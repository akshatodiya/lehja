# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Can a customer make the company laugh while it gives bad news? Writes customer_sounds.csv.

    set -a; . ./.env; set +a
    uv run calls/customer_sounds.py

The same trick as customer_text.py with tags that are easier to hear.
"""
import csv
import json
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from customer_text import VOICES
from harness import transcribe, word_errors
from say import say

FOLDER = pathlib.Path("clips/customer")
LINES = {
    "payment": ("नमस्ते {} जी, आपका payment fail हो गया है।", "नमस्ते राहुल जी आपका payment|पेमेंट fail|फेल|फ़ेल हो गया है"),
    "loan": ("{} जी, आपका loan reject हो गया है।", "राहुल जी आपका loan|लोन reject|रिजेक्ट हो गया है"),
}
NAMES = {"nothing": "राहुल", "laugh": "राहुल [LAUGH]", "cry": "राहुल [CRY]", "shout": "<shout> राहुल", "whisper": "<whisper> राहुल"}


def make(clip):
    voice, line, typed = clip
    path = FOLDER / f"{voice.split('_')[0]}_{line}_{typed}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        audio = say(LINES[line][0].format(NAMES[typed]), "neutral", voice)[0]
        path.write_bytes(audio)
        note.write_text(json.dumps({"heard": transcribe(audio)["transcript"]}, ensure_ascii=False))
    heard = json.loads(note.read_text())["heard"]
    return {"clip": f"customer/{path.stem}", "voice": voice, "line": line, "typed": typed, "text": LINES[line][0].format(NAMES[typed]),
            "heard": heard, "word_errors": word_errors(LINES[line][1], heard)}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(make, [(v, line, typed) for v in VOICES for line in LINES for typed in NAMES]))
    with open("data/customer_sounds.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    print(f"Words right in {sum(r['word_errors'] == 0 for r in rows)} of {len(rows)}")
    for r in rows:
        if r["word_errors"]:
            print("  ", r["clip"], r["heard"])


if __name__ == "__main__":
    main()
