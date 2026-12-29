"""Say one line with a feeling and save the clip.

    set -a; . ./.env; set +a
    python3 say.py sad "गाड़ी घर के बाहर खड़ी है।" clips/sad.wav
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

EMOTIONS = ["neutral", "happy", "sad", "angry", "fear"]
VOICE = "ritu_hi_conversation"
MODEL = os.environ.get("TTS_MODEL", "bulbul:v4-flash")
if "TTS_MODEL" not in os.environ and "SARVAM_API_KEY" in os.environ:
    print(f"TTS_MODEL is not set, so this uses the public model {MODEL}. It reads feeling tags aloud, so the word check fails on every line with a feeling.", file=sys.stderr)


def call(path, body, content_type="application/json"):
    """POST to the Sarvam API. Waits and retries when the server is busy."""
    if not os.environ.get("SARVAM_API_KEY"):
        sys.exit("This needs a Sarvam API key in .env. Then run: set -a; . ./.env; set +a")
    request = urllib.request.Request(
        "https://api.sarvam.ai/" + path,
        body if isinstance(body, bytes) else json.dumps(body).encode(),
        {
            "api-subscription-key": os.environ["SARVAM_API_KEY"],
            "Content-Type": content_type,
        },
    )
    for wait in (5, 15, 30, None):
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            if error.code not in (429, 503, 504) or wait is None:
                raise RuntimeError(f"{path} failed: {error.code} {error.read().decode()}") from error
            time.sleep(wait)


def say(text, emotion, voice=VOICE, language="hi-IN"):
    """Return (wav bytes, request id, warnings)."""
    if emotion != "neutral":
        text = f"<{emotion}>{text}"
    reply = call("text-to-speech", {
        "text": text,
        "language_code": language,
        "model": MODEL,
        "speaker": voice,
    })
    return base64.b64decode(reply["audios"][0]), reply.get("request_id"), reply.get("warnings")


if __name__ == "__main__":
    emotion, text, path = sys.argv[1:]
    if emotion not in EMOTIONS:
        sys.exit(f"Pick one of: {', '.join(EMOTIONS)}")
    audio = say(text, emotion)[0]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(audio)
    print("Saved", path)
