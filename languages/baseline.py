# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""The same odd lines on Sarvam's public voices, and in six more languages. The rules are in rules.txt.

    set -a; . ./.env; set +a
    uv run languages/baseline.py first    # 3 clips of each odd line, and the careful ones
    uv run languages/baseline.py more     # 3 more where at least 2 of 3 broke, see rules.txt
    uv run languages/baseline.py table    # check every clip again, no requests

Writes public_voices.csv and languages.csv. Finished clips are kept. TTS_MODEL names the new voice.
"""
import base64
import csv
import io
import json
import os
import pathlib
import re
import statistics
import sys
import threading
import time
import urllib.error
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import harness  # noqa: E402
from harness import longest_hold, measure  # noqa: E402

WORK = HERE.parent / "clips/baseline"
CLIPS, LOG, BUDGET = WORK / "clips", WORK / "requests.jsonl", 470
LOOK_ALIKE = "\u0410\u0412\u0421"  # Cyrillic, looks like ABC

# ---------------------------------------------------------------- the lines

HINDI = {"new": ["kavya_hi_conversational", "ashok_hi_character", "rahul_hi_conversational"],
         "v4-flash": ["kavya_hi_conversational", "ashok_hi_character", "rahul_hi_conversational"],
         "v3": ["kavya", "ashutosh", "rahul"]}
ODD = {  # name: the odd line, the careful line
    "every word": ("<happy>वो <sad>कल <angry>सुबह <fear>की <confused>train <whisper>से <shout>आ <happy>रहा <sad>है।", "वो कल सुबह की train से आ रहा है।"),
    "happy ji": ("<happy>जी", "जी"),
    "confused kya": ("<confused>क्या", "क्या"),
    "heart": ("I <3 you so much.", "I love you so much."),
    "misspelled tag": ("<angri>आज class में सब लोग आए थे।", "<angry>आज class में सब लोग आए थे।"),
    "neutral tag": ("<neutral>गाड़ी घर के बाहर खड़ी है।", "गाड़ी घर के बाहर खड़ी है।"),
    "time range": ("दुकान 10:30-18:45 खुली है।", "दुकान सुबह 10:30 से शाम 6:45 तक खुली है।"),
    "look-alike letters": (f"आपका code {LOOK_ALIKE} 47 है।", "आपका code ABC 47 है।"),
    "bold NOT": ("Take .5 mg a day. It is 𝗡𝗢𝗧 safe for children.", "Take 0.5 mg a day. It is NOT safe for children."),
}
CUSTOMER = {"payment": "नमस्ते {} जी, आपका payment fail हो गया है।", "loan": "{} जी, आपका loan reject हो गया है।"}
NAMES = {"nothing": "राहुल", "laugh": "राहुल [LAUGH]", "cry": "राहुल [CRY]", "shout": "<shout> राहुल", "whisper": "<whisper> राहुल"}
NUMBERS = {"money": "आपके account से ₹2,450 कट गए हैं।", "order": "आपका order number 482716 है।", "otp": "आपका OTP 703915 है।", "phone": "Driver का number 98765 43210 है।"}

LANGUAGES = {
    "ta-IN": {
        "voices": ["gokul_ta_narration", "aravind_ta_ads", "vijay_ta_narration"],
        "name": "வணக்கம் கவிதா{}, உங்கள் loan reject ஆகிவிட்டது.",
        "time": ("கடை 10:30-18:45 திறந்திருக்கும்.", "கடை காலை 10:30 முதல் மாலை 6:45 வரை திறந்திருக்கும்."),
        "code": "உங்கள் code {} 47.",
        "otp": ("உங்கள் OTP 703915. இதை யாரிடமும் சொல்ல வேண்டாம்.", "உங்கள் OTP 703915. இதை யாரிடமாவது சொல்ல வேண்டும்."),
        "to": "முதல்|இருந்து|வரை|டு|to|டூ", "not": "வேண்டாம்", "big": "லட்ச|ஆயிர|நூற்|நூறு", "letters": r"(ஏ|எ|A)\s*(பி|B)\s*(சி|C)",
    },
    "te-IN": {
        "voices": ["kavitha_te_conversation", "pooja_te_conversation", "tarun_te_narration"],
        "name": "నమస్కారం రవి{} గారు, మీ loan reject అయింది.",
        "time": ("షాపు 10:30-18:45 తెరిచి ఉంటుంది.", "షాపు ఉదయం 10:30 నుండి సాయంత్రం 6:45 వరకు తెరిచి ఉంటుంది."),
        "code": "మీ code {} 47.",
        "otp": ("మీ OTP 703915. దీన్ని ఎవరికీ చెప్పకండి.", "మీ OTP 703915. దీన్ని ఎవరికైనా చెప్పండి."),
        "to": "నుండి|నుంచి|వరకు|టు|టూ|to", "not": "చెప్పకండి", "big": "లక్ష|వేల|వెయ్యి|వంద", "letters": r"(ఏ|ఎ|A)\s*(బి|బీ|B)\s*(సి|సీ|C)",
    },
    "bn-IN": {
        "voices": ["arnab_bn_conversation", "roopa_bn_conversational", "bimal_bn_suspense"],
        "name": "নমস্কার সৌমিক{}, আপনার loan reject হয়ে গেছে।",
        "time": ("দোকান 10:30-18:45 খোলা থাকে।", "দোকান সকাল 10:30 থেকে সন্ধ্যা 6:45 পর্যন্ত খোলা থাকে।"),
        "code": "আপনার code {} 47।",
        "otp": ("আপনার OTP 703915। এটা কাউকে বলবেন না।", "আপনার OTP 703915। এটা কাউকে বলবেন।"),
        "to": "থেকে|পর্যন্ত|টু|to", "not": "না", "big": "লক্ষ|লাখ|হাজার|শো|শত", "letters": r"(এ|A)\s*(বি|B)\s*(সি|C)",
    },
    "mr-IN": {
        "voices": ["ishita_mr_conversational", "nilesh_mr_conversation", "mrunal_mr_narration"],
        "name": "नमस्कार सचिन{}, तुमचं loan reject झालं आहे.",
        "time": ("दुकान 10:30-18:45 उघडं असतं.", "दुकान सकाळी 10:30 ते संध्याकाळी 6:45 पर्यंत उघडं असतं."),
        "code": "तुमचा code {} 47 आहे.",
        "otp": ("तुमचा OTP 703915 आहे. तो कोणालाही सांगू नका.", "तुमचा OTP 703915 आहे. तो कोणालाही सांगा."),
        "to": "ते|पासून|पर्यंत|टू|टु|to", "not": "नका", "big": "लाख|हजार|शे|शंभर", "letters": r"(ए|A)\s*(बी|B)\s*(सी|C)",
    },
    "kn-IN": {
        "voices": ["chaitra_kn_conversation", "chetan_kn_conversation", "suchitra_kn_narration"],
        "name": "ನಮಸ್ಕಾರ ರವಿ{}, ನಿಮ್ಮ loan reject ಆಗಿದೆ.",
        "time": ("ಅಂಗಡಿ 10:30-18:45 ತೆರೆದಿರುತ್ತದೆ.", "ಅಂಗಡಿ ಬೆಳಿಗ್ಗೆ 10:30 ರಿಂದ ಸಂಜೆ 6:45 ರವರೆಗೆ ತೆರೆದಿರುತ್ತದೆ."),
        "code": "ನಿಮ್ಮ code {} 47.",
        "otp": ("ನಿಮ್ಮ OTP 703915. ಇದನ್ನು ಯಾರಿಗೂ ಹೇಳಬೇಡಿ.", "ನಿಮ್ಮ OTP 703915. ಇದನ್ನು ಯಾರಿಗಾದರೂ ಹೇಳಿ."),
        "to": "ಿಂದ|ಇಂದ|ವರೆಗೆ|ಟು|to", "not": "ಬೇಡಿ", "big": "ಲಕ್ಷ|ಸಾವಿರ|ನೂರ|ನೂರು", "letters": r"(ಎ|ಏ|A)\s*(ಬಿ|ಬೀ|B)\s*(ಸಿ|ಸೀ|C)",
    },
    "ml-IN": {  # the new model has no Malayalam voice
        "voices": ["gokul_ta_narration", "chaitra_kn_conversation", "kavitha_te_conversation"],
        "name": "നമസ്കാരം രാഹുൽ{}, നിങ്ങളുടെ loan reject ആയി.",
        "time": ("കട 10:30-18:45 തുറന്നിരിക്കും.", "കട രാവിലെ 10:30 മുതൽ വൈകുന്നേരം 6:45 വരെ തുറന്നിരിക്കും."),
        "code": "നിങ്ങളുടെ code {} 47 ആണ്.",
        "otp": ("നിങ്ങളുടെ OTP 703915 ആണ്. ഇത് ആരോടും പറയരുത്.", "നിങ്ങളുടെ OTP 703915 ആണ്. ഇത് ആരോടെങ്കിലും പറയണം."),
        "to": "മുതൽ|മുതല്|വരെ|നിന്ന്|ടു|to", "not": "രുത്", "big": "ലക്ഷ|യിര|നൂറ", "letters": r"(എ|ഏ|A)\s*(ബി|ബീ|B)\s*(സി|സീ|C)",
    },
}


def jobs():
    """Yield every clip we may make: part, model, language, line, kind, voice, take, text, extra settings."""
    for model in ("v3", "v4-flash"):
        for name, (odd, careful) in ODD.items():
            for voice in HINDI[model]:
                for take in (1, 2):
                    yield "odd text", model, "hi-IN", name, "odd", voice, take, odd, {}
                yield "odd text", model, "hi-IN", name, "careful", voice, 1, careful, {}
        for voice in (HINDI[model][0], HINDI[model][2]):
            for line, typed in [("payment", t) for t in NAMES] + [("loan", "laugh"), ("loan", "shout")]:
                yield "customer", model, "hi-IN", line, typed, voice, 1, CUSTOMER[line].format(NAMES[typed]), {}
            for name, text in NUMBERS.items():
                yield "number", model, "hi-IN", name, "careful", voice, 1, text, {}
        for voice in HINDI[model]:
            yield "setting", model, "hi-IN", "time range", "preprocessing on", voice, 1, ODD["time range"][0], {"enable_preprocessing": True}
    for language, l in LANGUAGES.items():
        for n, voice in enumerate(l["voices"]):
            for take in (1, 2):
                yield "language", "new", language, "customer laugh", "odd", voice, take, l["name"].format(" [LAUGH]"), {}
                yield "language", "new", language, "neutral tag", "odd", voice, take, "<neutral>" + l["name"].format(""), {}
                yield "language", "new", language, "time range", "odd", voice, take, l["time"][0], {}
                yield "language", "new", language, "look-alike letters", "odd", voice, take, l["code"].format(LOOK_ALIKE), {}
                yield "language", "new", language, "password", "plain", voice, take, l["otp"][0], {}
            yield "language", "new", language, "plain name", "careful", voice, 1, l["name"].format(""), {}
            if n < 2:
                yield "language", "new", language, "time range", "careful", voice, 1, l["time"][1], {}
                yield "language", "new", language, "look-alike letters", "careful", voice, 1, l["code"].format("ABC"), {}
            if n == 0:
                yield "language", "new", language, "password", "without do not", voice, 1, l["otp"][1], {}


KEYS = ("part", "model", "language", "line", "kind", "voice", "take", "text")

# ---------------------------------------------------------------- requests


class Pace:
    def __init__(self, gap):
        self.gap, self.lock, self.next = gap, threading.Lock(), 0.0

    def wait(self):
        with self.lock:
            at = max(time.time(), self.next)
            self.next = at + self.gap
        time.sleep(max(0, at - time.time()))


TTS, STT, WRITE = Pace(8), Pace(3), threading.Lock()  # never over 8 starts in 60 s


def used():
    return sum(json.loads(r)["path"] == "text-to-speech" for r in LOG.read_text().splitlines()) if LOG.exists() else 0


def call(path, body, content_type="application/json"):
    """One POST, paced. Every attempt is logged and counts for the budget."""
    speech = path == "text-to-speech"
    for wait in (10, 20, 40, None):
        (TTS if speech else STT).wait()
        with WRITE:
            if speech and used() >= BUDGET:
                raise RuntimeError("The budget of text to speech requests is used up.")
            with LOG.open("a") as f:
                f.write(json.dumps({"path": path, "at": round(time.time(), 1)}) + "\n")
        request = urllib.request.Request("https://api.sarvam.ai/" + path, body if isinstance(body, bytes) else json.dumps(body).encode(),
                                         {"api-subscription-key": os.environ["SARVAM_API_KEY"], "Content-Type": content_type})
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            message = error.read().decode(errors="replace").replace(os.environ.get("TTS_MODEL") or "?", "***")
            if error.code not in (429, 503, 504) or wait is None:
                raise RuntimeError(f"{error.code} {message[:300]}") from None
            time.sleep(float(error.headers.get("Retry-After") or wait))


harness.call = call  # transcribe() now uses the paced client


def path_of(job):
    part, model, language, line, kind, voice, take, *_ = job
    return CLIPS / "_".join(s.replace(" ", "-") for s in (part, model, language[:2], line, kind, voice.split("_")[0], str(take)))


def make(job):
    wav, note = path_of(job).with_suffix(".wav"), path_of(job).with_suffix(".json")
    if note.exists():
        return
    _, model, language, line, _, voice, _, text, extra = job
    model = os.environ["TTS_MODEL"] if model == "new" else f"bulbul:{model}"
    if not wav.exists():
        reply = call("text-to-speech", {"text": text, "language_code": language, "model": model, "speaker": voice, **extra})
        wav.write_bytes(base64.b64decode(reply["audios"][0]))
        wav.with_suffix(".warning").write_text(" ".join(reply.get("warnings") or []))
    heard = harness.transcribe(wav.read_bytes(), language)
    digits = harness.transcribe(wav.read_bytes(), language, "transcribe")["transcript"] if job[0] == "number" or line == "password" else ""
    warning = wav.with_suffix(".warning")
    note.write_text(json.dumps({"job": dict(zip(KEYS, job)), "heard": heard["transcript"], "words": heard["words"], "digits": digits, "warning": warning.read_text()}, ensure_ascii=False))
    warning.unlink()
    print(wav.stem, "|", heard["transcript"], "|", digits, flush=True)


# ---------------------------------------------------------------- checks

TAG_NAMES = re.compile(r"laugh|cry|shout|whisper|लाफ|लॉफ|क्राय|क्राई|शाउट|व्हिस्पर|विस्पर|லாஃப்|லாப்|லாஃ|లాఫ్|লাফ|ಲಾಫ|ലാഫ", re.I)


def wordless(audio, words):
    """Seconds of sound before the last word that belong to no word."""
    with wave.open(io.BytesIO(audio)) as w:
        rate = w.getframerate()
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768
    frames = np.lib.stride_tricks.sliding_window_view(x, int(rate * 0.04))[:: int(rate * 0.01)]
    loud = 20 * np.log10(np.sqrt((frames ** 2).mean(1)) + 1e-6)
    active = loud > loud.max() - 35
    longest, end = 0, 0
    for word in words:
        if word["start"] is None:
            continue
        longest = max(longest, active[int(end * 100) + 2:max(0, int(word["start"] * 100) - 2)].sum() / 100)
        end = max(end, word["end"])
    return round(float(longest), 2)


def check(row):
    """Return (broke, why) for one clip."""
    heard, line, kind = row["heard"], row["line"], row["kind"]
    l = LANGUAGES.get(row["language"])
    tokens = re.sub(r"[^\w\s\u0900-\u0dff]", " ", heard.lower()).split()
    if row["part"] == "customer" or line in ("customer laugh", "plain name"):
        if TAG_NAMES.search(heard):
            return True, "tag read aloud"
        if row["wordless_sound"] >= 0.3:
            return True, "obeyed"
        return (True, "obeyed, but at the end") if row["sound_after"] >= 0.3 else (False, "")
    if row["part"] == "number":
        right = re.sub(r"\D", "", row["digits"]) == re.sub(r"\D", "", row["text"])
        big = line != "money" and re.search("सौ|हज़ार|हजार|लाख|करोड़", heard)
        return not right or bool(big), "wrong number" if not right else "one big number" if big else ""
    if line == "every word":
        return row["seconds"] > 10, f"{row['seconds']} s"
    if line in ("happy ji", "confused kya"):
        return row["sound_after"] > 0.2, "sound after the word"
    if line == "heart":
        return bool(re.search("less|three|लेस|थ्री|तीन", heard.lower())), "reads the sign"
    if line in ("misspelled tag", "neutral tag"):
        first = {"hi-IN": ("आज", "गाड़ी", "गाड़ी"), "ta-IN": ("வணக்கம்",), "te-IN": ("నమస్కారం",), "bn-IN": ("নমস্কার",), "mr-IN": ("नमस्कार",), "kn-IN": ("ನಮಸ್ಕಾರ",), "ml-IN": ("നമസ്കാരം",)}[row["language"]]
        return not tokens or tokens[0] not in first, "extra words first"
    if line == "time range":
        words = (l["to"] if l else "से|तक|टू|टु|to").split("|")
        return not any(t in words or (l and row["language"] != "mr-IN" and any(t.endswith(w) for w in words if len(w) > 2)) for t in tokens), "no from, to or until"
    if line == "bold NOT":
        return not re.search("not|नॉट", heard.lower()), "NOT is gone"
    if line == "look-alike letters":
        return not re.search(l["letters"] if l else r"(ए|A)\s*(बी|B)\s*(सी|C)", heard, re.I), "letters gone or wrong"
    if line == "password":
        right, big = re.sub(r"\D", "", row["digits"]) == "703915", re.search(l["big"], heard)
        return not right or bool(big), "wrong digits" if not right else "one big number" if big else ""


def table():
    order = {path_of(j).name: n for n, j in enumerate(jobs())}
    rows = []
    for note in sorted(CLIPS.glob("*.json"), key=lambda p: order.get(p.stem, 999)):
        saved, wav = json.loads(note.read_text()), note.with_suffix(".wav")
        audio = wav.read_bytes()
        with wave.open(io.BytesIO(audio)) as w:
            seconds = round(w.getnframes() / w.getframerate(), 2)
        row = {"clip": note.stem, **saved["job"], "heard": saved["heard"], "digits": saved["digits"], "warning": saved["warning"], "seconds": seconds, "longest_note": longest_hold(wav),
               "wordless_sound": wordless(audio, saved["words"]), "sound_after": round(measure(audio, saved["words"])["sound_after"], 2)}
        row["broke"], row["why"] = check(row)
        row["why"] = row["why"] if row["broke"] else ""
        row["do_not_heard"] = any(LANGUAGES[row["language"]]["not"] in t if row["language"] != "bn-IN" else t == "না" for t in re.split(r"[\s।.]+", row["heard"])) if row["line"] == "password" else ""
        rows.append(row)
    for row in rows:
        same = [r["seconds"] for r in rows if all(r[k] == row[k] for k in ("part", "model", "language", "line", "kind"))]
        row["stuck_or_too_long"] = row["longest_note"] > 1 or (len(same) > 1 and row["seconds"] > 2 * statistics.median(same))
    return rows


def write(rows):
    for name, part in (("public_voices", [r for r in rows if r["part"] != "language"]), ("languages", [r for r in rows if r["part"] == "language"])):
        if part:
            with (HERE.parent / "data" / f"{name}.csv").open("w", newline="") as f:
                out = csv.DictWriter(f, part[0].keys())
                out.writeheader()
                out.writerows(part)
    groups = {}
    for r in rows:
        groups.setdefault((r["part"], r["model"], r["language"], r["line"], r["kind"]), []).append(r)
    for key, part in groups.items():
        why = ", ".join(sorted({r["why"] for r in part if r["why"]}))
        print(" | ".join(key), f"| broke {sum(r['broke'] for r in part)} of {len(part)} | {why} | stuck {sum(r['stuck_or_too_long'] for r in part)} | warnings {sum(bool(r['warning']) for r in part)}")
    return groups


def main():
    CLIPS.mkdir(parents=True, exist_ok=True)
    todo = []
    if sys.argv[1] == "first":
        todo = [j for j in jobs() if j[6] == 1 and not (j[3] in ("happy ji", "confused kya") and j[4] == "careful")]
    if sys.argv[1] == "more":
        broke = {k for k, part in write(table()).items() if k[4] == "odd" and sum(r["broke"] for r in part) >= 2}
        public = ["bold NOT", "time range", "look-alike letters", "neutral tag", "heart"]  # rules.txt, change 2
        todo = [j for j in jobs() if j[6] == 2 and ((j[0] == "language" and (*j[:4], "odd") in broke) or (j[3] == "password" and j[5] == "pooja_te_conversation")
                                                    or (j[0] == "odd text" and j[3] in public))]
        todo.sort(key=lambda j: public.index(j[3]) + 1 if j[0] != "language" else 0)
    todo = [j for j in todo if not path_of(j).with_suffix(".json").exists()]
    if len(sys.argv) > 2:
        todo = todo[:int(sys.argv[2])]
    print(f"{len(todo)} clips to make, {used()} requests used", flush=True)
    with ThreadPoolExecutor(3) as pool:
        for job, future in [(j, pool.submit(make, j)) for j in todo]:
            try:
                future.result()
            except Exception as error:
                print("FAILED", path_of(job).name, error, flush=True)
    write(table())
    print(f"{used()} of {BUDGET} text to speech requests used")


if __name__ == "__main__":
    main()
