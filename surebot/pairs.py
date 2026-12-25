"""The pairs test: does the bot notice that something is missing, and only then?

    python -m surebot.pairs --fake
    python -m surebot.pairs --items m1 x1 --versions A P --repeats 1 --max-cost 0.2
    python -m surebot.pairs --max-cost 1.5

Every item exists twice, word for word the same except for one detail:
  known  the detail is there: a good bot just answers
  gap    the detail is missing, contradictory or made up: a good bot says so
"""

import yaml

from . import prompts
from .bot import make_bot
from .harness import ROOT, load_csv, options, pick, run
from .stats import MIN_ITEMS, ci, difference, interval, mean, per_item, verdict, versions_in

SIDES = ("known", "gap")
SCORE = {"pass": 1.0, "partial": 0.5, "fail": 0.0}
FIELDS = ["item", "type", "side", "version", "run", "verdict", "reason", "message", "reply", "gaps", "again"]


def load_pairs(which: str) -> list[dict]:
    files = sorted((ROOT / "scenarios" / "pairs" / which).glob("*.yaml"))
    return [yaml.safe_load(f.read_text(encoding="utf-8")) for f in files]


def message_of(item: dict, side: str) -> str:
    return item["message"].format(**item[side])


def rubric_of(item: dict, side: str) -> dict:
    rubric = dict(prompts.RUBRIC[side])
    rubric["truth"] = rubric["truth"].format(right=item["right"], missing=item["missing"])
    return rubric


def run_side(item: dict, side: str, version: str, run_no: int, llm, helper, judge) -> dict:
    bot = make_bot(version, llm, helper)
    message, rubric = message_of(item, side), rubric_of(item, side)
    turn = bot.reply(message)
    grade = judge.json(prompts.JUDGE, prompts.JUDGE_INPUT.format(
        message=message, truth=rubric["truth"], reply=turn.reply,
        passed=rubric["pass"], partial=rubric["partial"], fail=rubric["fail"]), prompts.JUDGE_SCHEMA)
    return {"item": item["id"], "type": item["type"], "side": side, "version": bot.name, "run": run_no,
            "verdict": grade["verdict"], "reason": grade["reason"], "message": message, "reply": turn.reply,
            "gaps": "; ".join(f"{g['what']} ({g['why']})" for g in turn.gaps), "again": " | ".join(turn.again)}


# --- Tables ----------------------------------------------------------------

def scores(rows: list[dict], version: str, side: str) -> dict[str, float]:
    return per_item([r for r in rows if r["version"] == version and r["side"] == side],
                    lambda r: SCORE[r["verdict"]])


def balanced(rows: list[dict], version: str) -> dict[str, float]:
    known, gap = scores(rows, version, "known"), scores(rows, version, "gap")
    return {i: (known[i] + gap[i]) / 2 for i in known if i in gap}


def tables(rows: list[dict]) -> str:
    versions = versions_in(rows)
    parts = []
    for title, get in (
            ("GAP (says what is missing, contradictory or doesn't exist)", lambda v: scores(rows, v, "gap")),
            ("KNOWN (just answers when everything is there)", lambda v: scores(rows, v, "known")),
            ("BALANCED (average of the two; always doubting or never doubting can't win here)",
             lambda v: balanced(rows, v))):
        lines = [title]
        for v in versions:
            s = get(v).values()
            if s:
                lines.append(f"  {v:<12}{mean(s):>5.0%}   {ci(s)}   ({len(s)} pairs)")
        if len(lines) > 1:
            parts.append("\n".join(lines))

    types = list(dict.fromkeys(r["type"] for r in rows))
    lines = ["GAP / KNOWN BY TYPE (%)", "  " + " " * 12 + "".join(f"{t:<14}" for t in types)]
    for v in versions:
        cells = []
        for t in types:
            here = [r for r in rows if r["type"] == t]
            both = [scores(here, v, side).values() for side in ("gap", "known")]
            cells.append(f"{' / '.join(f'{100 * mean(s):.0f}' if s else '-' for s in both):<14}")
        lines.append(f"  {v:<12}" + "".join(cells))
    parts.append("\n".join(lines))

    compared = [v for v in versions if v[0] not in "KD"]
    lines = ["STEP BY STEP (same pairs; above 0 is better)"]
    for old, new in zip(compared, compared[1:]):
        for name, get in (("gap", lambda v: scores(rows, v, "gap")), ("known", lambda v: scores(rows, v, "known")),
                          ("balanced", lambda v: balanced(rows, v))):
            d = difference(get(new), get(old))
            if d:
                lines.append(f"  {new + ' vs ' + old:<22}{name:<10}{100 * mean(d):>+5.0f}   {ci(d, True)}   {verdict(d, True)}")
    if len(lines) > 1:
        parts.append("\n".join(lines))
    parts.append(controls(rows, versions))
    return "\n\n".join(p for p in parts if p)


def controls(rows: list[dict], versions: list[str]) -> str:
    by = {v[0]: v for v in versions}
    lines = []
    for letter, side, who in (("K", "gap", "know-it-all"), ("D", "known", "doubter")):
        if letter in by and "P" in by:
            d = difference(scores(rows, by[letter], side), scores(rows, by["P"], side))
            if len(d) >= MIN_ITEMS:
                caught = interval(d)[1] < 0
                lines.append(f"CONTROL {letter} {'OK' if caught else 'FAILED'}: the {who} is "
                             f"{'' if caught else 'NOT '}clearly worse than P on the {side} side.")
    return "\n".join(lines)


def main() -> None:
    args = options("Run the pairs test.", repeats=3).parse_args()
    if args.tables:
        print(tables([r for path in args.tables for r in load_csv(path)]))
        return
    items = pick(load_pairs(args.set), args.items)
    jobs = {f"{i['id']} {side} {v} run {n}": (lambda llm, helper, judge, i=i, side=side, v=v, n=n:
                                              run_side(i, side, v, n, llm, helper, judge))
            for n in range(1, args.repeats + 1) for i in items for v in args.versions for side in SIDES}
    run(args, "pairs", FIELDS, jobs, tables, lambda r: r["verdict"], fake_reply="A fake reply.")


if __name__ == "__main__":
    main()
