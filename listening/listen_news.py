"""Does the tone fit bad news? Run agent_lines.py first.

    python3 listening/listen_news.py your_name

24 clips such as "your payment failed", each with no feeling asked, sad or happy, in random
order. You are the customer on the phone. Answers go to answers_news.csv. Stop with Ctrl+C.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "fits", "2": "feels wrong", "0": "not sure"}
ANSWERS = "data/answers_news.csv"


def main():
    listener = sys.argv[1]
    with open("data/agent_lines.csv") as f:
        todo = [r["clip"] for r in csv.DictReader(f) if r["kind"] == "bad news"]
    random.Random(listener).shuffle(todo)
    done = set()
    if os.path.exists(ANSWERS):
        with open(ANSWERS) as f:
            done = {r["clip"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [c for c in todo if c not in done]
    print("A company calls you with bad news. Does the tone of the voice fit?")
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
