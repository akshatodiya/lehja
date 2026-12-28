# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors", "praat-parselmouth"]
# ///
"""Ten clips in each of five more languages for the game on the page. Writes game_languages.csv.

    set -a; . ./.env; set +a
    uv run languages/game_languages.py

The ten plain English lines of scenes.py, translated once with Sarvam Translate. Each language gets
the same feelings as the shared ten clips: 4 angry, 2 sad, 2 happy, 2 neutral, on lines drawn with seed 28.
We do not speak these languages, so visitors are the listeners here. The model has no Malayalam voice, so Malayalam is not here. Speech to text checks the words.
"""
import json
import pathlib
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

sys.path += [".", "feelings", "judging"]  # run it from the main folder

from harness import transcribe
from judges import emotion2vec
from say import call, say
from scenes import ENGLISH

FOLDER = pathlib.Path("clips/game_languages")
VOICES = {
    "ta": ("aravind_ta_ads", "gokul_ta_narration"),
    "te": ("tarun_te_narration", "tarun_te_narration"),
    "kn": ("chetan_kn_conversation", "chaitra_kn_conversation"),
    "bn": ("roopa_bn_conversational", "roopa_bn_conversational"),
    "mr": ("mrunal_mr_narration", "ishita_mr_conversational"),
}
# A Tamil speaker found a word ending missing in one translated line, and unclear words in one clip. Both are new here,
# with new names, so that guesses about the old sound do not count for them. PLAN.md, part 19
AGAIN = {"ta_09": ("ta_19", "Driver downstairs-ல wait பண்ணிட்டு இருக்காரு."), "ta_05": ("ta_15", "நான் laptop-அ shut down பண்ணிட்டேன்.")}
FEELINGS = ["angry"] * 4 + ["sad"] * 2 + ["happy"] * 2 + ["neutral"] * 2


def make(job):
    code, n, feeling, voice = job
    name, text = AGAIN.get(f"{code}_{n:02}", (f"{code}_{n:02}", None))
    path = FOLDER / f"{name}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        text = text or call("translate", {"input": ENGLISH[n - 1], "source_language_code": "en-IN", "target_language_code": f"{code}-IN", "model": "mayura:v1", "mode": "modern-colloquial"})["translated_text"]
        audio, request_id, _ = say(text, feeling, voice, f"{code}-IN")
        path.write_bytes(audio)
        note.write_text(json.dumps({"text": text, "heard": transcribe(audio, f"{code}-IN")["transcript"], "request_id": request_id}, ensure_ascii=False))
        time.sleep(max(0, 6.5 - (time.time() - started)))  # two at a time, under 20 requests a minute
    return {"clip": f"game_languages/{path.stem}", "language": code, "asked": feeling, "voice": voice, "meaning": ENGLISH[n - 1], **json.loads(note.read_text())}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    jobs = []
    for code, voices in VOICES.items():
        order = random.Random(28).sample(range(1, 11), 10)
        jobs += [(code, n, feeling, voices[i % 2]) for i, (n, feeling) in enumerate(zip(order, FEELINGS))]
    with ThreadPoolExecutor(2) as pool:
        clips = pd.DataFrame(pool.map(make, jobs))
    clips["judge"] = emotion2vec(clips)
    clips.to_csv("data/game_languages.csv", index=False)
    for r in clips.itertuples():
        print(r.language, r.asked, "| judge", r.judge, "|", r.text, "|", r.heard)


if __name__ == "__main__":
    main()
