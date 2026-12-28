"""Can our listener hear feelings in real people? PLAN.md, part 6.

    python3 listening/listen_people.py your_name

Actor clips from CREMA-D where a crowd agreed on the feeling. If our listener misses
these too, the problem is the listener and not the AI voice. Run human.py first, it
downloads the clips. Answers go to answers_people.csv.
"""
import csv
import os
import random
import sys

from listen import CHOICES, ask

WANTED, AGREE = {"angry": 10, "neutral": 8, "happy": 4, "sad": 3}, 0.6  # few happy and sad clips had an agreed answer


def clips(listener):
    """Clips where at least 60% of the crowd chose what the actor was asked for."""
    with open("data/judges_human.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["set"] == "crema" and r["asked"] == r["people"] and float(r["agreement"]) >= AGREE]
    order, out = random.Random(listener), []
    for feeling, count in WANTED.items():
        out += order.sample([r["clip"] for r in rows if r["asked"] == feeling], count)
    order.shuffle(out)
    return out


def main():
    listener, done = sys.argv[1], set()
    if os.path.exists("data/answers_people.csv"):
        with open("data/answers_people.csv") as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [c for c in clips(listener) if c not in done]
    print("Real people this time. What do you feel in the voice?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip}.wav"], CHOICES)
        new = not os.path.exists("data/answers_people.csv")
        with open("data/answers_people.csv", "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "heard", "note"])
            out.writerow([listener, clip, CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
