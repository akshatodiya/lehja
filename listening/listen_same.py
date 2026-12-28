"""Blind pair test: is it the same person in both clips?

    python3 listening/listen_same.py your_name

The first clip is always the neutral voice, the second says a different line. The
second is a mix of the clips the speaker model doubts most, ordinary emotional
clips, neutral clips and real other people. Answers go to answers_same.csv.
Stop any time with Ctrl+C and carry on later.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "same", "2": "different", "0": "not sure"}


def pairs(listener):
    """The same pairs in the same order every time for one listener."""
    with open("data/same_voice.csv") as f:
        rows = sorted(csv.DictReader(f), key=lambda r: float(r["same_voice"]))
    pick = random.Random(listener)
    neutral = [r for r in rows if r["emotion"] == "neutral"]
    others = [r for r in rows if r["emotion"].startswith("other")]
    emotional = [r for r in rows if r not in neutral and r not in others]
    women = [r for r in others if r["emotion"].split()[1] in ("simran", "roopa", "kavya")]
    second = emotional[:5] + pick.sample(emotional[5:], 5) + pick.sample(neutral, 4) + pick.sample(women, 4)
    pick.shuffle(second)
    return [(pick.choice([n for n in neutral if n["line"] != r["line"]]), r) for r in second]


def path(row):
    return f"clips/{'voices/' if row['emotion'].startswith('other') else ''}{row['clip']}.wav"


def main():
    listener = sys.argv[1]
    done = set()
    if os.path.exists("data/answers_same.csv"):
        with open("data/answers_same.csv") as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [p for p in pairs(listener) if p[1]["clip"] not in done]
    print("Same person in both clips?  1 same   2 different   0 not sure   r replay\n")
    for n, (first, second) in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [path(first), path(second)], CHOICES)
        new = not os.path.exists("data/answers_same.csv")
        with open("data/answers_same.csv", "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "first", "clip", "heard", "note"])
            out.writerow([listener, first["clip"], second["clip"], CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
