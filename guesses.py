"""What do visitors of the page hear? Writes guesses.csv.

    python3 guesses.py

The page adds one to an anonymous count for each guess. Anyone can play, more than once,
so this is a hint about our clips and not a test. Takes about five minutes.
"""
import csv
import json
import pathlib
import time
import urllib.error
import urllib.request

ANSWERS = ["neutral", "happy", "sad", "angry", "fear", "not sure"]


def count(clip, answer):
    url = f"https://abacus.jasoncameron.dev/get/lehja/{clip}-{answer.replace(' ', '-')}"
    for wait in (0.4, 10, 20):  # 30 requests in 10 seconds are allowed
        time.sleep(wait)
        try:
            with urllib.request.urlopen(url, timeout=20) as reply:
                return json.load(reply)["value"]
        except urllib.error.HTTPError as error:
            if error.code == 404:  # nobody gave this answer yet
                return 0
            if error.code != 429:
                raise
    raise SystemExit("The counter is busy. Try again in a minute.")


if __name__ == "__main__":
    page = pathlib.Path("docs/data.js").read_text()
    data = json.loads(page[page.index("{"):page.rindex("}") + 1])
    clips = data["game"] + sum(data["more"].values(), [])
    rows = [{"clip": c["file"][6:-4], "asked": c["asked"], "listener": c.get("listener", ""), "judge": c["judge"], **{a: count(c["file"][6:-4], a) for a in ANSWERS}} for c in clips]
    with open("data/guesses.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    print(sum(r[a] for r in rows for a in ANSWERS), "guesses,", sum(r[r["asked"]] for r in rows), "of them the asked feeling")
