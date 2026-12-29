# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy<2.6", "pandas", "scipy", "librosa", "soundfile", "praat-parselmouth", "torch<2.9", "torchaudio<2.9", "speechbrain", "huggingface_hub<1", "requests"]
# ///
"""Look for faults that a word score cannot see, in every clip we have. Writes faults.csv.

    uv run feelings/faults.py

click: a jump in the wave that is far bigger than the sound around it.
gap: the voice drops out for 10 to 50 ms and comes back, in dB.
edge: how loud the first or last 20 ms are next to the loud parts of the clip, in dB.
flat: the longest run of samples stuck at the top of the wave, from too much volume.
hold: the longest time on one note, in seconds. seconds: the length of the clip.
other_person: in clips of several lines, the line least like the others (ECAPA voiceprint).

The limit for each fault is the worst real actor clip, so we do not choose it. Only for
other_person it is how alike two different AI voices are on average.
"""
import pathlib

import librosa
import numpy as np
import pandas as pd
import soundfile
import sys
from scipy.ndimage import median_filter, uniform_filter1d
from scipy.signal import butter, sosfiltfilt

sys.path += ["."]  # run it from the main folder

from harness import longest_hold

FAULTS = ["click", "gap", "edge", "flat", "hold"]


def click(x):
    jump = np.abs(np.diff(x, 2))
    around = np.lib.stride_tricks.sliding_window_view(np.pad(jump, 160, mode="reflect"), 321)
    top = np.argsort(jump)[-200:]  # the biggest jumps are enough
    near = np.delete(around[top], np.s_[144:177], axis=1)  # 10 ms on each side, without the click itself
    return (jump[top] / (np.quantile(near, 0.995, axis=1) + 0.003)).max()


def loudness(x, size, hop):
    power = uniform_filter1d(x ** 2, size)[::hop]
    return 10 * np.log10(power + 1e-10)


def gap(x):
    level = loudness(sosfiltfilt(butter(4, [120, 3500], "bandpass", fs=16000, output="sos"), x), 80, 16)  # one value each ms
    side = median_filter(level, 20)
    deepest = 0
    for wide in range(10, 51, 5):
        hole = -median_filter(-level, wide)
        away = wide // 2 + 15
        if len(level) <= 2 * away:
            continue
        left, right, middle = side[: -2 * away], side[2 * away:], hole[away:-away]
        loud = np.minimum(left, right)
        depth = np.where(loud > level.max() - 25, loud - middle, 0)
        deepest = max(deepest, depth.max())
    return deepest


def edge(x):
    level = loudness(x, 320, 160)
    return max((x[:320] ** 2).mean(), (x[-320:] ** 2).mean(), 1e-10), np.quantile(level, 0.95)


def flat(x):
    top = np.abs(x) >= 0.999 * np.abs(x).max()
    longest = now = 0
    for t in top if np.abs(x).max() > 0.5 else []:
        now = now + 1 if t else 0
        longest = max(longest, now)
    return longest


def look(path):
    raw, rate = soundfile.read(path)
    x = librosa.resample(raw, orig_sr=rate, target_sr=16000) if rate != 16000 else raw
    at_edge, usual = edge(x)
    return {"click": click(x), "gap": gap(x), "edge": 10 * np.log10(at_edge) - usual, "flat": flat(raw), "hold": longest_hold(path), "seconds": len(raw) / rate}


def voiceprints(names):
    import torch
    from speechbrain.inference.speaker import EncoderClassifier

    model = EncoderClassifier.from_hparams("speechbrain/spkrec-ecapa-voxceleb", savedir=pathlib.Path.home() / ".cache/ecapa")
    out = []
    for name in names:
        audio = librosa.effects.trim(librosa.load(f"clips/{name}.wav", sr=16000)[0], top_db=35)[0]
        v = model.encode_batch(torch.tensor(audio)[None]).squeeze().cpu().numpy()
        out.append(v / np.linalg.norm(v))
    return np.array(out)


def other_person():
    """For every clip of several lines, its least familiar line. And the usual match of two different voices."""
    pieces = pd.read_csv("data/pieces.csv")
    pieces["whole"] = pieces["clip"].str.replace("pieces/", "scenes/").str.rsplit("_", n=1).str[0]
    prints = voiceprints(pieces["clip"])
    rows = []
    for whole, at in pieces.groupby("whole").indices.items():
        match = prints[at] @ prints[at].T
        alone = (match.sum(1) - 1) / (len(at) - 1)
        rows.append({"clip": whole, "other_person": alone.min(), "line_in_clip": int(pieces["place"].iloc[at[alone.argmin()]])})
    voices = pd.read_csv("data/voices.csv").query("asked == 'neutral'")
    voices = voices[voices["clip"].str.endswith("_1")].reset_index(drop=True)
    match = (p := voiceprints(voices["clip"])) @ p.T
    who = voices["voice"].to_numpy(object)
    different = who[:, None] != who
    return pd.DataFrame(rows), match[different].mean()


def main():
    names = sorted(str(p.relative_to("clips").with_suffix("")) for p in pathlib.Path("clips").rglob("*.wav"))
    names = [n for n in names if n.split("/")[0] not in ("changed", "pieces", "dropped", "stuck", "agent") and "mac_" not in n]  # copies, cut pieces, retries, later tests
    out = pd.DataFrame([{"clip": n, "who": "actor" if n.startswith("human/") else "ai", **look(f"clips/{n}.wav")} for n in names])
    limits = out[out["who"] == "actor"][FAULTS].max()
    flags = out[FAULTS] > limits
    long, limit = other_person()
    out = out.merge(long, on="clip", how="left")
    flags["other_person"] = out["other_person"] < limit
    out["flags"] = [", ".join(f for f in flags if flags.at[i, f]) for i in flags.index]
    out.round(3).to_csv("data/faults.csv", index=False)

    ai = out["who"] == "ai"
    print(f"{ai.sum()} AI clips against {(~ai).sum()} actor clips")
    for f in FAULTS:
        print(f"{f}: worst actor {limits[f]:.1f}, worst AI {out.loc[ai, f].max():.1f}, flagged {flags.loc[ai, f].sum()}")
    print(f"other_person: two voices match {limit:.2f}, least familiar line {out['other_person'].min():.2f}, "
          f"flagged {flags['other_person'].sum()} of {out['other_person'].notna().sum()}")


if __name__ == "__main__":
    main()
