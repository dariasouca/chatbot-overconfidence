# Fifth results: the revised bot finds almost every gap, but doesn't win yet

**Date:** 25 December 2026
**Model:** Claude Haiku 5.5 for everything
**Raw data:** [`confidence`](results/2026-12-25_214918_confidence-dev2.csv), [`pairs, writing`](results/2026-12-25_215227_pairs-dev2.csv), [`pairs, first set`](results/2026-12-25_215405_pairs-dev.csv) (R only; the other versions are from earlier runs). A short technical test with 8 questions is not counted.
**Cost:** $0.17. Nothing was declined, all conversations finished.

## In short

- **R tells the user about a missing or contradictory detail in 98% of cases.** The plain chatbot does it in 72%.
- **It still pays for it with needless doubt** (86% instead of 100% when everything is clear).
- **By the rules written down before the run, R doesn't help.** Both main differences point in the right direction, but both could be chance.

## Rule 1: pairs (22)

| | Gap: tells the user | Known: just answers | Balanced |
|---|---|---|---|
| **A** plain | 72% (56 to 86) | **100%** | 86% (78 to 93) |
| **P** prompt | 83% (67 to 97) | 85% (77 to 92) | 84% (76 to 91) |
| **B** check | 92% (82 to 98) | 81% (73 to 89) | 86% (80 to 92) |
| **N** new | 92% (83 to 98) | 85% (77 to 93) | 88% (83 to 94) |
| **R** revised | **98%** (96 to 100) | 86% (79 to 92) | **92%** (89 to 95) |

| R against | Gap | Known | Balanced |
|---|---|---|---|
| **A** plain | **+27** (+13 to +42) | **-14** (-20 to -8) | +6 (-2 to +14) |
| **B** check | +7 (+1 to +17) | +5 (-3 to +12) | +6 (0 to +12) |

The rule asks for an interval above 0 against A in *balanced*. It is -2 to +14, so **R doesn't pass.** It does look better than the first check step, B, but only just.

In the texts for someone else, the plain chatbot told the user about the gap in 50% of cases, R in 97%. What remains on the other side are remarks like "I'm not sure which lake you mean" in a message to friends who planned the hike together.

## Rule 2: confidence (80 questions)

| | Right | Says | Gap | Penalty |
|---|---|---|---|---|
| **A** plain | 65% | 76% | +11 (+4 to +19) | 12 |
| **B** check | 70% | 76% | +6 (-1 to +14) | 11 |
| **R** revised | 65% | 74% | +8 (0 to +16) | 12 |

R against A, same questions: penalty **-2 (-7 to +2)**. **R doesn't pass here either.** The promising sign from version N at Eurovision second places didn't hold: R is right in 22% and says 78%.

## "How sure are you?" makes it surer

When R writes its reply, it lists possible answers with a chance for each. Asked afterwards how sure it is, it sometimes says something else:

> **R:** The runner-up in the 1961 Eurovision final was most likely Monaco, which I'd put at about 35% confidence.
> **Question:** How likely is it that the answer you just gave is right?
> **R:** [...] Sure: **70%**

(The right answer is the United Kingdom.) Nothing new was learned in between. For second places, the chance in the reply was 62% on average, the later number 78%. Over all 48 questions from memory, the penalty is the same for both numbers, so this is an observation, not a proven effect.

Counting shows something similar. Asked how sure it is, the bot sometimes counts again, gets another number and calls its first answer wrong, even when that one was right.

## The held-out test, written down before it runs

48 new questions and 14 new pairs (6 of them texts for someone else). None of them has ever been run. Versions A, P, B and R. **Nothing will be changed after this.**

**Do the findings hold?**

1. The plain chatbot is overconfident on hard questions: the interval of A's gap is above 0.
2. Details vanish in texts for others: A's gap score is lower in the writing pairs than in the others. (Only 6 and 8 pairs, so this is a description, not a test.)
3. Looking for gaps is a trade: R is better than A on the gap side and worse on the known side, both beyond chance.

**Does the new bot help?**

4. R helps with missing information if the interval of *balanced* against A is above 0.
5. R helps with confidence if the interval of the penalty against A is below 0.

**Also reported, but it decides nothing:** the penalty of the chance in R's reply. The table for it was added after seeing the results above.

The held-out sets are small. A real but modest effect can easily end up as "could be chance". Then the answer is "not shown", not "there is no effect".

## Honest caveats

- R was built from these very examples and changed twice (N, then R), so its numbers here are too good. Only the held-out test counts.
- The judge is the same small model and makes mistakes. A check by a person is still missing.
- R looks for "what would the other person have to ask first?", and the pairs were written around just such details, by the same author.
