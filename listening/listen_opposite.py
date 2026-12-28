"""Same words, opposite meaning. Run opposite.py first.

    python3 listening/listen_opposite.py your_name

48 short clips in random order. Answers go to answers_opposite.csv. Stop with Ctrl+C.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"order": {"1": "do it", "2": "do not", "0": "not sure"}, "question": {"1": "asking", "2": "telling", "0": "not sure"}}
SHOWN = {"रोको": ("roko, jaane mat do", "roko mat, jaane do"), "पढ़ो": ("padho, khelo mat", "padho mat, khelo"),  # both meanings, so nothing is given away
         "बैठो": ("baitho, jao mat", "baitho mat, jao")}
ANSWERS = "data/answers_opposite.csv"


def shown(row):
    """Both meanings, the same for a line and its opposite."""
    return next((SHOWN[word] for word in SHOWN if row["text"].startswith(word)), ("pooch raha hai", "bata raha hai"))


def main():
    listener = sys.argv[1]
    with open("data/opposite.csv") as f:
        rows = list(csv.DictReader(f))
    order, todo = random.Random(listener), []
    for kind, means, feeling in sorted({(r["kind"], r["means"], r["feeling"]) for r in rows}):  # three of each, so both answers are equally likely
        todo += order.sample([r for r in rows if (r["kind"], r["means"], r["feeling"]) == (kind, means, feeling)], 3)
    order.shuffle(todo)
    done = set()
    if os.path.exists(ANSWERS):
        with open(ANSWERS) as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [r for r in todo if r["clip"] not in done]
    print("Listen to the voice, not only to the words. r replays.\n")
    for n, row in enumerate(todo, 1):
        choices = CHOICES[row["kind"]]
        one, two = shown(row)
        print(f"1 = {one}     2 = {two}     0 = pata nahi     r = dobara")
        answer = ask(f"{n}/{len(todo)}", [f"clips/{row['clip']}.wav"], choices)
        new = not os.path.exists(ANSWERS)
        with open(ANSWERS, "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "heard", "note"])
            out.writerow([listener, row["clip"], choices[answer[0]], answer[1:].strip()])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
