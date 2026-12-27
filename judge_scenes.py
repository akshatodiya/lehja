# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa"]
# ///
"""Ask the emotion judge about the harder clips from scenes.py. Writes judges_scenes.csv.

    uv run judge_scenes.py
"""
import pandas as pd

from judges import emotion2vec


def main():
    clips = pd.read_csv("scenes.csv")
    whole = clips[clips["test"].isin(["clash", "language"])].copy()  # the others change inside the clip
    whole["emotion2vec"] = emotion2vec(whole)
    whole.to_csv("judges_scenes.csv", index=False)
    for (test, language, words), group in whole.groupby(["test", "language", "words"]):
        print(f"\n{test} {language}, {words} words\n{pd.crosstab(group['asked'], group['emotion2vec'])}")


if __name__ == "__main__":
    main()
