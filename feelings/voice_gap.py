# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pandas"]
# ///
"""In which voices do angry and happy come apart? Follows PLAN.md, part 1. Writes voice_gap.csv.

    uv run feelings/sharpness.py
    uv run feelings/voice_gap.py
"""
from itertools import combinations, product

import numpy as np
import pandas as pd


def gap(x, angry):
    """Distance between the two averages, each measure divided by its spread inside the emotions."""
    a, h = x[angry], x[~angry]
    spread = np.sqrt((a.var(0, ddof=1) + h.var(0, ddof=1)) / 2)
    return np.sqrt((((a.mean(0) - h.mean(0)) / spread) ** 2).sum())


def p_value(x, angry, lines):
    """Swap the labels inside each line in every possible way."""
    ways = []
    for line in np.unique(lines):
        rows = np.flatnonzero(lines == line)
        ways.append([list(c) for c in combinations(rows, angry[rows].sum())])
    real, as_large, total = gap(x, angry), 0, 0
    for choice in product(*ways):
        labels = np.zeros(len(x), bool)
        labels[[i for part in choice for i in part]] = True
        as_large += gap(x, labels) >= real - 1e-9
        total += 1
    return as_large / total


def main():
    clips = pd.read_csv("data/sharpness.csv")
    clips = clips[clips["clip"].str.startswith("by_voice/") & clips["asked"].isin(["angry", "happy"])]
    rows = []
    for voice, group in clips.groupby("voice"):
        x, angry = group[["pitch", "sharp"]].values, (group["asked"] == "angry").values
        means = group.groupby("asked")[["pitch", "sharp"]].mean().round(1)
        rows.append({"voice": voice, "gap": round(gap(x, angry), 2), "p": p_value(x, angry, group["line"].values),
                     **{f"{e}_{m}": means.loc[e, m] for e in ("angry", "happy") for m in ("pitch", "sharp")}})
    out = pd.DataFrame(rows).sort_values("p").reset_index(drop=True)
    out["p_holm"] = np.maximum.accumulate(np.minimum(1, out["p"] * (len(out) - out.index))).round(4)
    out["p"] = out["p"].round(4)
    out["apart"] = out["p_holm"] < 0.05
    out = out.sort_values("gap", ascending=False)
    out.to_csv("data/voice_gap.csv", index=False)
    print(out.to_string(index=False))


if __name__ == "__main__":
    main()
