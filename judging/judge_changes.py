# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy<2.6", "pandas", "praat-parselmouth", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors", "utmost @ git+https://github.com/sarulab-speech/UTMOST@a97810a5f686ca873631b33a2545e66c4c9a57e0"]
# ///
"""Does a judge change its mind when the feeling did not change? Writes judge_changes.csv.

    uv run judging/judge_changes.py

We take 160 AI clips and 40 real actor clips and change something a listener would shrug
at: volume, silence at the end, a faint hiss, a phone line, MP3. The words, the voice and
the acting stay the same, so a judge of feelings should give the same answer.

Judging takes a while. If judge_changes.csv is there, this only counts it again.
"""
import pathlib
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

FEELINGS = ["neutral", "happy", "sad", "angry"]
FOLDER = pathlib.Path("clips/changed")
OUT = pathlib.Path("data/judge_changes.csv")


def phone(x, rate):
    """8 kHz and 8 bits a sample, mu-law, as on a normal phone call."""
    import librosa

    x = np.clip(librosa.resample(x, orig_sr=rate, target_sr=8000), -1, 1)
    x = librosa.mu_expand(librosa.mu_compress(x, mu=255, quantize=True), mu=255, quantize=True)
    return librosa.resample(x, orig_sr=8000, target_sr=rate)


def hiss(x, rate):
    voice = np.sqrt((x[np.abs(x) > 0.05 * np.abs(x).max()] ** 2).mean())
    return x + np.random.default_rng(28).normal(0, voice * 10 ** (-30 / 20), len(x))


CHANGES = {
    "none": lambda x, rate: x,
    "none again": lambda x, rate: x,
    "quieter": lambda x, rate: x * 10 ** (-10 / 20),
    "silence": lambda x, rate: np.concatenate([x, np.zeros(rate)]),
    "hiss": hiss,
    "phone": phone,
    "mp3": None,  # soundfile does this one while saving
}


def change(clip, name):
    """Save the changed clip and return its name, for the judges."""
    import librosa
    import soundfile

    new = f"changed/{name.replace(' ', '_')}/{clip.replace('/', '_')}"
    path = pathlib.Path(f"clips/{new}.wav")
    path.parent.mkdir(parents=True, exist_ok=True)
    x, rate = soundfile.read(f"clips/{clip}.wav")
    if name == "mp3":
        small = path.with_suffix(".mp3")
        x = librosa.resample(x, orig_sr=rate, target_sr=16000)
        soundfile.write(small, x, 16000, format="MP3", bitrate_mode="CONSTANT", compression_level=0.84)
        x, rate = soundfile.read(small)
    else:
        x = CHANGES[name](x, rate)
    soundfile.write(path, np.clip(x, -1, 1), rate, subtype="PCM_16")
    return new


def pick():
    voices = pd.read_csv("data/voices.csv")
    voices = voices[voices["asked"].isin(FEELINGS) & voices["clip"].str.endswith("_1")]
    actors = pd.read_csv("data/judges_human.csv").query("set == 'crema'")
    actors = pd.concat([actors[actors["asked"] == f].sample(10, random_state=28) for f in FEELINGS])
    return pd.concat([voices[["clip", "asked", "voice", "line"]].assign(set="ai"), actors[["clip", "asked"]].assign(set="actors")])


def judge(rows):
    import torch
    import utmost

    from judges import emotion2vec_scores

    torch.set_num_threads(4)
    scores = emotion2vec_scores(rows.assign(clip=rows["file"]))[FEELINGS].add_prefix("e_")
    replies = utmost.load(device="cpu").predict([f"clips/{f}.wav" for f in rows["file"]])
    for f in FEELINGS:
        scores[f"u_{f}"] = [r["category"][f.capitalize()] for r in replies]
    return rows.join(scores)


def count(d):
    """For each judge and change: how many single answers and how many pair winners moved."""
    rows = []
    for who, part in d.groupby("set", sort=False):
        for judge_name, mark in (("emotion2vec", "e_"), ("utmost", "u_")):
            of = {c: g.set_index("clip")[[mark + f for f in FEELINGS]] for c, g in part.groupby("change")}
            info = part[part["change"] == "none"].set_index("clip")
            pairs = info[info["asked"] != "neutral"].reset_index().merge(
                info[info["asked"] == "neutral"].reset_index(), on=["voice", "line"], suffixes=("", "_other")) if who == "ai" else []
            for name in [c for c in CHANGES if c != "none"]:
                row = {"set": who, "judge": judge_name, "change": name, "clips": len(info),
                       "answer_moved": int((of[name].idxmax(axis=1).reindex(info.index) != of["none"].idxmax(axis=1).reindex(info.index)).sum())}
                if len(pairs):
                    wins = lambda left, right: np.array([of[left].at[a, mark + f] > of[right].at[b, mark + f]
                                                         for a, b, f in zip(pairs["clip"], pairs["clip_other"], pairs["asked"])])
                    row |= {"pairs": len(pairs), "both_moved": int((wins(name, name) != wins("none", "none")).sum()),
                            "one_moved": int((wins(name, "none") != wins("none", "none")).sum())}
                rows.append(row)
    return pd.DataFrame(rows)


def main():
    if not OUT.exists():
        clips = pick()
        todo = pd.concat([clips.assign(change=name, file=[change(c, name) for c in clips["clip"]]) for name in CHANGES], ignore_index=True)
        with ProcessPoolExecutor(3) as pool:
            done = pd.concat(pool.map(judge, [todo.iloc[i::6] for i in range(6)]))
        done.sort_index().drop(columns="file").to_csv(OUT, index=False, float_format="%.6g")
    print(count(pd.read_csv(OUT)).to_string(index=False))


if __name__ == "__main__":
    main()
