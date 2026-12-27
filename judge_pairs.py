# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors"]
# ///
"""Ask the judges to compare instead of name. Run listener_judge.py first. Writes judge_pairs.csv.

    uv run judge_pairs.py

Alone: does the judge name the asked feeling in one clip?
Pair: with two clips of the same line and voice, does it give the asked one the higher
score for that feeling? Guessing gives half right. Every possible pair is used.
"""
import pandas as pd
from funasr import AutoModel

from say import VOICE

PAIRS = [("angry", "neutral"), ("angry", "happy"), ("happy", "neutral"), ("sad", "neutral")]
FEELINGS = {"neutral": "neutral", "happy": "happy", "sad": "sad", "angry": "angry"}


def main():
    first = pd.read_csv("judges.csv").rename(columns={"emotion": "asked"}).assign(voice=VOICE)
    clips = pd.concat([d[["clip", "asked", "voice", "line"]] for d in (first, pd.read_csv("voices.csv"))])
    clips = clips[clips["asked"].isin(FEELINGS)].merge(pd.read_csv("judges_utmost.csv").drop(columns=["asked", "set"]), on="clip")

    model = AutoModel(model="emotion2vec/emotion2vec_plus_base", hub="hf", disable_update=True, log_level="ERROR")
    scores = []
    for clip in clips["clip"]:
        reply = model.generate(f"clips/{clip}.wav", granularity="utterance", extract_embedding=False, disable_pbar=True)[0]
        found = {label.split("/")[-1]: score for label, score in zip(reply["labels"], reply["scores"])}
        scores.append({f"e_{f}": found[f] for f in FEELINGS})
    clips = pd.concat([clips.reset_index(drop=True), pd.DataFrame(scores)], axis=1)

    rows = []
    for judge, mark in (("emotion2vec", "e_"), ("utmost", "p_")):
        best = clips[[mark + f for f in FEELINGS]].idxmax(axis=1).str[2:]
        for feeling, other in PAIRS:
            asked = clips[clips["asked"] == feeling]
            alone = best[asked.index] == feeling
            pairs = asked.merge(clips[clips["asked"] == other], on=["voice", "line"], suffixes=("", "_other"))
            right = pairs[mark + feeling] > pairs[mark + feeling + "_other"]
            for voice in clips["voice"].unique():
                here = pairs["voice"] == voice
                rows.append({"judge": judge, "voice": voice, "feeling": feeling, "against": other,
                             "alone_right": int(alone[asked["voice"] == voice].sum()), "alone": int((asked["voice"] == voice).sum()),
                             "pair_right": int(right[here].sum()), "pairs": int(here.sum())})
    out = pd.DataFrame(rows)
    out.to_csv("judge_pairs.csv", index=False)
    for name, part in (("first voice", out[out["voice"] == VOICE]), ("eight new voices", out[out["voice"] != VOICE])):
        print(f"\n{name}\n{part.groupby(['judge', 'feeling', 'against'])[['alone_right', 'alone', 'pair_right', 'pairs']].sum()}")


if __name__ == "__main__":
    main()
