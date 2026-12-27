# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors"]
# ///
"""Ask both emotion judges about the harder clips. Run scenes.py, cut.py and fixes.py first.

    uv run judge_scenes.py

Writes judges_scenes.csv, judges_pieces.csv and judges_fixes.csv.
"""
import pandas as pd

from judges import emotion2vec, podcast


def main():
    scenes = pd.read_csv("scenes.csv")
    sets = {
        "scenes": (scenes[scenes["test"].isin(["clash", "language"])].copy(), ["test", "language", "words"]),  # the others change inside the clip
        "pieces": (pd.read_csv("pieces.csv"), ["test", "first", "place"]),
        "fixes": (pd.read_csv("fixes.csv"), ["fix"]),
    }
    for name, (clips, groups) in sets.items():
        clips["emotion2vec"], clips["podcast"] = emotion2vec(clips), podcast(clips)
        clips.to_csv(f"judges_{name}.csv", index=False)
        for judge in ("emotion2vec", "podcast"):
            for key, group in clips.groupby(groups):
                print(f"\n{judge}, {name}: {', '.join(map(str, key))}\n{pd.crosstab(group['asked'], group[judge])}")


if __name__ == "__main__":
    main()
