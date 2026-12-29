# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "praat-parselmouth", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "soundfile", "safetensors", "utmost @ git+https://github.com/sarulab-speech/UTMOST@a97810a5f686ca873631b33a2545e66c4c9a57e0"]
# ///
"""Check how well one voice carries emotion. Everything we learned, in one command.

    set -a; . ./.env; set +a
    uv run check.py kavya_hi_conversational
    uv run check.py simran_enhi_companion en-IN
    uv run check.py kavya_hi_conversational --listen your_name
    uv run check.py any_name --voice examples/mac_voice.py    # any other voice, see that file
    uv run check.py new_name --gate --against old_name        # before a release: exit code 1 if a rule got worse

It says five plain lines in four feelings, two takes each, and writes reports/<voice>.md. The numbers for each clip go to data/check_<voice>.csv.

- Rules: three things a voice agent needs from every clip, each with its worst clip if it breaks.
- Compare: next to a neutral clip of the same line, do two AI judges pick the right one?
- Name: how many single clips does each judge name? Shown only so you can see them disagree.
- Listen: a person hears 16 single clips, blind. Only this tells you if users will feel it.

About three minutes for a new voice. Finished clips are kept, but a gate always makes new ones.
"""
import argparse
import csv
import hashlib
import json
import os
import pathlib
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["feelings", "judging", "listening"]

LINES = [2, 4, 6, 7, 9]
FEELINGS = ["neutral", "happy", "sad", "angry"]


def speaker(path):
    """Sarvam's voice, or your own file with say(text, feeling, voice, language) that returns the bytes of a sound file.

    Also what the clips are made with, so a new model or a changed file never gets the old clips.
    """
    if not path:
        from say import say
        return say, os.environ.get("TTS_MODEL", "public")
    import io
    import runpy

    import soundfile

    yours = runpy.run_path(path)["say"]

    def say_as_wav(*asked):
        x, rate = soundfile.read(io.BytesIO(yours(*asked)), always_2d=True)
        wav = io.BytesIO()
        soundfile.write(wav, x.mean(1), rate, format="WAV", subtype="PCM_16")
        return wav.getvalue(), None, None

    return say_as_wav, hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def make(row, say, made_with, fresh=False):
    from harness import longest_hold, measure, transcribe, word_errors

    wav = pathlib.Path(f"clips/{row['clip']}.wav")
    note = wav.with_suffix(".json")
    made = {"made_with": made_with, "text": row["text"]}  # another voice, model or line needs a new clip
    if fresh or not note.exists() or made != {k: json.loads(note.read_text()).get(k, made[k]) for k in made}:
        started = time.time()
        audio, request_id, warnings = say(row["text"], row["asked"], row["voice"], row["language"])
        heard = transcribe(audio, row["language"])
        wav.write_bytes(audio)
        note.write_text(json.dumps({"heard": heard["transcript"], "words": heard["words"], "warnings": warnings, "request_id": request_id, **made}, ensure_ascii=False))
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    found = json.loads(note.read_text())
    return {**row, "word_errors": word_errors(row["line_options"], found["heard"]), "warning": bool(found["warnings"]), "hold": longest_hold(wav),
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
    return [
        ("Never gets stuck: no note held for over 1 s", "the caller hears a buzz, or thinks the line is dead", clips["hold"], 1),
        ("Stops with the words: no sound over 0.2 s after the last one", "the turn ends late, or a laugh is cut off", clips["extra_sound"], 0.2),
        ("The feeling never changes the words", "the caller gets wrong information", clips["word_errors"], 0),
    ]


def told_apart(clips, feeling):
    """Can each judge tell this feeling from neutral? At least 17 of 20 pairs right, our rule of thumb."""
    return [right / pairs >= 0.85 for right, pairs in (compare(clips, mark, feeling, "neutral") for mark in ("e_", "u_"))]


def verdict(clips, feeling):
    """One plain sentence."""
    clear = told_apart(clips, feeling)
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
        worst = f"`{clips.loc[badness.idxmax(), 'clip'].split('/')[-1]}` ({badness.max():.2g})" if broken else "none"
        lines.append(f"| {rule} | {harm} | {len(clips) - broken} of {len(clips)} | {worst} |")
    lines += ["", "This is a test, not a proof. Even a rule that held in 40 of 40 clips could still break in about 7 of 100.", "",
             "## Does the voice change with the feeling?", "",
             "Two clips, same line. Does the judge give the asked one the higher score? Guessing gives half, and a tie counts as wrong.", "",
             "| Feeling | Against | emotion2vec | UTMOST |", "|---|---|---|---|"]
    for feeling, other in (("angry", "neutral"), ("angry", "happy"), ("happy", "neutral"), ("sad", "neutral")):
        lines.append(f"| {feeling} | {other} | {of(compare(clips, 'e_', feeling, other))} | {of(compare(clips, 'u_', feeling, other))} |")
    lines += ["", "## Can a judge name it in one clip?", "", "Do not use this as a score. The two judges often disagree here.", "",
              "| Feeling | emotion2vec | UTMOST |", "|---|---|---|"]
    for feeling in FEELINGS:
        part = clips[clips["asked"] == feeling]
        named = [int((part[[m + f for f in FEELINGS]].idxmax(axis=1) == m + feeling).sum()) for m in ("e_", "u_")]
        lines.append(f"| {feeling} | {named[0]} of {len(part)} | {named[1]} of {len(part)} |")
    if clips["warning"].any():
        lines += ["", f"The API gave a quality warning on {int(clips['warning'].sum())} of {len(clips)} clips."]
    lines += ["", "## Can a person name it in one clip?", ""]
    answers = pathlib.Path("data/answers_check.csv")
    heard = [r for r in csv.DictReader(answers.open())] if answers.exists() else []
    asked = dict(zip(clips["clip"], clips["asked"]))
    heard = [r for r in heard if r["clip"] in asked and r["sound"] == sound_id(r["clip"])]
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


def sound_id(clip):
    """An answer belongs to this exact sound. New clips get the same names, but nobody has heard them."""
    return hashlib.sha256(pathlib.Path(f"clips/{clip}.wav").read_bytes()).hexdigest()[:12]


def listen(rows, listener):
    """Four clips of each feeling, one at a time."""
    from listen import CHOICES, ask

    answers = pathlib.Path("data/answers_check.csv")
    done = {(r["clip"], r["sound"]) for r in csv.DictReader(answers.open()) if r["listener"] == listener} if answers.exists() else set()
    order = random.Random(listener + rows[0]["clip"])
    todo = [c for f in FEELINGS for c in order.sample([r["clip"] for r in rows if r["asked"] == f], 4)]
    order.shuffle(todo)
    todo = [c for c in todo if (c, sound_id(c)) not in done]
    print("What do you feel in the voice?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip}.wav"], CHOICES)
        new = not answers.exists()
        with answers.open("a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "heard", "note", "sound"])
            out.writerow([listener, clip, CHOICES[answer[0]], answer[1:].strip(), sound_id(clip)])


def gate(clips, old=None):
    """Rules that break. With an earlier check: rules that break more often than then, and feelings that got lost.

    A happy clip gets an extra sound by luck, so the same voice checked twice can differ. One or two more broken clips
    than before do not stop a release. A stuck note is rare and always does.
    """
    broken = lambda c: [int((badness > limit).sum()) for _, _, badness, limit in rules(c)]
    before = [0, 0, 0] if old is None else broken(old)
    worse = [f"{rule}: broken in {now} clips, before {then}" for (rule, *_), now, then in zip(rules(clips), broken(clips), before) if now > then + (0 if old is None or "stuck" in rule else 2)]
    lost = [] if old is None else [f for f in FEELINGS[1:] if all(told_apart(old, f)) and not any(told_apart(clips, f))]
    return worse + [f"{f}: both judges could tell it from neutral before, now neither can" for f in lost]


def main():
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("name", help="a Sarvam voice, or any name you like with --voice")
    args.add_argument("language", nargs="?", default="hi-IN", choices=["hi-IN", "en-IN"])
    args.add_argument("--voice", metavar="FILE", help="a Python file that speaks with another voice")
    args.add_argument("--listen", metavar="NAME", help="a person listens, blind")
    args.add_argument("--gate", action="store_true", help="exit code 1 if a rule breaks")
    args.add_argument("--against", metavar="NAME", help="gate against this earlier check: fail if a rule breaks in three more clips than in it, if a note gets stuck more often, or if a feeling got lost")
    args = args.parse_args()
    rows, voice = rows_for(args.name, args.language), speaker(args.voice)
    gated = bool(args.gate or args.against)  # needs new clips: the maker can change a voice behind the same name
    print(f"Making {len(rows)} clips, about two minutes. {'A gate makes all of them new.' if gated else 'Finished clips are kept.'}", flush=True)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(lambda row: make(row, *voice, gated), rows))
    if args.listen:
        listen(rows, args.listen)
    import pandas as pd

    old = pd.read_csv(f"data/check_{args.against}_{args.language[:2]}.csv") if args.against else None  # before a check with the same name replaces it
    clips = judge(rows)
    worse = gate(clips, old) if gated else []
    if not (worse and args.name == args.against):  # a failed check never becomes the one to beat, or a second try would pass
        clips.drop(columns=["line_options"]).to_csv(f"data/check_{args.name}_{args.language[:2]}.csv", index=False)
    report(clips, args.name, args.language)
    if gated:
        print("\nGATE:", "do not ship. " + "; ".join(worse) if worse else "nothing got worse. A person should still listen.")
        sys.exit(bool(worse))


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nSaved. Run the same command to carry on.")  # not 0, or a stopped --gate would pass
