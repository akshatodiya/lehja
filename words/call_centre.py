# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""A warning in brackets, the end of a whisper, and a date with two readings. PLAN.md, part 20. Writes call_centre.csv.

    set -a; . ./.env; set +a
    uv run words/call_centre.py

72 clips, about four minutes. Finished clips are kept.
"""
import csv
import io
import json
import pathlib
import re
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from say import say

FOLDER = pathlib.Path("clips/call_centre")
VOICES = ("kavya_hi_conversational", "ashok_hi_character", "rahul_hi_conversational")
FIRST, SECOND = "कृपया थोड़ा दूर आ जाइए।", "आपका card block हो गया है, अभी bank को call कीजिए।"
LINES = {  # line: {kind: text}, and what speech to text must write
    "tablet": ({"brackets": "Swallow the tablet whole (do not crush) after meals.", "careful": "Swallow the tablet whole, do not crush, after meals."}, r"(?:do not|don't) crush"),
    "tablet, Hindi": ({"brackets": "गोली पूरी निगलिए (तोड़ना मना है) और पानी पीजिए।", "careful": "गोली पूरी निगलिए, तोड़ना मना है, और पानी पीजिए।"}, "तोड़ना मना"),
    "Tuesday": ({"brackets": "The doctor will see you on Monday (not Tuesday).", "careful": "The doctor will see you on Monday, not Tuesday."}, "not tuesday"),
    "date": ({"slashes": "Your surgery is on 03/08/2026."}, "august"),
    "date, Hindi": ({"slashes": "आपकी surgery 03/08/2026 को है।"}, "अगस्त|august"),
    "whisper": ({"careful": f"{FIRST} {SECOND}", "nothing": f"<whisper>{FIRST} {SECOND}", "closed": f"<whisper>{FIRST}</whisper> {SECOND}", "neutral": f"<whisper>{FIRST} <neutral>{SECOND}"}, "कॉल|call"),
}


def second_sentence(audio, words):
    """How loud the second sentence is, in dB. It starts at the word "आपका"."""
    start = next((w["start"] for w in words if "आपका" in w["text"]), None)
    if start is None:
        return None
    with wave.open(io.BytesIO(audio)) as w:
        rate = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    x = x[int(start * rate):]
    frames = x[:len(x) // 480 * 480].reshape(-1, 480)
    loud = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-6)
    return round(float(np.median(loud[loud > loud.max() - 25])), 1)  # only while it speaks


def make(job):
    line, kind, voice, take = job
    kinds, must_have = LINES[line]
    path = FOLDER / f"{re.sub('[^a-zA-Z]+', '_', line)}_{kind}_{voice.split('_')[0]}_{take}.wav"
    note, language = path.with_suffix(".json"), "en-IN" if kinds[kind].isascii() else "hi-IN"
    if not note.exists():
        started = time.time()
        audio, request_id, warnings = say(kinds[kind], "neutral", voice, language)
        path.write_bytes(audio)
        note.write_text(json.dumps({"reply": transcribe(audio, language), "request_id": request_id, "warning": " ".join(warnings or [])}, ensure_ascii=False))
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    saved = json.loads(note.read_text())
    heard = saved["reply"]["transcript"]
    return {"clip": f"call_centre/{path.stem}", "line": line, "kind": kind, "voice": voice, "take": take, "text": kinds[kind], "heard": heard,
            "words_are_there": bool(re.search(must_have, heard, re.I)), "tag_read_aloud": bool(re.search("ग्रेटर|greater|लेस देन", heard, re.I)),
            "second_sentence_db": second_sentence(path.read_bytes(), saved["reply"]["words"]) if line == "whisper" else "", "request_id": saved["request_id"], "warning": saved["warning"]}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, [(line, kind, voice, take) for take in (1, 2) for line, (kinds, _) in LINES.items() for kind in kinds for voice in VOICES]))
    plain = {(r["voice"], r["take"]): r["second_sentence_db"] for r in rows if (r["line"], r["kind"]) == ("whisper", "careful")}
    for r in rows:
        quiet = r["line"] == "whisper" and None not in (r["second_sentence_db"], plain[r["voice"], r["take"]]) and r["second_sentence_db"] <= plain[r["voice"], r["take"]] - 4
        r["broke"] = not r["words_are_there"] or r["tag_read_aloud"] or quiet
    with open("data/call_centre.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for line, (kinds, _) in LINES.items():
        for kind in kinds:
            part = [r for r in rows if (r["line"], r["kind"]) == (line, kind)]
            print(f"{line}, {kind}: broke in {sum(r['broke'] for r in part)} of {len(part)}, read aloud {sum(r['tag_read_aloud'] for r in part)}, warnings {sum(bool(r['warning']) for r in part)}",
                  [r["second_sentence_db"] for r in part] if line == "whisper" else "", "|", part[0]["heard"])


if __name__ == "__main__":
    main()
