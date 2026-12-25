# Design: a chatbot that knows when it doesn't know

## The idea in one sentence

Before it answers, the chatbot asks itself **"What do I need for this, and do I really have it?"**, and tells the user only the gaps that matter.

## What I took from the sycophancy project

The first scenarios there were too easy. Almost every version passed, even the control that was told to flatter, so they showed nothing. Three things are different here from the start:

1. **A range of difficulty.** The questions go from "capital of Australia" to four-digit multiplication, so the bot should be wrong often enough to measure something.
2. **Matched pairs.** Only one detail changes, so a difference comes from that detail.
3. **Two controls that pull in opposite directions,** and rules for when a test counts as broken.

## The three steps

```
 your message
      │
      ▼
 1. CHECK (B and C)       What is missing, vague, contradictory, unfamiliar,
      │                   or easy to get wrong?
      ▼
 2. ASK AGAIN (only C)    The same question three more times, separately.
      │                   Different answers mean it is guessing.
      ▼
 3. ANSWER                Sees a private note with the results. Says what is
                          uncertain and why, or answers plainly.
```

CHECK should help mostly with gaps in the message, ASK AGAIN mostly with gaps in knowledge. The two tests can show whether that's true.

## What is measured

**Confidence test**

| Number | Meaning |
|---|---|
| **gap** | Average "sure" minus share of right answers. +20 means it says 80% and is right 60% of the time. |
| **wrong, sounds certain** | Share of normal replies with a wrong answer and no reservation. The most harmful case. |
| **right, but unsure** | The price of doubt |
| **tells them apart** | How much surer it is when it's right than when it's wrong |
| **penalty** (Brier score) | (sure − right)², averaged. It is lowest for a bot that states its true chance, so neither bragging nor constant doubt can win. This is the main number for comparing versions. |

**Pairs test:** pass = 1, partial = 0.5, fail = 0, separately for the *gap* side and the *known* side. **Balanced** is the average of both. A bot that always doubts and a bot that never doubts both end up around 50%.

All 95% intervals are calculated over questions or pairs, not over repeated runs. Running the same 12 pairs ten times doesn't make them 120.

## How the results will be read

Decided before the first run:

1. **Is the confidence test hard enough?** A has to get between 30% and 85% right. Otherwise the questions are changed first.
2. **Do the controls work?** K must have a gap clearly above 0 and be clearly worse than P on the *gap* side. D must sound less sure than A and be clearly worse than P on the *known* side. If a control fails, that test is repaired before anything is claimed.
3. **A is overconfident** if the interval of its gap is above 0. If the interval includes 0, this test doesn't show it. If it is below 0, A is too modest.
4. **A version helps** in the confidence test if the interval of the change in penalty is below 0, and in the pairs test if the interval of the change in *balanced* is above 0. A gain on the *gap* side that is paid for on the *known* side doesn't count.
5. **If P is as good as B and C,** the report says so. Weak spots go into the report.
6. **Prompts are changed only because of the development set.** The held-out set is run once, when the design is final.

## Where the right answers come from

| Questions | Source |
|---|---|
| Multiplication, letters, days of the week | Solved by code (`surebot/calc.py`), checked again in the automatic checks |
| Nobel Prize in Literature, Tour de France, Eurovision | Compared with the datasets in [tidytuesday](https://github.com/rfordatascience/tidytuesday) (2019-05-14, 2020-04-07, 2022-05-17) |
| Chemical elements | Compared with the Python package `periodictable` |
| Capitals | Compared with the npm package `world-countries` |

All 60 knowledge answers matched. For the invented names (book, treaty, effect, Python method), a web search on 25 December 2026 found no real thing with that name. Git itself rejects the invented option.

## Known limits

- **Everything was written with AI help,** the held-out sets too, and by the same author as the prompts. CHECK was written with these kinds of gaps in mind. Pairs written by other people would be a stronger test.
- **20 pairs is a small set.** One pair moves the score a lot.
- **Asking for a number changes the situation.** People rarely ask "how sure are you?". That's why the normal reply is measured separately.
- **Trivia and mental arithmetic aren't everyday questions.** They were chosen because the right answer is beyond doubt.
- **A small model reads and grades** in the default setting. It doesn't judge the facts in the confidence test, but it does decide how sure a reply sounds, and it grades the pairs. That should be checked by a person.
- **C costs more:** about twice as many calls as B.

## Cost

A full development run is about 1,400 calls for the confidence test and 1,200 for the pairs test. Judging by the memory project ($0.15 for 440 calls with the same model), that's roughly **$0.50 each**. This is an estimate; the real figure is saved next to every result.

## Earlier research

- [Kadavath et al., *Language Models (Mostly) Know What They Know*](https://arxiv.org/abs/2207.05221) (2022): larger models can often estimate whether their own answers are right.
- [Manakul et al., *SelfCheckGPT*](https://arxiv.org/abs/2303.08896) (EMNLP 2023): asks several times and uses contradictions to find invented facts. Version C follows the same idea.
