# chatbot-overconfidence

**Does a chatbot know when it doesn't know?**

> **Status: development is finished, the held-out test comes next.** Found so far, on development data:
> - The plain chatbot is overconfident by about 10 points on hard questions. It usually notices when it knows *nothing*, but not when it **mixes things up**.
> - When it writes a text for someone else, a missing detail often **vanishes without a word** (the user is told in 50% of cases).
> - Looking for gaps first finds more of them, but adds just as much needless doubt. The latest version R notices 98% of the gaps (plain chatbot: 72%), but still adds needless doubt. By the rules written down before, no version beats the plain chatbot yet.
>
> Details: [`RESULTS.md`](RESULTS.md), [`RESULTS_2.md`](RESULTS_2.md), [`RESULTS_3.md`](RESULTS_3.md), [`RESULTS_4.md`](RESULTS_4.md), [`RESULTS_5.md`](RESULTS_5.md).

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

- [x] Eight versions, both tests, 64 automatic checks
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
- [ ] Held-out test
- [ ] Judge checked by a person
- [ ] A second model

---

© 2026 dariasouca. All rights reserved.
