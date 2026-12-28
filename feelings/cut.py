# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Cut the switch and fade clips into single lines. Writes clips/pieces and pieces.csv.

    set -a; . ./.env; set +a
    uv run feelings/cut.py

Sarvam speech to text gives the time of every word. We cut halfway between the last
word of one line and the first word of the next, so each line can be judged alone.
"""
import csv
import json
import pathlib
import re
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import transcribe

FOLDER = pathlib.Path("clips/pieces")


def cut(row):
    name = row["clip"].split("/")[1]
    note = FOLDER / f"{name}.json"
    if not note.exists():
        note.write_text(json.dumps(transcribe(pathlib.Path(f"clips/{row['clip']}.wav").read_bytes()), ensure_ascii=False))
    words = json.loads(note.read_text())["words"]
    second = re.search(r"<(\w+)>", row["text"])
    lines = [s.split() for s in re.findall(r"[^।]+।", re.sub(r"<\w+>", "", row["text"]))]
    if len(words) != sum(map(len, lines)):
        print(f"skipped {name}: {len(words)} words heard, {sum(map(len, lines))} expected")
        return []
    pieces, at = [], 0
    with wave.open(f"clips/{row['clip']}.wav") as w:
        rate, total = w.getframerate(), w.getnframes()
        for n, line in enumerate(lines, 1):
            last = at + len(line)
            start = 0 if at == 0 else (words[at - 1]["end"] + words[at]["start"]) / 2
            end = total / rate if last == len(words) else (words[last - 1]["end"] + words[last]["start"]) / 2
            w.setpos(int(start * rate))
            audio = w.readframes(int((end - start) * rate))
            with wave.open(str(FOLDER / f"{name}_{n}.wav"), "wb") as out:
                out.setparams((1, 2, rate, 0, "NONE", ""))
                out.writeframes(audio)
            asked = second.group(1) if second and n == 2 else row["asked"]
            pieces.append({"clip": f"pieces/{name}_{n}", "test": row["test"], "place": n, "first": row["asked"], "asked": asked, "text": " ".join(line), "seconds": round(end - start, 2)})
            at = last
    return pieces


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with open("data/scenes.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["test"] in ("switch", "fade")]
    with ThreadPoolExecutor(4) as pool:
        pieces = [p for group in pool.map(cut, rows) for p in group]
    with open("data/pieces.csv", "w", newline="") as f:
        out = csv.DictWriter(f, pieces[0].keys())
        out.writeheader()
        out.writerows(pieces)
    print(len(rows), "clips,", len(pieces), "pieces")


if __name__ == "__main__":
    main()
