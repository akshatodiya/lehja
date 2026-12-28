"""Does an emotion depend on the voice? Saves clips in clips/by_voice and lists them in voices.csv.

    set -a; . ./.env; set +a
    python3 feelings/voices.py

Eight Hindi voices say five of our neutral lines in every emotion, two takes each.
"""
import csv
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from say import EMOTIONS, say
from scenes import HINDI

FOLDER = pathlib.Path("clips/by_voice")
LINES = [2, 4, 6, 7, 9]
VOICES = [
    "simran_hi_conversation", "kavya_hi_conversational", "roopa_hi_conversational", "sanchita_hi_romantic",
    "kabir_hi_conversational", "rahul_hi_conversational", "ashok_hi_character", "shubh_hi_stories_mixed",
]


def make(row):
    path = pathlib.Path(f"clips/{row['clip']}.wav")
    if not path.exists():
        started = time.time()
        path.write_bytes(say(row["text"], row["asked"], row["voice"])[0])
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    return row


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    rows = [{"clip": f"by_voice/{voice.split('_')[0]}_{n:02}_{emotion}_{take}", "asked": emotion, "voice": voice, "line": n, "text": HINDI[n - 1]}
            for take in (1, 2) for voice in VOICES for n in LINES for emotion in EMOTIONS]
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, rows))
    with open("data/voices.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    print(len(rows), "clips ready")


if __name__ == "__main__":
    main()
