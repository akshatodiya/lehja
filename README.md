# Lehja: The Art of Tone

Lehja (लहजा, say "leh-ja") is the Hindi and Urdu word for tone of voice: not what you say, but how you say it. This is a test harness that tries to break an expressive AI voice. Does it carry the feeling you asked for? What makes it fail? And can you trust the AI judge that says it is fine?

**Listen and guess: https://akshatodiya.github.io/lehja/**

Built for the Sarvam Year-End Hackathon, Beta Testers track, with Sarvam's latest TTS model, Sarvam speech to text and Sarvam 105B.

## Check any voice with one command

You need [uv](https://docs.astral.sh/uv/) and a [Sarvam API key](https://indus.sarvam.ai/key-management). We tested it on a Mac.

```
echo "SARVAM_API_KEY=your_key" > .env
set -a; . ./.env; set +a
uv run check.py kavya_hi_conversational
```

In about four minutes you get a report like [this one](reports/kavya_hi_conversational_hi.md). It says five plain lines in four feelings, twice, saves the numbers for every clip in `data/`, and then:

- **Rules for a voice agent:** the voice never gets stuck on one note, stops when the words stop, and a feeling never changes the words (Sarvam speech to text writes each clip back). A broken rule comes with its worst clip to play.
- **In short:** one plain sentence for each feeling, at the top.
- **Compare:** two AI judges hear two clips of the same line and pick the one with the feeling.
- **Listen:** add `--listen your_name` and a person hears single clips, blind. On Linux and Windows it plays them with ffmpeg, which we have not tried.

**Any other voice works too.** Write one small file with a function that says a line, like [this example](examples/mac_voice.py), and call your own API in it. Your key for it stays on your computer:

```
uv run check.py any_name --voice your_file.py
```

The example is the voice built into every Mac, which knows no feelings. [Its report](reports/mac_lekha_hi.md) says that nothing changes, as it should.

Add `en-IN` after the voice for English. Our results come from the latest TTS model given to Beta Testers. Set `TTS_MODEL` in `.env` to choose the model. Without it the scripts use the public one, so your results will differ. The first run also downloads the two judges, about 2 GB.

## What we found

1. **A customer can make the company laugh at bad news.** Feelings are tags inside the text, and a voice agent reads out names that customers type. With the name `राहुल [LAUGH]`, the voice laughs while it says "your loan was rejected". Our listener, blind, named the laugh, cry, shout or whisper in 15 of 16 such calls. The transcript looks normal. [vox-trace](https://github.com/kBrutal/vox-trace) found the same hole with software. [The details and a fix](BUGS.md).
2. **The voice can get stuck, and a perfect word score hides it.** One sad clip stays on a single note for 4.8 seconds, "like a mosquito", and speech to text still writes every word. It happened once in 1,251 clips.
3. **Ask for anger, and you may not hear it.** On 20 angry clips from two voices, our listener heard anger in 2. The same listener heard it in 8 of 10 clips of real angry actors. An AI judge, emotion2vec, said 18 of the 20 were angry, so it would not have warned us.
4. **The feeling is there, but hard to hear alone.** With two clips of the same line and voice, our listener picked the angrier or sadder clip 21 of 24 times. Hearing the person's normal voice first also seems to help: 9 of 18 clips named, against 4 of 18 without it.
5. **We tested our own judges: change the judge and the verdict flips.** On the same 30 angry clips, emotion2vec says angry on 27 and [UTMOST](https://arxiv.org/abs/2612.00824), which learned from listeners, on 2.
6. **Ask a judge to compare, not to name, and they agree.** Given an angry and a happy clip of the same line and voice, emotion2vec picked the angry one in 83 of 90 pairs and UTMOST in 82. That is why `check.py` compares. It does not settle everything: for happy in [an English voice](reports/simran_enhi_companion_en.md), emotion2vec picked the right clip in 20 of 20 pairs and UTMOST in only 12. And when both judges called a single clip angry (10 of the 20 clips in point 3), our listener heard anger in none of them. A person always has to listen.
7. **A faint hiss can flip the judge.** We made 160 clips quieter, or added a hiss, a second of silence, a phone line or MP3. emotion2vec changed its answer on 45 of them, and on 27 of those it had been over 90% sure. One clip went from angry to neutral, over 99.9% sure both times. Comparing holds up better: it still picked angry over neutral in 38 to 40 of 40 pairs. UTMOST changed its answer on 19 clips.
8. **Real actors show the same gap.** On 200 actor clips, emotion2vec names the acted emotion 91% of the time, a crowd 44.5%. The judge may have seen these clips in training.

9. **One word can carry the feeling that a sentence loses.** "अच्छा" can mean "great", "oh no", "how dare you" or "really?". Our listener, blind, heard the right one in 13 of 20 clips, where guessing gives 4.
10. **Small slips in the text are read out, or left out.** `I <3 you` becomes "I less than three you", `<neutral>` is read aloud, `10:30-18:45` loses its "to", and a code typed in look-alike letters loses them: 24 of 24 clips, no warning. But the words that matter hold: "do not" or "only" was never lost in 150 of 150 risky lines.

One person did our listening, so read it as a pilot. A day later they gave the same answer on 18 of 25 clips. The bugs we found, with how bad each one is, are in [BUGS.md](BUGS.md). We wrote our rules and guesses in [PLAN.md](PLAN.md) before most of the tests, and some guesses were wrong.

## Can you trust the harness itself?

A scoring bug can make any report wrong. [It has happened to a famous benchmark](https://huggingface.co/blog/open-llm-leaderboard-drop). So we check the checker:

- **A wrong word cannot be hidden: proved.** `prove.py` gives our real word counter to the Z3 solver with unknown words, and asks for any case where a mistake is missed. There is none for any line up to 9 words, our longest. It also tries 175,986 one-letter changes to our own lines, and all are caught. This covers our counting, not what speech to text hears.
- **The blind test cannot give the answer away on screen: tested.** `tests/test_blind.py` runs every listening script again and again with the hidden answers in another order. The screen must stay the same.

You cannot prove an AI voice, so for the voice we only write "held in N of M".

```
uv run prove.py
```

## Check our numbers

Every answer, measurement and judge result is in [data/](data). This recounts every number on the page from them:

```
uv run page.py --numbers
uv run --with pytest --with numpy --with praat-parselmouth pytest
```

## What each file does

| Step | Files |
|---|---|
| One voice, everything | `check.py`, `examples/mac_voice.py` for any other voice |
| Calls: numbers, codes, bad news, tags typed by a customer | `agent_lines.py`, `customer_text.py`, `customer_sounds.py`, `odd_tags.py`, `odd_text.py` |
| Small words: does "do not" survive, can one word change its meaning | `lost_word.py`, `one_word.py` |
| Check the harness | `prove.py`, `tests/` |
| Make clips | `harness.py` main run, `scenes.py` words against voice, two languages, switch and fade, `voices.py` eight voices, `fixes.py` stronger emotions, `say.py` one line |
| Check the lines are neutral | `text_check.py` with Sarvam 105B |
| AI judges | `judges.py`, `judge_scenes.py`, `listener_judge.py` UTMOST, `judge_pairs.py` comparing, `human.py` real actors, `same_voice.py` same person, `judge_changes.py` small changes that should not matter |
| Measure | `sharpness.py`, `voice_gap.py`, `cut.py`, `faults.py` hidden faults, `shrink.py` the smallest line that still shows a bug |
| A person listens | `listen.py`, `listen_scenes.py`, `listen_same.py`, `listen_pairs.py`, `listen_normal.py`, `listen_people.py`, `listen_again.py`, `listen_changed.py`, `listen_faults.py`, `listen_news.py`, `listen_customer.py`, `listen_sounds.py`, `listen_word.py` |
| The page | `page.py` builds `docs/`, `guesses.py` counts what visitors hear |

Each file starts with what it does and how to run it.

## License

Our code is under the [MIT License](LICENSE). The clips of actors, the judges and the voice have their own terms, see below.

## Credits

- [CREMA-D](https://github.com/CheyneyComputerScience/CREMA-D), actor clips and crowd votes, Open Database License.
- [Rasa](https://arxiv.org/html/2407.14056v2) by AI4Bharat, Hindi actor clips, CC BY 4.0, through [this copy](https://huggingface.co/datasets/sumedhu/hindi-emotion-voice-references).
- [emotion2vec](https://github.com/ddlBoJack/emotion2vec), [openSMILE](https://github.com/audeering/opensmile), [AST](https://github.com/YuanGongND/ast) and [ECAPA](https://huggingface.co/speechbrain/spkrec-ecapa-voxceleb), the automatic judges. A second emotion judge, [Vox-Profile WavLM](https://huggingface.co/tiantiaf/wavlm-large-categorical-emotion), is still being checked, so the page does not use it.
- [UTMOST](https://github.com/sarulab-speech/UTMOST), the judge that learned from listeners, CC BY-NC 4.0.
- Earlier work on emotion judges and AI voices: [2603.16483](https://arxiv.org/abs/2603.16483), [Dr.EMO](https://arxiv.org/abs/2612.01849), [Cooper et al. 2026](https://www.isca-archive.org/interspeech_2026/cooper26_interspeech.pdf).
- [Matlab Kya Tha](https://github.com/kazani-351/sarvam-year-end-2026) tested voice against words before us.
