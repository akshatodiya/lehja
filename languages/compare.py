# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""The new voice next to the two public ones, one row for each line. Writes compare.csv.

    set -a; . ./.env; set +a
    uv run languages/compare.py

The new voice's clips are the old ones in data/odd_text.csv, data/guard_voice.csv, data/customer_sounds.csv and data/agent_lines.csv.
Its 20 customer clips go to speech to text once more, for word times. No text to speech requests.
"""
import csv
import json
import sys

sys.path += ["."]  # run it from the main folder

import baseline
from baseline import HERE, WORK, check, wordless
from harness import measure, transcribe

DATA = HERE.parent / "data"


def read(path):
    return list(csv.DictReader(path.open()))


def new_voice():
    """The old clips of the new voice, checked with the same rules."""
    for r in read(DATA / "odd_text.csv"):
        yield {**r, "part": "odd text", "language": "hi-IN", "seconds": float(r["seconds"]), "sound_after": float(r["sound_after"]), "wordless_sound": 0}
    for r in read(DATA / "guard_voice.csv"):
        if r["line"] == "bold NOT":
            yield {**r, "part": "odd text", "kind": "odd" if r["kind"] == "as is" else "careful", "language": "hi-IN"}
    times = WORK / "customer_new.json"
    known = json.loads(times.read_text()) if times.exists() else {}
    for r in read(DATA / "customer_sounds.csv"):
        audio = (HERE.parent / "clips" / f"{r['clip']}.wav").read_bytes()
        if r["clip"] not in known:
            reply = transcribe(audio)
            known[r["clip"]] = {"heard": reply["transcript"], "words": reply["words"]}
            times.write_text(json.dumps(known, ensure_ascii=False))
        yield {**r, "part": "customer", "kind": r["typed"], "language": "hi-IN", "heard": known[r["clip"]]["heard"], "wordless_sound": wordless(audio, known[r["clip"]]["words"]), "sound_after": round(measure(audio, known[r["clip"]]["words"])["sound_after"], 2)}
    for r in read(DATA / "agent_lines.csv"):
        if r["line"] in baseline.NUMBERS and r["asked"] == "neutral":
            yield {**r, "part": "number", "kind": "careful", "language": "hi-IN", "digits": r["heard"], "heard": r["spoken"]}


def main():
    found = {}
    for r in new_voice():
        found.setdefault((r["part"], r["line"] if r["part"] != "customer" else r["kind"], "careful" if r["kind"] in ("careful", "nothing") else "odd"), {}).setdefault("new", []).append(check(r))
    for r in read(DATA / "public_voices.csv"):
        part, kind = r["part"], "careful" if r["kind"] in ("careful", "nothing") else "odd"
        name = r["kind"] if part == "customer" else f"{r['line']}, {r['kind']}" if part == "setting" else r["line"]
        found.setdefault((part, name, kind), {}).setdefault(r["model"], []).append((r["broke"] == "True", r["why"]))
    count = lambda clips: f"{sum(b for b, _ in clips)} of {len(clips)}" + "".join(sorted({f" ({w})" for b, w in clips if b and w and not w.endswith(" s")})) if clips else ""
    rows = [{"part": p, "line": n, "kind": k, **{m: count(v.get(m, [])) for m in ("new", "v4-flash", "v3")}} for (p, n, k), v in found.items()]
    with (DATA / "compare.csv").open("w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for r in rows:
        print(" | ".join(r.values()))


if __name__ == "__main__":
    main()
