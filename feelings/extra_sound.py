# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Does a feeling bring a sound that nobody asked for? Writes extra_sound.csv.

Five everyday lines in eight voices (voices.csv), and in two voices the call lines (agent_lines.csv) and four short lines of good news.

    set -a; . ./.env; set +a
    uv run feelings/extra_sound.py

sound_after: seconds of sound from 0.15 s after the last word, the same measure and 0.2 s limit as everywhere.
quiet_before: the longest quiet between the last word and that sound. With none, it may be the last word drawn out.
"""
import csv
import io
import json
import pathlib
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path += ["."]  # run it from the main folder

from harness import measure, transcribe
from say import say

NEWS = {"order": "आपका order आ गया है।", "loan": "आपका loan approve हो गया है।", "booking": "आपकी booking हो गई है।", "payment": "आपका payment मिल गया है।"}


def quiet_before(audio, end):
    """Longest quiet, in seconds, between just before the end of the last word and the last sound."""
    with wave.open(io.BytesIO(audio)) as w:
        rate = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    frames = np.lib.stride_tricks.sliding_window_view(x, int(rate * 0.04))[::int(rate * 0.01)]
    loud = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-6)
    active = np.flatnonzero(loud > loud.max() - 35)
    active = active[active >= (end - 0.15) * 100]
    return float((np.diff(active).max(initial=1) - 1) / 100)


def look(row):
    path = pathlib.Path(f"clips/{row['clip']}.wav")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(say(row["text"], row["asked"], row["voice"])[0])
    audio, note = path.read_bytes(), path.with_suffix(".words.json")
    if not note.exists():
        note.write_text(json.dumps(transcribe(audio), ensure_ascii=False))
    words = json.loads(note.read_text())["words"]
    after = measure(audio, words)["sound_after"]
    quiet = quiet_before(audio, max(w["end"] for w in words if w["end"] is not None)) if after > 0.2 else ""
    return {"lines": row["lines"], "clip": row["clip"], "asked": row["asked"], "voice": row["voice"], "text": row["text"], "sound_after": round(after, 2), "quiet_before": quiet}


def main():
    rows = []
    for lines, table in (("everyday", "voices"), ("call", "agent_lines")):
        with open(f"data/{table}.csv") as f:
            rows += [{**r, "lines": lines} for r in csv.DictReader(f) if r["asked"] != "fear"]
    for voice in ("kavya_hi_conversational", "rahul_hi_conversational"):
        for line, text in NEWS.items():
            for asked, take in [("happy", 1), ("happy", 2), ("happy", 3)] + [("neutral", 1)] * (line != "booking"):
                rows.append({"lines": "good news", "clip": f"good_news/{voice.split('_')[0]}_{line}_{asked}_{take}", "asked": asked, "voice": voice, "text": text})
    with ThreadPoolExecutor(2) as pool:
        out = list(pool.map(look, rows))
    with open("data/extra_sound.csv", "w", newline="") as f:
        table = csv.DictWriter(f, out[0].keys())
        table.writeheader()
        table.writerows(out)
    for kind, asked in dict.fromkeys((r["lines"], r["asked"]) for r in out):
        part = [r for r in out if (r["lines"], r["asked"]) == (kind, asked)]
        extra = [r for r in part if r["sound_after"] > 0.2]
        apart = [r["voice"] for r in extra if r["quiet_before"] >= 0.04]
        print(f"{kind}, {asked}: {len(extra)} of {len(part)} clips, {len(apart)} of them after a pause, voices: {len(set(apart))}")


if __name__ == "__main__":
    main()
