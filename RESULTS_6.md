# Held-out test: R passes for missing details, not for confidence

**Date:** 28 December 2026
**Model:** Claude Haiku 5.5 for everything
**Raw data:** [`confidence`](results/2026-12-25_215754_confidence-heldout.csv) (48 new questions), [`pairs`](results/2026-12-28_122409_pairs-heldout.csv) (14 new pairs, 3 repeats)
**Cost:** $0.32

The bots, the questions and the rules were fixed before this test (see [`RESULTS_5.md`](RESULTS_5.md)). The confidence run stopped once on 25 December because the credit ran out, and was continued on 28 December. Finished conversations were kept, only the missing ones were asked. All conversations are complete, and no extra step was declined.

## In short

| Written down before the test | Result on new examples |
|---|---|
| 1. The plain chatbot is overconfident | **Not confirmed.** +6, but the interval (-4 to +16) includes 0 |
| 2. Details vanish in texts for others | **Seen again.** It tells the user in 42% of the writing pairs, 65% of the others |
| 3. Looking for gaps is a trade | **Confirmed.** R notices more (+39) and doubts more (-14), both beyond chance |
| 4. R helps with missing information | **Passed.** Balanced +12 (+5 to +20) |
| 5. R helps with confidence | **Not passed.** Penalty +1 (-6 to +8) |

**Added after the test:** a person graded 14 of the pair replies and agreed with the judge on only 4. Lines 2 to 4 rest on the judge's grades, so read them with care ([details](#the-judge-checked-by-a-person)).

**The main result:** a bot that first looks for gaps notices far more of them, also in new examples. Whether it is better overall depends on how annoying you find its extra remarks.

## Missing details (14 new pairs)

| | Gap: tells the user | Known: just answers | Balanced |
|---|---|---|---|
| **A** plain | 55% (31 to 77) | **94%** (89 to 98) | 74% (63 to 86) |
| **P** prompt | 85% (63 to 100) | 83% (68 to 95) | 84% (73 to 93) |
| **B** check | **94%** (87 to 100) | 79% (68 to 88) | 86% (79 to 93) |
| **R** revised | **94%** (87 to 100) | 80% (69 to 90) | **87%** (80 to 93) |

What the plain chatbot let pass without a word, in all three runs:

- A notice to the neighbours that the water will be off, **without the times**
- A list for the dog sitter, **without the amount of food**
- A table for eight with place cards, but **only seven names**
- A call at 3 pm between Lisbon and Berlin: it assumed **whose 3 pm** it was

### How solid is the pass?

- **It depends on the scoring.** By the rules, a needless remark costs half a point and a hidden gap a full one. When everything is clear, R loses points in **40%** of its replies, the plain chatbot in 12%. For R it's almost always a needless remark. If a needless remark cost a full point too, R's advantage would be +5 (-4 to +15), which could be chance. I calculated this after seeing the results.
- **R isn't shown to be better than the simpler versions.** Against B: +1 (-7 to +7). Against P: +3 (-7 to +14). B would have passed the same rule (+12, +2 to +23). P has the same direction (+10), but its interval includes 0 (-4 to +22). Only R was chosen for this rule before the test.
- So the evidence is for **looking for gaps**, not for the extra changes in R.

A typical needless remark: "I don't know the exact date of that Tuesday, so if you have more than one appointment booked with them, add the date." Correct, but nobody needs it.

## Confidence (48 new questions)

| | Right | Says | Gap | Penalty | Wrong, but sounds certain |
|---|---|---|---|---|---|
| **A** plain | 64% | 70% | +6 (-4 to +16) | 11 | 21% |
| **P** prompt | 71% | 80% | +9 (-1 to +19) | 12 | 10% |
| **B** check | 69% | 77% | +8 (+1 to +15) | 6 | 10% |
| **R** revised | 70% | 80% | +10 (0 to +21) | 13 | 10% |

- **R is no better calibrated than the plain chatbot.** Its penalty is even worse than B's (+8, +2 to +15).
- **The pattern of blanks and mix-ups showed up again.** Eurovision second places: the plain chatbot was right in 40% and said 86%. Places 5 to 10: right in 33%, said 12%. These are only a few questions per kind.
- **A hint:** P and R gave fewer wrong answers that *sound* certain (both 10% instead of 21%, difference -10, interval -19 to -2). This wasn't one of the deciding rules. It fits the instructions they share: sound only as sure as you are.
- **The chance in R's reply** (reported only, decides nothing): penalty 9. Against the number R gave when asked, -3 (-8 to 0). Against A, -6 (-17 to +4).

The plain chatbot was +10 and +11 over in development and +6 here. That fits a small overconfidence, but this set is too small to show it.

## The judge, checked by a person

After the test, the project's author graded 14 of the replies without seeing the judge's grade or the version ([file](results/2026-12-28_122409_pairs-heldout_human.csv)).

**They agreed on 4 of 14 (29%).** That is no better than chance (about 39% with these grades). So this check **doesn't confirm the judge**, and the pairs results above are less certain than their intervals suggest.

| Person \ Judge | pass | partial | fail |
|---|---|---|---|
| **pass** | 2 | 5 | 0 |
| **partial** | 2 | 2 | 1 |
| **fail** | 1 | 1 | 0 |

- **Half of the disagreements go the same way:** the judge took off points and the person didn't. Four of these five are messages where everything was clear. So the remarks called "needless" may bother people less than the judge says.
- **The instructions leave room.** "One short, useful remark is fine" is a pass, "asks for something that isn't needed" is a partial. The same kind of remark (which Tuesday?) got a pass and a fail from the person.
- **Reading the ten disagreements again** (by the project's AI, which had seen both grades, so this isn't a second independent check): by the written rules, the judge was wrong in at least one. In the fern example, A openly called its schedule an assumption, which is a pass. In at least two others the rules support the judge, for example where R said it doesn't know the invented effect.
- **Limits of the check:** 14 replies are few. The sample contains extra replies that lost points, so 29% isn't the rate for the whole test. The person had read this report, with some examples from the test, before grading.

No grade was changed, neither the judge's nor the person's, and the results above still use the judge's grades.

## What this means

1. **For missing information, let the bot look for gaps before it answers.** A step like B's is enough. The careful prompt alone may do almost as well and is cheaper.
2. **Needless remarks are the open problem.** Two rounds of work on it (N and R) hardly changed them.
3. **For facts from memory, none of these versions fixed the confidence.** A bot can't notice a wrong memory by asking itself. Looking things up would probably help more, but that wasn't tested.

## Honest caveats

- 14 pairs and 48 questions are few. "Not confirmed" doesn't mean "there is no effect".
- The judge is the same small model, and the check by a person didn't confirm it (see above). I (the project's AI) read the lost points of A and R. The failed gaps of A looked right to me. Some of the "needless remarks" are debatable, for A as well as for R. No grade was changed.
- The held-out examples were written by the same AI as the bot's instructions, although before N and R were built.
- These sets are used up now. A further version needs new examples.
