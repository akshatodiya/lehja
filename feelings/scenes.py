"""Make the harder clips. Saves them in clips/scenes and lists them in scenes.csv.

    set -a; . ./.env; set +a
    python3 feelings/scenes.py

clash:    the words say one feeling, the voice is asked for another. Which one wins?
language: the same neutral lines in Hindi and English, in one voice that speaks both.
switch:   two neutral lines in one clip, each with its own emotion.
fade:     one emotion, then six neutral lines. How long does the feeling last?

Finished clips are kept, so a stopped run can be started again.
"""
import csv
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import permutations

sys.path += ["."]  # run it from the main folder

from say import EMOTIONS, VOICE, say

FOLDER = pathlib.Path("clips/scenes")
BOTH = "simran_enhi_companion"  # one voice for Hindi and English
HINDI = [" ".join(t.split("|")[0] for t in line.split()) for line in pathlib.Path("lines.txt").read_text().splitlines()]
ENGLISH = [
    "My office is on the third floor.",
    "The meeting will start at five.",
    "He is coming by the morning train tomorrow.",
    "Your phone is on the table.",
    "I have shut down the laptop.",
    "She has sent me a message.",
    "The car is parked outside the house.",
    "Everyone came to class today.",
    "The driver is waiting downstairs.",
    "A new bank has opened next to the shop.",
]
CLASH = {
    "hi-IN": {
        "happy": ["वाह, बहुत अच्छा काम किया तुमने!", "मुझे job मिल गई, आज party मेरी तरफ से।", "हम match जीत गए!", "तुमसे मिलकर बहुत अच्छा लगा।"],
        "sad": ["दादी अब नहीं रहीं।", "मैं interview में फिर से fail हो गया।", "वो मुझे छोड़कर चला गया।", "हमारा dog कल रात मर गया।"],
    },
    "en-IN": {
        "happy": ["Wow, you did a great job!", "I got the job, the party is on me today.", "We won the match!", "It was so nice to meet you."],
        "sad": ["Grandma is no more.", "I failed the interview again.", "He left me and went away.", "Our dog died last night."],
    },
}


def scenes():
    """Yield (name, test, language, voice, words, asked, text)."""
    for language, groups in CLASH.items():
        for words, lines in groups.items():
            for n, line in enumerate(lines, 1):
                for emotion in ("neutral", "happy", "sad", "angry"):
                    for take in (1, 2, 3):
                        yield f"clash_{language[:2]}_{words}{n}_{emotion}_{take}", "clash", language, BOTH, words, emotion, line
    for language, lines in (("hi-IN", HINDI), ("en-IN", ENGLISH)):
        for n, line in enumerate(lines, 1):
            for emotion in EMOTIONS:
                for take in (1, 2):
                    yield f"language_{language[:2]}_{n:02}_{emotion}_{take}", "language", language, BOTH, "neutral", emotion, line
    for first, second in permutations(("happy", "sad", "angry"), 2):
        for n, (a, b) in enumerate(((HINDI[6], HINDI[4]), (HINDI[3], HINDI[8])), 1):
            for take in (1, 2):
                yield f"switch_{first}_{second}_{n}_{take}", "switch", "hi-IN", VOICE, "neutral", first, f"{a} <{second}>{b}"
    for emotion in EMOTIONS:
        for n, order in enumerate((HINDI[1:7], HINDI[9:3:-1]), 1):
            for take in (1, 2):
                yield f"fade_{emotion}_{n}_{take}", "fade", "hi-IN", VOICE, "neutral", emotion, " ".join(order)


def make(scene):
    name, test, language, voice, words, asked, text = scene
    path = FOLDER / f"{name}.wav"
    if not path.exists():
        started = time.time()
        path.write_bytes(say(text, asked, voice, language)[0])
        time.sleep(max(0, 9.5 - (time.time() - started)))  # three at a time, under 20 requests a minute
    return {"clip": f"scenes/{name}", "test": test, "language": language, "voice": voice, "words": words, "asked": asked, "text": text}


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(make, scenes()))
    with open("data/scenes.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    print(len(rows), "clips ready")


if __name__ == "__main__":
    main()
