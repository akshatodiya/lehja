# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "pandas", "opensmile"]
# ///
"""Ask automatic judges which emotion each clip has. Writes judges.csv.

    uv run judges.py

egemaps: openSMILE's 88 standard voice features. Each clip gets the emotion whose
average is nearest, learned only from the other lines. It never hears a label from
a person, so it shows if each tag has its own sound, not if the emotion is felt.
"""
import numpy as np
import opensmile
import pandas as pd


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


def main():
    clips = pd.read_csv("results.csv")
    out = clips[["clip", "line", "emotion"]].copy()
    out["egemaps"] = egemaps(clips)
    out.to_csv("judges.csv", index=False)
    print(pd.crosstab(out["emotion"], out["egemaps"]))
    print(f"\negemaps matches the tag on {(out['emotion'] == out['egemaps']).mean():.0%} of clips. Guessing gives 20%.")


if __name__ == "__main__":
    main()
