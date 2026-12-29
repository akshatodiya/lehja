# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy<2.6", "pandas", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "safetensors"]
# ///
"""Try the emotion judges on real people first. Writes judges_human.csv.

    uv run judging/human.py

CREMA-D: American actors saying the same 12 plain sentences in different emotions.
Around ten people voted on each clip from the sound alone, so we can compare the
judge with a crowd. Data under the Open Database License.
https://github.com/CheyneyComputerScience/CREMA-D

Rasa (AI4Bharat): an Indian voice actor in Hindi, CC BY 4.0. Here the words are
emotional too, and there is no neutral, so it only supports the first set.

Clips are picked at random with a fixed seed, before any judge hears them.
"""
import json
import pathlib
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from judges import emotion2vec, podcast

FOLDER = pathlib.Path("clips/human")
CREMA = "https://media.githubusercontent.com/media/CheyneyComputerScience/CREMA-D/master/AudioWAV/"
VOTES = "https://raw.githubusercontent.com/CheyneyComputerScience/CREMA-D/master/processedResults/tabulatedVotes.csv"
RASA = "https://huggingface.co/{}datasets/sumedhu/hindi-emotion-voice-references/"
LETTERS = {"N": "neutral", "H": "happy", "S": "sad", "A": "angry", "F": "fear", "D": "disgust"}
CODES = {"NEU": "neutral", "HAP": "happy", "SAD": "sad", "ANG": "angry", "FEA": "fear"}


def fetch(job):
    url, path = job
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urllib.request.urlopen(url, timeout=60).read())


def crema():
    fetch((VOTES, FOLDER / "votes.csv"))
    votes = pd.read_csv(FOLDER / "votes.csv", index_col=0)
    votes = votes[votes.index // 100000 == 1]  # 1 = voice only, 2 = face only, 3 = both
    votes["asked"] = votes["fileName"].str.split("_").str[2].map(CODES)
    votes = votes[votes["asked"].notna() & (votes["numResponses"] >= 7)]
    votes = votes.groupby("asked").sample(40, random_state=1)
    top = votes[list(LETTERS)]
    winner = top.idxmax(axis=1).map(LETTERS).where(top.eq(top.max(axis=1), axis=0).sum(axis=1) == 1, "tie")
    out = pd.DataFrame({"set": "crema", "clip": "human/crema/" + votes["fileName"], "asked": votes["asked"],
                        "people": winner, "voters": votes["numResponses"], "agreement": votes["agreement"].round(2)})
    return out, [(CREMA + name + ".wav", FOLDER / "crema" / f"{name}.wav") for name in votes["fileName"]]


def rasa():
    rows, jobs = [], []
    for folder, emotion in (("anger", "angry"), ("happy", "happy"), ("sad", "sad"), ("fear", "fear")):
        listing = json.load(urllib.request.urlopen(RASA.format("api/") + f"tree/main/hindi/male/{folder}?limit=1000", timeout=60))
        names = pd.Series([f["path"] for f in listing if "/HIN_" in f["path"]]).sample(20, random_state=1)
        for name in names:
            stem = pathlib.Path(name).stem
            rows.append({"set": "rasa", "clip": f"human/rasa/{stem}", "asked": emotion})
            jobs.append((RASA.format("") + "resolve/main/" + name, FOLDER / "rasa" / f"{stem}.wav"))
    return pd.DataFrame(rows), jobs


def main():
    (a, first), (b, second) = crema(), rasa()
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(fetch, first + second))
    clips = pd.concat([a, b], ignore_index=True)
    clips["emotion2vec"], clips["podcast"] = emotion2vec(clips), podcast(clips)
    clips.to_csv("data/judges_human.csv", index=False)
    for judge in ("emotion2vec", "podcast"):
        for name, group in clips.groupby("set"):
            print(f"\n{judge}, {name}: matches the actor on {(group['asked'] == group[judge]).mean():.0%}\n{pd.crosstab(group['asked'], group[judge])}")
    crowd = clips[clips["set"] == "crema"]
    for judge in ("emotion2vec", "podcast"):
        print(f"\n{judge} matches the crowd on {(crowd['people'] == crowd[judge]).mean():.0%}")
    print(f"crowd matches the actor on {(crowd['asked'] == crowd['people']).mean():.0%}\n{pd.crosstab(crowd['asked'], crowd['people'])}")


if __name__ == "__main__":
    main()
