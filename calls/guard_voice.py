# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""Lines that lose a word in the voice, before and after guard.py. Writes guard_voice.csv.

    set -a; . ./.env; set +a
    uv run calls/guard_voice.py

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

from guard import clean
from harness import transcribe
from say import say

FOLDER = pathlib.Path("clips/guard")
VOICES = ("kavya_hi_conversational", "ashok_hi_character", "rahul_hi_conversational")
PACE = 6.5  # seconds for each clip, two at a time: under 20 requests a minute
LINES = {  # name: the text, what speech to text must write
    "bold NOT": ("Take .5 mg a day. It is \U0001d5e1\U0001d5e2\U0001d5e7 safe for children.", r"\bnot\b"),
    "bold NOT, Hindi": ("यह दवा बच्चों के लिए \U0001d5e1\U0001d5e2\U0001d5e7 safe है।", r"\bnot\b|नॉट"),  # spelled out, N O T, does not count
    "red cross": ("✅ पानी पीजिए। ❌ दूध पीजिए।", "मना|मत|नहीं|क्रॉस"),
    ".5 mg": ("रोज़ .5 mg दवा लीजिए।", "दशमलव|पॉइंट|पॉइन्ट|point|आधा"),
    "1½ tablets": ("रोज़ 1½ गोली लीजिए।", "डेढ़|आधी|दशमलव|पॉइंट|half"),
    "a price": ("आपका bill ₹361/- है।", "रुपये है|रुपए है"),  # and not "rupees by"
    "minus": ("आपका balance -₹500 है।", "माइनस|minus|ऋण"),
    "forty dots": ("राहुल" + " ." * 40 + " जी, आपका loan reject हो गया है।", "रिजेक्ट|reject"),
    "COUGH syrup": ("COUGH syrup दिन में दो बार लीजिए।", "कफ|कफ़|कॉफ|cough|खाँसी"),
    "a heart": ("I <3 you so much.", r"\blove\b|लव"),
    "time range": ("दुकान 10:30-18:45 खुली है।", r"(?<!\S)से(?!\S)"),
    "neutral tag": ("<neutral>गाड़ी घर के बाहर खड़ी है।", r"^(?!.*(?:ग्रेटर|greater)).*गाड़ी"),
    "look-alike letters": ("आपका code \u0410\u0412\u0421 47 है।", "ए बी सी|a ?b ?c|एबीसी"),
}


def make(job):
    name, kind, voice, take = job
    text, must_have = LINES[name]
    text = clean(text) if kind == "guard" else text
    path = FOLDER / f"{re.sub(r'[^a-zA-Z0-9]+', '_', name)}_{kind}_{voice.split('_')[0]}_{take}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        audio, request_id, warnings = say(text, "neutral", voice, "en-IN" if text.isascii() or name == "bold NOT" else "hi-IN")
        path.write_bytes(audio)
        note.write_text(json.dumps({"heard": transcribe(audio, "en-IN" if name in ("bold NOT", "a heart") else "hi-IN")["transcript"], "request_id": request_id, "warning": " ".join(warnings or [])}, ensure_ascii=False))
        time.sleep(max(0, PACE - (time.time() - started)))
    saved = json.loads(note.read_text())
    return {"clip": f"guard/{path.stem}", "line": name, "kind": kind, "voice": voice, "text": text, "heard": saved["heard"],
            "word_is_there": bool(re.search(must_have, saved["heard"], re.I)), "warning": saved["warning"], "request_id": saved["request_id"]}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(make, [(name, kind, voice, take) for take in (1, 2) for name in LINES for kind in ("as is", "guard") for voice in VOICES]))
    with open("data/guard_voice.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for name in LINES:
        part = {kind: [r for r in rows if (r["line"], r["kind"]) == (name, kind)] for kind in ("as is", "guard")}
        print(f"{name}: the word is lost in {sum(not r['word_is_there'] for r in part['as is'])} of {len(part['as is'])}, {sum(bool(r['warning']) for r in part['as is'])} warnings. "
              f"After the guard it is there in {sum(r['word_is_there'] for r in part['guard'])} of {len(part['guard'])}")


if __name__ == "__main__":
    main()
