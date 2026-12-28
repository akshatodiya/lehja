"""Can a small change make a weak emotion stronger? Saves clips in clips/fixes and lists them in fixes.csv.

    set -a; . ./.env; set +a
    python3 feelings/fixes.py

The plain tag is compared with punctuation, with another tag, and with another voice.
The words never change. The plain clips are the ones harness.py already made.
"""
import csv
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from say import VOICE, say
from scenes import HINDI

FOLDER = pathlib.Path("clips/fixes")
LINES = [1, 3, 5, 7, 9]
FIXES = {  # emotion: {fix: (text, voice)}
    "angry": {"punctuation": ("<angry>{}!", VOICE), "other tag": ("<shout>{}!", VOICE), "other voice": ("<angry>{}।", "ashok_hi_character")},
    "sad": {"punctuation": ("<sad>{}...", VOICE), "other tag": ("<sad>[SIGH] {}।", VOICE), "other voice": ("<sad>{}।", "simran_hi_latenight")},
    "fear": {"punctuation": ("<fear>{}...", VOICE), "other tag": ("<whisper>{}...", VOICE), "other voice": ("<fear>{}।", "mukul_hi_suspense")},
}


def fixes():
    for emotion, options in FIXES.items():
        for n in LINES:
            for take in (1, 2):
                yield {"clip": f"{n:02}_{emotion}_{take}", "asked": emotion, "fix": "plain", "line": n, "text": HINDI[n - 1], "voice": VOICE}
                for fix, (text, voice) in options.items():
                    name = f"{emotion}_{fix.replace(' ', '-')}_{n:02}_{take}"
                    yield {"clip": f"fixes/{name}", "asked": emotion, "fix": fix, "line": n, "text": text.format(HINDI[n - 1].rstrip("।")), "voice": voice}


def make(row):
    path = pathlib.Path(f"clips/{row['clip']}.wav")
    if not path.exists():
        started = time.time()
        path.write_bytes(say(row["text"], "neutral", row["voice"])[0])  # the tag is already in the text
        time.sleep(max(0, 9.5 - (time.time() - started)))
    return row


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, fixes()))
    with open("data/fixes.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    print(len(rows), "clips ready")


if __name__ == "__main__":
    main()
