"""Blind listening test for the harder clips: words against voice, and Hindi against English.

    python3 listen_scenes.py your_name

Answer for the voice, not the words. The clips are picked evenly from every case, at
random, without looking at what the judge said. Answers go to answers_scenes.csv.
Run it again for a new round. Stop any time with Ctrl+C and carry on later.
"""
import csv
import os
import random
import sys

from listen import CHOICES, ask


def pick(listener, done):
    """One new clip from every case: test, language, words, emotion asked."""
    with open("scenes.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["test"] in ("clash", "language")]
    order = random.Random(listener)
    order.shuffle(rows)
    cases = {}
    for r in rows:
        cases.setdefault((r["test"], r["language"], r["words"], r["asked"]), []).append(r["clip"])
    rounds = min(sum(c in done for c in clips) for clips in cases.values())
    todo = [clips[rounds] for clips in cases.values() if clips[rounds] not in done]
    order.shuffle(todo)
    return todo


def main():
    listener, done = sys.argv[1], set()
    if os.path.exists("answers_scenes.csv"):
        with open("answers_scenes.csv") as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = pick(listener, done)
    print("What do you feel in the VOICE, not the words?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay")
    print("You can add a note after the number, like: 4 sounds like a taunt\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip}.wav"], CHOICES)
        new = not os.path.exists("answers_scenes.csv")
        with open("answers_scenes.csv", "a", newline="") as f:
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
