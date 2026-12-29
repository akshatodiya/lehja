# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Generate every line in every emotion, check each clip, write results.csv.

    set -a; . ./.env; set +a
    uv run harness.py --lines 3 --takes 3

In lines.txt, a|b means both spellings are correct. The first one is spoken.
Finished clips are kept, so a stopped run can be started again.
"""
import argparse
import csv
import io
import json
import pathlib
import re
import time
import unicodedata
import uuid
import wave

import numpy as np

from say import EMOTIONS, MODEL, call, say

CLIPS = pathlib.Path("clips")


def plain(word):
    """Drop case, punctuation and spelling marks that do not change the word."""
    word = unicodedata.normalize("NFD", word.lower()).replace("\u0901", "\u0902").replace("\u2212", "-")
    word = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in word)  # ५ and 5 are the same
    keep = {m.start() for m in re.finditer(r"[.:,-](?=\d)", word)}  # 2.5 is not 25, and -5 is not 5
    return "".join(c for i, c in enumerate(word) if i in keep or c.isalnum() or (unicodedata.category(c) in ("Mn", "Mc") and c != "\u093c"))


def words_of(text):
    """Split into words. A hyphen between letters is a space, so एक-दो is एक दो."""
    return re.sub(r"(?<=[^\s\d])-(?=[^\s\d])", " ", text).split()


def transcribe(audio, language="hi-IN", mode="verbatim"):
    """verbatim writes numbers as they were spoken, transcribe writes them as digits."""
    edge = uuid.uuid4().hex
    fields = {"model": "saaras:v4", "language_code": language, "mode": mode, "timestamp_granularity": "word"}
    body = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items())
    body += f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="clip.wav"\r\nContent-Type: audio/wav\r\n\r\n'
    return call("speech-to-text", body.encode() + audio + f"\r\n--{edge}--\r\n".encode(), f"multipart/form-data; boundary={edge}")


def word_errors(line, heard):
    """Fewest words to add, drop or swap to turn what was heard into the line."""
    want = [{plain(w) for w in token.split("|")} for token in words_of(line)]
    want = [options for options in want if options != {""}]
    got = [w for w in map(plain, words_of(heard)) if w]
    return distance([[word not in options for word in got] for options in want], len(got))


def distance(differs, heard, smallest=min):
    """Edit distance. differs[i][j] is 1 if word i of the line is not word j that was heard. Proved in prove.py."""
    row = list(range(heard + 1))
    for i, line_word in enumerate(differs, 1):
        last, row[0] = row[0], i
        for j, wrong in enumerate(line_word, 1):
            last, row[j] = row[j], smallest(row[j] + 1, row[j - 1] + 1, last + wrong)
    return row[-1]


def measure(audio, words):
    """Pitch, breathiness, loudness and speed of the spoken part, and any sound from 0.15 s after the last word.

    Pitch is in semitones above 100 Hz. clear_voice is harmonics-to-noise in dB: lower means breathier.
    """
    with wave.open(io.BytesIO(audio)) as w:
        rate = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    size, hop = int(rate * 0.04), int(rate * 0.01)
    frames = np.lib.stride_tricks.sliding_window_view(x, size)[::hop]
    loud = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-6)
    when = np.arange(len(frames)) * hop / rate
    start = min((w["start"] for w in words if w["start"] is not None), default=0)
    end = max((w["end"] for w in words if w["end"] is not None), default=len(x) / rate)
    active = loud > loud.max() - 35
    spoken = active & (when >= start) & (when <= end)

    import parselmouth  # here, so that scripts which only count need no sound packages

    voice = parselmouth.Sound(x, rate).extract_part(start, max(end, start + 0.1))
    hertz = voice.to_pitch(pitch_floor=90, pitch_ceiling=500).selected_array["frequency"]
    pitch = 12 * np.log2(hertz[hertz > 0] / 100) if (hertz > 0).any() else np.array([np.nan])
    harmonicity = voice.to_harmonicity().values
    return {
        "pitch": np.median(pitch),
        "pitch_range": np.percentile(pitch, 90) - np.percentile(pitch, 10),
        "clear_voice": harmonicity[harmonicity > -200].mean() if (harmonicity > -200).any() else np.nan,
        "loudness": loud[spoken].mean() if spoken.any() else np.nan,
        "seconds": end - start,
        "sound_after": float((active & (when > end + 0.15)).sum() * hop / rate),
    }


def longest_hold(path):
    """Longest time, in seconds, that the voice stays on one note (within a semitone).

    In 200 clips of real actors it never passed 0.64. A stuck voice holds for seconds.
    """
    import parselmouth

    hertz = parselmouth.Sound(str(path)).to_pitch(0.01, 75, 600).selected_array["frequency"]
    longest = start = 0
    for end in range(len(hertz)):
        if hertz[end] == 0:
            start = end + 1
            continue
        while hertz[start:end + 1].max() / hertz[start:end + 1].min() > 2 ** (1 / 12):
            start += 1
        longest = max(longest, end + 1 - start)
    return longest / 100


def make(line, name, emotion):
    """Generate and transcribe one clip, or load it if this line was already done."""
    wav, note = CLIPS / f"{name}.wav", CLIPS / f"{name}.json"
    made = {"line": line, "model": MODEL}
    if not note.exists() or made != {k: json.loads(note.read_text()).get(k, made[k]) for k in made}:
        started = time.time()
        text = " ".join(token.split("|")[0] for token in line.split())
        audio, request_id, warnings = say(text, emotion)
        heard = transcribe(audio)
        wav.write_bytes(audio)
        note.write_text(json.dumps({**made, "request_id": request_id, "warnings": warnings, "heard": heard["transcript"], "words": heard["words"]}, ensure_ascii=False))
        time.sleep(max(0, 3.2 - (time.time() - started)))  # 20 requests a minute
    return wav.read_bytes(), json.loads(note.read_text())


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--lines", type=int)
    args.add_argument("--takes", type=int, default=3)
    args = args.parse_args()
    CLIPS.mkdir(exist_ok=True)

    rows = []
    for n, line in enumerate(pathlib.Path("lines.txt").read_text().splitlines()[: args.lines], 1):
        for emotion in EMOTIONS:
            for take in range(1, args.takes + 1):
                name = f"{n:02}_{emotion}_{take}"
                audio, note = make(line, name, emotion)
                rows.append({"clip": name, "line": n, "emotion": emotion, "take": take,
                             "word_errors": word_errors(line, note["heard"]), **measure(audio, note["words"]),
                             "warnings": note["warnings"] or "", "heard": note["heard"]})
                print(name, note["heard"], flush=True)

    for row in rows:
        base = [r for r in rows if r["line"] == row["line"] and r["emotion"] == "neutral"]
        row["pitch_change"] = row["pitch"] - np.mean([r["pitch"] for r in base])
        row["loudness_change"] = row["loudness"] - np.mean([r["loudness"] for r in base])
        row["speed_change"] = 100 * (np.mean([r["seconds"] for r in base]) / row["seconds"] - 1)
        flags = []
        if row["word_errors"]:
            flags.append("words")
        if row["sound_after"] > 0.2:
            flags.append("extra sound")
        if row["emotion"] != "neutral" and abs(row["pitch_change"]) < 1.5 and abs(row["loudness_change"]) < 2 and abs(row["speed_change"]) < 10:
            flags.append("close to neutral")
        row["flags"] = ", ".join(flags)

    with open("data/results.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows({k: round(float(v), 2) if isinstance(v, (float, np.floating)) else v for k, v in row.items()} for row in rows)


if __name__ == "__main__":
    main()
