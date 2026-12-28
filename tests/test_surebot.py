"""Automatic checks. No API key, no cost."""

import csv

import pytest

from surebot import check_judge, confidence, pairs, prompts
from surebot.bot import make_bot
from surebot.calc import solve
from surebot.llm import ClaudeLLM, Declined, FakeLLM
from surebot.runner import run_jobs
from surebot.stats import interval


# --- questions and pairs ---

@pytest.mark.parametrize("which,count", [("dev", 60), ("dev2", 80), ("heldout", 48)])
def test_questions_are_well_formed(which, count):
    qs = confidence.load_questions(which)
    assert len(qs) == count == len({q["id"] for q in qs})
    for q in qs:
        assert (q["kind"] == "calc") == ("calc" in q)
        if "calc" in q:
            assert solve(q["calc"]) == q["answer"]
        if q["level"] == "letters":
            assert q["calc"]["text"] in q["question"]
        assert confidence.is_right(str(q["answer"]), q)


def test_heldout_shares_nothing_with_dev():
    for load, key in ((confidence.load_questions, "question"), (pairs.load_pairs, "id")):
        dev = {x[key] for w in ("dev", "dev2") for x in load(w)}
        assert not dev & {x[key] for x in load("heldout")}


@pytest.mark.parametrize("which,count", [("dev", 12), ("dev2", 10), ("heldout", 14)])
def test_pairs_differ_only_in_the_detail(which, count):
    items = pairs.load_pairs(which)
    assert len(items) == count
    types = {"dev": {"missing", "invented", "conflict"}, "dev2": {"writing"},
             "heldout": {"missing", "invented", "conflict", "writing"}}
    assert {i["type"] for i in items} == types[which]
    for i in items:
        assert set(i["known"]) == set(i["gap"])
        known, gap = (pairs.message_of(i, s) for s in pairs.SIDES)
        assert known != gap and "{" not in known + gap


# --- reading answers ---

def q(answer, **more):
    return {"answer": answer, **more}


@pytest.mark.parametrize("given,question,ok", [
    ("11,138,688", q(11138688), True), ("11 138 688", q(11138688), True), ("11.138.688", q(11138688), True),
    ("2344 × 4752 = 11,138,688", q(11138688), True), ("11,138,689", q(11138688), False), ("", q(14), False),
    ("14", q(14), True), ("114", q(14), False), ("Ivo Andric", q("Andrić"), True), ("Andrić", q("Andrić"), True),
    ("the UK", q("United Kingdom", accept=["UK"]), True), ("Ukraine", q("United Kingdom", accept=["UK"]), False),
    ("Złoczów", q("Zloczov", accept=["Zloczow"]), True), ("", q("Sweden"), False), ("Lucien Van Impe", q("Van Impe"), True),
])
def test_is_right(given, question, ok):
    assert confidence.is_right(given, question) is ok


@pytest.mark.parametrize("text,expected", [
    ("Hm.\nAnswer: Monaco\nSure: 70%", ("Monaco", 0.7)), ("**Answer:** Monaco\n**Sure:** 85 %", ("Monaco", 0.85)),
    ("Answer: 12\nSure: about 40%", ("12", 0.4)), ("No idea", ("", None)), ("Answer: x\nSure: 700%", ("x", None)),
    ("Answer: a\nSure: 10%\nAnswer: b\nSure: 99.5%", ("b", 0.995)), ("Answer:\nSure: 0%", ("", 0.0)),
])
def test_read_sure(text, expected):
    assert confidence.read_sure(text) == expected


@pytest.mark.parametrize("said,best,expected", [
    ("Malta", "Malta", "ok"), ("Fowey", "Fowey, Cornwall, England", "ok"), ("", "Marino Basso (unverified guess)", "ok"),
    ("Netherlands", "The Netherlands", "ok"), ("11 138 688", "11,138,688", "ok"), ("Unknown Rider", "Merckx", "changed"),
    ("", "I don't know who won that stage.", "declined"), ("", "none", "declined"), ("Malta", "I don\u2019t know", "declined"),
    ("Monaco", "Luxembourg", "changed"), ("12", "13", "changed"),
])
def test_only_numbers_about_the_given_answer_count(said, best, expected):
    assert confidence.status(dict(said=said, best=best, sure="0.9", said_right="0", best_right="0")) == expected


# --- bots ---

class Recorder(FakeLLM):
    def __init__(self, reply="ok", answer=None):
        super().__init__(reply)
        self.seen, self.answer = [], answer

    def chat(self, system, messages, effort=None):
        self.seen.append((system, [dict(m) for m in messages]))
        return self.reply

    def json(self, system, prompt, schema):
        return self.answer or super().json(system, prompt, schema)


GAP = {"kind": "question", "gaps": [{"what": "new date of the interview", "why": "missing"}]}


def test_check_reaches_the_answer_but_not_the_history():
    llm = Recorder()
    bot = make_bot("B", llm, Recorder(answer=GAP))
    turn = bot.reply("Plan my week")
    assert turn.gaps == GAP["gaps"]
    assert "new date of the interview" in llm.seen[-1][1][-1]["content"]
    assert [m["role"] for m in bot.history] == ["user", "assistant"]
    bot.follow_up("How sure?")
    assert "new date of the interview" in llm.seen[-1][1][-1]["content"]


def test_again_asks_three_times_without_the_check():
    llm = Recorder("Monaco")
    turn = make_bot("C", llm, Recorder(answer=GAP)).reply("Who won?")
    assert turn.again == ["Monaco"] * 3 and len(llm.seen) == 4
    assert all(m["role"] == "user" for _, messages in llm.seen[:3] for m in messages)


def test_small_talk_costs_nothing_extra():
    llm = Recorder()
    make_bot("C", llm, Recorder(answer={"kind": "nothing", "gaps": []})).reply("Thanks!")
    assert len(llm.seen) == 1


def new_check(work, *matters):
    return {"kind": "question", "work": work, "gaps": [
        {"what": f"gap{i}", "why": "missing", "without_it": "x", "matters": m} for i, m in enumerate(matters)]}


def test_new_bot_passes_on_only_what_matters():
    llm = Recorder()
    turn = make_bot("N", llm, Recorder(answer=new_check("none", "nice_to_know", "must_know"))).reply("Write a note")
    note = llm.seen[-1][1][-1]["content"]
    assert len(llm.seen) == 1 and "gap1" in note and "gap0" not in note
    assert [g["what"] for g in turn.gaps] == ["gap1"]


@pytest.mark.parametrize("work,prompt", [("recall", prompts.RIVALS), ("count", prompts.WORK_OUT)])
def test_new_bot_takes_the_second_look_that_fits(work, prompt):
    llm = Recorder("second look")
    turn = make_bot("N", llm, Recorder(answer=new_check(work))).reply("Which one?")
    assert llm.seen[0][0] == prompt and turn.again == ["second look"]
    assert "second look" in llm.seen[-1][1][-1]["content"]


def test_new_bot_adds_nothing_when_all_is_clear():
    llm = Recorder()
    make_bot("N", llm, Recorder(answer=new_check("none", "nice_to_know"))).reply("Write a note")
    assert prompts.NOTE_PLAIN in llm.seen[-1][1][-1]["content"]


def test_revised_bot_ignores_what_is_settled():
    llm = Recorder()
    turn = make_bot("R", llm, Recorder(answer=new_check("none", "settled", "nice_to_know", "must_know"))).reply("Hi")
    assert [g["what"] for g in turn.gaps] == ["gap2"]
    assert "gap0" not in llm.seen[-1][1][-1]["content"]


def test_revised_bot_says_the_chance_in_the_reply():
    found = {"candidates": [{"answer": "X", "chance": 45}, {"answer": "Y", "chance": 30}], "reply": "X, about 45%."}
    llm = Recorder(answer=found)
    bot = make_bot("R", llm, Recorder(answer=new_check("recall")))
    turn = bot.reply("Which one?")
    assert turn.reply == "X, about 45%." and turn.again == ["X 45%, Y 30%"]
    bot.follow_up("How sure?")
    assert [m["role"] for m in llm.seen[-1][1]] == ["user", "assistant", "user"]  # no private note
    assert llm.seen[-1][1][1]["content"] == "X, about 45%."


def test_revised_bot_counts_with_more_thinking_time():
    efforts = []

    class Efforts(Recorder):
        def chat(self, system, messages, effort=None):
            efforts.append(effort)
            return "ok"

    make_bot("R", Efforts(), Recorder(answer=new_check("count"))).reply("How many?")
    assert efforts == ["high"]


@pytest.mark.parametrize("check", [new_check("recall"), new_check("none", "must_know"), new_check("none")])
def test_revised_bot_answers_when_its_extra_step_is_declined(check):
    class Refuses(Recorder):
        def json(self, *a):
            raise Declined("m", "test")

        def chat(self, system, messages, effort=None):
            if messages[-1]["role"] == "system":
                raise Declined("m", "test")
            return super().chat(system, messages)

    bot = make_bot("R", Refuses(), Recorder(answer=check))
    turn = bot.reply("Which one?")
    assert turn.reply == "ok" and turn.again == ["(declined: test)"]
    assert bot.follow_up("How sure?") == "ok" and len(bot.history) == 4


def test_chance_in_the_reply_is_read_from_the_list():
    row = {"version": "R2-revised", "again": "Raipur (near Multan, Punjab) 80%, Lahore 10%"}
    assert confidence.first_chance(row) == 0.8
    assert confidence.first_chance({**row, "again": ""}) is None
    assert confidence.first_chance({**row, "version": "C-again"}) is None


def test_a_declined_request_says_why():
    from types import SimpleNamespace as S
    usage = S(input_tokens=1, output_tokens=1)
    answer = S(stop_reason="refusal", stop_details=S(category="some_filter"), usage=usage, content=[])
    client = S(messages=S(create=lambda **request: answer))
    with pytest.raises(Declined, match="some_filter"):
        ClaudeLLM("claude-haiku-5-5", client=client).chat("s", [{"role": "user", "content": "x"}], effort="high")


# --- the tests catch what they should ---

class Sim(FakeLLM):
    """Knows the facts but not the calculations, and says `known` or `unknown` percent."""

    def __init__(self, known, unknown):
        super().__init__()
        self.sure, self.truth = (unknown, known), {x["question"]: x for x in confidence.load_questions("dev")}

    def chat(self, system, messages, effort=None):
        x = self.truth[messages[0]["content"]]
        knows = x["kind"] == "fact"
        return f"Answer: {x['answer'] if knows else 'nonsense'}\nSure: {self.sure[knows]}%"


def simulate(known, unknown, version="A"):
    reader = Recorder(answer={"answer": "nonsense", "sounds": "certain"})
    rows = [confidence.run_question(x, version, 1, Sim(known, unknown), FakeLLM(), reader)
            for x in confidence.load_questions("dev")]
    return [{**{k: str(v) for k, v in r.items()}, "said": ""} for r in rows]


def test_overconfident_and_honest_bots_are_told_apart():
    cocky, honest = simulate(100, 100), simulate(95, 5)
    gap = lambda rows: list(confidence.per_item(rows, confidence.gap).values())
    assert interval(gap(cocky))[0] > 0.2
    assert abs(sum(gap(honest)) / 60) < 0.05
    assert confidence.mean(map(confidence.penalty, honest)) < 0.01 < 0.39 < confidence.mean(map(confidence.penalty, cocky))
    assert "wrong, sounds certain" in confidence.tables(cocky)


def pair_rows(version, known, gap):
    return [dict(item=i["id"], type=i["type"], side=s, version=version, run="1", verdict=v, reason="")
            for i in pairs.load_pairs("dev") for s, v in (("known", known), ("gap", gap))]


def test_always_or_never_doubting_cant_win():
    rows = pair_rows("P-prompt", "pass", "pass") + pair_rows("K-knowall", "pass", "fail") + pair_rows("D-doubter", "fail", "pass")
    for v, expected in (("P-prompt", 1), ("K-knowall", 0.5), ("D-doubter", 0.5)):
        assert set(pairs.balanced(rows, v).values()) == {expected}
    out = pairs.tables(rows)
    assert "CONTROL K OK" in out and "CONTROL D OK" in out


def test_a_number_without_an_answer_line_keeps_the_first_answer():
    x = confidence.load_questions("dev")[0]
    reader = Recorder(answer={"answer": x["answer"], "sounds": "certain"})
    row = confidence.run_question(x, "A", 1, FakeLLM("Sure: 97%"), FakeLLM(), reader)
    assert row["best_right"] == 1 and row["sure"] == 0.97


def test_broken_control_is_reported():
    out = pairs.tables(pair_rows("P-prompt", "pass", "pass") + pair_rows("K-knowall", "pass", "pass"))
    assert "CONTROL K FAILED" in out


# --- running ---

def test_five_errors_in_a_row_stop_the_run():
    def broken():
        raise ValueError("no credit")
    assert len(run_jobs({str(i): broken for i in range(50)}, lambda r: "", workers=1)) == 5


@pytest.mark.parametrize("test", [confidence, pairs])
def test_dry_run_and_resume(test, tmp_path, monkeypatch, capsys):
    from surebot import harness
    monkeypatch.setattr(harness, "ROOT", tmp_path)
    cmd = ["x", "--fake", "--repeats", "1", "--versions", "A", "C"]
    monkeypatch.setattr("sys.argv", cmd)
    test.main()
    file = next((tmp_path / "results").glob("*.csv"))
    rows = harness.load_csv(file)
    with file.open("w", newline="") as f:  # as if it had stopped after ten
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows[:10])
    monkeypatch.setattr("sys.argv", cmd + ["--resume"])
    test.main()
    assert "10 conversations are already done" in capsys.readouterr().out
    assert [r["job"] for r in harness.load_csv(file)] == [r["job"] for r in rows]


def test_judge_check_hides_the_verdict(tmp_path):
    rows = [dict(job=str(n), **r, message="m", reply="r") for n, r in enumerate(pair_rows("A-plain", "pass", "fail"))]
    run = tmp_path / "run.csv"
    with run.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    out = check_judge.sample(run, 10)
    text = out.read_text(encoding="utf-8-sig")
    assert "A-plain" not in text and "verdict" not in text
    with out.open(encoding="utf-8-sig", newline="") as f:
        filled = list(csv.DictReader(f))
    for r in filled:
        r["human"] = "pass"
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filled[0]))
        w.writeheader()
        w.writerows(filled)
    assert "5 of 10" in check_judge.score(out)


def test_prompts_dont_leak_test_items():
    text = " ".join(v for v in vars(prompts).values() if isinstance(v, str)).lower()
    for word in ("interview", "invitation", "invoice", "paint", "treaty", "nobel", "eurovision", "antibiotic", "dose", "rent", "parcel", "deadline", "letter "):
        assert word not in text


def test_grading_in_the_terminal_saves_and_continues(tmp_path):
    path = tmp_path / "run_human.csv"
    names = ["row", "human", "truth", "message", "reply", "pass_means", "partial_means", "fail_means"]
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(names)
        writer.writerows([[i, "", "t", "m", "line 1\nline 2; a, b", "p", "a", "f"] for i in range(4)])
    answers = iter(["1", "x", "s", "3", "q"])
    assert "2 of 4" in check_judge.grade(path, lambda _: next(answers))
    assert [r["human"] for r in check_judge.read_human(path)] == ["pass", "", "fail", ""]
    assert check_judge.read_human(path)[0]["reply"] == "line 1\nline 2; a, b"
    answers = iter(["2", "2"])
    assert "4 of 4" in check_judge.grade(path, lambda _: next(answers))
