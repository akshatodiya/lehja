# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["pandas", "opensmile"]
# ///
"""How high and how sharp is each voice, next to its own neutral? Writes sharpness.csv.

    uv run feelings/sharpness.py

pitch: change in the middle pitch, in semitones.
sharp: change in the alpha ratio, the energy above 1 kHz against the energy below it, in dB.
People who push their voice sound sharper, even when the clip is not louder.
"""
import pathlib

import opensmile
import pandas as pd
import sys

sys.path += ["."]  # run it from the main folder

from say import VOICE

FEATURES = {"F0semitoneFrom27.5Hz_sma3nz_percentile50.0": "pitch", "alphaRatioV_sma3nz_amean": "sharp"}


def main():
    first = pd.read_csv("data/results.csv").assign(voice=VOICE).rename(columns={"emotion": "asked"})
    second = pd.read_csv("data/scenes.csv").query("test == 'language' and language == 'hi-IN'")
    parts = [first, second.assign(line=second["clip"].str.extract(r"_(\d\d)_")[0].astype(int))]
    if pathlib.Path("data/voices.csv").exists():
        parts.append(pd.read_csv("data/voices.csv"))
    out = pd.concat([p[["clip", "asked", "voice", "line"]] for p in parts], ignore_index=True)

    smile = opensmile.Smile(opensmile.FeatureSet.eGeMAPSv02, opensmile.FeatureLevel.Functionals)
    found = [smile.process_file(f"clips/{c}.wav")[list(FEATURES)].iloc[0] for c in out["clip"]]
    values = pd.DataFrame(found).reset_index(drop=True).rename(columns=FEATURES)
    out = pd.concat([out, values], axis=1)
    neutral = out[out["asked"] == "neutral"].groupby(["voice", "line"])[["pitch", "sharp"]].mean()
    for name in ("pitch", "sharp"):
        out[name] = (out[name] - [neutral.loc[(v, n), name] for v, n in zip(out["voice"], out["line"])]).round(2)
    out.to_csv("data/sharpness.csv", index=False)
    print(out.groupby(["voice", "asked"])[["pitch", "sharp"]].mean().round(1).unstack())


if __name__ == "__main__":
    main()
