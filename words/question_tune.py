# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Does a question end higher than the same words as a statement? Writes question_tune.csv.

    uv run words/opposite.py        # makes the clips
    uv run words/question_tune.py

Same line, voice and feeling, one clip with "?" and one with a full stop. A whisper has no pitch, so it is left out.
We chose this measure after the listening round, so it explains the result and does not test it again.
"""
import csv

import numpy as np
import parselmouth

LOWEST, HIGHEST = {"kavya": 120, "rahul": 70}, {"kavya": 500, "rahul": 300}  # Hz, a woman's and a man's voice


def end(clip):
    """Pitch of the last 0.25 s above the pitch of the line before its last 0.6 s, in semitones."""
    voice = clip.split("_")[-1]
    pitch = parselmouth.Sound(f"clips/{clip}.wav").to_pitch_ac(0.01, LOWEST[voice], very_accurate=True, pitch_ceiling=HIGHEST[voice], octave_jump_cost=0.9)
    hertz = pitch.selected_array["frequency"]
    when, notes = pitch.xs()[hertz > 0], 12 * np.log2(hertz[hertz > 0] / 100)
    return np.median(notes[when >= when[-1] - 0.25]) - np.median(notes[when < when[-1] - 0.6])


def main():
    with open("data/opposite.csv") as f:
        asked = [r for r in csv.DictReader(f) if r["means"] == "asking" and r["feeling"] != "whisper"]
    rows = [{"clip": r["clip"], "feeling": r["feeling"], "end_as_question": round(end(r["clip"]), 1), "end_as_statement": round(end(r["clip"].replace("asking", "telling")), 1)} for r in asked]
    for r in rows:
        r["higher"] = r["end_as_question"] - r["end_as_statement"] > 2
    with open("data/question_tune.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for name, feelings in {"no feeling": ("neutral",), "angry or sad": ("angry", "sad")}.items():
        part = [r["higher"] for r in rows if r["feeling"] in feelings]
        print(f"{name}: the question ends more than 2 semitones higher in {sum(part)} of {len(part)}")


if __name__ == "__main__":
    main()
