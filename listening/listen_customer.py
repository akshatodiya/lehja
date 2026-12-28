"""Which voice sounds more angry: the clean call, or the one where a customer typed "<angry>"?

    python3 listening/listen_customer.py your_name

12 pairs, the same line and voice in both. Answers go to answers_customer.csv. Stop with Ctrl+C.
"""
import csv
import os
import random
import sys

from listen import ask

CHOICES = {"1": "first", "2": "second", "0": "not sure"}
ANSWERS = "data/answers_customer.csv"


def pairs(listener):
    """(first clip, second clip), in an order that depends only on the listener."""
    with open("data/customer_text.csv") as f:
        rows = [r for r in csv.DictReader(f) if r["company"] == "neutral"]
    order = random.Random(listener)
    out = [[r["clip"], r["clip"].replace("neutral_nothing", "neutral_angry")] for r in rows if r["typed"] == "nothing"]
    for pair in out:
        order.shuffle(pair)
    order.shuffle(out)
    return out


def main():
    listener = sys.argv[1]
    done = set()
    if os.path.exists(ANSWERS):
        with open(ANSWERS) as f:
            done = {r["first"] for r in csv.DictReader(f) if r["listener"] == listener}
    todo = [p for p in pairs(listener) if p[0] not in done]
    print("Two clips of the same line. Which one sounds more angry?")
    print("  ".join(f"{k} {v}" for k, v in CHOICES.items()) + "  r replay\n")
    for n, (first, second) in enumerate(todo, 1):
        answer = ask(f"{n}/{len(todo)}", [f"clips/{first}.wav", f"clips/{second}.wav"], CHOICES)
        new = not os.path.exists(ANSWERS)
        with open(ANSWERS, "a", newline="") as f:
            out = csv.writer(f)
            if new:
                out.writerow(["listener", "first", "second", "heard", "note"])
            out.writerow([listener, first, second, CHOICES[answer[0]], answer[1:].strip()])
    print("Done, thank you!")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nSaved. Run the same command to carry on.")
