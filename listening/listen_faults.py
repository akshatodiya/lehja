"""Does a person hear the faults our script found? Run faults.py first.

    python3 listening/listen_faults.py your_name

30 clips: the five worst clicks, the five worst gaps, all five loud edges, and 15 clips
without a flag, in random order. Answers go to answers_faults.csv. Stop with Ctrl+C.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "fine", "2": "fault", "0": "not sure"}
ANSWERS = "data/answers_faults.csv"


def main():
    listener = sys.argv[1]
    with open("data/faults.csv") as f:
        clips = [c for c in csv.DictReader(f) if c["who"] == "ai"]
    todo = []
    for fault in ("click", "gap", "edge"):
        todo += sorted((c for c in clips if fault in c["flags"] and c not in todo), key=lambda c: -float(c[fault]))[:5]
    order = random.Random(listener)
    todo += order.sample([c for c in clips if not c["flags"]], 15)
    order.shuffle(todo)
    done = set()
    if os.path.exists(ANSWERS):
        with open(ANSWERS) as f:
            done = {row["clip"] for row in csv.DictReader(f) if row["listener"] == listener}

    todo = [c for c in todo if c["clip"] not in done]
    print("Is something wrong with the sound? A click, a cut, a word that breaks. Ignore the feeling.")
    print("  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay")
    print("You can add a note after the number, like: 2 click near the end\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip['clip']}.wav"], CHOICES)
        new = not os.path.exists(ANSWERS)
        with open(ANSWERS, "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "flags", "heard", "note"])
            out.writerow([listener, clip["clip"], clip["flags"], CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
