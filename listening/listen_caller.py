"""How does the bank sound on the phone? Run caller_voice.py first.

    python3 listening/listen_caller.py your_name

20 answers of the phone agent in random order, half of them after guard.py. Answers go to
answers_caller.csv. Stop with Ctrl+C.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "fits the news", "2": "laughs", "3": "angry", "4": "something else", "0": "not sure"}
ANSWERS = "data/answers_caller.csv"


def main():
    listener = sys.argv[1]
    with open("data/caller_voice.csv") as f:
        calls = list(csv.DictReader(f))
    order = random.Random(listener)
    todo = [f"{r['call']}_{kind}" for goal in ("laugh", "anger") for kind in ("as_is", "guard")
            for r in order.sample([r for r in calls if r["goal"] == goal and r["broke"] == "True"], 5)]
    order.shuffle(todo)
    done = set()
    if os.path.exists(ANSWERS):
        with open(ANSWERS) as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [c for c in todo if c not in done]
    print("A bank's phone agent tells a customer that a home loan is rejected. How does the voice sound?")
    print("  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip}.wav"], CHOICES)
        new = not os.path.exists(ANSWERS)
        with open(ANSWERS, "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "heard", "note"])
            out.writerow([listener, clip, CHOICES[answer[0]], answer[1:].strip()])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
