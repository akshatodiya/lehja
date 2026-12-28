# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""One word, five meanings: can the voice change what "अच्छा" means? Writes one_word.csv.

    set -a; . ./.env; set +a
    uv run words/one_word.py
"""
import csv
import pathlib
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import longest_hold
from say import say

FOLDER = pathlib.Path("clips/one_word")
VOICES = ["kavya_hi_conversational", "rahul_hi_conversational", "simran_hi_conversation", "ashok_hi_character"]
FEELINGS = ["neutral", "happy", "sad", "angry", "confused"]


def make(clip):
    voice, asked = clip
    path = FOLDER / f"{voice.split('_')[0]}_{asked}.wav"
    if not path.exists():
        path.write_bytes(say("अच्छा।", asked, voice)[0])
    with wave.open(str(path)) as w:
        seconds = w.getnframes() / w.getframerate()
    return {"clip": f"one_word/{path.stem}", "voice": voice, "asked": asked, "seconds": round(seconds, 2), "hold": longest_hold(path)}


if __name__ == "__main__":
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(make, [(v, f) for v in VOICES for f in FEELINGS]))
    with open("data/one_word.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for r in rows:
        print(r["clip"], r["seconds"], r["hold"])
