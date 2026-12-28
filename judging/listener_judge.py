# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["pandas", "utmost @ git+https://github.com/sarulab-speech/UTMOST@a97810a5f686ca873631b33a2545e66c4c9a57e0"]
# ///
"""Ask a judge that learned from listeners. Run the other judges first. Writes judges_utmost.csv.

    uv run judging/listener_judge.py

UTMOST learned from 262 people rating emotional AI voices, so it is asked our real
question: what would a listener hear? It was trained on English and has
no fear, so clips where we asked for fear get no match score.

emos: how well the clip matches the emotion we asked for, 1 to 5.
utmost: the feeling most listeners would pick, out of neutral, happy, sad and angry.
quality: how natural the voice sounds, 1 to 5.

UTMOST is CC BY-NC 4.0: https://arxiv.org/abs/2612.00824
"""
import sys

import pandas as pd
import torch
import utmost

KNOWN = ["neutral", "happy", "sad", "angry"]


def clips():
    main = pd.read_csv("data/judges.csv").rename(columns={"emotion": "asked"})
    parts = {"main": main, **{k: pd.read_csv(f"data/judges_{k}.csv") for k in ("human", "scenes", "pieces", "fixes", "voices")}}
    out = pd.concat([d[["clip", "asked"]].assign(set=k) for k, d in parts.items()])
    return out.drop_duplicates("clip").reset_index(drop=True)  # the plain fixes are main clips


def main():
    todo = clips()
    part, parts = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (0, 1)  # split the work: 0 2 and 1 2
    todo = todo.iloc[part::parts].copy()
    if len(sys.argv) > 3:
        todo = todo.head(int(sys.argv[3]))
    torch.set_num_threads(4)
    model = utmost.load(device="cpu")
    asked = [e.capitalize() if e in KNOWN else None for e in todo["asked"]]
    replies = model.predict([f"clips/{c}.wav" for c in todo["clip"]], emotion=asked)
    todo["emos"] = [round(r["emos"], 2) if a else None for r, a in zip(replies, asked)]
    todo["utmost"] = [max(KNOWN, key=lambda e: r["category"][e.capitalize()]) for r in replies]
    todo["quality"] = [round(r["qmos"], 2) for r in replies]
    for e in KNOWN:
        todo[f"p_{e}"] = [round(r["category"][e.capitalize()], 3) for r in replies]
    todo.to_csv("data/judges_utmost.csv" if parts == 1 else f"data/judges_utmost_{part}.csv", index=False)
    print(len(todo), "clips judged")


if __name__ == "__main__":
    main()
