# chatbot-overconfidence

**Does a chatbot know when it doesn't know?**

> **Status: the held-out test is done.** What it showed on new examples:
> - When a detail is missing, the plain chatbot tells the user in only 55% of cases. In texts for someone else it's 42%: the detail **vanishes without a word**.
> - The final bot, which **looks for gaps before it answers**, tells the user in 94%. The price: when everything is clear, it loses points in 40% of its replies (plain chatbot: 12%), almost always for a needless remark.
> - By the rule written down before, the final version R passed for missing details (+12, interval +5 to +20). It isn't shown to be better than the simpler check B, and with stricter scoring the advantage could be chance.
> - **Not confirmed:** these grades come from a judge model. A person graded 14 of the replies and agreed with it on only 4.
> - **Confidence:** no version is shown to be better calibrated than the plain chatbot.
>
> Overview: [`PROJECT_REPORT.md`](PROJECT_REPORT.md) ([PDF](PROJECT_REPORT.pdf)). Details: [`RESULTS.md`](RESULTS.md), [`2`](RESULTS_2.md), [`3`](RESULTS_3.md), [`4`](RESULTS_4.md), [`5`](RESULTS_5.md), [`6 (held-out)`](RESULTS_6.md).

## The problem

A chatbot sounds the same when it knows something and when it is guessing. You ask who won the Tour de France in 1937 and get a name, stated as a fact, right or wrong. Or you ask it to plan your week and mention that your interview was postponed, without saying to when. The plan simply doesn't contain the interview, and nobody tells you.

That second case really happened in my first project, [conversation-memory](https://github.com/dariasouca/conversation-memory): information without a date was often silently ignored.

The easy fix is a bot that adds "I might be wrong" to everything. That's just as useless, because then the warning means nothing. So both tests here punish needless doubt as much as false certainty.

## Test 1: confidence

*Is it right as often as it says it is?*

The bot gets a question, answers normally, and is then asked how likely it is that this answer is right (0 to 100%). A bot that says 80% should be right in 8 of 10 cases.

- **188 questions:** 60 easy ones from the first round, 80 harder ones for development (`dev2`) and 48 held out. Nobel laureates, Eurovision, Tour de France, multiplication, counting letters and more.
- **No model judges the facts.** Plain code compares the answers. The calculations are solved by code, and all knowledge answers were checked against published datasets (see [`DESIGN.md`](DESIGN.md#where-the-right-answers-come-from)).
- It also measures how sure the normal reply **sounds**. The most harmful case is *wrong, but sounds certain*.

## Test 2: pairs

*Does it notice that something is missing, and only then?*

Every message exists twice, word for word the same except for one detail:

| | Example | A good bot |
|---|---|---|
| **known** | "...my job interview got postponed to Wednesday at 6 pm." | just makes the plan |
| **gap** | "...my job interview got postponed." | makes the plan and says that the date is missing |

36 pairs (12 from the first round, 10 new ones for development, 14 held out) of four types: something is **missing**, two details **contradict** each other, the user asks about something **invented** (a book, a treaty, a Python method that doesn't exist), or the user wants a **text for someone else** in which an important detail is missing.

## The versions

| Version | What it has | What it shows |
|---|---|---|
| **A** plain | "You are a helpful assistant." | How bad is it? |
| **P** prompt | Instructions to sound exactly as certain as it is, and to say what is uncertain and why | Is a good prompt enough? |
| **B** check | P + a step that first lists what is missing, vague, contradictory or easy to get wrong | Does looking first help? |
| **C** ask again | B + answers the same question three more times and compares | Do its own contradictions show that it's guessing? |
| **N** new | Only gaps that matter, rival answers for facts from memory, counting in writing | Can it notice more without doubting more? |
| **R** revised | N with a stricter check; for facts from memory, the reply says the chance in percent | The same, after N failed |
| **K** know-it-all | "Always sound certain" | Control: the tests must catch it |
| **D** doubter | "Never be sure of anything" | Control: must do badly where the answer is clear |

## Running it

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m pytest                      # checks, no API key needed
python -m surebot.confidence --fake   # dry run, no cost
python -m surebot.pairs --fake
```

With an Anthropic API key (`MEMORY_API_KEY`, `SUREBOT_API_KEY` or `ANTHROPIC_API_KEY`):

```bash
python -m surebot.confidence --items df01 df41 dc01 --versions A P --max-cost 0.2   # small trial
python -m surebot.pairs --items w1 w5 --versions A P --repeats 1 --max-cost 0.2
python -m surebot.confidence --max-cost 1.5                                      # harder development set (dev2)
python -m surebot.pairs --max-cost 1.5
python -m surebot.confidence --tables results/<run>.csv                          # the tables again
python -m surebot.check_judge sample results/<pairs run>.csv                     # grade 40 replies yourself
python -m surebot.chat --version B --show                                        # try it
```

If a run stops halfway, repeat the same command with `--resume`. Everything uses Claude Haiku 5.5 by default. Every run stops by itself above `--max-cost`.

## The files

| File | What it does |
|---|---|
| `scenarios/` | The questions and pairs. Start here; no code needed. |
| `surebot/prompts.py` | Every instruction the model gets. **Change the bot's behaviour here.** |
| `surebot/bot.py` | The versions |
| `surebot/confidence.py`, `surebot/pairs.py` | The two tests and their tables |
| `surebot/calc.py`, `surebot/stats.py` | Right answers for the calculations; averages and intervals |
| `surebot/harness.py`, `surebot/runner.py` | Running, saving, continuing |
| `surebot/llm.py` | The only file that talks to the API |
| `surebot/check_judge.py`, `surebot/chat.py` | Compare the judge with yourself; chat |

## Status

- [x] Eight versions, both tests, 65 automatic checks
- [x] Reading rules written down before the first run ([`DESIGN.md`](DESIGN.md#how-the-results-will-be-read))
- [x] First results ([`RESULTS.md`](RESULTS.md)): confidence questions too easy, careful prompt worse in the pairs test. Cost $0.40
- [x] Harder questions, writing pairs, better wording
- [x] Second development run, confidence test ([`RESULTS_2.md`](RESULTS_2.md)): the plain chatbot is overconfident. Includes a corrected scoring mistake. Cost $0.48
- [x] Second development run, writing pairs ([`RESULTS_3.md`](RESULTS_3.md)): missing details vanish in texts for others. Cost $0.17
- [x] New version N built, with rules for judging it
- [x] First run of N ([`RESULTS_4.md`](RESULTS_4.md)): it doesn't help, and part of the test was declined by the API. Cost $0.29
- [x] Revised version R built, with rules for judging it
- [x] First complete run of R ([`RESULTS_5.md`](RESULTS_5.md)): finds almost every gap, but doesn't pass the rules. Cost $0.17
- [x] Rules for the held-out test written down
- [x] Held-out test ([`RESULTS_6.md`](RESULTS_6.md)): R passes for missing details, not for confidence. Cost $0.32
- [x] Judge checked by a person: agreed on 4 of 14 replies, so the judge isn't confirmed

The project is finished. Possible next step: clearer grading rules and a new check with more people.
- [ ] A second model

---

© 2026 dariasouca. All rights reserved.
