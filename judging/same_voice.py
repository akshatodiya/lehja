# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy<2.6", "pandas", "librosa", "torch<2.9", "torchaudio<2.9", "speechbrain", "huggingface_hub<1", "requests"]
# ///
"""Does the voice still sound like the same person when the emotion changes? Writes same_voice.csv.

    set -a; . ./.env; set +a
    uv run judging/same_voice.py

A speaker model (ECAPA) turns each clip into a voiceprint. Every clip is compared
with the neutral clips of the other lines, so the same words never help the match.
Other voices saying our lines show what a different person scores.
"""
import pathlib

import librosa
import numpy as np
import pandas as pd
import sys
import torch
from speechbrain.inference.speaker import EncoderClassifier

sys.path += ["."]  # run it from the main folder

from say import say

OTHERS = ["simran_hi_conversation", "roopa_hi_conversational", "kavya_hi_conversational", "kabir_hi_conversational", "rahul_hi_conversational"]
FOLDER = pathlib.Path("clips/voices")


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    clips = pd.read_csv("data/results.csv")[["clip", "line", "emotion"]]
    clips["path"] = "clips/" + clips["clip"] + ".wav"
    others = []
    for n, line in enumerate(pathlib.Path("lines.txt").read_text().splitlines(), 1):
        for voice in OTHERS:
            path = FOLDER / f"{voice}_{n:02}.wav"
            if not path.exists():
                path.write_bytes(say(" ".join(t.split("|")[0] for t in line.split()), "neutral", voice)[0])
            others.append({"clip": path.stem, "line": n, "emotion": f"other: {voice.split('_')[0]}", "path": str(path)})
    clips = pd.concat([clips, pd.DataFrame(others)], ignore_index=True)

    model = EncoderClassifier.from_hparams("speechbrain/spkrec-ecapa-voxceleb", savedir=pathlib.Path.home() / ".cache/ecapa")
    prints = []
    for path in clips["path"]:
        audio = librosa.effects.trim(librosa.load(path, sr=16000)[0], top_db=35)[0]
        v = model.encode_batch(torch.tensor(audio)[None]).squeeze().cpu().numpy()
        prints.append(v / np.linalg.norm(v))
    match = np.array(prints) @ np.array(prints).T

    lines, neutral = clips["line"].values, (clips["emotion"] == "neutral").values
    clips["same_voice"] = [match[i][neutral & (lines != lines[i])].mean().round(3) for i in range(len(clips))]
    clips.drop(columns="path").to_csv("data/same_voice.csv", index=False)
    print(clips.groupby("emotion")["same_voice"].describe()[["count", "mean", "min", "max"]].round(2).sort_values("mean", ascending=False))


if __name__ == "__main__":
    main()
