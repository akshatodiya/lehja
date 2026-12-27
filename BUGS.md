# What we found in the voice

Sarvam's latest TTS model, 25 to 27 December 2026. One listener, so treat the listening counts as a pilot. Every clip name matches a row in the CSV files.

## 1. Emotions often sound neutral

- **Asked:** a plain line with one emotion tag, such as `<angry>Meeting पाँच बजे शुरू होगी।`
- **Expected:** a listener hears that emotion.
- **Got:** in blind listening the asked emotion was heard in 11 of 20 happy clips, 7 of 19 angry, 5 of 11 fear and 3 of 13 sad. Most of the rest sounded neutral.
- **Files:** `answers.csv`, `answers_scenes.csv`. Two Hindi voices, Hindi and English.

## 2. In one voice, angry and happy sound almost the same

- **Voice:** `ritu_hi_conversation`.
- **Got:** compared with neutral, angry is 1.8 semitones higher and happy 1.5. Both sound sharper, by 3.1 and 2.8 dB on the alpha ratio. Neither is louder. Our listener often noted angry clips as "loud" but not angry.
- **Not every voice:** in `simran_enhi_companion` angry is clearly apart from happy: 4.1 against 2.3 semitones, 4.4 against 1.8 dB.
- **Files:** `sharpness.csv`, 30 clips of each in the first voice, 10 in the second.
- **Idea:** say in the docs which voices do angry well.

## 3. Happy adds a breath or laugh nobody asked for

- **Asked:** `<happy>` with no sound tag.
- **Got:** 6 of 30 happy clips have 0.29 to 0.53 s of extra sound after the last word, 0 of 120 in the other emotions. Heard and confirmed, with the listener knowing these clips were flagged. It can feel cut off from the line.
- **Clips:** 01_happy_3, 04_happy_2, 04_happy_3, 05_happy_1, 05_happy_2, 07_happy_3 in `results.csv`.
- **Idea:** add the sound only when a sound tag asks for it, or say in the docs that happy may add one.

## 4. One harmless line always brings a quality warning

- **Asked:** `मेरा office तीसरे floor पर है।` in five emotions, three takes each.
- **Got:** 15 of 15 replies warn that some audio could not be quality-checked. 0 of 135 for the other nine lines. Speech to text still matched every word.
- **Idea:** say which part could not be checked, and why.

## Early signs, too few clips to call

- **Long text:** with one tag before six lines, all 9 single lines we heard (happy, sad, angry) sounded neutral, even the first.
- **Changing emotion inside a clip:** a change to happy was heard 2 of 2 times, to angry or sad 0 of 4.
- **Words against voice:** when the words and the tag disagreed, 4 of 8 clips sounded neutral.

## What works well

- **Words:** speech to text matched all 150 lines in the main run.
- **Same person:** the voice keeps its identity. In a blind pair test, 10 of 10 emotional clips sounded like the same person (one after a second listen), and 4 of 4 other voices were caught.
