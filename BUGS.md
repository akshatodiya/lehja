# What we found in the voice

Sarvam's latest TTS model, 25 to 28 December 2026. One listener, so treat the listening counts as a pilot. Every clip name matches a row in the CSV files in `data/`.

| Bug | How bad | How often | Until it is fixed |
|---|---|---|---|
| [A customer types `[LAUGH]` in a name](#read-this-first-a-customer-can-make-the-company-laugh) | High | heard in 15 of 16 calls | delete `< > [ ]` from customer text |
| [Emotions often sound neutral](#2-emotions-often-sound-neutral) | High | anger heard in 2 of 20 clips | play clips to a person, do not trust the tag |
| [The voice gets stuck on one note](#1-the-voice-can-get-stuck-and-a-perfect-word-score-hides-it) | Medium | once in 1,251 clips | look for a long held note, try again |
| [Text in `< >` is read aloud](#6-text-in-angle-brackets-is-read-aloud) | Medium | 22 of 22 | send only the tags in the docs |
| [A time range loses its "to"](#7-a-time-range-loses-its-to) | Medium | 6 of 6 | write "से" and "तक" |
| [Look-alike letters disappear from a code](#8-look-alike-letters-disappear-from-a-code) | Medium | 6 of 6 | check which alphabet a code uses |
| [A tag on every word makes 2 seconds last 20](#9-a-tag-on-every-word-makes-2-seconds-last-20) | Low | 6 of 6 | one tag for one sentence |
| [Happy adds a breath or laugh](#4-happy-adds-a-breath-or-laugh-nobody-asked-for) | Low | 6 of 30 | none yet |
| ["तीसरे floor" brings a warning](#5-तीसरे-floor-always-brings-a-quality-warning) | Low | 15 of 15 | write floor in Hindi letters |

**High:** it happens most of the time with normal text, and no warning says so. **Medium:** wrong or strange speech, but rare or only with unusual text. **Low:** small, or easy to avoid.

## Read this first: a customer can make the company laugh

- **Asked:** a call that reads out the customer's name, `{name} जी, आपका loan reject हो गया है।`, with no feeling. The customer typed the name `राहुल [LAUGH]`.
- **Got:** the voice laughs while it rejects the loan. `[CRY]`, `<shout>` and `<whisper>` work the same way.
- **How often:** two lines, two voices. Blind, our listener named the laugh in 4 of 4 clips, the cry in 4 of 4, the shout in 4 of 4 and the whisper in 3 of 4. All 4 clean calls had nothing special.
- **Hidden:** the tag is never read aloud, and speech to text writes the normal sentence (one name was lost in 20 clips). A log of the call looks fine.
- **Also found by:** [vox-trace](https://github.com/kBrutal/vox-trace), another entry, which measured it with software in 44 of 58 tries. We found it on our own, and what we add is a person who heard it blind.
- **`<angry>` is weaker:** both judges heard more anger in 24 of 24 pairs, but our listener in 7 of 12, with five "not sure".
- **A list of the exact tags is not enough:** `<angrry>` and `[LAUGHH]` are corrected to the real tag, with a warning. `< angry >`, `<ANGRY>` and `[laugh]` are not read aloud either, so they seem to count as tags too. See `odd_tags.csv`.
- **Until there is a fix:** delete the four characters `<`, `>`, `[` and `]` from every text a customer can type, before it goes into the line. Do not delete whole brackets with their content: that also removes real words, as in "amount < 500 and balance > 200".
- **Idea:** a setting that turns tags off, or a way to mark part of the text as plain words.
- **Files:** `customer_sounds.csv`, `answers_sounds.csv`, `customer_text.csv`, `answers_customer.csv`.

## 1. The voice can get stuck, and a perfect word score hides it

- **Asked:** `<sad>Meeting पाँच बजे शुरू होगी।`, voice `ashok_hi_character`.
- **Got:** a clip of 10.8 s instead of about 3. After "Meeting" the voice stays on one note for 4.8 s. Our listener: "didn't sound sad, it sounded more like a stuck voice, like a mosquito."
- **Hidden:** speech to text wrote every word correctly, and the reply carried no warning. A test that only counts words calls this clip perfect.
- **How often:** once in 1,251 clips. The next longest hold was 1.1 s. The same request 12 more times did not get stuck again. Real actors never held a note over 0.64 s in 200 clips.
- **Clip:** `02_sad_2` in [this report](reports/ashok_hi_character_hi.md), playable on [the page](https://akshatodiya.github.io/lehja/).
- **Also seen by others:** vox-trace heard a long drone in 4 of 112 very short lines.
- **Idea:** check each clip for a long held note before sending it, and try again. `longest_hold()` in `harness.py` does it in a few lines.

## 2. Emotions often sound neutral

- **Asked:** a plain line with one emotion tag, such as `<angry>Meeting पाँच बजे शुरू होगी।`
- **Expected:** a listener hears that emotion.
- **Got:** in the first blind round on plain lines, the asked emotion was heard in 9 of 16 happy clips, 5 of 15 angry, 5 of 11 fear and 1 of 9 sad. In a second round with two other voices it was 6 of 20 happy and 2 of 20 angry. Most misses sounded neutral, except sad, where only half did.
- **How the clips were picked:** in the first round, 24 of 58 were clips our script had flagged. The second round used every clip of its two voices.
- **Files:** `answers.csv`, `answers_scenes.csv`.

## 3. The feeling is clear only next to another clip

- **Measured:** in 7 of 8 Hindi voices angry is clearly higher and sharper than happy. In `ashok_hi_character`, and in our first voice `ritu_hi_conversation`, the two are close.
- **Heard:** the measured gap did not help. Anger was heard in 2 of 10 clips from the voice with the widest gap (`kavya_hi_conversational`) and 0 of 10 from the one with the smallest.
- **Side by side:** with two clips of the same line and voice, our listener picked the angrier or sadder one 21 of 24 times. So the model does change its voice, and angry is 2 to 8 semitones higher than neutral. Alone, that may pass for a person with a high, sharp voice. After hearing the person's normal voice first, our listener named the feeling in 9 of 18 clips, against 4 of 18 without it.
- **Not a strict listener:** with real actors, the same listener heard anger in 8 of 10 angry clips.
- **Watch out:** the emotion2vec judge called 18 of these 20 clips angry. A test that uses only that judge would miss this. UTMOST, another judge, said angry on only 2 of 30 clips in our first voice. Given two clips to compare, both judges agree with our listener.
- **Idea:** check each emotion with people who hear one clip and do not know the voice. A higher, sharper voice may not be enough to say anger.
- **Files:** `answers_pairs.csv`, `voice_gap.csv`, `sharpness.csv`, `judges_voices.csv`.

## 4. Happy adds a breath or laugh nobody asked for

- **Asked:** `<happy>` with no sound tag.
- **Got:** 6 of 30 happy clips have 0.29 to 0.53 s of extra sound after the last word. No clip in the other emotions (0 of 120) passed our 0.2 s cutoff. Heard and confirmed, with the listener knowing these clips were flagged. It can feel cut off from the line.
- **Clips:** 01_happy_3, 04_happy_2, 04_happy_3, 05_happy_1, 05_happy_2, 07_happy_3 in `results.csv`.
- **Another voice too:** `kavya_hi_conversational` did it in 4 of 10 happy clips and 0 of 30 others. In English, `simran_enhi_companion` did it in 2 of 10 happy clips and 0 of 30 others. `ashok_hi_character` did it in 3 of 10 happy and 2 of 10 sad. Found by the script, not yet heard by a person. See [the reports](reports).
- **Idea:** add the sound only when a sound tag asks for it, or say in the docs that happy may add one.

## 5. "तीसरे floor" always brings a quality warning

- **Asked:** `मेरा office तीसरे floor पर है।` in five emotions, three takes each.
- **Got:** 15 of 15 replies warn that some audio could not be quality-checked. 0 of 135 for the other nine lines. Speech to text still matched every word.
- **Smallest case:** `shrink.py` dropped one word at a time while the warning stayed. Two words are left: `तीसरे floor`.
- **Pattern, two tries each:** `तीसरे floor`, `चौथे floor` and `तीसरे office` warn both times. `दूसरे floor`, `तीसरे फ्लोर`, `तीसरे दिन`, `तीसरी मंज़िल` and `third floor` never do. So it looks like some Hindi number words before an English word in English letters.
- **Way around it:** write the English word in Hindi letters.
- **Idea:** say in the warning which words could not be checked, and why.
- **Files:** `results.csv`, `warnings.csv`.

## 6. Text in angle brackets is read aloud

- **Asked:** `नमस्ते <name> जी, आपका order आ गया है।`, a message where the name was never filled in.
- **Got:** "नमस्ते less than name greater than जी". The same for `<date>`, `<year>` and `<dear>`: four of four. Two replies had the general quality warning, and none named the field.
- **A neutral tag too:** `<neutral>` is not in the docs, but anyone who loops over feelings will write it. It was read aloud in 6 of 6 clips, with no warning.
- **A misspelled tag:** `<angri>` was read aloud in 6 of 6 clips, with only the general quality warning. `<angrry>` is corrected to angry. So some spelling mistakes are saved and others reach the customer.
- **A heart:** `I <3 you so much.` becomes "I less than three you so much" in 6 of 6.
- **Why it matters:** these are common mistakes, and here the customer hears them.
- **Idea:** warn when text in angle brackets is not a known tag, or do not read it. Take `<neutral>` as "no feeling".
- **Files:** `odd_tags.csv`, `odd_text.csv`.

## 7. A time range loses its "to"

- **Asked:** `दुकान 10:30-18:45 खुली है।`
- **Got:** "The shop is open ten thirty, six forty-five", in 6 of 6 clips, with no warning. "से" is missing, and nothing says that 18:45 is in the evening.
- **Careful version:** `दुकान सुबह 10:30 से शाम 6:45 तक खुली है।` was right in 6 of 6.
- **Also found by:** [Bulbul Says](https://github.com/brightyorcerf/sarvam-hackathon), another entry, for ranges like "5-10 ml". They report that Sarvam's older voice reads those right.
- **File:** `odd_text.csv`.

## 8. Look-alike letters disappear from a code

- **Asked:** `आपका code АВС 47 है।`. The three letters are Cyrillic. They look the same as ABC, and can come in when text is copied from somewhere else.
- **Got:** "Your code is 47" in 6 of 6 clips, with no warning. With normal letters, "A B C 47" was right in 6 of 6.
- **Idea:** read them as the letters they look like, or warn that some text was left out.
- **File:** `odd_text.csv`.

## 9. A tag on every word makes 2 seconds last 20

- **Asked:** `<happy>वो <sad>कल <angry>सुबह ...`, nine words with a tag on each.
- **Got:** clips of 18 to 25 s, where the plain line takes 2 to 3. The words are cut apart, with up to 2 s of silence between them. 5 of 6 replies had the general quality warning.
- **Why low:** few people write this. But the words are right, so a test that only checks words would pass it.
- **Idea:** say in the docs how many tags one line can take.
- **File:** `odd_text.csv`.

Speech to text and a script checked 6 to 9, in three voices with two takes each. Our listener did not hear these clips. `odd_text.py` makes them again.

## Early signs, too few clips to call

- **Long text:** with one tag before six lines, all 9 single lines we heard (happy, sad, angry) sounded neutral, even the first.
- **Bad news:** for lines like "your payment failed", the tone fit in 8 of 8 clips with no tag, 7 of 8 with sad and 4 of 8 with happy. So leave bad news without a tag. `answers_news.csv`.
- **Changing emotion inside a clip:** a change to happy was heard 2 of 2 times, to angry or sad 0 of 4.
- **Making weak emotions stronger:** punctuation, another tag or another voice gave the asked feeling in 3 of 18 clips. No fix to recommend.
- **Words against voice:** when the words and the tag disagreed, 4 of 8 clips sounded neutral.

## What works well

- **One word, many meanings:** for "अच्छा" with four feelings and none, our listener, blind, heard the right one in 13 of 20 clips. Guessing gives 4. `answers_word.csv`.
- **Small words that matter:** "do not", "only" or "without" was never lost in 150 of 150 risky lines, such as "do not eat before surgery", said plainly, sad, whispered, shouted, or after a sigh. One voice. `lost_word.csv`.
- **Laugh, cry, shout and whisper:** heard right in 15 of 16 single clips, blind, on plain lines of bad news. Happy, sad and angry were much harder to hear alone. `answers_sounds.csv`.
- **Words:** speech to text matched all 150 lines in the main run.
- **Same person:** the voice keeps its identity. In a blind pair test, 10 of 10 emotional clips sounded like the same person (one after a second listen), and 4 of 4 other voices were caught.
- **Clean sound:** a script searched 1,251 clips for clicks, gaps, cut edges, too much volume and a voice that turns into another person. Our listener heard no fault in the 15 worst ones. `faults.py` and `faults.csv`.
- **Plain numbers on calls:** amounts like ₹2,450, dates, an OTP and phone numbers came back right in 128 of 128 clips, in all four feelings and two voices. Codes were read digit by digit in 48 of 48, without asking for it. A Mac's built-in Hindi voice reads the same OTP as "seven lakh three thousand". Harder formats do break: [another entry](https://github.com/brightyorcerf/sarvam-hackathon) heard "Take 5-10 ml" go wrong. `agent_lines.csv`.
