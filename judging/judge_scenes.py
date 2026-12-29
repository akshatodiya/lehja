# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy<2.6", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors"]
# ///
"""Ask both emotion judges about the harder clips. Run scenes.py, cut.py, fixes.py and voices.py first.

    uv run judging/judge_scenes.py

Writes judges_scenes.csv, judges_pieces.csv, judges_fixes.csv and judges_voices.csv.
"""
import sys

import pandas as pd

from judges import emotion2vec, podcast


def main():
    scenes = pd.read_csv("data/scenes.csv")
    sets = {
        "scenes": (scenes[scenes["test"].isin(["clash", "language"])].copy(), ["test", "language", "words"]),  # the others change inside the clip
        "pieces": (pd.read_csv("data/pieces.csv"), ["test", "first", "place"]),
        "fixes": (pd.read_csv("data/fixes.csv"), ["fix"]),
        "voices": (pd.read_csv("data/voices.csv"), ["voice"]),
    }
    if len(sys.argv) > 1:  # only the sets you name
        sets = {name: sets[name] for name in sys.argv[1:]}
    for name, (clips, groups) in sets.items():
        clips["emotion2vec"], clips["podcast"] = emotion2vec(clips), podcast(clips)
        clips.to_csv(f"data/judges_{name}.csv", index=False)
        for judge in ("emotion2vec", "podcast"):
            for key, group in clips.groupby(groups):
                print(f"\n{judge}, {name}: {', '.join(map(str, key))}\n{pd.crosstab(group['asked'], group[judge])}")


if __name__ == "__main__":
    main()
