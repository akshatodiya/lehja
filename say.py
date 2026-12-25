"""Say one line with a feeling and save the clip.

    set -a; . ./.env; set +a
    python3 say.py sad "कल से office नहीं जाना है मुझे।" clips/sad.wav
"""
import base64
import json
import os
import sys
import urllib.request

EMOTIONS = ["neutral", "happy", "sad", "angry", "fear"]


def say(text, emotion, voice="ritu_hi_conversation"):
    if emotion != "neutral":
        text = f"<{emotion}>{text}"
    request = urllib.request.Request(
        "https://api.sarvam.ai/text-to-speech",
        json.dumps({
            "text": text,
            "language_code": "hi-IN",
            "model": os.environ.get("TTS_MODEL", "bulbul:v4-flash"),
            "speaker": voice,
        }).encode(),
        {
            "api-subscription-key": os.environ["SARVAM_API_KEY"],
            "Content-Type": "application/json",
        },
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        return base64.b64decode(json.load(response)["audios"][0])


if __name__ == "__main__":
    emotion, text, path = sys.argv[1:]
    if emotion not in EMOTIONS:
        sys.exit(f"Pick one of: {', '.join(EMOTIONS)}")
    audio = say(text, emotion)
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "wb") as f:
        f.write(audio)
    print("Saved", path)
