# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Two Tamil lines that a Tamil speaker called gibberish, once more. PLAN.md, part 19. Writes tamil.csv.

    set -a; . ./.env; set +a
    uv run languages/tamil.py

Makes clips/tamil/1.m4a to 8.m4a in random order, to send to a listener. Needs ffmpeg.
"""
import csv
import pathlib
import random
import subprocess
import sys
from itertools import product

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from say import say

FOLDER = pathlib.Path("clips/tamil")
LINES = {  # the feeling it had before, the English words in English letters, and in Tamil letters
    "I have shut down the laptop.": ("happy", "நான் laptop-அ shut down பண்ணிட்டேன்.", "நான் லேப்டாப்பை ஷட் டவுன் பண்ணிட்டேன்."),
    "The driver is waiting downstairs.": ("angry", "Driver downstairs wait பண்ணிட்டு இருக்காரு.", "டிரைவர் டவுன்ஸ்டேர்ஸ் வெயிட் பண்ணிட்டு இருக்காரு."),
}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    jobs = list(product(LINES, ("aravind_ta_ads", "gokul_ta_narration"), ("English", "Tamil")))
    random.Random(28).shuffle(jobs)
    rows = []
    for n, (meaning, voice, letters) in enumerate(jobs, 1):
        feeling, *texts = LINES[meaning]
        text = texts[letters == "Tamil"]
        audio, request_id, warnings = say(text, feeling, voice, "ta-IN")
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", "-", str(FOLDER / f"{n}.m4a")], input=audio, check=True)
        rows.append([f"tamil/{n}", meaning, voice, letters, feeling, text, transcribe(audio, "ta-IN")["transcript"], request_id, " ".join(warnings or [])])
    with open("data/tamil.csv", "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["clip", "meaning", "voice", "letters", "feeling", "text", "speech_to_text", "request_id", "warning"])
        out.writerows(rows)


if __name__ == "__main__":
    main()
