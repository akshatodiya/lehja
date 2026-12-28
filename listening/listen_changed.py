"""When a judge changes its mind, does a person hear another feeling too? Run judge_changes.py first.

    python3 listening/listen_changed.py your_name

In 15 pairs the second clip is the first one with a hiss, a phone line, MP3 or silence
added, and emotion2vec changed its answer. In five, the AI voice was asked for another
feeling. In five, a real actor is first neutral and then angry, and a crowd heard both.
If the listener calls those five the same, their other answers mean nothing.
Answers go to answers_changed.csv.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "same", "2": "different", "0": "not sure"}
FEELINGS = ["neutral", "happy", "sad", "angry"]
ANSWERS = "data/answers_changed.csv"
ACTORS = [("1013_DFA_NEU_XX", "1013_TIE_ANG_XX"), ("1014_ITH_NEU_XX", "1014_DFA_ANG_XX"), ("1018_TAI_NEU_XX", "1018_TIE_ANG_XX"),
          ("1048_IOM_NEU_XX", "1048_IWL_ANG_XX"), ("1061_ITS_NEU_XX", "1061_DFA_ANG_XX")]  # all our actors where the crowd heard both


def pairs():
    with open("data/judge_changes.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["set"] == "ai"]
    answer = {(r["clip"], r["change"]): max(FEELINGS, key=lambda e: float(r["e_" + e])) for r in rows}
    order, used, out = random.Random(28), set(), []

    def add(change, count):
        moved = [c for c, k in answer if k == change and answer[c, k] != answer[c, "none"] and c not in used]
        for clip in order.sample(sorted(moved), count):
            used.add(clip)
            out.append({"clip": clip, "change": change, "second": clip})

    for change, count in (("silence", 3), ("hiss", 3), ("phone", 2), ("mp3", 2)):
        add(change, count)
    neutral = sorted(c for c, k in answer if k == "none" and "_neutral_" in c)
    out += [{"clip": c, "change": "another feeling", "second": c.replace("neutral", "angry")} for c in order.sample(neutral, 5)]
    for change, count in (("silence", 1), ("hiss", 1), ("phone", 2), ("mp3", 1)):  # the second round
        add(change, count)
    return out + [{"clip": f"human/crema/{a}", "change": "real actor", "second": f"human/crema/{b}"} for a, b in ACTORS]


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
        second = pair["second"] if pair["second"] != pair["clip"] else f"changed/{pair['change']}/{pair['clip'].replace('/', '_')}"
        answer = ask(f"{n}/{len(todo)}", [f"clips/{pair['clip']}.wav", f"clips/{second}.wav"], CHOICES)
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
