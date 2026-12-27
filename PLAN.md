# Rules we wrote before looking

Written on 27 December 2026, while the clips were still being made. Nobody had measured, judged or heard them. Any later change is listed at the end.

## 1. Do angry and happy come apart in some voices?

The idea came from two voices, so those two do not count as proof. The test uses eight new voice settings in `voices.py`: five neutral lines, two takes each, so 10 angry and 10 happy clips per voice.

- **Measures:** pitch and sharpness against the same voice's neutral, from `sharpness.py`. No others.
- **Gap:** the distance between the angry and happy averages, each measure divided by its spread inside the two emotions.
- **Test:** swap the angry and happy labels inside each line in all 7,776 ways and count how often the gap is as large. Holm's correction for eight voices.
- **Result:** a voice keeps them apart if the corrected p is below 0.05. If not, we say "we could not tell", not "they are the same".

## 2. Does that gap reach the ear?

- **Clips:** the voice with the widest gap and the voice with the smallest. All 10 angry and 10 happy clips from each, 40 in all, in random order.
- **Blind:** the listener is not told the voice, the emotion or which voice had the wider gap. The usual six answers.
- **Guess, made now:** the asked emotion is heard more often in the voice with the wide gap.
- **Result:** we give the counts for both voices, whichever way it goes. One listener and two voices cannot prove a rule.

## 3. Does our listener agree with themselves?

- **When:** 28 December, at least a day after most of the first answers.
- **Clips:** 25 of the 74 whole clips heard blind before, five for each asked emotion, picked at random with a fixed seed.
- **Result:** the share with the same answer, and Cohen's kappa. In CREMA-D, raters repeated their own answer about 70% of the time.
- **If it is low,** we say so next to every listening number.

## 4. Is the feeling missing, or only weak?

Added on 27 December after parts 1 and 2, before anyone heard a pair. Naming a feeling in one clip is hard. Telling two clips apart is easier.

- **Clips:** 24 pairs, three from each of the eight voices: angry against neutral, angry against happy, sad against neutral. Same line and voice in both, random order.
- **Question:** which one sounds more angry, or more sad? Guessing gives half right. "Not sure" counts as wrong.
- **Guess, made now:** more than half right for angry against neutral, about half for angry against happy.
- **Result:** counts for each kind, and an exact binomial test on all 24. If pairs are easy and single clips are not, the feeling is there but too weak to name.

## 5. Does knowing the normal voice help?

Added on 27 December after part 4, before anyone heard these clips. Angry is up to 8 semitones higher than neutral, so "too weak" does not explain part 2. Maybe the listener cannot tell an angry person from a person with a high voice.

- **Clips:** 48 from the six voices not yet heard alone: angry, happy, sad and neutral. None was in part 4.
- **First half:** 24 clips, each alone. **Second half:** 24 other clips, each after a neutral clip of the same voice saying a different line. The halves are not mixed, because a neutral clip would give the voice away.
- **Question:** the usual six answers, for the last clip only.
- **Guess, made now:** the asked feeling is heard more often in the second half.
- **Result:** counts out of 18 emotional clips in each half, compared voice by voice and feeling by feeling with an exact McNemar test, and how often neutral is called emotional. The order is fixed, so practice or tiredness could also play a part.

## 6. Is our listener too strict?

Added on 27 December after an outside review and before the listener heard any of these clips. Maybe our listener calls almost everything neutral, whoever is speaking.

- **Clips:** 25 actor clips from CREMA-D where at least 60% of the crowd heard the asked feeling: 10 angry, 8 neutral, 4 happy, 3 sad. Random order. The main question is anger. We had few happy and sad clips that a crowd agreed on.
- **Question:** the same six answers, one clip at a time.
- **Rule, set now:** if our listener names anger in 7 or more of the 10, the 2 of 20 in part 2 is not just a strict listener. With 4 or fewer, it probably is, and the page will say so. In between, we cannot tell.
- **Limits:** these are American actors speaking English, so language and acting style differ too.

## What came out

- **Part 1:** 7 of 8 voices keep angry and happy apart. `ashok_hi_character`: we could not tell. Numbers in `voice_gap.csv`.
- **Part 2: our guess was wrong.** The asked emotion was heard in 3 of 20 clips from the wide-gap voice (`kavya_hi_conversational`) and 5 of 20 from the small-gap one (`ashok_hi_character`). 31 of 40 sounded neutral.
- **Part 3:** on 28 December.
- **Part 4:** right 21 of 24 times, 7 of 8 for each kind, exact two-sided p = 0.0003. We guessed right for angry against neutral, and wrong for angry against happy, which was far better than half. One answer was "second" when typed, and the listener called it "not sure" before seeing any result. We count it as wrong. Our reading of it, "too weak to name", was itself wrong: the change is large when measured. Part 5 follows from that.
- **Part 5:** the asked feeling was heard in 4 of 18 clips alone and 9 of 18 after the normal voice, as we guessed. Anger went from 2 of 6 to 5 of 6. In five voice and feeling pairs only the second half was right, in none only the first: exact p = 0.06, so this is a strong hint and not proof. All 12 neutral clips were called neutral. One clip was typed as happy with the note "little sad". We left it as typed.
- **Part 6:** our listener named anger in 8 of 10 real angry clips, which passes the rule we set (7 or more). Over all 25 clips, 20 matched. So the 2 of 20 in part 2 is not just a strict listener.

## Changes after this was written

27 December, after parts 1 and 2 and before part 3, following an outside review:

- Part 3 uses the 58 plain clips, not all 74. The other 16 have emotional words, which are easy to remember.
- The seed is 28. "Low" means a kappa under 0.4.
