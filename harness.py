# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy"]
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
import time
import unicodedata
import uuid
import wave

import numpy as np

from say import EMOTIONS, call, say

CLIPS = pathlib.Path("clips")


def plain(word):
    """Drop case, punctuation and spelling marks that do not change the word."""
    word = unicodedata.normalize("NFD", word.lower()).replace("\u0901", "\u0902")
    return "".join(c for c in word if c.isalnum() or (unicodedata.category(c) in ("Mn", "Mc") and c != "\u093c"))


def transcribe(audio):
    edge = uuid.uuid4().hex
    fields = {"model": "saaras:v4", "language_code": "hi-IN", "mode": "verbatim", "timestamp_granularity": "word"}
    body = "".join(f'--{edge}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n' for k, v in fields.items())
    body += f'--{edge}\r\nContent-Disposition: form-data; name="file"; filename="clip.wav"\r\nContent-Type: audio/wav\r\n\r\n'
    return call("speech-to-text", body.encode() + audio + f"\r\n--{edge}--\r\n".encode(), f"multipart/form-data; boundary={edge}")


def word_errors(line, heard):
    """Fewest words to add, drop or swap to turn what was heard into the line."""
    want = [{plain(w) for w in token.split("|")} for token in line.split()]
    got = [plain(w) for w in heard.split()]
    got = [w for w in got if w]
    row = list(range(len(got) + 1))
    for i, options in enumerate(want, 1):
        last, row[0] = row[0], i
        for j, word in enumerate(got, 1):
            last, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, last + (word not in options))
    return row[-1]


def measure(audio, words):
    """Pitch, loudness and speed of the spoken part, and any sound after the last word."""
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

    pitch = []
    low, high = int(rate / 500), int(rate / 90)
    for frame in frames[spoken]:
        frame = frame - frame.mean()
        spectrum = np.fft.rfft(frame, 2 * size)
        r = np.fft.irfft(abs(spectrum) ** 2)[:high]
        r = r / (r[0] + 1e-9) / (1 - np.arange(high) / size)
        # The true period also peaks at its multiples, so take the first strong peak.
        peaks = [i for i in range(low, high - 1) if r[i - 1] < r[i] >= r[i + 1] and r[i] > 0.9 * r[low:].max()]
        lag = peaks[0] if peaks else low + r[low:].argmax()
        if r[lag] > 0.6:
            pitch.append(12 * np.log2(rate / lag / 100))
    pitch = np.array(pitch or [np.nan])
    return {
        "pitch": np.median(pitch),
        "pitch_range": np.percentile(pitch, 90) - np.percentile(pitch, 10),
        "loudness": loud[spoken].mean() if spoken.any() else np.nan,
        "seconds": end - start,
        "sound_after": float((active & (when > end + 0.15)).sum() * hop / rate),
    }


def make(line, name, emotion):
    """Generate and transcribe one clip, or load it if this line was already done."""
    wav, note = CLIPS / f"{name}.wav", CLIPS / f"{name}.json"
    if not note.exists() or json.loads(note.read_text())["line"] != line:
        started = time.time()
        text = " ".join(token.split("|")[0] for token in line.split())
        audio, request_id, warnings = say(text, emotion)
        heard = transcribe(audio)
        wav.write_bytes(audio)
        note.write_text(json.dumps({"line": line, "request_id": request_id, "warnings": warnings, "heard": heard["transcript"], "words": heard["words"]}, ensure_ascii=False))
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
                             "warnings": note["warnings"] or "", "heard": note["heard"], "request_id": note["request_id"]})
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

    with open("results.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows({k: round(float(v), 2) if isinstance(v, (float, np.floating)) else v for k, v in row.items()} for row in rows)


if __name__ == "__main__":
    main()
