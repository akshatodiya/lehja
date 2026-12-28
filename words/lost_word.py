# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Can one lost word turn the advice around? Writes lost_word.csv.

    set -a; . ./.env; set +a
    uv run words/lost_word.py

Each line of words/danger_lines.txt has one small word marked with *. Without it, the line says
the opposite. About nine minutes. Finished clips are kept.
"""
import csv
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import plain, transcribe, words_of
from say import say

FOLDER = pathlib.Path("clips/lost_word")
WAYS = ["neutral", "sad", "whisper", "shout", "sigh", "without"]  # without: the control, where the word is really gone
SAME = {"ना": {"ना", "न"}}  # two spellings of one word


def make(job):
    n, line, way = job
    word = next(w for w in line.split() if w.startswith("*")).strip("*")
    text = line.replace("*", "")
    if way == "sigh":
        text = line.replace(f"*{word}*", f"[SIGH] {word}")
    if way == "without":
        text = line.replace(f"*{word}* ", "")
    path = FOLDER / f"{n:02}_{way}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        audio = say(text, "neutral" if way in ("sigh", "without") else way, "kavya_hi_conversational")[0]
        path.write_bytes(audio)
        note.write_text(json.dumps({"heard": transcribe(audio)["transcript"]}, ensure_ascii=False))
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    heard = json.loads(note.read_text())["heard"]
    wanted = {plain(w) for w in SAME.get(word, {word})}
    return {"clip": f"lost_word/{path.stem}", "line": n, "way": way, "word": word, "text": text, "heard": heard, "word_heard": bool(wanted & set(map(plain, words_of(heard))))}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    lines = pathlib.Path("words/danger_lines.txt").read_text().splitlines()
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, [(n, line, way) for way in WAYS for n, line in enumerate(lines, 1)]))
    with open("data/lost_word.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for way in WAYS:
        part = [r for r in rows if r["way"] == way]
        print(f"{way}: small word heard in {sum(r['word_heard'] for r in part)} of {len(part)}")
    for r in rows:
        if r["word_heard"] == (r["way"] == "without"):
            print("  ", r["clip"], r["word"], "|", r["text"], "|", r["heard"])


if __name__ == "__main__":
    main()
