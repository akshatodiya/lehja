# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy<2.6", "librosa", "torch<2.9", "transformers<5"]
# ///
"""How sure a sound model (AST, trained on AudioSet) is that a clip has a laugh or crying. No requests.

    uv run languages/laugh_score.py out.csv clip.wav ...

0 to 1, the best second of each clip. It is a program, not a listener.
"""
import csv
import pathlib
import sys

import librosa
from transformers import pipeline

KINDS = {"laugh": ("Laughter", "Giggle", "Chuckle, chortle", "Belly laugh", "Snicker"), "cry": ("Crying, sobbing", "Whimper", "Wail, moan", "Baby cry, infant cry"),
         "shout": ("Shout", "Yell", "Screaming", "Bellow"), "whisper": ("Whispering",)}


def main():
    out, *clips = sys.argv[1:]
    model = pipeline("audio-classification", "MIT/ast-finetuned-audioset-10-10-0.4593", top_k=527)
    rows = []
    for clip in clips:
        x = librosa.load(clip, sr=16000)[0]
        best = dict.fromkeys(KINDS, 0)
        for a in range(0, max(1, len(x) - 8000), 8000):
            scores = {s["label"]: s["score"] for s in model({"raw": x[a:a + 16000], "sampling_rate": 16000})}
            best = {k: max(best[k], round(max(scores.get(l, 0) for l in KINDS[k]), 3)) for k in KINDS}
        rows.append({"clip": pathlib.Path(clip).stem, **best})
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
