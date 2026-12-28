"""Does it help to know the person's normal voice? PLAN.md, part 5.

    python3 listening/listen_normal.py your_name

First 24 clips alone. Then 24 other clips, each after a neutral clip of the same voice.
Answers go to answers_normal.csv. Stop any time with Ctrl+C and carry on later.
"""
import csv
import os
import random
import sys

from listen import CHOICES, ask

FEELINGS = ("angry", "happy", "sad", "neutral")


def trials(listener):
    """Return (normal voice or empty, clip) for both halves, the same every time for one listener."""
    with open("data/voices.csv") as f:
        rows = list(csv.DictReader(f))
    with open("data/answers_pairs.csv") as f:
        used = {c for r in csv.DictReader(f) for c in (r["first"], r["second"])}
    with open("data/answers_scenes.csv") as f:
        heard_alone = {r["clip"] for r in csv.DictReader(f)}
    known = {r["voice"] for r in rows if r["clip"] in heard_alone}
    order, alone, after = random.Random(listener), [], []
    for voice in sorted({r["voice"] for r in rows} - known):
        for feeling in FEELINGS:
            fresh = [r for r in rows if r["voice"] == voice and r["asked"] == feeling and r["clip"] not in used]
            one, two = order.sample(fresh, 2)
            alone.append(one)
            after.append(two)
    asked = {r["clip"] for r in alone + after}
    normal = lambda r: order.choice([n["clip"] for n in rows if n["voice"] == r["voice"] and n["asked"] == "neutral" and n["line"] != r["line"] and n["clip"] not in asked])
    order.shuffle(alone)
    order.shuffle(after)
    return [("", r["clip"]) for r in alone] + [(normal(r), r["clip"]) for r in after]


def main():
    listener, done = sys.argv[1], set()
    if os.path.exists("data/answers_normal.csv"):
        with open("data/answers_normal.csv") as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [t for t in trials(listener) if t[1] not in done]
    print("What do you feel in the voice?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    told = False
    for n, (normal, clip) in enumerate(todo, 1):
        if normal and not told:
            input("\nSecond half. You now hear two clips. The first is the person's NORMAL voice. Answer for the SECOND one only. Press Enter.\n")
            told = True
        answer = ask(f"{n}/{len(todo)}", [f"clips/{c}.wav" for c in (normal, clip) if c], CHOICES)
        new = not os.path.exists("data/answers_normal.csv")
        with open("data/answers_normal.csv", "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "normal", "clip", "heard", "note"])
            out.writerow([listener, normal, clip, CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
