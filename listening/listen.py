"""Blind listening test. Plays clips without saying which emotion was asked for.

    python3 listening/listen.py your_name 16

Half the clips are ones the harness flagged, half are ones it passed.
Answers go to answers.csv. Stop any time with Ctrl+C and carry on later.
"""
import csv
import os
import random
import shutil
import subprocess
import sys

PLAYERS = [["afplay"], ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"], ["aplay", "-q"]]  # Mac, then Linux and Windows
CHOICES = {"1": "neutral", "2": "happy", "3": "sad", "4": "angry", "5": "fear", "0": "not sure"}


def ask(label, paths, choices):
    """Play the clips and return what was typed: a choice, then maybe a note. r plays them again."""
    if not all(map(os.path.exists, paths)):
        sys.exit("A clip is missing. Make the clips first.")  # never print its name, it holds the answer
    player = next((p for p in PLAYERS if shutil.which(p[0])), None)
    if not player:
        sys.exit("Install ffmpeg to hear the clips.")
    answer = "r"
    while answer == "r":
        for path in paths:
            subprocess.run([*player, path], check=True)
        answer = input(f"{label}: ").strip()
        while answer != "r" and answer.split(" ")[0] not in choices:
            answer = input(f"Type {', '.join(choices)} or r: ").strip()
    return answer


def main():
    listener, count = sys.argv[1], int(sys.argv[2])
    with open("data/results.csv") as f:
        clips = list(csv.DictReader(f))
    done = set()
    if os.path.exists("data/answers.csv"):
        with open("data/answers.csv") as f:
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
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip['clip']}.wav"], CHOICES)
        new = not os.path.exists("data/answers.csv")
        with open("data/answers.csv", "a", newline="") as f:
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
