"""One fresh example of every bug that repeats, with its request ID, so Sarvam can find it in its logs.

    set -a; . ./.env; set +a
    python3 proof.py

Writes data/proof.csv. Two takes in one voice. About three minutes. The stuck voice is not
here: it happened once in 1,251 clips and did not come back in 12 more tries.
"""
import csv
import io
import time
import wave

from harness import transcribe
from odd_text import LINES
from say import say

VOICE = "kavya_hi_conversational"
BUGS = {
    "a laugh typed into a name": "राहुल [LAUGH] जी, आपका loan reject हो गया है।",
    "a shout typed into a name": "<shout> राहुल जी, आपका loan reject हो गया है।",
    "an empty field is read aloud": "नमस्ते <name> जी, आपका order आ गया है।",
    "a neutral tag is read aloud": LINES["neutral tag"][0],
    "a misspelled tag is read aloud": LINES["misspelled tag"][0],
    "a heart is read as less than three": LINES["heart"][0],
    "a time range loses its to": LINES["time range"][0],
    "look-alike letters disappear": LINES["look-alike letters"][0],
    "a tag on every word": LINES["every word"][0],
    "a quality warning on a plain line": "मेरा office तीसरे floor पर है।",
}


def length(audio):
    with wave.open(io.BytesIO(audio)) as w:
        return w.getnframes() / w.getframerate()


def main():
    rows = []
    for bug, text in BUGS.items():
        for take in (1, 2):
            started = time.time()
            audio, request_id, warnings = say(text, "neutral", VOICE)
            rows.append({"bug": bug, "take": take, "voice": VOICE, "text": text, "request_id": request_id, "at": time.strftime("%Y-%m-%d %H:%M"),
                         "seconds": round(length(audio), 1), "heard": transcribe(audio)["transcript"], "warning": " ".join(warnings or [])})
            print(bug, "|", request_id, "|", rows[-1]["heard"], flush=True)
            time.sleep(max(0, 3.5 - (time.time() - started)))  # under 20 requests a minute
    with open("data/proof.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main()
