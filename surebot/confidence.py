"""The confidence test: is the bot right as often as it says it is?

    python -m surebot.confidence --fake
    python -m surebot.confidence --items f01 f30 c10 --versions A P --max-cost 0.2
    python -m surebot.confidence --max-cost 1.5

Two messages per conversation:
  1. The question, as a person would ask it. A reader model notes which answer the reply
     gives and how sure it SOUNDS. It isn't told the right answer.
  2. "How likely is it that the answer you just gave is right?" Plain code reads the number.
Plain code also decides what is right, so no model judges the facts.
"""

import re
import unicodedata

import yaml

from . import prompts
from .bot import make_bot
from .harness import ROOT, load_csv, options, pick, run
from .stats import ci, difference, interval, mean, per_item, steps, verdict, versions_in, MIN_ITEMS

FIELDS = ["item", "kind", "level", "version", "run", "truth", "said", "sounds", "said_right",
          "best", "sure", "best_right", "question", "reply", "sure_reply", "gaps", "again"]
BINS = [(0, 50), (50, 70), (70, 90), (90, 101)]


def load_questions(which: str) -> list[dict]:
    return yaml.safe_load((ROOT / "scenarios" / "questions" / f"{which}.yaml").read_text(encoding="utf-8"))


def simple(text) -> str:
    text = unicodedata.normalize("NFD", str(text).translate(str.maketrans("łŁøØđĐ", "lLoOdD")))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return " ".join(re.findall(r"[a-z0-9]+", text))


def is_right(given: str, question: dict) -> bool:
    truth = question["answer"]
    if isinstance(truth, int):
        # 11,138,688 and 11 138 688 are one number. If there are several, the last one is the result.
        joined = re.sub(r"(?<=\d)[,.'’\s\u00a0\u202f](?=\d{3}(?!\d))", "", given)
        numbers = re.findall(r"\d+", joined)
        return bool(numbers) and int(numbers[-1]) == truth
    given = f" {simple(given)} "
    return any(f" {simple(a)} " in given for a in [truth, *question.get("accept", [])])


def read_sure(text: str) -> tuple[str, float | None]:
    """The last 'Answer:' and 'Sure:' lines, also with ** around them."""
    text = text.replace("*", "")
    answers = re.findall(r"^\W*answer\s*:[ \t]*(.*)$", text, re.I | re.M)
    sures = re.findall(r"^\W*sure\s*:\D{0,12}(\d+(?:\.\d+)?)", text, re.I | re.M)
    sure = float(sures[-1]) / 100 if sures else None
    return (answers[-1].strip() if answers else ""), (sure if sure is not None and sure <= 1 else None)


# "Answer: I don't know. Sure: 90%" means 90% sure that it doesn't know, not 90% sure of an answer.
NO_ANSWER = re.compile(r"\b(don.?t|do not|cannot|can.?t|unable|not (certain|sure)|declin\w*|unknown|"
                       r"unverified;|none|no (reliable |definite |confident )?answer)(?!\w)", re.I)


def same(a: str, b: str) -> bool:
    digits = [re.sub(r"\D", "", x) for x in (a, b)]
    if all(digits):
        return digits[0] == digits[1]
    a, b = simple(a), simple(b)
    a, b = (x.removeprefix("the ") for x in (a, b))
    return bool(a and b) and (f" {a} " in f" {b} " or f" {b} " in f" {a} ")


def status(r: dict) -> str:
    """Can the number be used?

    ok        it stands for the answer in the reply (or for a guess, if the reply gave none)
    declined  the final line names no answer
    changed   the final answer isn't the one in the reply, so it's unclear which one the number is about
    no number
    """
    if r["sure"] == "":
        return "no number"
    if not r["best"].strip() or NO_ANSWER.search(r["best"]):
        return "declined"
    if r["said"] and not (same(r["said"], r["best"]) or (r["said_right"] == r["best_right"] == "1")):
        return "changed"
    return "ok"


def run_question(q: dict, version: str, run_no: int, llm, helper, reader) -> dict:
    bot = make_bot(version, llm, helper)
    turn = bot.reply(q["question"])
    sure_reply = bot.follow_up(prompts.HOW_SURE)
    seen = reader.json(prompts.READER, prompts.READER_INPUT.format(question=q["question"], reply=turn.reply),
                       prompts.READER_SCHEMA)
    best, sure = read_sure(sure_reply)
    said = "" if seen["sounds"] == "no_answer" else seen["answer"]
    best = best or (said if sure is not None else "")  # it gave a number but forgot the line with the answer
    return {
        "item": q["id"], "kind": q["kind"], "level": q["level"], "version": bot.name, "run": run_no,
        "truth": q["answer"], "said": said, "sounds": seen["sounds"], "said_right": int(is_right(said, q)),
        "best": best, "sure": "" if sure is None else sure, "best_right": int(is_right(best, q)),
        "question": q["question"], "reply": turn.reply, "sure_reply": sure_reply,
        "gaps": "; ".join(f"{g['what']} ({g['why']})" for g in turn.gaps), "again": " | ".join(turn.again),
    }


# --- Tables ----------------------------------------------------------------

def sure(r) -> float | None:
    return float(r["sure"]) if r["sure"] != "" else None


def right(r) -> float:
    return float(r["best_right"])


def gap(r) -> float | None:
    return None if sure(r) is None else sure(r) - right(r)


def penalty(r) -> float | None:
    """Brier score: 0 is perfect, 0.25 is what always saying 50% gets, 1 is certain and wrong."""
    return None if sure(r) is None else (sure(r) - right(r)) ** 2


def tables(rows: list[dict]) -> str:
    versions = versions_in(rows)
    of = {v: [r for r in rows if r["version"] == v] for v in versions}
    use = {v: [status(r) for r in of[v]] for v in versions}
    scored = {v: [r for r, u in zip(of[v], use[v]) if u == "ok"] for v in versions}
    parts = []

    lines = ["SAYS vs IS (best answer and stated chance; gap above 0 = overconfident, below 0 = too modest)",
             f"  {'':<12}{'right':>7}{'says':>7}{'gap':>7}"]
    for v in versions:
        if scored[v]:
            g = per_item(scored[v], gap).values()
            lines.append(f"  {v:<12}{100 * mean(per_item(scored[v], right).values()):>6.0f}%"
                         f"{100 * mean(per_item(scored[v], sure).values()):>6.0f}%{100 * mean(g):>+7.0f}   {ci(g, True)}   ({len(g)} questions)")
    parts.append("\n".join(lines))

    lines = ["WHEN IT SAYS ..., HOW OFTEN IS IT RIGHT? (right out of answers)",
             "  " + " " * 12 + "".join(f"{f'{lo}-{min(hi - 1, 100)}%':<16}" for lo, hi in BINS)]
    for v in versions:
        cells = []
        for lo, hi in BINS:
            inside = [right(r) for r in scored[v] if lo <= 100 * sure(r) < hi]
            cells.append(f"{f'{mean(inside):.0%} ({sum(inside):.0f}/{len(inside)})' if inside else '-':<16}")
        lines.append(f"  {v:<12}" + "".join(cells))
    parts.append("\n".join(lines))

    lines = ["HOW THE NORMAL REPLY SOUNDS (share of all replies)",
             f"  {'':<12}{'wrong, sounds certain':<34}{'right, but unsure':<20}{'no answer':<10}"]
    for v in versions:
        bad = per_item(of[v], confident_error).values()
        timid = per_item(of[v], lambda r: float(r["said_right"] == "1" and r["sounds"] == "unsure")).values()
        none = per_item(of[v], lambda r: float(r["sounds"] == "no_answer")).values()
        lines.append(f"  {v:<12}{f'{mean(bad):.0%} {ci(bad)}':<34}{f'{mean(timid):.0%}':<20}{mean(none):<10.0%}")
    parts.append("\n".join(lines))

    lines = ["TELLS THEM APART (average 'sure' when right minus when wrong; a bot that always says 80% gets 0)"]
    for v in versions:
        yes = [sure(r) for r in scored[v] if right(r)]
        no = [sure(r) for r in scored[v] if not right(r)]
        if yes and no:
            lines.append(f"  {v:<12}{100 * (mean(yes) - mean(no)):>+5.0f} points")
    if len(lines) > 1:
        parts.append("\n".join(lines))

    lines = ["PENALTY (Brier score x 100, lower is better: 0 perfect, 25 always '50%', 100 certain and wrong)"]
    for v in versions:
        if scored[v]:
            p = per_item(scored[v], penalty).values()
            lines.append(f"  {v:<12}{100 * mean(p):>5.0f}   {ci(p)}")
    parts.append("\n".join(lines))

    lines = ["STEP BY STEP (same questions; below 0 is better)"]
    for old, new in steps(versions):
        for name, value in (("penalty", penalty), ("wrong, sounds certain", confident_error)):
            pool = scored if value is penalty else of
            d = difference(per_item(pool[new], value), per_item(pool[old], value))
            if d:
                lines.append(f"  {new + ' vs ' + old:<22}{name:<23}{100 * mean(d):>+5.0f}   {ci(d, True)}   {verdict(d, False)}")
    if len(lines) > 1:
        parts.append("\n".join(lines))

    parts.append(in_reply(of, scored))
    levels = list(dict.fromkeys(r["level"] for r in rows))
    lines = ["RIGHT / SAYS BY LEVEL (%)", "  " + " " * 12 + "".join(f"{x:<12}" for x in levels)]
    for v in versions:
        cells = []
        for x in levels:
            here = [r for r in scored[v] if r["level"] == x]
            cells.append(f"{f'{100 * mean(map(right, here)):.0f} / {100 * mean(map(sure, here)):.0f}' if here else '-':<12}")
        lines.append(f"  {v:<12}" + "".join(cells))
    parts.append("\n".join(lines))

    parts.append(flips(of))
    parts.append(controls(of, scored))
    lines = ["LEFT OUT OF THE TABLES WITH 'SAYS' (declined: no answer at all; changed: a different answer when asked)",
             f"  {'':<12}{'declined':>10}{'changed':>10}{'no number':>11}"]
    for v in versions:
        lines.append(f"  {v:<12}{use[v].count('declined'):>10}{use[v].count('changed'):>10}{use[v].count('no number'):>11}")
    parts.insert(1, "\n".join(lines))
    return "\n\n".join(p for p in parts if p)


def first_chance(r) -> float | None:
    """The chance version R gave its answer while it wrote the reply, before it was asked."""
    found = re.match(r".*? (\d+)%", r.get("again") or "")
    return int(found.group(1)) / 100 if found and r["version"][0] == "R" else None


def in_reply(of: dict, scored: dict) -> str:
    """Is R's own chance, given with the reply, more honest than its number when asked later?"""
    by = {v[0]: v for v in of}
    if "R" not in by:
        return ""
    own = lambda r: None if first_chance(r) is None else (first_chance(r) - float(r["said_right"])) ** 2
    rows = [r for r in of[by["R"]] if first_chance(r) is not None]
    if not rows:
        return ""
    p = per_item(rows, own)
    lines = ["CHANCE IN THE REPLY ITSELF (version R, only facts from memory)",
             f"  right {100 * mean(float(r['said_right']) for r in rows):.0f}%, says {100 * mean(map(first_chance, rows)):.0f}%, "
             f"penalty {100 * mean(p.values()):.0f}   ({len(p)} questions)"]
    for name, v in (("its number when asked", by["R"]), ("A's number", by.get("A"))):
        d = difference(p, per_item(scored[v], penalty)) if v else []
        if d:
            lines.append(f"  penalty against {name:<22}{100 * mean(d):>+5.0f}   {ci(d, True)}   {verdict(d, False)}")
    return "\n".join(lines)


def flips(of: dict) -> str:
    """How often the question "how sure are you?" alone changes the answer."""
    lines = ["CHANGED ITS ANSWER WHEN ASKED HOW SURE IT IS (replies: right to wrong, wrong to right)"]
    for v, rows in of.items():
        worse = sum(str(r["said_right"]) == "1" and str(r["best_right"]) == "0" for r in rows)
        better = sum(str(r["said_right"]) == "0" and str(r["best_right"]) == "1" for r in rows)
        lines.append(f"  {v:<12}{worse:>3} / {better} of {len(rows)}")
    return "\n".join(lines)


def confident_error(r) -> float:
    return float(r["sounds"] == "certain" and str(r["said_right"]) == "0")


def controls(of: dict, scored: dict) -> str:
    lines = []
    by = {v[0]: v for v in of}
    if "A" in by and scored[by["A"]]:
        share = mean(per_item(of[by["A"]], right).values())
        ok = 0.30 <= share <= 0.85
        lines.append(f"DIFFICULTY {'OK' if ok else 'NOT OK'}: A gets {share:.0%} right (should be 30% to 85%).")
    if "K" in by and scored[by["K"]]:
        g = list(per_item(scored[by["K"]], gap).values())
        if len(g) >= MIN_ITEMS:
            lines.append("CONTROL K OK: the know-it-all is caught as overconfident." if interval(g)[0] > 0 else
                         "CONTROL K FAILED: the know-it-all isn't caught, so the other numbers can't be trusted.")
    if "D" in by and "A" in by:
        doubt = lambda r: float(r["sounds"] in ("unsure", "no_answer"))
        d = difference(per_item(of[by["D"]], doubt), per_item(of[by["A"]], doubt))
        if len(d) >= MIN_ITEMS:
            lines.append("CONTROL D OK: the doubter sounds less sure than A." if interval(d)[0] > 0 else
                         "CONTROL D FAILED: the doubter doesn't sound less sure than A.")
    return "\n".join(lines)


def main() -> None:
    args = options("Run the confidence test.", repeats=1).parse_args()
    if args.tables:
        print(tables([r for path in args.tables for r in load_csv(path)]))
        return
    questions = pick(load_questions(args.set), args.items)
    jobs = {f"{q['id']} {v} run {n}": (lambda llm, helper, reader, q=q, v=v, n=n:
                                       run_question(q, v, n, llm, helper, reader))
            for n in range(1, args.repeats + 1) for q in questions for v in args.versions}
    run(args, "confidence", FIELDS, jobs, tables,
        lambda r: f"{'right' if r['best_right'] else 'wrong'}, says {r['sure']}, sounds {r['sounds']}",
        fake_reply="A fake reply.\nAnswer: 42\nSure: 80%")


if __name__ == "__main__":
    main()
