"""Do the words alone already suggest a feeling? Writes text_check.csv.

    set -a; . ./.env; set +a
    python3 words/text_check.py

Sarvam 105B reads each line as plain text, five times. A line is fair to use only
if it reads as neutral, so any feeling people hear must come from the voice.
The control lines are emotional on purpose, to show it does not call everything neutral.
"""
import csv
import pathlib
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from say import EMOTIONS, call

ASKS = 5
CONTROLS = {
    "happy": "मुझे job मिल गई, आज party मेरी तरफ से!",
    "sad": "दादी अब नहीं रहीं, घर बहुत खाली लगता है।",
    "angry": "तुमने फिर झूठ बोला, निकल जाओ यहाँ से!",
    "fear": "कोई दरवाज़ा तोड़ रहा है, please जल्दी police को बुलाओ!",
}
QUESTION = "Read this line as plain text. Which one feeling do the words alone suggest: neutral, happy, sad, angry or fear? Reply with one word.\n\n"


def guess(text):
    reply = call("v1/chat/completions", {
        "model": "sarvam-105b",
        "messages": [{"role": "user", "content": QUESTION + text}],
        "max_tokens": 2000,
    })
    word = (reply["choices"][0]["message"]["content"] or "").strip().lower().strip(".")
    return word if word in EMOTIONS else "no answer"


def main():
    lines = pathlib.Path("lines.txt").read_text().splitlines()
    rows = [("neutral", " ".join(t.split("|")[0] for t in line.split())) for line in lines]
    rows += CONTROLS.items()
    with ThreadPoolExecutor(4) as pool:
        guesses = list(pool.map(guess, [text for _, text in rows for _ in range(ASKS)]))
    with open("data/text_check.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["text", "expected", "guesses", "matches"])
        for i, (expected, text) in enumerate(rows):
            mine = guesses[i * ASKS:(i + 1) * ASKS]
            out.writerow([text, expected, " ".join(mine), mine.count(expected)])
            print(f"{mine.count(expected)}/{ASKS} {expected:8} {text}  {mine}")


if __name__ == "__main__":
    main()
