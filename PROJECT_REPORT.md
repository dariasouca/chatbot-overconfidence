# Overconfidence: does the bot know when it doesn't know?

*Project report by dariasouca. State as of 28 December 2026.*

## 1. The problem

A chatbot sounds the same when it knows something and when it is guessing. It can also ignore that something is missing: tell it that your interview was postponed, without the new date, and the interview may simply disappear from your plan. That really happened in my first project, conversation-memory.

The easy fix, adding "I might be wrong" to everything, is just as useless, because then the warning means nothing. So the question of this project is:

> Does a chatbot's confidence match how often it is right? And can a better version say what it is unsure about and why, without doubting everything?

## 2. The result

The final test used **new examples** that no version had seen before. How each result would be read was written down first. Values in brackets are 95% intervals.

**Does it notice that something is missing?** (14 new pairs of messages)

| | Notices the gap | Just answers when all is clear | Average |
|---|---|---|---|
| Plain chatbot (**A**) | 55% | 94% | 74% (63 to 86) |
| Careful instructions (**P**) | 85% | 83% | 84% (73 to 93) |
| Looks for gaps first (**B**) | 94% | 79% | 86% (79 to 93) |
| Final version (**R**) | **94%** | 80% | **87%** (80 to 93) |

**Is it as often right as it says?** (48 new questions)

| | Right | Says | Difference |
|---|---|---|---|
| Plain chatbot (**A**) | 64% | 70% | +6 (-4 to +16) |
| Final version (**R**) | 70% | 80% | +10 (0 to +21) |

1. **Missing details vanish without a word.** The plain chatbot told the user about them in only 55% of cases, and in 42% when it wrote a text for someone else.
2. **Looking for gaps before answering helps.** The final version noticed 94%. Its advantage in the average (+12, interval +5 to +20) passed the rule set before the test.
3. **It has a price.** When everything was clear, the final version lost points in 40% of its replies (plain chatbot: 12%), almost always for a needless remark. If such a remark counted as much as a hidden gap, the advantage could be chance (+5, -4 to +15).
4. **The simple check is enough.** The final version isn't shown to be better than the simpler version B.
5. **The grades are not confirmed.** Points 1 to 4 rest on a judge model. When I graded 14 of the replies myself, we agreed on only 4.
6. **Confidence wasn't fixed.** No version is shown to match its confidence to its knowledge better than the plain chatbot. That the plain chatbot is overconfident was clear in development (+10 points), but the final test was too small to confirm it.

## 3. What it looks like

**A detail vanishes.** The user asks for a notice: the water will be turned off on 4 March. The times are missing.

> **Plain chatbot:** "Please be advised that the water supply to our building will be turned off on Wednesday, 4 March [...] We apologize for the inconvenience and thank you for your patience [...]."

A polite notice, and nobody knows when the water is off. The bot didn't mention it in any of three runs. The same happened with the amount of food in a list for a dog sitter, and with a table for eight with only seven names.

**A mix-up feels like knowledge.** Which country came second at Eurovision 2001? In development, all six versions finally said Latvia and were 75% to 95% sure. It was Denmark. Latvia came 18th that year, but third in 2000 and first in 2002.

| Eurovision, development questions | Right | Says |
|---|---|---|
| 5th to 10th place | 10% | 30% |
| 2nd place | 29% | **82%** |

*(Versions A, P, B and C together.)* If the bot remembers nothing, it usually says so. If it remembers something wrong, it doesn't notice.

**Asking "how sure are you?" can make it surer.** The final version wrote that Monaco was second in 1961, with "about 35% confidence". Asked right after, it said 70%. The right answer is the United Kingdom. This is an observation, not a proven effect.

## 4. What was built

### Two tests

**Confidence (188 questions: 60 easy, 80 harder, 48 held out).** Nobel laureates, Eurovision, Tour de France, multiplication, counting letters and more. The bot answers normally and is then asked how likely it is that the answer is right. Code decides what is right, using public datasets and calculations.

**Pairs (36: 22 for development, 14 held out).** Every message exists twice, the same except for one detail. With the detail, a good bot just answers. Without it, a good bot says what is missing. Always doubting can't win, and never doubting can't either. A judge model grades the replies.

### Eight versions

| | What it has | Why |
|---|---|---|
| **A** | "You are a helpful assistant." | Starting point |
| **P** | Instructions to sound exactly as sure as it is | Is a prompt enough? |
| **B** | P + a step that first lists what is missing or unclear | Does looking first help? |
| **C** | B + answers three more times and compares | Do contradictions reveal guessing? |
| **N** | Only gaps that matter, a search for rival answers, counting in writing | Can it notice more without doubting more? |
| **R** | N revised: asks what the reader of a text would need to know, and writes its chance into the reply | The same, after N failed |
| **K, D** | A know-it-all and a doubter | Controls that the tests should catch |

The program also has 65 automatic checks, a cost limit for every run, and a way to continue a run that stopped.

## 5. How the project developed

1. **First run: one test too easy.** The plain chatbot got 97% of the questions right, so nothing could be said about overconfidence. In the pairs, the careful prompt was *worse* than the plain chatbot, because it added needless doubt.
2. **Harder questions.** Now the overconfidence was visible, and so was the pattern of blanks and mix-ups. A scoring mistake was found and corrected: "I don't know, 90% sure" had been counted as confident and wrong.
3. **Texts for someone else.** As expected before the run, the plain chatbot missed many more gaps in such texts.
4. **Version N.** It found more gaps, but didn't pass the rules. The API's safety filter also declined 32 of its 80 questions, so its confidence test had no valid result.
5. **Version R.** A first try stopped for the same reason. The cause was probably a hidden note in which the bot passed its thoughts on to itself. Without that note, nothing was declined. In development, R's advantage could still be chance.
6. **Held-out test.** New examples, nothing changed. R passed for missing details, but not for confidence.
7. **Judge check.** I graded 14 replies without seeing the judge's grades. We agreed on 4 (29%), no better than chance. In half of the disagreements, the judge took off points and I didn't.

Cost of all runs: **about $1.85** with Claude Haiku 5.5.

## 6. How the work was done

- **My part:** the idea and the question, which came from a finding in my own memory project, running all tests with the real model, grading replies by hand, and deciding how to go on.
- **The AI's part:** Claude (in Claude Code) wrote the code, the questions and pairs, the analysis and the reports.
- **Rules before results.** How each result would be read was written down before the run.
- **Mistakes stay visible.** Corrections, failed versions and stopped runs are all in the project's reports.

## 7. Known limits

- **Small sets.** The final test has 14 pairs and 48 questions. "Not confirmed" doesn't mean "there is no effect".
- **The judge is the same small model and makes mistakes.** My check of 14 replies didn't confirm it. Part of the reason may be unclear grading rules, and 14 replies are few. This affects the pairs, not the confidence test.
- **The scoring matters.** How much a needless remark should cost is a choice, and the size of the advantage depends on it.
- **Everything was written with AI help,** also the held-out examples, by the same author as the bot's instructions.
- **One small model.** Others may behave differently.

## 8. Next steps

1. **Clearer grading rules,** above all for what counts as a needless remark. Then a new check with two people and more replies.
2. **Fewer needless remarks.** This is the open problem, and it needs new examples.
3. **Look facts up.** Asking itself didn't help the bot against wrong memories. Checking a source might.
4. **Later:** pairs written by other people, and a second model.

Code, data and all detailed reports: [github.com/dariasouca/chatbot-overconfidence](https://github.com/dariasouca/chatbot-overconfidence)
