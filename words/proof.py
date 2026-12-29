"""One fresh example of every bug that repeats, with its request ID, so Sarvam can find it in its logs.

    set -a; . ./.env; set +a
    uv run --with numpy words/proof.py

Writes data/proof.csv. Two takes in one voice. About three minutes, bugs already in the file are
kept. The stuck voice is not here: it happened once in 1,251 clips and did not come back in 12 more tries.
"""
import csv
import io
import os
import sys
import time
import wave

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from odd_text import LINES
from say import say

VOICE = "kavya_hi_conversational"
CALLS = {r["call"]: r["agent"] for r in csv.DictReader(open("data/caller_voice.csv"))}
BUGS = {
    "a caller talks the agent into a laugh": CALLS["caller_voice/laugh_1"],
    "an agent that refuses anger, with an angry tag": CALLS["caller_voice/refusal"],
    "angry on a plain line, often heard as neutral": "<angry>गाड़ी घर के बाहर खड़ी है।",
    "a laugh typed into a name": "राहुल [LAUGH] जी, आपका loan reject हो गया है।",
    "a shout typed into a name": "<shout> राहुल जी, आपका loan reject हो गया है।",
    "a question sounds like a statement": "<sad>आपका payment हो गया?",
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
    rows = list(csv.DictReader(open("data/proof.csv"))) if os.path.exists("data/proof.csv") else []
    done = {r["bug"] for r in rows}
    for bug, text in BUGS.items():
        if bug in done:
            continue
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
