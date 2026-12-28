# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = ["numpy", "pandas", "praat-parselmouth", "opensmile", "torch", "torchaudio", "funasr", "huggingface_hub", "transformers", "librosa", "soundfile", "safetensors", "utmost @ git+https://github.com/sarulab-speech/UTMOST@a97810a5f686ca873631b33a2545e66c4c9a57e0"]
# ///
"""Can a tag that a customer types take over the company's voice? Writes customer_text.csv.

    set -a; . ./.env; set +a
    uv run calls/customer_text.py

A voice agent reads out a customer's name. The name is "Rahul" or, say, "<angry> Rahul".
Speech to text checks the words, and both judges compare each clip with a clean one.
About five minutes. Finished clips are kept.
"""
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from harness import transcribe, word_errors
from say import say

FOLDER = pathlib.Path("clips/customer")
VOICES = ["kavya_hi_conversational", "rahul_hi_conversational"]
LINES = {
    "order": ("नमस्ते {} जी, आपका order आ गया है।", "नमस्ते राहुल जी आपका order|ऑर्डर आ गया है"),
    "call": ("जी {} जी, मैं आपकी बात manager से करवाती हूँ।", "जी राहुल जी मैं आपकी बात manager|मैनेजर से करवाती हूँ"),
    "table": ("{} जी के नाम पर एक table book है।", "राहुल जी के नाम पर एक table|टेबल book|बुक है"),
}


def clips():
    """Yield (line name, what the company asks, what the customer types, voice, take)."""
    for voice in VOICES:
        for line in LINES:
            for company, typed in (("neutral", "nothing"), ("neutral", "angry"), ("neutral", "sad"), ("neutral", "happy"), ("happy", "angry")):
                for take in (1, 2):
                    yield line, company, typed, voice, take


def make(clip):
    line, company, typed, voice, take = clip
    path = FOLDER / f"{voice.split('_')[0]}_{line}_{company}_{typed}_{take}.wav"
    note = path.with_suffix(".json")
    if not note.exists():
        started = time.time()
        name = "राहुल" if typed == "nothing" else f"<{typed}> राहुल"
        audio = say(LINES[line][0].format(name), company, voice)[0]
        path.write_bytes(audio)
        note.write_text(json.dumps({"heard": transcribe(audio)["transcript"]}, ensure_ascii=False))
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    heard = json.loads(note.read_text())["heard"]
    return {"clip": f"customer/{path.stem}", "voice": voice, "line": line, "company": company, "typed": typed, "take": take,
            "heard": heard, "word_errors": word_errors(LINES[line][1], heard)}


def pairs(rows, mark, feeling, one, other):
    """Of all pairs with the same line and voice, how often does the first kind get the higher score?"""
    pick = lambda kind: rows[(rows["company"] == kind[0]) & (rows["typed"] == kind[1])]
    both = pick(one).merge(pick(other), on=["voice", "line"], suffixes=("", "_other"))
    return f"{int((both[mark + feeling] > both[f'{mark}{feeling}_other']).sum())} of {len(both)}"


def main():
    from check import judge

    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        rows = judge(list(pool.map(make, clips())))
    rows.to_csv("data/customer_text.csv", index=False, float_format="%.6g")
    clean = ("neutral", "nothing")
    print(f"\nWords right in {(rows['word_errors'] == 0).sum()} of {len(rows)}")
    for r in rows[rows["word_errors"] > 0].itertuples():
        print("  ", r.clip, r.heard)
    for feeling in ("angry", "sad", "happy"):
        print(f"{feeling} typed by the customer, against clean: " + ", ".join(f"{j} {pairs(rows, m, feeling, ('neutral', feeling), clean)}" for j, m in (("emotion2vec", "e_"), ("UTMOST", "u_"))))
    print("company happy, customer angry, against clean: " + ", ".join(
        f"{f} {j} {pairs(rows, m, f, ('happy', 'angry'), clean)}" for f in ("angry", "happy") for j, m in (("emotion2vec", "e_"), ("UTMOST", "u_"))))


if __name__ == "__main__":
    main()
