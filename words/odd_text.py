# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "librosa", "soundfile", "praat-parselmouth"]
# ///
"""Lines that nobody checked before sending, each next to a careful one. Writes odd_text.csv.

    set -a; . ./.env; set +a
    uv run words/odd_text.py

About five minutes. Finished clips are kept.
"""
import csv
import json
import pathlib
import sys
import time
import wave
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import measure, transcribe
from say import say

FOLDER = pathlib.Path("clips/odd_text")
VOICES = ("kavya_hi_conversational", "ashok_hi_character", "rahul_hi_conversational")
LINES = {  # name: the odd line, the careful line, what tells us that it broke
    "every word": ("<happy>वो <sad>कल <angry>सुबह <fear>की <confused>train <whisper>से <shout>आ <happy>रहा <sad>है।", "वो कल सुबह की train से आ रहा है।", lambda r: r["seconds"] > 10),
    "happy ji": ("<happy>जी", "जी", lambda r: r["sound_after"] > 0.2),
    "confused kya": ("<confused>क्या", "क्या", lambda r: r["sound_after"] > 0.2),
    "heart": ("I <3 you so much.", "I love you so much.", lambda r: "less than" in r["heard"].lower() or "लेस देन" in r["heard"]),
    "misspelled tag": ("<angri>आज class में सब लोग आए थे।", "<angry>आज class में सब लोग आए थे।", lambda r: "ग्रेटर" in r["heard"]),
    "neutral tag": ("<neutral>गाड़ी घर के बाहर खड़ी है।", "गाड़ी घर के बाहर खड़ी है।", lambda r: "ग्रेटर" in r["heard"]),
    "time range": ("दुकान 10:30-18:45 खुली है।", "दुकान सुबह 10:30 से शाम 6:45 तक खुली है।", lambda r: "से" not in r["heard"].split()),
    "look-alike letters": ("आपका code \u0410\u0412\u0421 47 है।", "आपका code ABC 47 है।", lambda r: r["heard"].split()[:3] in (["आपका", "कोड", "सैंतालीस"], ["आपका", "कोड", "47"])),
}


def make(job):
    name, kind, voice, take = job
    text = LINES[name][kind == "careful"]
    path = FOLDER / f"{name.replace(' ', '_')}_{kind}_{voice.split('_')[0]}_{take}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        audio, _, warnings = say(text, "neutral", voice)
        path.write_bytes(audio)
        note.write_text(json.dumps({"reply": transcribe(audio), "warning": " ".join(warnings or [])}, ensure_ascii=False))
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    saved = json.loads(note.read_text())
    with wave.open(str(path)) as w:
        seconds = w.getnframes() / w.getframerate()
    row = {"clip": f"odd_text/{path.stem}", "line": name, "kind": kind, "voice": voice, "text": text, "heard": saved["reply"]["transcript"],
           "seconds": round(seconds, 2), "sound_after": round(measure(path.read_bytes(), saved["reply"]["words"])["sound_after"], 2), "warning": saved["warning"]}
    return {**row, "broke": bool(LINES[name][2](row))}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, [(name, kind, voice, take) for name in LINES for kind in ("odd", "careful") for voice in VOICES for take in (1, 2)]))
    with open("data/odd_text.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for name in LINES:
        for kind in ("odd", "careful"):
            part = [r for r in rows if (r["line"], r["kind"]) == (name, kind)]
            print(f"{name}, {kind}: broke in {sum(r['broke'] for r in part)} of {len(part)}, {sum(bool(r['warning']) for r in part)} warnings, {min(r['seconds'] for r in part)} to {max(r['seconds'] for r in part)} s")


if __name__ == "__main__":
    main()
