"""When a judge changes its mind, does a person hear another feeling too? Run judge_changes.py first.

    python3 listen_changed.py your_name

15 pairs. In ten, the second clip is the first one with a hiss, a phone line, MP3 or silence
added, and emotion2vec changed its answer. In five, the same voice says the same line with
another feeling, so "same" is not always right. Answers go to answers_changed.csv.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "same", "2": "different", "0": "not sure"}
FEELINGS = ["neutral", "happy", "sad", "angry"]
ANSWERS = "data/answers_changed.csv"


def pairs():
    """Three clips for silence and hiss, two for phone and MP3, no clip twice. Then five neutral and angry pairs."""
    with open("data/judge_changes.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["set"] == "ai"]
    answer = {(r["clip"], r["change"]): max(FEELINGS, key=lambda e: float(r["e_" + e])) for r in rows}
    order, used, out = random.Random(28), set(), []
    for change, count in (("silence", 3), ("hiss", 3), ("phone", 2), ("mp3", 2)):
        moved = [c for c, k in answer if k == change and answer[c, k] != answer[c, "none"] and c not in used]
        for clip in order.sample(sorted(moved), count):
            used.add(clip)
            out.append({"clip": clip, "change": change, "second": clip})
    neutral = sorted(c for c, k in answer if k == "none" and "_neutral_" in c)
    return out + [{"clip": c, "change": "another feeling", "second": c.replace("neutral", "angry")} for c in order.sample(neutral, 5)]


def main():
    listener = sys.argv[1]
    done = set()
    if os.path.exists(ANSWERS):
        with open(ANSWERS) as f:
            done = {(r["clip"], r["change"]) for r in csv.DictReader(f) if r["listener"] == listener}
    todo = pairs()
    random.Random(listener).shuffle(todo)
    todo = [p for p in todo if (p["clip"], p["change"]) not in done]
    print("Two clips. Is the feeling in the voice the same? Ignore the sound quality.")
    print("  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    for n, pair in enumerate(todo, 1):
        file = lambda clip, change: f"clips/changed/{change}/{clip.replace('/', '_')}.wav"
        second = "none" if pair["change"] == "another feeling" else pair["change"]
        answer = ask(f"{n}/{len(todo)}", [file(pair["clip"], "none"), file(pair["second"], second)], CHOICES)
        new = not os.path.exists(ANSWERS)
        with open(ANSWERS, "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "clip", "change", "heard", "note"])
            out.writerow([listener, pair["clip"], pair["change"], CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
