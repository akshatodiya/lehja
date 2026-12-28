"""Does the listener agree with themselves? The same clips again, a day later.

    python3 listening/listen_again.py your_name

25 of the 58 plain clips from the first round, five for each feeling we asked for.
Answers go to answers_again.csv. Run it once more when you are done to see how often they match.
"""
import csv
import os
import random
import sys

from listen import CHOICES, ask

ANSWERS = "data/answers_again.csv"


def read(path):
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.DictReader(f))


def first_answers(listener):
    """What this listener heard in each plain clip, and the feeling we asked for."""
    asked = {r["clip"]: r["emotion"] for r in read("data/results.csv")}
    heard = {r["clip"]: r["heard"] for r in read("data/answers.csv") if r["listener"] == listener}
    asked |= {r["clip"]: r["asked"] for r in read("data/scenes.csv") if r["test"] == "language"}
    heard |= {r["clip"]: r["heard"] for r in read("data/answers_scenes.csv") if r["listener"] == listener and r["clip"].startswith("scenes/language")}
    return heard, asked


def kappa(pairs):
    """Cohen's kappa: agreement beyond luck. 0 is luck, 1 is perfect."""
    same = sum(a == b for a, b in pairs) / len(pairs)
    firsts, seconds = zip(*pairs)
    luck = sum(firsts.count(c) * seconds.count(c) for c in set(firsts)) / len(pairs) ** 2
    return (same - luck) / (1 - luck) if luck < 1 else 1.0


def main():
    listener = sys.argv[1]
    heard, asked = first_answers(listener)
    order = random.Random(28)
    clips = [c for e in ("neutral", "happy", "sad", "angry", "fear") for c in order.sample(sorted(c for c in heard if asked[c] == e), 5)]
    random.Random(listener).shuffle(clips)
    done = {r["clip"] for r in read(ANSWERS) if r["listener"] == listener}
    todo = [c for c in clips if c not in done]
    if not todo:
        pairs = [(heard[r["clip"]], r["heard"]) for r in read(ANSWERS) if r["listener"] == listener]
        sys.exit(f"Same answer in {sum(a == b for a, b in pairs)} of {len(pairs)} clips, kappa {kappa(pairs):.2f}.")
    print("What do you feel in the voice?  " + "  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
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
