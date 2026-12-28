# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Lines a voice agent says on real calls: numbers, codes and bad news. Writes agent_lines.csv.

    set -a; . ./.env; set +a
    uv run calls/agent_lines.py

number_right: the digits speech to text heard are the digits of the line.
read_as_code: an order number, OTP or phone number is not spoken as one big number.
About nine minutes. Finished clips are kept.
"""
import csv
import json
import pathlib
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from say import say

FOLDER = pathlib.Path("clips/agent")
VOICES = ["kavya_hi_conversational", "rahul_hi_conversational"]
NUMBERS = {
    "money": "आपके account से ₹2,450 कट गए हैं।",
    "order": "आपका order number 482716 है।",
    "emi": "आपकी EMI ₹12,675 है।",
    "date": "आपका appointment 17 January को है।",
    "otp": "आपका OTP 703915 है।",
    "platform": "Train platform number 14 पर आएगी।",
    "tax": "आपके bill पर 18% GST लगेगा।",
    "phone": "Driver का number 98765 43210 है।",
}
CODES = ["order", "otp", "phone"]
BAD_NEWS = {
    "payment": "आपका payment fail हो गया है।",
    "flight": "आपकी flight cancel हो गई है।",
    "loan": "आपका loan reject हो गया है।",
    "claim": "आपका insurance claim मंज़ूर नहीं हुआ है।",
}
BIG = re.compile("सौ|हज़ार|हजार|लाख|करोड़")  # hundred, thousand, lakh, crore


def clips():
    """Yield (kind, line name, text, voice, asked, take)."""
    for voice in VOICES:
        for name, text in NUMBERS.items():
            for asked in ("neutral", "happy", "sad", "angry"):
                for take in (1, 2):
                    yield "number", name, text, voice, asked, take
        for name, text in BAD_NEWS.items():
            for asked in ("neutral", "sad", "happy"):
                yield "bad news", name, text, voice, asked, 1


def make(clip):
    kind, name, text, voice, asked, take = clip
    path = FOLDER / f"{voice.split('_')[0]}_{name}_{asked}_{take}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        audio = say(text, asked, voice)[0]
        heard = {mode: transcribe(audio, mode=mode)["transcript"] for mode in ("transcribe", "verbatim")}
        path.write_bytes(audio)
        note.write_text(json.dumps(heard, ensure_ascii=False))
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    heard = json.loads(note.read_text())
    digits = lambda s: re.sub(r"\D", "", s)
    return {"clip": f"agent/{path.stem}", "kind": kind, "line": name, "voice": voice, "asked": asked, "take": take, "text": text, "heard": heard["transcribe"], "spoken": heard["verbatim"],
            "number_right": digits(heard["transcribe"]) == digits(text) if kind == "number" else "",
            "read_as_code": not BIG.search(heard["verbatim"]) if name in CODES else ""}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, clips()))
    with open("data/agent_lines.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for rule in ("number_right", "read_as_code"):
        part = [r for r in rows if r[rule] != ""]
        print(f"{rule}: {sum(r[rule] for r in part)} of {len(part)}")
        for r in part:
            if not r[rule]:
                print("  ", r["clip"], "|", r["heard"], "|", r["spoken"])


if __name__ == "__main__":
    main()
