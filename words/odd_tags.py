# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""What happens to empty template fields and badly written tags? Writes odd_tags.csv.

    set -a; . ./.env; set +a
    uv run words/odd_tags.py

heard: what speech to text wrote. warning: what the API said about the text.
"""
import csv
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from say import say

TEXTS = {
    "empty field": ["नमस्ते <name> जी, आपका order आ गया है।", "आपकी delivery <date> को होगी।", "आपका plan <year> तक valid है।", "<dear> customer, आपका order आ गया है।"],
    "badly written tag": [f"नमस्ते {tag} राहुल जी, आपका order आ गया है।" for tag in ("<angrry>", "< angry >", "<ANGRY>", "[laugh]", "[LAUGHH]", "＜angry＞", "<गुस्सा>")],
}


def look(row):
    kind, text = row
    audio, _, warnings = say(text, "neutral", "kavya_hi_conversational")
    heard = transcribe(audio)["transcript"]
    time.sleep(4)  # two at a time, under 20 requests a minute
    return {"kind": kind, "text": text, "heard": heard, "warning": " ".join(warnings or [])}


if __name__ == "__main__":
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(look, [(kind, text) for kind, texts in TEXTS.items() for text in texts]))
    with open("data/odd_tags.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for r in rows:
        print(r["text"], "|", r["heard"], "|", r["warning"])
