# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy<2.6", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors"]
# ///
"""Ask automatic judges which emotion each clip has. Writes judges.csv.

    uv run judging/judges.py

egemaps: openSMILE's 88 standard voice features. Each clip gets the emotion whose
average is nearest, learned only from the other lines. It never hears a label from
a person, so it shows if each tag has its own sound, not if the emotion is felt.

emotion2vec: a speech emotion model. We take its best guess among our five emotions.

podcast: a second emotion model, from the USC team behind one of the best systems in
the Interspeech 2025 emotion challenge (Vox-Profile, WavLM-Large). It learned only from
real podcast talk, so it has never met our actor clips. Best guess among our five too.
It was trained on clips of 3 seconds and longer, and most of ours are shorter.

sigh, laugh: how sure the AudioSet sound model (AST) is that it hears one, 0 to 1.

The models download on the first run and then run on your own computer.
"""
import contextlib
import io
import logging

import librosa
import numpy as np
import opensmile
import pandas as pd
import torch
from funasr import AutoModel
from huggingface_hub import hf_hub_download
from safetensors.torch import load_file
from transformers import AutoConfig, AutoFeatureExtractor, WavLMModel, pipeline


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


def emotion2vec_scores(clips):
    """One row for each clip, one column for each of our five emotions."""
    with contextlib.redirect_stdout(io.StringIO()):  # it prints every layer it loads
        logging.disable(logging.WARNING)
        model = AutoModel(model="emotion2vec/emotion2vec_plus_base", hub="hf", disable_update=True, log_level="ERROR")
    names = {"neutral": "neutral", "happy": "happy", "sad": "sad", "angry": "angry", "fearful": "fear"}
    rows = []
    for c in clips["clip"]:
        reply = model.generate(f"clips/{c}.wav", granularity="utterance", extract_embedding=False, disable_pbar=True)[0]
        scores = {label.split("/")[-1]: score for label, score in zip(reply["labels"], reply["scores"])}
        rows.append({ours: scores[theirs] for theirs, ours in names.items()})
    return pd.DataFrame(rows, index=clips.index)


def emotion2vec(clips):
    return emotion2vec_scores(clips).idxmax(axis=1).tolist()


class Podcast(torch.nn.Module):
    """WavLM, a learned mix of its layers, three small convolutions, then the emotion layer."""

    def __init__(self):
        super().__init__()
        self.backbone_model = WavLMModel(AutoConfig.from_pretrained("microsoft/wavlm-large"))
        size = self.backbone_model.config.hidden_size
        self.weights = torch.nn.Parameter(torch.zeros(self.backbone_model.config.num_hidden_layers + 1))
        relu, drop = torch.nn.ReLU(), torch.nn.Dropout(0.1)
        conv = lambda a: torch.nn.Conv1d(a, 256, 1)
        self.model_seq = torch.nn.Sequential(conv(size), relu, drop, conv(256), relu, drop, conv(256))
        self.emotion_layer = torch.nn.Sequential(torch.nn.Linear(256, 256), relu, torch.nn.Linear(256, 9))

    def forward(self, x):
        layers = torch.stack(self.backbone_model(x, output_hidden_states=True).hidden_states)
        mixed = (self.weights.softmax(0)[:, None, None, None] * layers).sum(0)
        return self.emotion_layer(self.model_seq(mixed.transpose(1, 2)).mean(2))


def podcast(clips):
    labels = ["angry", "contempt", "disgust", "fear", "happy", "neutral", "sad", "surprise", "other"]
    ours = [labels.index(e) for e in ("neutral", "happy", "sad", "angry", "fear")]
    model = Podcast().eval()
    saved = load_file(hf_hub_download("tiantiaf/wavlm-large-categorical-emotion", "model.safetensors"))
    missing, extra = model.load_state_dict(saved, strict=False)
    assert not missing and all(k.split(".")[0] in ("arousal_layer", "valence_layer", "dominance_layer", "detailed_out_layer") for k in extra), (missing, extra)
    prepare = AutoFeatureExtractor.from_pretrained("microsoft/wavlm-large")
    answers = []
    for c in clips["clip"]:
        audio = librosa.load(f"clips/{c}.wav", sr=16000)[0][: 15 * 16000]
        with torch.no_grad():
            scores = model(prepare(audio, sampling_rate=16000, return_tensors="pt")["input_values"])[0]
        answers.append(labels[max(ours, key=lambda i: scores[i])])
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
    clips = pd.read_csv("data/results.csv")
    out = clips[["clip", "line", "emotion"]].copy()
    out["egemaps"] = egemaps(clips)
    out["emotion2vec"] = emotion2vec(clips)
    out["podcast"] = podcast(clips)
    out["sigh"], out["laugh"] = sounds(clips)
    out.to_csv("data/judges.csv", index=False)
    for judge in ("egemaps", "emotion2vec", "podcast"):
        print(f"\n{pd.crosstab(out['emotion'], out[judge])}")
        print(f"{judge} matches the tag on {(out['emotion'] == out[judge]).mean():.0%} of clips. Guessing gives 20%.")


if __name__ == "__main__":
    main()
