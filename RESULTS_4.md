# Fourth results: version N fails, and a third of its hardest test is missing

**Date:** 25 December 2026
**Model:** Claude Haiku 5.5 for everything
**Raw data:** [`confidence`](results/2026-12-25_212658_confidence-dev2.csv) (A, B, N), [`pairs, writing`](results/2026-12-25_213528_pairs-dev2.csv) and [`pairs, first set`](results/2026-12-25_213707_pairs-dev.csv) (N only; A and B are from the earlier runs)
**Cost:** $0.29

## In short

- **By the rules written down before the run, version N does not help.** It notices far more gaps than the plain chatbot, but still adds needless doubt.
- **The confidence test of N is incomplete.** The API declined 32 of its 80 questions, among them all 20 multiplications. The cause is most likely one of my prompts, not the questions.
- **One idea looks promising:** looking for rival answers makes N much more careful where it tends to mix things up.

## Rule 1: pairs (22)

| | Gap: tells the user | Known: just answers | Balanced |
|---|---|---|---|
| **A** plain | 72% (56 to 86) | 100% | 86% (78 to 93) |
| **B** check | 92% (82 to 98) | 81% (73 to 89) | 86% (80 to 92) |
| **N** new | 92% (83 to 98) | 85% (77 to 93) | 88% (83 to 94) |

- N against A, balanced: **+2 (-6 to +12)**. The interval includes 0, so **N doesn't help.**
- N against B, known side: +4 (-4 to +11). It doesn't break the trade-off either.

What went wrong:

- **Second meanings of clear things.** "It has to be there by 15 January" became a "vague" deadline in all three runs. "From 1 March" became a question about the due date in all three.
- **Things the other person knows.** For the handover note to a colleague, it asked where the report is saved and how to order paper.
- **Still missed:** the order number in an email to a shop (2 of 3) and the day of the parcel (2 of 3).

## Rule 2: confidence (80 questions)

**No conclusion, because the data has a hole.** N has results for only 48 questions, and the missing ones are not a random part:

| Question type | Missing for N |
|---|---|
| Multiplications | 20 of 20 |
| Counting letters | 8 of 10 |
| Tour de France stages | 3 of 10 |
| Eurovision 5th to 10th | 1 of 10 |

A and B answered the same questions without a single refusal. So the cause is in N's extra step, most likely the prompt that asks for the whole calculation in writing. The API gives a category for each refusal, but the program didn't save it, so the exact reason is unknown.

The table of the program shows a penalty of 7 for N and 12 for A. **These numbers can't be compared,** because they come from different questions. On the questions that both answered, the difference is -7 (-14 to +1), which could be chance.

**The promising part:** second places at Eurovision, where the chatbot mixes things up most (9 questions with a usable answer from both):

| | Right | Says |
|---|---|---|
| **A** plain | 33% | 90% |
| **N** new | 33% | **57%** |

N knows no more than A, but it no longer sounds so sure. Nine questions are too few to prove it.

## The revised version (R)

| Problem | Change |
|---|---|
| Doubts about clear things | For each gap, CHECK first quotes what the message already says about it, and can mark it as *settled* |
| Doubts about things the other person knows | CHECK asks: what would this person have to write back before they can act? A colleague knows the office, a shop doesn't know the customer |
| Declined requests, counting | It no longer asks for a written-out calculation. The model gets more thinking time (a setting of the API) and answers directly |
| Rival answers as a long text | A short list of possible answers, each with a chance in percent. The chance is part of the reply |
| One declined step stopped the whole answer | The bot answers without the extra step. The refusal and its category are saved and counted |

### A stopped first try

The first try of R stopped after 20 questions: 8 finished, 12 were declined ([data](results/2026-12-25_214224_confidence-dev2.csv), $0.02). This time the category was saved: `reasoning_extraction`. This filter stops requests that ask the model to repeat its inner reasoning. In that try, the result of the second look went to the bot as a *private note*, and the test then asked how sure it was. That is probably what set off the filter, for N too.

The 8 finished questions showed a second problem: **the bot ignored the note.** The list gave Russia a chance of 70%, and the bot then said 95%. So a chance in a hidden note doesn't help. Now the bot writes the chance into its reply, where the user can see it too, and there is no hidden note about it.

So R was changed once more before its first complete run. The results call the new one `R2-revised`.

### How it will be judged, written down before its first complete run

The same rules as for N:

1. **Pairs (22):** R helps if the interval of its change in *balanced* against A is above 0.
2. **Confidence (80 questions):** R helps if the interval of its change in penalty against A is below 0. If the extra step is declined in more than 5% of the answers, that is reported next to the result.

**This is the last change on the development sets.** Every further round would fit the bot more closely to these examples. After this run the held-out sets are used once, whatever comes out, with A, P, B and R.

## Honest caveats

- **The judge makes mistakes.** In one run N wrote "I don't know the deadline for the letter, so please add it to the email", and the judge gave a fail because the user was "never told". The grades were not changed. A check by a person is still missing.
- N was built from these examples, so even its small plus is probably too good.
- A and B in the pairs come from earlier runs on the same day, not from the same run as N.
