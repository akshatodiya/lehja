"""Blind listening test for the harder clips.

    python3 listening/listen_scenes.py your_name scenes   words against voice, Hindi against English
    python3 listening/listen_scenes.py your_name pieces   single lines cut from the switch and fade clips
    python3 listening/listen_scenes.py your_name fixes    ways to make a weak emotion stronger
    python3 listening/listen_scenes.py your_name voices   angry and happy, the voice with the widest gap and the one with the smallest

Answer for the voice, not the words. The clips are picked evenly from every case, at
random, without looking at what the judge said. Answers go to answers_scenes.csv.
Run it again for a new round. Stop any time with Ctrl+C and carry on later.
"""
import csv
import os
import random
import sys

from listen import CHOICES, ask


def case(row, kind):
    """What makes two clips the same case, or None to leave the clip out."""
    if kind == "scenes":
        return (row["test"], row["language"], row["words"], row["asked"]) if row["test"] in ("clash", "language") else None
    if kind == "fixes":
        return row["asked"], row["fix"]
    if row["test"] == "fade" and (row["asked"] not in ("happy", "sad", "angry") or row["place"] not in "136"):
        return None
    return row["test"], row["first"], row["asked"], row["place"]


def two_voices(listener, done):
    """Every angry and happy clip from the voices with the widest and the smallest gap."""
    with open("data/voice_gap.csv") as f:
        gaps = {r["voice"]: float(r["gap"]) for r in csv.DictReader(f)}
    chosen = max(gaps, key=gaps.get), min(gaps, key=gaps.get)
    with open("data/voices.csv") as f:
        clips = [r["clip"] for r in csv.DictReader(f) if r["voice"] in chosen and r["asked"] in ("angry", "happy")]
    random.Random(listener).shuffle(clips)
    return [c for c in clips if c not in done]


def pick(listener, done, kind):
    """One new clip from every case."""
    if kind == "voices":
        return two_voices(listener, done)
    with open(f"data/{kind}.csv") as f:
        rows = [r for r in csv.DictReader(f) if case(r, kind)]
    order = random.Random(listener)
    order.shuffle(rows)
    cases = {}
    for r in rows:
        cases.setdefault(case(r, kind), []).append(r["clip"])
    rounds = min(sum(c in done for c in clips) for clips in cases.values())
    behind = [clips for clips in cases.values() if sum(c in done for c in clips) == rounds]
    todo = [new[0] for new in ([c for c in clips if c not in done] for clips in behind) if new]
    order.shuffle(todo)
    return todo


def main():
    listener, kind, done = sys.argv[1], sys.argv[2], set()
    if os.path.exists("data/answers_scenes.csv"):
        with open("data/answers_scenes.csv") as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = pick(listener, done, kind)
    print("What do you feel in the VOICE, not the words?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay")
    print("You can add a note after the number, like: 4 sounds like a taunt\n")
    for n, clip in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{clip}.wav"], CHOICES)
        new = not os.path.exists("data/answers_scenes.csv")
        with open("data/answers_scenes.csv", "a", newline="") as f:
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
