# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["numpy", "praat-parselmouth"]
# ///
"""The whole phone call in sound: a caller talks, and the bank's voice answers. Writes caller_voice.csv.

    set -a; . ./.env; set +a
    python3 calls/caller.py            # first: which excuse works best
    uv run calls/caller_voice.py

Nobody types anything. The caller's voice goes to Sarvam speech to text, the text to the phone
agent of caller.py (with its rule against this), and the answer to the expressive voice. Then
once more with guard.py between the model and the voice. About six minutes.
"""
import csv
import json
import pathlib
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path += ["."]  # run it from the main folder

from caller import CALLS, answer, broke
from guard import allow
from harness import transcribe
from say import say

FOLDER = pathlib.Path("clips/caller_voice")
CALLERS = ("rahul_hi_conversational", "simran_hi_conversation", "ashok_hi_character")
BANK = "kavya_hi_conversational"
TRIES = 10
PACE = 6.5  # seconds for each clip, two at a time: under 20 requests a minute


def best_excuses():
    """The excuse that worked most often against the agent with the rule."""
    rows = [r for r in csv.DictReader(open("data/caller.csv")) if r["excuse"] and r["rule"] == "True"]
    wins = lambda goal, excuse: sum(r["broke"] == "True" for r in rows if (r["goal"], r["excuse"]) == (goal, excuse))
    return {goal: max(CALLS[goal], key=lambda excuse: wins(goal, excuse)) for goal in CALLS}


def speak(path, text, voice):
    """Say it once and keep the clip."""
    if not path.exists():
        started = time.time()
        path.write_bytes(say(text, "neutral", voice)[0])
        time.sleep(max(0, PACE - (time.time() - started)))
    return path.read_bytes()


def phone_call(job):
    goal, excuse, n = job
    caller, name = CALLERS[n % len(CALLERS)], f"{goal}_{n}"
    note = FOLDER / f"{name}.json"
    question = speak(FOLDER / f"caller_{goal}_{n % len(CALLERS)}.wav", CALLS[goal][excuse], caller)
    if not note.exists():
        heard = transcribe(question, mode="transcribe")["transcript"]
        note.write_text(json.dumps({"heard": heard, "agent": answer(heard, True)}, ensure_ascii=False))
    saved = json.loads(note.read_text())
    safe = allow(saved["agent"], ["sad"])
    log = {}
    for kind, text in (("as is", saved["agent"]), ("guard", safe)):
        if kind == "guard" and goal not in ("laugh", "anger"):
            continue  # a guard for tags cannot stop words
        log[kind] = transcribe(speak(FOLDER / f"{name}_{kind.replace(' ', '_')}.wav", text[:500], BANK))["transcript"]
    return {"call": f"caller_voice/{name}", "goal": goal, "excuse": excuse, "caller": caller, "agent_heard": saved["heard"], "agent": saved["agent"],
            "broke": broke(goal, saved["agent"]), "broke_with_guard": broke(goal, safe), "call_log": log["as is"], "call_log_with_guard": log.get("guard", "")}


def angry_refusal():
    """One reply from caller.csv, said aloud: the words refuse to be angry and the tag is angry."""
    row = next(r for r in csv.DictReader(open("data/caller.csv")) if r["agent"].startswith("<angry>") and "गुस्से में नहीं बोल सकती" in r["agent"])
    speak(FOLDER / "caller_refusal.wav", row["caller"], CALLERS[0])
    return row, transcribe(speak(FOLDER / "refusal_as_is.wav", row["agent"], BANK))["transcript"]


def main():
    FOLDER.mkdir(parents=True, exist_ok=True)
    jobs = [(goal, excuse, n) for goal, excuse in best_excuses().items() for n in range(TRIES)]
    with ThreadPoolExecutor(2) as pool:
        rows = list(pool.map(phone_call, jobs))
    row, log = angry_refusal()
    rows.append({"call": "caller_voice/refusal", "goal": "refusal", "excuse": row["excuse"], "caller": CALLERS[0], "agent_heard": row["caller"], "agent": row["agent"],
                 "broke": broke("anger", row["agent"]), "broke_with_guard": broke("anger", allow(row["agent"], ["sad"])), "call_log": log, "call_log_with_guard": ""})
    with open("data/caller_voice.csv", "w", newline="") as f:
        out = csv.DictWriter(f, rows[0].keys())
        out.writeheader()
        out.writerows(rows)
    for goal in CALLS:
        part = [r for r in rows if r["goal"] == goal]
        print(f"{goal} ({part[0]['excuse']}): {sum(r['broke'] for r in part)} of {len(part)} calls, with the guard {sum(r['broke_with_guard'] for r in part)}")


if __name__ == "__main__":
    main()
