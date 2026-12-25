# Lehja

Lehja means tone of voice: not what you say, but how you say it. This project checks if an AI voice can get that right.

We take Sarvam's latest TTS model, give it everyday Hinglish lines, and check how well it carries emotion. Scripts do the first check, people have the final say, and we share what works and what doesn't.

Built for the Sarvam Year-End Hackathon, Beta Testers track.

## Run it

You need Python 3.11+, [uv](https://docs.astral.sh/uv/) and a [Sarvam API key](https://indus.sarvam.ai/key-management).

```
echo "SARVAM_API_KEY=your_key" > .env
set -a; . ./.env; set +a
uv run harness.py --lines 3 --takes 3
```

It says each line in `lines.txt` in five emotions, three times each, and writes `results.csv`. For every clip it checks:

- **Words:** Sarvam speech to text writes the clip back as text, and we count the words that differ.
- **Extra sound:** anything after the last word, such as a laugh nobody asked for.
- **Change from neutral:** pitch, loudness and speed against the neutral clips of the same line.

A flag only means "listen to this one". It does not say what a clip feels like. People decide that.

## Status

Day 1. The harness works on a first set of clips. The listening test comes next.
