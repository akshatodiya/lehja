# Lehja: The Art of Tone

Lehja (लहजा, say "leh-ja") is the Hindi and Urdu word for tone of voice: not what you say, but how you say it. This project checks if an AI voice can get that right, and if AI judges can hear it.

We take Sarvam's latest TTS model, give it everyday Hinglish lines, and check how well it carries emotion. Scripts do the first check, people have the final say, and we share what works and what doesn't.

**Listen and guess: https://akshatodiya.github.io/lehja/**

Built for the Sarvam Year-End Hackathon, Beta Testers track.

## Run it

You need Python 3.11+, [uv](https://docs.astral.sh/uv/) and a [Sarvam API key](https://indus.sarvam.ai/key-management).

```
echo "SARVAM_API_KEY=your_key" > .env
set -a; . ./.env; set +a
uv run harness.py --lines 3 --takes 3
```

Our results come from the latest TTS model given to Beta Testers. Set `TTS_MODEL` in `.env` to choose the model. Without it the scripts use the public one, so your results will differ.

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

## Harder tests

```
uv run human.py            # try the emotion judge on real actors with crowd votes
uv run same_voice.py       # is it still the same person in every emotion?
python3 scenes.py          # words against voice, Hindi against English, switch, fade
uv run judge_scenes.py
uv run cut.py              # cut switch and fade clips into single lines
python3 voices.py          # eight Hindi voices
uv run sharpness.py        # pitch and sharpness against neutral
uv run voice_gap.py        # do angry and happy come apart?
uv run listener_judge.py   # ask a judge that learned from 262 listeners
uv run judge_pairs.py      # let the judges compare two clips
python3 listen_same.py your_name
python3 listen_pairs.py your_name
python3 listen_normal.py your_name
python3 listen_people.py your_name
python3 fixes.py           # ways to make a weak emotion stronger
python3 listen_scenes.py your_name scenes   # or pieces, fixes, voices
```

`uv run page.py` builds the page in `docs/` from these results.

## Check our numbers

All answers, measurements and judge results are in the CSV files here. `uv run page.py --numbers` recounts every number on the page from them. The bugs we found are in [BUGS.md](BUGS.md).

```
uv run --with pytest --with numpy --with praat-parselmouth pytest
```

checks the word counting and the listening rounds.

## Status

Day 3. The page is live. What we have so far:

1. **The AI judge hears anger that a person does not.** On 20 angry clips from two voices, emotion2vec heard anger in 18, our listener in 2. The same listener heard it in 8 of 10 clips of real angry actors.
2. **The feeling is hard to name alone, and easy to hear side by side.** With two clips of the same line and voice, our listener picked the angrier or sadder clip 21 of 24 times. Hearing the person's normal voice first also seems to help: 9 of 18 clips named, against 4 of 18 without it.
3. **Change the judge and the verdict flips.** On the same 30 angry clips, emotion2vec says angry on 27 and [UTMOST](https://arxiv.org/abs/2612.00824), which learned from listeners, on 2.
4. **Ask a judge to compare, not to name, and they agree.** Given an angry and a happy clip of the same line and voice, emotion2vec picked the angry one in 83 of 90 pairs and UTMOST in 82.
5. **Real actors show the same gap.** On 200 actor clips, emotion2vec names the acted emotion 91% of the time, a crowd 44.5%. The judge may have seen these clips in training.
6. **A wider gap on paper did not help the ear.** We wrote our guesses in [PLAN.md](PLAN.md) first, and two of them were wrong.

One person did our listening, so read it as a pilot.

## Credits

- [CREMA-D](https://github.com/CheyneyComputerScience/CREMA-D), actor clips and crowd votes, Open Database License.
- [Rasa](https://arxiv.org/html/2407.14056v2) by AI4Bharat, Hindi actor clips, CC BY 4.0, through [this copy](https://huggingface.co/datasets/sumedhu/hindi-emotion-voice-references).
- [emotion2vec](https://github.com/ddlBoJack/emotion2vec), [openSMILE](https://github.com/audeering/opensmile), [AST](https://github.com/YuanGongND/ast) and [ECAPA](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb), the automatic judges. A second emotion judge, [Vox-Profile WavLM](https://huggingface.co/tiantiaf/wavlm-large-categorical-emotion), is still being checked, so the page does not use it.
- [UTMOST](https://github.com/sarulab-speech/UTMOST), the judge that learned from listeners, CC BY-NC 4.0.
- Earlier work on emotion judges and AI voices: [2603.16483](https://arxiv.org/abs/2603.16483), [Dr.EMO](https://arxiv.org/abs/2612.01849), [Cooper et al. 2026](https://www.isca-archive.org/interspeech_2026/cooper26_interspeech.pdf).
- [Matlab Kya Tha](https://github.com/kazani-351/sarvam-year-end-2026) tested voice against words before us.
