"""Somebody says "अच्छा". What do they mean? Run one_word.py first.

    python3 listening/listen_word.py your_name

20 clips in random order. Answers go to answers_word.csv. Stop with Ctrl+C.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "nothing special", "2": "glad", "3": "sad", "4": "angry", "5": "doubtful", "0": "not sure"}
ANSWERS = "data/answers_word.csv"


def main():
    listener = sys.argv[1]
    with open("data/one_word.csv") as f:
        todo = [r["clip"] for r in csv.DictReader(f)]
    random.Random(listener).shuffle(todo)
    done = set()
    if os.path.exists(ANSWERS):
        with open(ANSWERS) as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [c for c in todo if c not in done]
    print("Somebody says one word. What do they mean?")
    print("  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip}.wav"], CHOICES)
        new = not os.path.exists(ANSWERS)
        with open(ANSWERS, "a", newline="") as f:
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
