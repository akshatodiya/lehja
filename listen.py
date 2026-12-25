"""Blind listening test. Plays clips without saying which emotion was asked for.

    python3 listen.py your_name 16

Half the clips are ones the harness flagged, half are ones it passed.
Answers go to answers.csv. Stop any time with Ctrl+C and carry on later.
"""
import csv
import os
import random
import subprocess
import sys

CHOICES = {"1": "neutral", "2": "happy", "3": "sad", "4": "angry", "5": "fear", "0": "not sure"}


def main():
    listener, count = sys.argv[1], int(sys.argv[2])
    with open("results.csv") as f:
        clips = list(csv.DictReader(f))
    done = set()
    if os.path.exists("answers.csv"):
        with open("answers.csv") as f:
            done = {row["clip"] for row in csv.DictReader(f) if row["listener"] == listener}
    clips = [c for c in clips if c["clip"] not in done]
    random.shuffle(clips)
    flagged = [c for c in clips if c["flags"]][: count // 2]
    passed = [c for c in clips if not c["flags"]][: count - len(flagged)]
    todo = flagged + passed
    random.shuffle(todo)

    print("What do you feel in the voice?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay")
    print("You can add a note after the number, like: 2 fake laugh\n")
    for n, clip in enumerate(todo, 1):
        answer = "r"
        while answer == "r":
            subprocess.run(["afplay", f"clips/{clip['clip']}.wav"], check=True)
            answer = input(f"{n}/{len(todo)}: ").strip()
            while answer != "r" and answer[:1] not in CHOICES:
                answer = input("Type 0 to 5, or r: ").strip()
        new = not os.path.exists("answers.csv")
        with open("answers.csv", "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "heard", "note"])
            out.writerow([listener, clip["clip"], CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
