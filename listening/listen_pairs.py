"""Which of these two sounds more angry, or more sad? PLAN.md, part 4.

    python3 listening/listen_pairs.py your_name

Both clips say the same line in the same voice. One was asked for the feeling, the
other was not. Guessing gives half right. Answers go to answers_pairs.csv.
Stop any time with Ctrl+C and carry on later.
"""
import csv
import os
import random
import sys

from listen import ask

PAIRS = [("angry", "neutral"), ("angry", "happy"), ("sad", "neutral")]
CHOICES = {"1": "first", "2": "second", "0": "not sure"}


def pairs(listener):
    """One pair of every kind from each voice, the same every time for one listener."""
    with open("data/voices.csv") as f:
        rows = list(csv.DictReader(f))
    order, out = random.Random(listener), []
    for voice in sorted({r["voice"] for r in rows}):
        lines = order.sample(sorted({r["line"] for r in rows}), len(PAIRS))
        for (feeling, other), line in zip(PAIRS, lines):
            one = lambda asked: order.choice([r["clip"] for r in rows if (r["voice"], r["line"], r["asked"]) == (voice, line, asked)])
            two = [one(feeling), one(other)]
            order.shuffle(two)
            out.append((feeling, other, *two))
    order.shuffle(out)
    return out


def main():
    listener, done = sys.argv[1], set()
    if os.path.exists("data/answers_pairs.csv"):
        with open("data/answers_pairs.csv") as f:
            done = {(r["first"], r["second"]) for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [p for p in pairs(listener) if p[2:] not in done]
    print("Two clips, same line, same voice.   1 first   2 second   0 not sure   r replay\n")
    for n, (feeling, other, first, second) in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)} Which sounds more {feeling.upper()}?", [f"clips/{first}.wav", f"clips/{second}.wav"], CHOICES)
        new = not os.path.exists("data/answers_pairs.csv")
        with open("data/answers_pairs.csv", "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "feeling", "against", "first", "second", "heard", "note"])
            out.writerow([listener, feeling, other, first, second, CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
