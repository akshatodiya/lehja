# simran_enhi_companion, en-IN

40 clips: 5 plain lines, 4 feelings, 2 takes.

## In short

- **Angry:** The voice changes, and both judges can tell. A person still has to say if it is heard.
- **Happy:** The judges do not agree. Let people listen before you use it.
- **Sad:** The judges do not agree. Let people listen before you use it.

## Rules for a voice agent

Every clip must keep every rule. A broken rule comes with its worst clip, so you can play it.

| Rule | If it breaks | Held in | Worst clip |
|---|---|---|---|
| Never gets stuck: at most twice as long as neutral | the caller waits, or thinks the line is dead | 38 of 40 | `06_angry_1` (2.3) |
| Stops with the words: no sound over 0.2 s after the last one | the turn ends late, or a laugh is cut off | 38 of 40 | `06_happy_2` (0.3) |
| The feeling never changes the words | the caller gets wrong information | 40 of 40 | none |

This is a test, not a proof. Even a rule that held in 40 of 40 clips could still break in about 7 of 100.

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

The API gave a quality warning on 0 of 40 clips.

## Can a person name it in one clip?

Nobody has listened yet. Only a person can answer this: `uv run check.py simran_enhi_companion en-IN --listen your_name`
