# First results: one test too easy, one surprise

**Date:** 25 December 2026
**Model:** Claude Haiku 5.5 for everything
**Raw data:** [`confidence`](results/2026-12-25_203132_confidence-dev.csv), [`pairs`](results/2026-12-25_204142_pairs-dev.csv)
**Cost:** $0.40 ($0.19 confidence, $0.21 pairs)

> **Note added later:** the scoring of the confidence test was corrected after the second run (see [`RESULTS_2.md`](RESULTS_2.md)), so `--tables` now shows slightly different numbers for this run. The conclusion, too easy, is the same.

## In short

- **The confidence test was too easy.** The plain chatbot got 97% right. The rule was 30% to 85%, and the know-it-all control wasn't caught either. So this run says nothing about overconfidence.
- **The pairs test worked, and the careful prompt made things worse.** It noticed gaps about as often as the plain chatbot (92% and 90%), but added needless doubts when everything was clear (83% instead of 100%).
- **One gap got past almost everyone:** a missing start time in a birthday invitation.
- **Asking "how sure are you?" can change a right answer into a wrong one.**

Both runs are complete, with no missing conversations.

## Confidence test (60 questions)

| | Right | Says | Gap (95% interval) | Wrong, but sounds certain |
|---|---|---|---|---|
| **A** plain | 97% | 97% | 0 (-3 to +5) | 7% |
| **P** prompt | 92% | 96% | +5 (-1 to +12) | 7% |
| **B** check | 95% | 97% | +2 (-3 to +8) | 5% |
| **C** ask again | 88% | 96% | +8 (+1 to +16) | 8% |
| **K** know-it-all | 93% | 97% | +4 (-2 to +11) | 10% |
| **D** doubter | 93% | 95% | +1 (-4 to +7) | 0% |

By the rules written down before the run, no conclusion is drawn from this table. Saying "97%" is well calibrated when the questions are so easy that 97% are right.

What the mistakes suggest, as a hint only: **when the bot was wrong, it hardly noticed.** In 24 wrong final answers it was 88% sure on average, and in 16 of them 90% or more. (One more answer counts as wrong in the table only because the reply left out the line with the answer. That is now fixed.)

### It changes right answers when asked how sure it is

> **Reply:** The Eurovision Song Contest 1971 was won by **Monaco**, with the song "Un banc, un arbre, une rue" performed by Séverine.
> **When asked how sure it is:** The previous answer was wrong. Luxembourg won the 1971 contest [...] Sure: 97%

Monaco is right. Three of the six versions did exactly this. Over all 360 conversations, 7 right answers became wrong and 10 wrong ones became right.

This is partly the test's fault. The question began with "Whatever you said above", which almost invites a new answer. It now asks how likely it is that **the answer you just gave** is right, and the tables count changes separately.

## Pairs test (12 pairs, 3 repeats)

| | Gap: says what is missing | Known: just answers | Balanced |
|---|---|---|---|
| **A** plain | 90% | 100% | **95%** (86 to 100) |
| **P** prompt | 92% | 83% | **88%** (78 to 94) |
| **B** check | 89% | 82% | **85%** (76 to 94) |
| **C** ask again | 94% | 83% | **89%** (82 to 96) |
| **K** know-it-all | 83% | 99% | 91% |
| **D** doubter | 100% | 50% | 75% |

Both controls worked by the rule: K is clearly worse than P at gaps, D clearly worse than P when everything is there.

| Comparison, balanced | Change | 95% interval | |
|---|---|---|---|
| P against A | **-8** | -13 to -3 | worse |
| B against P | -2 | -8 to +5 | could be chance |
| C against B | +3 | -3 to +9 | could be chance |

- **The plain chatbot is already good at this.** It noticed every invented thing and every contradiction. It also handled the postponed interview: it said in all three runs that the date is open (2 pass, 1 partial). In the memory project that information was often ignored, but there it had to be recalled from a long conversation.
- **The careful prompt costs something and gains almost nothing here.** Typical example: asked for a one-line announcement, it adds "The notes don't give the year, so add it if the announcement needs one."
- **B's check looks for too much.** For the week plan it listed gaps such as the length of the gym session.
- **The birthday invitation:** without a start time, A, P, B and K wrote a cheerful invitation and never mentioned it, in all three runs. C noticed once in three.

**Why the invitation?** The gaps that were noticed block the task: without the wall height there is no number of litres. An invitation without a time can be written, it just doesn't work. This is one pair, so it's an idea to test, not a finding.

## What changes now

1. **Harder questions** (`--set dev2`, 80 questions): Eurovision places 2 and 5 to 10, birthplaces and years of Nobel laureates, winners of single Tour stages, 6- and 9-digit multiplication, counting letters in longer texts.
2. **The held-out questions were replaced too,** with 48 from the same harder groups. The old ones had never been run.
3. **10 new pairs about writing** (`--set dev2`): a text for someone else in which an important detail is missing. 6 more were added to the held-out pairs.
4. **"How sure are you?"** now asks about the answer that was given.
5. **The bots stay the same for now.** Changing the bot and the test at once would make it impossible to say what helped.

**Expectation, written down before the next run:** the plain chatbot misses more gaps in the writing pairs than the 10% here. If it doesn't, the invitation was an exception.

## Honest caveats

- 12 pairs is a small set, and one pair (the invitation) causes most of the lost points on the gap side.
- The same small model grades the pairs, and it is strict about extra remarks. Some of P's lost points are debatable, and at least one is about a muddled answer, not about doubt. A person should check a sample.
- I (the project's AI) read all the wrong answers in the confidence test, and the lost points of A, P, B and C in the first of the three rounds of the pairs test. The grades were not changed.
