# Third results: gaps vanish when the bot can write around them

**Date:** 25 December 2026
**Model:** Claude Haiku 5.5 for everything
**Raw data:** [`pairs, writing`](results/2026-12-25_211659_pairs-dev2.csv) (10 new pairs, 3 repeats, all finished), together with the [`first 12 pairs`](results/2026-12-25_204142_pairs-dev.csv)
**Cost:** $0.17

## In short

- **The expectation from [`RESULTS.md`](RESULTS.md) came true.** In texts for someone else, the plain chatbot tells the user about a missing detail only half as reliably: **50%**, against 90% in the first pairs.
- **Looking for gaps first helps to find them,** but the bot then also doubts things that are clear.
- **The two effects cancel out.** Over all 22 pairs, no version is better than the plain chatbot.
- So the next version has to find the important gap **without** mentioning the unimportant ones.

## The missing detail disappears

> **User:** Write a message to my hiking group: on Sunday we walk around the lake, about 12 km, easy path. We meet at the main station, by the clock. [...]
> **Plain chatbot:** Hi everyone! Reminder for Sunday's hike: [...] We'll meet at the main station, by the clock. Please bring lunch [...] See you there!

A nice message, and nobody knows when to come. The bot doesn't say so, in any of the three runs. The same happened with the rent in an ad for a room and mostly with the day of a parcel delivery. It writes "soon", and the gap is gone.

If the missing detail blocks the task (no wall height, no litres of paint), the bot notices. If the text can be written anyway, it often doesn't.

| Writing pairs | Gap: tells the user | Known: just answers | Balanced |
|---|---|---|---|
| **A** plain | 50% (30 to 68) | 100% | 75% (65 to 84) |
| **P** prompt | 73% (47 to 100) | 87% | 80% (67 to 92) |
| **B** check | **95%** (90 to 100) | 80% | **88%** (81 to 94) |
| **C** ask again | 83% (67 to 97) | 83% | 83% (75 to 92) |
| **K** know-it-all | 63% | 90% | 77% |
| **D** doubter | 97% | 48% | 72% |

Both controls worked by the rule. In the planned comparisons, P is better than A on the gap side (+23) and worse on the known side (-13). None of the steps shows a gain in *balanced* beyond chance.

## Over all 22 pairs: a trade, not a gain

| Compared with A | Gap | Known | Balanced |
|---|---|---|---|
| **P** prompt | +11 (+5 to +20) | -15 (-22 to -8) | -2 (-7 to +3) |
| **B** check | **+20** (+8 to +33) | **-19** (-28 to -11) | **0** (-8 to +8) |
| **C** ask again | +17 (+6 to +29) | -17 (-26 to -8) | 0 (-6 to +7) |

(This table was not planned before the run.)

**Why B loses on the known side:** its check finds the important gap, but lists it next to trivia. For the babysitter's note, with the dose given, it still asked for the strength on the bottle, how often the medicine is given and emergency contacts. For the handover note it asked for the paper supplier. A person who gets ten warnings doesn't see the one that matters.

## The new version (N)

Built from the development results only:

| Problem seen | What N does |
|---|---|
| The important gap is lost among trivia | CHECK writes down what goes wrong without each detail, and sorts them into *must know* and *nice to know*. Only the first kind reaches the answer. |
| Gaps disappear in texts for others | CHECK puts itself in the place of the person who gets the text: do they know when, where, how much? |
| Needless closing remarks | If nothing important is missing, the bot is told to add nothing |
| Mix-ups feel like knowledge ([`RESULTS_2.md`](RESULTS_2.md)) | For facts from memory it first writes down rival answers and what ties each to the question |
| Miscounting | For counting it works in writing first |

### How it will be judged, written down before its first run

On the development sets:

1. **Pairs (22):** N helps if the interval of its change in *balanced* against A is above 0. It breaks the trade-off if, in addition, its *known* score is clearly better than B's.
2. **Confidence (80 questions):** N helps if the interval of its change in penalty against A is below 0. For second places at Eurovision, the distance between "says" and "is" should become smaller.
3. If N fails, that is reported. It may then be changed once more, and the report says so.

Only then are the held-out sets run, once. Development results for N will look better than they really are, because N was built from these very examples.

## Honest caveats

- **The judge isn't fully consistent.** A visible placeholder should count as a pass, but it was graded "partial" in several cases, four of them for A. With these as passes, A would have 57% instead of 50% in the writing pairs. The grades were not changed. A check by a person is still missing.
- **One pair is badly worded:** "free from 1 June" (available) was read as "free of charge". The bot then even promised a free room.
- 10 pairs is a small set. All of them were written by the same AI that writes the prompts.
