# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "praat-parselmouth", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors", "utmost @ git+https://github.com/sarulab-speech/UTMOST@a97810a5f686ca873631b33a2545e66c4c9a57e0"]
# ///
"""Check how well one voice carries emotion. Everything we learned, in one command.

    set -a; . ./.env; set +a
    uv run check.py kavya_hi_conversational
    uv run check.py simran_enhi_companion en-IN
    uv run check.py kavya_hi_conversational --listen your_name

It says five plain lines in four feelings, two takes each, and writes reports/<voice>.md:

- Rules: three things a voice agent needs from every clip, each with its worst clip if it breaks.
- Compare: next to a neutral clip of the same line, do two AI judges pick the right one?
- Name: how many single clips does each judge name? Shown only so you can see them disagree.
- Listen: a person hears 16 single clips, blind. Only this tells you if users will feel it.

About three minutes for a new voice. Finished clips are kept.
"""
import csv
import json
import pathlib
import random
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor

LINES = [2, 4, 6, 7, 9]
FEELINGS = ["neutral", "happy", "sad", "angry"]


def make(row):
    from harness import measure, transcribe, word_errors
    from say import say

    wav = pathlib.Path(f"clips/{row['clip']}.wav")
    note = wav.with_suffix(".json")
    if not note.exists():
        started = time.time()
        audio, _, warnings = say(row["text"], row["asked"], row["voice"], row["language"])
        heard = transcribe(audio, row["language"])
        wav.write_bytes(audio)
        note.write_text(json.dumps({"heard": heard["transcript"], "words": heard["words"], "warnings": warnings}, ensure_ascii=False))
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    found = json.loads(note.read_text())
    with wave.open(str(wav)) as w:
        seconds = w.getnframes() / w.getframerate()
    return {**row, "word_errors": word_errors(row["line_options"], found["heard"]), "warning": bool(found["warnings"]), "seconds": seconds,
            "extra_sound": measure(wav.read_bytes(), found["words"])["sound_after"]}


def rows_for(voice, language):
    from scenes import ENGLISH, HINDI

    options = pathlib.Path("lines.txt").read_text().splitlines() if language == "hi-IN" else ENGLISH
    spoken = HINDI if language == "hi-IN" else ENGLISH
    folder = f"check/{voice}_{language[:2]}"
    pathlib.Path(f"clips/{folder}").mkdir(parents=True, exist_ok=True)
    return [{"clip": f"{folder}/{n:02}_{feeling}_{take}", "voice": voice, "language": language, "line": n, "asked": feeling,
             "text": spoken[n - 1], "line_options": options[n - 1]}
            for take in (1, 2) for n in LINES for feeling in FEELINGS]


def compare(clips, mark, feeling, other):
    """Of all pairs with the same line, how often does the asked clip get the higher score?"""
    pairs = clips[clips["asked"] == feeling].merge(clips[clips["asked"] == other], on="line", suffixes=("", "_other"))
    return int((pairs[mark + feeling] > pairs[f"{mark}{feeling}_other"]).sum()), len(pairs)


def judge(rows):
    import pandas as pd
    import torch
    import utmost

    from judges import emotion2vec_scores

    print("Two AI judges are listening. This takes about a minute.", flush=True)
    clips = pd.DataFrame(rows)
    clips = clips.join(emotion2vec_scores(clips)[FEELINGS].add_prefix("e_"))
    torch.set_num_threads(4)
    replies = utmost.load(device="cpu").predict([f"clips/{c}.wav" for c in clips["clip"]])
    for f in FEELINGS:
        clips[f"u_{f}"] = [r["category"][f.capitalize()] for r in replies]
    return clips


def rules(clips):
    """What a voice agent needs from every clip: (rule, harm, how bad each clip is, the limit)."""
    normal = clips[clips["asked"] == "neutral"].groupby("line")["seconds"].mean()
    return [
        ("Never gets stuck: at most twice as long as neutral", "the caller waits, or thinks the line is dead", clips["seconds"] / clips["line"].map(normal), 2),
        ("Stops with the words: no sound over 0.2 s after the last one", "the turn ends late, or a laugh is cut off", clips["extra_sound"], 0.2),
        ("The feeling never changes the words", "the caller gets wrong information", clips["word_errors"], 0),
    ]


def verdict(clips, feeling):
    """One plain sentence. Clear means at least 17 of 20 pairs right, our rule of thumb."""
    right, pairs = zip(*(compare(clips, mark, feeling, "neutral") for mark in ("e_", "u_")))
    clear = [r / n >= 0.85 for r, n in zip(right, pairs)]
    if all(clear):
        return "The voice changes, and both judges can tell. A person still has to say if it is heard."
    if any(clear):
        return "The judges do not agree. Let people listen before you use it."
    return "No clear change from neutral."


def report(clips, voice, language):
    of = lambda pair: f"{pair[0]} of {pair[1]}"
    lines = [f"# {voice}, {language}", "", f"{len(clips)} clips: {len(LINES)} plain lines, {len(FEELINGS)} feelings, 2 takes.", "",
             "## In short", "",
             *(f"- **{f.capitalize()}:** {verdict(clips, f)}" for f in ("angry", "happy", "sad")), "",
             "## Rules for a voice agent", "", "Every clip must keep every rule. A broken rule comes with its worst clip, so you can play it.", "",
             "| Rule | If it breaks | Held in | Worst clip |", "|---|---|---|---|"]
    for rule, harm, badness, limit in rules(clips):
        broken = int((badness > limit).sum())
        worst = f"`{clips.loc[badness.idxmax(), 'clip'].split('/')[-1]}` ({badness.max():.1f})" if broken else "none"
        lines.append(f"| {rule} | {harm} | {len(clips) - broken} of {len(clips)} | {worst} |")
    lines += ["", "This is a test, not a proof. Even a rule that held in 40 of 40 clips could still break in about 7 of 100.", "",
             "## Does the voice change with the feeling?", "",
             "Two clips, same line. Does the judge give the asked one the higher score? Guessing gives half.", "",
             "| Feeling | Against | emotion2vec | UTMOST |", "|---|---|---|---|"]
    for feeling, other in (("angry", "neutral"), ("angry", "happy"), ("happy", "neutral"), ("sad", "neutral")):
        lines.append(f"| {feeling} | {other} | {of(compare(clips, 'e_', feeling, other))} | {of(compare(clips, 'u_', feeling, other))} |")
    lines += ["", "## Can a judge name it in one clip?", "", "Do not use this as a score. The two judges often disagree here.", "",
              "| Feeling | emotion2vec | UTMOST |", "|---|---|---|"]
    for feeling in FEELINGS:
        part = clips[clips["asked"] == feeling]
        named = [int((part[[m + f for f in FEELINGS]].idxmax(axis=1) == m + feeling).sum()) for m in ("e_", "u_")]
        lines.append(f"| {feeling} | {named[0]} of {len(part)} | {named[1]} of {len(part)} |")
    lines += ["", f"The API gave a quality warning on {int(clips['warning'].sum())} of {len(clips)} clips.", "", "## Can a person name it in one clip?", ""]
    answers = pathlib.Path("data/answers_check.csv")
    heard = [r for r in csv.DictReader(answers.open())] if answers.exists() else []
    asked = dict(zip(clips["clip"], clips["asked"]))
    heard = [r for r in heard if r["clip"] in asked]
    if heard:
        lines += [f"Blind, one clip at a time. Listeners: {len({r['listener'] for r in heard})}.", "", "| Feeling | Heard | Heard as neutral |", "|---|---|---|"]
        for feeling in FEELINGS:
            part = [r["heard"] for r in heard if asked[r["clip"]] == feeling]
            lines.append(f"| {feeling} | {part.count(feeling)} of {len(part)} | {part.count('neutral')} of {len(part)} |")
    else:
        lines.append(f"Nobody has listened yet. Only a person can answer this: `uv run check.py {voice} {language} --listen your_name`")
    path = pathlib.Path(f"reports/{voice}_{language[:2]}.md")
    path.parent.mkdir(exist_ok=True)
    path.write_text("\n".join(lines) + "\n")
    print("\n".join(lines), f"\nSaved {path}")


def listen(rows, listener):
    """Four clips of each feeling, one at a time."""
    from listen import CHOICES, ask

    answers = pathlib.Path("data/answers_check.csv")
    done = {r["clip"] for r in csv.DictReader(answers.open()) if r["listener"] == listener} if answers.exists() else set()
    order = random.Random(listener + rows[0]["clip"])
    todo = [c for f in FEELINGS for c in order.sample([r["clip"] for r in rows if r["asked"] == f], 4)]
    order.shuffle(todo)
    todo = [c for c in todo if c not in done]
    print("What do you feel in the voice?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip}.wav"], CHOICES)
        new = not answers.exists()
        with answers.open("a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "heard", "note"])
            out.writerow([listener, clip, CHOICES[answer[0]], answer[1:].strip()])


def main():
    args = sys.argv[1:]
    listener = args[args.index("--listen") + 1] if "--listen" in args else None
    names = args[:args.index("--listen")] if listener else args
    if not names:
        sys.exit(__doc__)
    voice, language = names[0], names[1] if len(names) > 1 else "hi-IN"
    rows = rows_for(voice, language)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, rows))
    if listener:
        listen(rows, listener)
    report(judge(rows), voice, language)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
