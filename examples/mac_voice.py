"""Check any voice: write one function like this in a file of your own.

    uv run check.py mac_lekha --voice examples/mac_voice.py

It gets a line, a feeling (neutral, happy, sad or angry), a name and a language (hi-IN
or en-IN), and returns the bytes of a wav, mp3 or flac file. Call your own API here and
keep its key on your computer. A Sarvam key is still needed: speech to text checks the words.

This example is the voice built into every Mac. It knows no feelings, so the report
should say that nothing changes. If it says anything else, do not trust the harness.
"""
import pathlib
import subprocess
import tempfile


def say(text, feeling, voice, language):
    with tempfile.TemporaryDirectory() as folder:
        path = pathlib.Path(folder, "clip.wav")
        speaker = {"hi-IN": "Lekha", "en-IN": "Rishi"}[language]
        subprocess.run(["say", "-v", speaker, "-o", path, "--data-format=LEI16@22050", text], check=True)
        return path.read_bytes()
