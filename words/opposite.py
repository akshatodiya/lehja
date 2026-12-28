# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Same words, opposite meaning: does the pause or the tune survive a feeling? Writes opposite.csv.

    set -a; . ./.env; set +a
    uv run words/opposite.py
    python3 listening/listen_opposite.py your_name

A word check gives both sides of every pair a perfect score. About five minutes.
"""
import csv
import io
import json
import pathlib
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path += ["."]  # run it from the main folder

from harness import plain, transcribe
from say import say

FOLDER = pathlib.Path("clips/opposite")
VOICES = ("kavya_hi_conversational", "rahul_hi_conversational")
ORDERS = {"stop": ("रोको", "जाने दो"), "study": ("पढ़ो", "खेलो"), "sit": ("बैठो", "जाओ")}
QUESTIONS = {"loan": "आपने loan लिया था", "payment": "आपका payment हो गया", "otp": "आपने OTP भेज दिया"}


def lines():
    """Yield (name, kind, what it means, feeling, text)."""
    for feeling in ("neutral", "angry", "sad", "shout"):
        for name, (first, second) in ORDERS.items():
            yield name, "order", "do it", feeling, f"{first}, मत {second}।"
            yield name, "order", "do not", feeling, f"{first} मत, {second}।"
    for feeling in ("neutral", "angry", "sad", "whisper"):
        for name, text in QUESTIONS.items():
            yield name, "question", "asking", feeling, text + "?"
            yield name, "question", "telling", feeling, text + "।"


def longest_silence(audio, start, end):
    """Longest quiet stretch between two moments, in seconds."""
    with wave.open(io.BytesIO(audio)) as w:
        rate = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float)
    hop = rate // 100
    loud = np.sqrt((x[:len(x) // hop * hop].reshape(-1, hop) ** 2).mean(1))
    longest = run = 0
    for quiet in (loud < loud.max() * 0.03)[int(start * 100):int(end * 100)]:
        run = run + 1 if quiet else 0
        longest = max(longest, run)
    return longest / 100


def make(job):
    voice, (name, kind, means, feeling, text) = job
    path = FOLDER / f"{name}_{means.replace(' ', '_')}_{feeling}_{voice.split('_')[0]}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        audio, _, warnings = say(text, feeling, voice)
        path.write_bytes(audio)
        note.write_text(json.dumps({"reply": transcribe(audio, mode="transcribe"), "warning": " ".join(warnings or [])}, ensure_ascii=False))
        time.sleep(max(0, 6.5 - (time.time() - started)))  # two at a time, under 20 requests a minute
    saved = json.loads(note.read_text())
    heard, words = saved["reply"]["transcript"], saved["reply"]["words"]
    row = {"clip": f"opposite/{path.stem}", "kind": kind, "means": means, "feeling": feeling, "voice": voice, "text": text, "heard": heard, "pause_before": "", "pause_after": ""}
    if kind == "order":
        not_word = next((w for w in words if plain(w["text"]) == plain("मत")), None)
        if not_word:
            middle = (not_word["start"] + not_word["end"]) / 2
            row["pause_before"] = longest_silence(path.read_bytes(), words[0]["start"], middle)
            row["pause_after"] = longest_silence(path.read_bytes(), middle, words[-1]["end"])
    return row


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(make, [(voice, line) for voice in VOICES for line in lines()]))
    with open("data/opposite.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for feeling in ("neutral", "angry", "sad", "shout", "whisper"):
        orders = [r for r in rows if (r["kind"], r["feeling"]) == ("order", feeling) and r["pause_before"] != ""]
        asked = [r for r in rows if (r["kind"], r["feeling"]) == ("question", feeling)]
        if orders:
            print(f"{feeling}: the pause is on the right side of मत in {sum((r['pause_before'] > r['pause_after']) == (r['means'] == 'do it') for r in orders)} of {len(orders)}")
        if asked:
            print(f"{feeling}: speech to text puts the right mark in {sum(('?' in r['heard']) == (r['means'] == 'asking') for r in asked)} of {len(asked)}")


if __name__ == "__main__":
    main()
