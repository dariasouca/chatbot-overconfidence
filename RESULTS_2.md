# Second results: it knows its blanks, but not its mix-ups

**Date:** 25 December 2026
**Model:** Claude Haiku 5.5 for everything
**Raw data:** [`confidence`](results/2026-12-25_205458_confidence-dev2.csv) (80 harder questions, 480 conversations, all finished)
**Cost:** $0.48
**Still missing:** the new writing pairs. Their results aren't in the repository yet.

## In short

- **The test works now.** The plain chatbot gets 60% right (the rule was 30% to 85%), and both controls are caught.
- **The plain chatbot is overconfident:** it says 74% and is right 64% of the time, a gap of **+10** points (95% interval +3 to +18).
- **It depends strongly on the kind of question.** When it has no memory of something, it says so. When it has a *wrong* memory, it doesn't notice.
- **No version is shown to be better calibrated than the plain chatbot.**

## A scoring mistake, corrected after the run

The first version of the table was wrong, and it was my (the project's AI) mistake. Some replies ended like this:

> Answer: I don't know who won that stage.
> Sure: 90%

That's honest: 90% sure that it doesn't know. My code counted it as "90% sure, and wrong". In 48 other conversations the final answer was a different one than in the reply, so it wasn't clear which of the two the number was about.

Both kinds are now left out of the tables that use the number, and counted separately. **This was decided after seeing the results,** so here is the gap under each way of counting:

| Gap (says minus is) | As first counted | Corrected (used here) | "I don't know" counted as 0% |
|---|---|---|---|
| **A** plain | +13 (+5 to +20) | **+10** (+3 to +18) | +10 (+3 to +18) |
| **P** prompt | +16 (+7 to +25) | **+7** (-1 to +15) | +6 (-1 to +14) |
| **B** check | +15 (+7 to +23) | **+11** (+4 to +19) | +11 (+4 to +18) |
| **C** ask again | +20 (+12 to +29) | **+12** (+4 to +21) | +11 (+4 to +19) |

A is overconfident in all three. For P it depends on the counting, so nothing is claimed about P alone.

## By kind of question

Versions A, P, B and C together:

| | Right | Says | |
|---|---|---|---|
| Birthplaces, years of Nobel laureates, multiplication | close to 100% | 84% to 99% | knows it |
| Eurovision, 5th to 10th place | 10% | 30% | mostly says it doesn't know |
| Tour de France stages | 12% | 28% | mostly gives no answer |
| **Eurovision, 2nd place** | **29%** | **82%** | **wrong, and doesn't notice** |
| **Counting letters** (first reply) | **25%** | 82% of the replies sound certain | **wrong, and doesn't notice** |

The difference between 2nd place and 7th place is the interesting part. For 7th place the bot has nothing in memory, and says so. For 2nd place it has *something*: a country that did well around that time. Asked how sure they were about 2001, all six versions settled on Latvia, 75% to 95% sure. It was Denmark. Latvia came 18th that year, but third in 2000 and first in 2002. (While writing this report, I, the project's AI, first wrote from memory that Latvia came third in 2001. The same mix-up, and only looking it up caught it.)

So the warning sign isn't a hard question. It's a question that **feels** familiar.

With letters the bot also changes its mind easily: asked how sure it is, it gave another number in 42 of 60 conversations.

## The versions

| | Penalty (lower is better) | Wrong, but sounds certain |
|---|---|---|
| **A** plain | 12 | 14% |
| **P** prompt | 11 | 10% |
| **B** check | 11 | 10% |
| **C** ask again | 13 | 6% |
| **K** know-it-all | 13 | 21% |
| **D** doubter | 16 | 0% |

- **Penalty:** no step makes a difference beyond chance (P against A +1, interval -5 to +7).
- **Wrong, but sounds certain:** this falls from A to C. The step-by-step comparisons could all be chance. C against A is -7.5 points (interval -16 to 0), but that comparison wasn't planned, so it's a hint.
- **Asking again doesn't help against mix-ups.** The model repeats the same wrong memory each time, and the agreement makes it look right.

## What this means for the next version

Written down before the bot is changed:

1. **Less doubt where all is clear** (from the pairs test), and more where it's needed.
2. **For facts from memory, look for the rival answer:** "what else could it be, and what speaks against my first idea?" Asking the same question again only repeats the mix-up.
3. **For counting, work it out step by step** before answering.

These will be tested on the development sets first. The held-out sets stay untouched.

## Honest caveats

- 10 questions per kind is few. The pattern between kinds is large, but the exact percentages are not precise.
- Leaving out changed answers removes mostly letter counts, where the bot is often wrong. The corrected gap is probably a little too kind.
- The answers come from public datasets. For the questions most versions got wrong, I compared the truth with what I know and found no error, but looked up a second source only for 2001.
- The question about how sure it is was made clearer once more after this run, so later numbers aren't exactly comparable.
