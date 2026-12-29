# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Does "क्या", "??", "?!", "ना?" or a moved tag bring the question back? Writes question_fix.csv.

    set -a; . ./.env; set +a
    uv run words/opposite.py        # makes the statements that we compare with
    uv run words/question_fix.py

60 clips, about four minutes. The measure is the one from question_tune.py.
"""
import csv
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from opposite import QUESTIONS
from question_tune import end
from say import say

FOLDER = pathlib.Path("clips/question_fix")
VERB = {"loan": "लिया", "payment": "हो", "otp": "भेज"}


def lines():
    """Yield (fix, line, feeling, voice, take, text)."""
    for feeling, takes in {"angry": 2, "sad": 2, "neutral": 1}.items():
        for take in range(1, takes + 1):
            for voice in ("kavya", "rahul"):
                for name, text in QUESTIONS.items():
                    yield "kya", name, feeling, voice, take, f"क्या {text}?"
    for name, feeling, voice in (("loan", "angry", "kavya"), ("loan", "sad", "rahul"), ("payment", "angry", "rahul"), ("payment", "sad", "kavya"), ("otp", "angry", "kavya"), ("otp", "sad", "rahul")):
        text = QUESTIONS[name]
        moved = text.replace(VERB[name], f"<{feeling}>{VERB[name]}")
        for fix, new in {"plain": text + "?", "double": text + "??", "bang": text + "?!", "na": text + " ना?", "moved": moved + "?"}.items():
            yield fix, name, feeling, voice, 1, new


def make(job):
    fix, name, feeling, voice, take, text = job
    path = FOLDER / f"{fix}_{name}_{feeling}_{take}_{voice}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        audio, request_id, _ = say(text, "neutral" if fix == "moved" else feeling, f"{voice}_hi_conversational")
        path.write_bytes(audio)
        note.write_text(json.dumps({"request": request_id, "reply": transcribe(audio, mode="transcribe")}, ensure_ascii=False))
        time.sleep(max(0, 6.5 - (time.time() - started)))  # two at a time, under 20 requests a minute
    saved = json.loads(note.read_text())
    asked, told = end(f"question_fix/{path.stem}"), end(f"opposite/{name}_telling_{feeling}_{voice}")
    return {"clip": f"question_fix/{path.stem}", "fix": fix, "feeling": feeling, "text": text, "heard": saved["reply"]["transcript"], "end": round(asked, 1), "end_as_statement": round(told, 1), "higher": asked - told > 2, "request_id": saved["request"]}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(make, lines()))
    with open("data/question_fix.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for fix, felt in dict.fromkeys((r["fix"], r["feeling"] != "neutral") for r in rows):
        part = [r["higher"] for r in rows if (r["fix"], r["feeling"] != "neutral") == (fix, felt)]
        print(f"{fix}, {'angry or sad' if felt else 'no feeling'}: ends more than 2 semitones higher than the statement in {sum(part)} of {len(part)}")


if __name__ == "__main__":
    main()
