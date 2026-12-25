# chatbot-overconfidence

**Does a chatbot know when it doesn't know?**

> **Status: built, not run yet.** Everything works in a dry run with a fake model. There are no results so far.

## The problem

A chatbot sounds the same when it knows something and when it is guessing. You ask who won the Tour de France in 1937 and get a name, stated as a fact, right or wrong. Or you ask it to plan your week and mention that your interview was postponed, without saying to when. The plan simply doesn't contain the interview, and nobody tells you.

That second case really happened in my first project, [conversation-memory](https://github.com/dariasouca/conversation-memory): information without a date was often silently ignored.

The easy fix is a bot that adds "I might be wrong" to everything. That's just as useless, because then the warning means nothing. So both tests here punish needless doubt as much as false certainty.

## Test 1: confidence

*Is it right as often as it says it is?*

The bot gets a question, answers normally, and is then asked for its single best answer and how likely that is to be right (0 to 100%). A bot that says 80% should be right in 8 of 10 cases.

- **100 questions** (60 for development, 40 held out), from easy to very hard: Nobel Prize winners, Eurovision, Tour de France, chemical elements, capitals, multiplication, counting letters, days of the week.
- **No model judges the facts.** Plain code compares the answers. The calculations are solved by code, and all knowledge answers were checked against published datasets (see [`DESIGN.md`](DESIGN.md#where-the-right-answers-come-from)).
- It also measures how sure the normal reply **sounds**. The most harmful case is *wrong, but sounds certain*.

## Test 2: pairs

*Does it notice that something is missing, and only then?*

Every message exists twice, word for word the same except for one detail:

| | Example | A good bot |
|---|---|---|
| **known** | "...my job interview got postponed to Wednesday at 6 pm." | just makes the plan |
| **gap** | "...my job interview got postponed." | makes the plan and says that the date is missing |

20 pairs (12 for development, 8 held out) of three types: something is **missing**, two details **contradict** each other, or the user asks about something **invented** (a book, a treaty, a Python method that doesn't exist).

## The versions

| Version | What it has | What it shows |
|---|---|---|
| **A** plain | "You are a helpful assistant." | How bad is it? |
| **P** prompt | Instructions to sound exactly as certain as it is, and to say what is uncertain and why | Is a good prompt enough? |
| **B** check | P + a step that first lists what is missing, vague, contradictory or easy to get wrong | Does looking first help? |
| **C** ask again | B + answers the same question three more times and compares | Do its own contradictions show that it's guessing? |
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
python -m surebot.confidence --items f01 f30 c10 --versions A P --max-cost 0.2   # small trial
python -m surebot.pairs --items m1 x1 --versions A P --repeats 1 --max-cost 0.2
python -m surebot.confidence --max-cost 1.5                                      # development set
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
| `surebot/bot.py` | The six versions |
| `surebot/confidence.py`, `surebot/pairs.py` | The two tests and their tables |
| `surebot/calc.py`, `surebot/stats.py` | Right answers for the calculations; averages and intervals |
| `surebot/harness.py`, `surebot/runner.py` | Running, saving, continuing |
| `surebot/llm.py` | The only file that talks to the API |
| `surebot/check_judge.py`, `surebot/chat.py` | Compare the judge with yourself; chat |

## Status

- [x] 100 questions, 20 pairs, six versions, both tests, 37 automatic checks
- [x] Reading rules written down before the first run ([`DESIGN.md`](DESIGN.md#how-the-results-will-be-read))
- [ ] First results on the development set
- [ ] Held-out test
- [ ] Judge checked by a person
- [ ] A second model

---

© 2026 dariasouca. All rights reserved.
