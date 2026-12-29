# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth", "z3-solver"]
# ///
"""Prove that a wrong word cannot be hidden from our reports.

    uv run prove.py

1. Counting. The Z3 solver runs our real distance() on unknown words and looks for any
   case that breaks a rule. If it finds none, the rule holds for every line of that size.
2. Reading. We change every letter of every line we use, in every way, and check that
   the real word_errors() notices. This part is an exhaustive check, not a proof.

It proves our checking, not the voice, and not the speech to text that we trust to listen.
"""
import itertools
import pathlib
import sys
import time
import unicodedata

from z3 import And, Bool, If, IntVal, Not, Or, Solver, Sum, unsat

sys.path += ["feelings"]

from harness import distance, word_errors
from scenes import ENGLISH

LONGEST = 9  # words in our longest line
LETTERS = [chr(c) for c in range(0x900, 0x980)] + list("abcdefghijklmnopqrstuvwxyz0123456789")
SPELLED_BOTH_WAYS = "\u0901\u0902\u093c"  # chandrabindu, anusvara and nukta


def smallest(*values):
    best = values[0]
    for v in values[1:]:
        best = If(v < best, v, best)
    return best


def unknown(line, heard):
    """Does word i of the line differ from word j that was heard? Nobody knows, so Z3 tries all."""
    return [[Bool(f"{i}_{j}") for j in range(heard)] for i in range(line)]


def count(table, heard):
    return distance([[If(x, 1, 0) for x in row] for row in table], heard, smallest)


def zero_means_perfect(line, heard):
    table = unknown(line, heard)
    perfect = And([Not(table[i][i]) for i in range(line)]) if line == heard else False
    return (count(table, heard) == 0) == perfect


def fewest_mistakes(line, heard):
    """The count equals the best way to line up the two sentences, found by listing them all."""
    table, costs = unknown(line, heard), []
    for k in range(min(line, heard) + 1):
        for a, b in itertools.product(itertools.combinations(range(line), k), itertools.combinations(range(heard), k)):
            costs.append(Sum([IntVal(line + heard - 2 * k)] + [If(table[i][j], 1, 0) for i, j in zip(a, b)]))
    errors = count(table, heard)
    return And(And([errors <= c for c in costs]), Or([errors == c for c in costs]))


RULES = {
    "A report says 0 wrong words only if every word was right, in order": (zero_means_perfect, LONGEST),
    "The count is exactly the fewest words to add, drop or swap": (fewest_mistakes, 5),
}


def broken_sizes(rule, longest):
    for line, heard in itertools.product(range(1, longest + 1), range(longest + 1)):
        solver = Solver()
        solver.add(Not(rule(line, heard)))
        if solver.check() != unsat:
            yield f"{line} words, {heard} heard"


def bare(word):
    """Without punctuation and without the dots that people write both ways, as in फ़ोन and फोन."""
    return "".join(c for c in unicodedata.normalize("NFD", word.lower()) if c not in SPELLED_BOTH_WAYS and unicodedata.category(c)[0] != "P")


def hidden_changes():
    """Change, drop or add one letter anywhere in our lines. Return the real changes that word_errors() missed."""
    tried, missed = 0, set()
    for line in pathlib.Path("lines.txt").read_text().splitlines() + ENGLISH:
        words = [w.split("|")[0].strip("।.") for w in line.split()]
        for n, word in enumerate(words):
            right = {bare(w) for w in line.split()[n].split("|")}
            wrong = {word[:i] + new + word[i + cut:] for i in range(len(word) + 1) for cut in (0, 1) for new in LETTERS + [""]}
            for other in wrong:
                if bare(other) in right:
                    continue
                tried += 1
                if word_errors(line, " ".join(words[:n] + [other] + words[n + 1:])) == 0:
                    missed.add((word, other))
    return tried, missed


def main():
    failed = False
    print("The solver is looking for a mistake that we would miss. About 30 seconds.", flush=True)
    for name, (rule, longest) in RULES.items():
        started, broken = time.time(), list(broken_sizes(rule, longest))
        failed |= bool(broken)
        print(f"{'FAILED' if broken else 'PROVED'}   {name}\n         every line and answer up to {longest} words, {time.time() - started:.0f} s", *broken[:3])
    tried, missed = hidden_changes()
    print(f"{'FAILED' if missed else 'CHECKED'}  {tried} one-letter changes to our own lines, {len(missed)} got past the word check", *sorted(missed)[:5])
    failed |= bool(missed)
    sys.exit(failed)


if __name__ == "__main__":
    main()
