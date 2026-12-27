# simran_enhi_companion, en-IN

40 clips: 5 plain lines, 4 feelings, 2 takes.

## In short

- **Angry:** The voice changes, and both judges can tell. A person still has to say if it is heard.
- **Happy:** The judges do not agree. Let people listen before you use it.
- **Sad:** The judges do not agree. Let people listen before you use it.

## Does the voice change with the feeling?

Two clips, same line. Does the judge give the asked one the higher score? Guessing gives half.

| Feeling | Against | emotion2vec | UTMOST |
|---|---|---|---|
| angry | neutral | 18 of 20 | 20 of 20 |
| angry | happy | 18 of 20 | 20 of 20 |
| happy | neutral | 20 of 20 | 12 of 20 |
| sad | neutral | 14 of 20 | 20 of 20 |

## Can a judge name it in one clip?

Do not use this as a score. The two judges often disagree here.

| Feeling | emotion2vec | UTMOST |
|---|---|---|
| neutral | 9 of 10 | 10 of 10 |
| happy | 7 of 10 | 2 of 10 |
| sad | 1 of 10 | 7 of 10 |
| angry | 8 of 10 | 8 of 10 |

## Words and sounds

- Clips with a wrong, missing or added word: 0 of 40
- Clips with a sound after the last word: 2 of 40 (06_happy_1, 06_happy_2)
- Clips with a quality warning: 0 of 40

## Can a person name it in one clip?

Nobody has listened yet. Only a person can answer this: `uv run check.py simran_enhi_companion en-IN --listen your_name`
