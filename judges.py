# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa"]
# ///
"""Ask automatic judges which emotion each clip has. Writes judges.csv.

    uv run judges.py

egemaps: openSMILE's 88 standard voice features. Each clip gets the emotion whose
average is nearest, learned only from the other lines. It never hears a label from
a person, so it shows if each tag has its own sound, not if the emotion is felt.

emotion2vec: a speech emotion model. We take its best guess among our five emotions.

sigh, laugh: how sure the AudioSet sound model (AST) is that it hears one, 0 to 1.

The models download on the first run and then run on your own computer.
"""
import librosa
import numpy as np
import opensmile
import pandas as pd
from funasr import AutoModel
from transformers import pipeline


def egemaps(clips):
    smile = opensmile.Smile(opensmile.FeatureSet.eGeMAPSv02, opensmile.FeatureLevel.Functionals)
    x = np.vstack([smile.process_file(f"clips/{c}.wav").values for c in clips["clip"]])
    lines, emotions = clips["line"].values, clips["emotion"].values
    for line in set(lines):
        x[lines == line] -= x[lines == line].mean(0)  # remove what the words themselves sound like
    x /= x.std(0) + 1e-9
    names = sorted(set(emotions))
    answers = []
    for i, line in enumerate(lines):
        centres = [x[(lines != line) & (emotions == e)].mean(0) for e in names]
        answers.append(names[np.argmin([np.linalg.norm(x[i] - c) for c in centres])])
    return answers


def emotion2vec(clips):
    model = AutoModel(model="emotion2vec/emotion2vec_plus_base", hub="hf", disable_update=True, log_level="ERROR")
    names = {"neutral": "neutral", "happy": "happy", "sad": "sad", "angry": "angry", "fearful": "fear"}
    answers = []
    for c in clips["clip"]:
        reply = model.generate(f"clips/{c}.wav", granularity="utterance", extract_embedding=False, disable_pbar=True)[0]
        scores = {label.split("/")[-1]: score for label, score in zip(reply["labels"], reply["scores"])}
        answers.append(names[max(names, key=scores.get)])
    return answers


def sounds(clips):
    model = pipeline("audio-classification", model="MIT/ast-finetuned-audioset-10-10-0.4593")
    sigh, laugh = [], []
    for c in clips["clip"]:
        audio = librosa.load(f"clips/{c}.wav", sr=16000)[0]
        scores = {r["label"]: r["score"] for r in model({"raw": audio, "sampling_rate": 16000}, top_k=527)}
        sigh.append(round(scores["Sigh"], 3))
        laugh.append(round(max(scores[k] for k in ("Laughter", "Giggle", "Chuckle, chortle")), 3))
    return sigh, laugh


def main():
    clips = pd.read_csv("results.csv")
    out = clips[["clip", "line", "emotion"]].copy()
    out["egemaps"] = egemaps(clips)
    out["emotion2vec"] = emotion2vec(clips)
    out["sigh"], out["laugh"] = sounds(clips)
    out.to_csv("judges.csv", index=False)
    for judge in ("egemaps", "emotion2vec"):
        print(f"\n{pd.crosstab(out['emotion'], out[judge])}")
        print(f"{judge} matches the tag on {(out['emotion'] == out[judge]).mean():.0%} of clips. Guessing gives 20%.")


if __name__ == "__main__":
    main()
