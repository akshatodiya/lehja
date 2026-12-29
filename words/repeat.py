# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy"]
# ///
"""Does the voice say a line as often as it is written? A hold message, a breathing exercise, a list of instalments, a story.

    set -a; . ./.env; set +a
    uv run words/repeat.py

Speech to text can lose count too, so each clip is cut at its silences and written back in parts of under 8 seconds.
"""
import csv
import io
import json
import pathlib
import sys
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

sys.path += ["."]  # run it from the main folder

from harness import transcribe
from say import say

FOLDER = pathlib.Path("clips/repeat")
VOICES = ["kavya_hi_conversational", "rahul_hi_conversational"]
MORE = ["ashok_hi_character", "ritu_hi_conversation", "simran_hi_conversation"]  # the second round
BREATH = "साँस अंदर लीजिए। साँस बाहर छोड़िए। "
NUMBERS = "एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह".split()
STORY = ("कल रात बारिश हो रही थी। रमेश ने दरवाज़ा खोला। बाहर कोई नहीं था। वो वापस अंदर आया। फिर घंटी बजी। उसने खिड़की से देखा। "
         "सड़क पर एक कुत्ता बैठा था। रमेश ने उसे रोटी दी। कुत्ता खुश हो गया। अगले दिन वो फिर आया। रमेश ने उसका नाम शेरू रखा। "
         "अब दोनों रोज़ बगीचे में घूमते हैं। शेरू पेड़ के नीचे सोता है। बच्चे उसके साथ खेलते हैं। माँ उसे दूध देती है। "
         "पिताजी उसे अख़बार दिखाते हैं। रात को शेरू दरवाज़े पर पहरा देता है। अब घर में सब चैन से सोते हैं।")
LINES = {  # name: (text, the word that is there once in each line, how many lines)
    "breath18": ((BREATH * 9).strip(), "साँस", 18),
    "breath26": ((BREATH * 13).strip(), "साँस", 26),
    "emi": (" ".join(f"किस्त {n}, दो हज़ार रुपये, जमा।" for n in NUMBERS), "किस्त", 12),
    "hold": (" ".join(["कृपया line पर बने रहिए।"] * 18), "कृपया", 18),
    "hold9": (" ".join(["कृपया line पर बने रहिए।"] * 9), "कृपया", 9),
    "hold3": (" ".join(["कृपया line पर बने रहिए।"] * 3), "कृपया", 3),
    "story": (STORY, "शेरू", 3),
}


def parts(audio, most=8):
    """Cut at silences of 0.18 s or more, and join the pieces to parts of up to 8 seconds."""
    with wave.open(io.BytesIO(audio)) as w:
        rate = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    hop = rate // 100
    loud = 20 * np.log10(np.sqrt((x[: len(x) // hop * hop].reshape(-1, hop) / 32768) ** 2).mean(1) + 1e-6)
    on = np.flatnonzero(loud > loud.max() - 35)
    breaks = np.flatnonzero(np.diff(on) > 18)
    pieces = list(zip(on[np.r_[0, breaks + 1]], on[np.r_[breaks, len(on) - 1]]))
    joined = [list(pieces[0])]
    for start, end in pieces[1:]:
        if end - joined[-1][0] < most * 100:
            joined[-1][1] = end
        else:
            joined.append([start, end])
    for start, end in joined:
        out = io.BytesIO()
        with wave.open(out, "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
            w.writeframes(x[max(0, start - 8) * hop:(end + 8) * hop].tobytes())
        yield len(pieces), out.getvalue()


def make(job):
    line, voice, take = job
    text, word, asked = LINES[line]
    path = FOLDER / f"{line}_{voice.split('_')[0]}_{take}"
    if not path.with_suffix(".json").exists():
        audio, request_id, warnings = say(text, "neutral", voice)
        path.with_suffix(".wav").write_bytes(audio)
        cut = list(parts(audio))
        heard = [transcribe(part)["transcript"] for _, part in cut]
        path.with_suffix(".json").write_text(json.dumps({"pieces": cut[0][0], "heard": heard, "request_id": request_id, "warnings": warnings}, ensure_ascii=False))
    note = json.loads(path.with_suffix(".json").read_text())
    heard = " | ".join(note["heard"])
    with wave.open(str(path.with_suffix(".wav"))) as w:
        seconds = round(w.getnframes() / w.getframerate(), 1)
    return {"line": line, "voice": voice, "take": take, "asked": asked, "spoken": heard.replace("सांस", "साँस").replace("किश्त", "किस्त").count(word), "pieces": note["pieces"],
            "seconds": seconds, "warning": note["warnings"] or "", "request_id": note["request_id"], "heard": heard}


def jobs():
    every = VOICES + MORE
    plan = [(name, VOICES, 3) for name in ("breath18", "breath26", "emi", "story")] + [("breath26", MORE, 3), ("story", MORE, 1)]
    plan += [("hold", every, 2), ("hold9", every, 2), ("hold3", MORE[1:], 2)]
    return [(name, voice, take) for name, voices, takes in plan for voice in voices for take in range(1, takes + 1)]


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(make, jobs()))
    rows.sort(key=lambda r: (r["line"], r["voice"], r["take"]))
    with open("data/repeat.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0])
        out.writeheader()
        out.writerows(rows)
    for r in rows:
        print(r["line"], r["voice"], "asked", r["asked"], "spoken", r["spoken"], "pieces", r["pieces"], r["seconds"], "s", "WARNING" if r["warning"] else "")


if __name__ == "__main__":
    main()
