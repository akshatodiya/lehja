"""Does Sarvam's own setting, enable_preprocessing, repair what the voice gets wrong? Writes preprocessing.csv.

    set -a; . ./.env; set +a
    uv run --with numpy --with praat-parselmouth words/preprocessing.py

It is off unless you ask for it. Rule, set before the first clip: a line is repaired in a model if it is right in every clip with the setting on.
"""
import base64
import csv
import pathlib
import re
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from say import MODEL, call

LINES = {  # name: the line, its language, what the words must hold, what they must not hold
    "bold NOT": ("It is 𝗡𝗢𝗧 safe for children.", "en-IN", r"\bnot\b", None),
    "bold NOT, PIN": ("Please do 𝗡𝗢𝗧 share your PIN with anyone.", "en-IN", r"\bnot\b", None),
    "half": ("Take .5 mg a day.", "en-IN", r"point|half|0\.5", None),
    "credit": ("Your account balance is ₹2,450.00 Cr.", "en-IN", r"rupees|₹", r"crore"),
    "lakh": ("आपको ₹5lakh तक का loan मिल सकता है।", "hi-IN", r"लाख|lakh", None),
    "negative": ("Your dengue test report is -ve.", "en-IN", r"negative|minus", None),
    "typed laugh": ("राहुल [LAUGH] जी, आपका loan reject हो गया है।", "hi-IN", None, None),  # the gap after the name tells, see below
}
MODELS = {"new": MODEL, "v4-flash": "bulbul:v4-flash", "v3": "bulbul:v3"}


def look(job):
    model, name, voice, setting, take = job
    text, language, must, never = LINES[name]
    reply = call("text-to-speech", {"text": text, "language_code": language, "model": MODELS[model], "speaker": voice if model != "v3" else voice.split("_")[0], "enable_preprocessing": setting})
    audio = base64.b64decode(reply["audios"][0])
    path = pathlib.Path(f"clips/preprocessing/{model}_{re.sub('[^a-zA-Z]+', '_', name)}_{voice.split('_')[0]}_{'on' if setting else 'off'}_{take}.wav")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(audio)
    heard = transcribe(audio, language)
    said, words = heard["transcript"], [w for w in heard["words"] if w["start"] is not None]
    gap = max((round(b["start"] - a["end"], 2) for a, b in zip(words, words[1:])), default=0)
    right = gap < 0.6 if must is None else bool(re.search(must, said, re.I)) and not (never and re.search(never, said, re.I))
    return {"model": model, "line": name, "voice": voice, "setting": "on" if setting else "off", "take": take, "right": right, "longest_gap": gap, "text": text, "heard": said, "request_id": reply.get("request_id")}


def main():
    jobs = [(model, name, voice, setting, take) for model in MODELS for name in LINES for voice in ("kavya_hi_conversational", "rahul_hi_conversational")
            for setting, takes in ((True, 2), (False, 1)) for take in range(1, takes + 1)]
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(look, jobs))
    with open("data/preprocessing.csv", "w", newline="") as f:
        table = csv.DictWriter(f, rows[0].keys(), lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    for model in MODELS:
        for name in LINES:
            right = {s: [r["right"] for r in rows if (r["model"], r["line"], r["setting"]) == (model, name, s)] for s in ("off", "on")}
            print(f"{model:9} {name:14} right with the setting off {sum(right['off'])} of {len(right['off'])}, on {sum(right['on'])} of {len(right['on'])}")


if __name__ == "__main__":
    main()
