"""Find the smallest part of a line that still brings a quality warning.

    set -a; . ./.env; set +a
    python3 words/shrink.py "मेरा office तीसरे floor पर है।"

It drops one word at a time and keeps the shorter line if the API still warns, two times
out of two. A bug report with two words is easier to fix than one with a sentence.
"""
import sys
import time

sys.path += ["."]  # run it from the main folder

from say import say


def warns(words, tries=2):
    for _ in range(tries):
        time.sleep(3.2)  # 20 requests a minute
        if not say(" ".join(words), "neutral")[2]:
            return False
    return True


def shrink(words, still):
    """Drop words while the problem stays. What is left cannot lose one more word."""
    n = 0
    while n < len(words) and len(words) > 1:
        shorter = words[:n] + words[n + 1:]
        if still(shorter):
            words, n = shorter, 0
        else:
            n += 1
        print(" ".join(words), flush=True)
    return words


if __name__ == "__main__":
    line = sys.argv[1].split()
    if not warns(line):
        sys.exit("No warning for the whole line.")
    print("Smallest line that still warns:", " ".join(shrink(line, warns)))
