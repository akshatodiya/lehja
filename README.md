# Lehja: The Art of Tone

Lehja (लहजा, say "leh-ja") is the Hindi and Urdu word for tone of voice: not what you say, but how you say it. This project checks if an AI voice can get that right, and if AI judges can hear it.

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

## Check the lines

```
python3 text_check.py
```

Sarvam 105B reads each line as plain text, five times, and says which feeling the words suggest. A line is fair only if it reads as neutral, because then any feeling must come from the voice. Four emotional lines are mixed in to show it does not call everything neutral. All 10 of our lines read as neutral every time, and all four emotional lines were caught.

## Listen

```
python3 listen.py your_name 16
```

A blind test: it plays clips without saying which emotion was asked for, and you type what you hear. This is the part that decides.

## Automatic judges

```
uv run judges.py
```

Tools that guess the emotion from the sound alone. We compare them with people to see which ones can be trusted.

## Status

Day 2. 150 clips made and checked, the lines are checked, and the first listening test is done. Next: more listeners, more judges, and a page where anyone can listen and guess.
