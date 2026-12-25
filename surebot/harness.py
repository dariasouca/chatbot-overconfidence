"""What both tests share: options, running, saving after every conversation, continuing."""

import argparse
import csv
from datetime import datetime
from pathlib import Path

from .bot import VERSIONS
from .llm import HELPER_MODEL, TEST_MODEL, USAGE, ClaudeLLM, FakeLLM
from .runner import run_jobs

ROOT = Path(__file__).resolve().parent.parent
SETS = ("dev", "dev2", "heldout")


def options(description: str, repeats: int) -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=description)
    p.add_argument("--set", choices=SETS, default="dev2")
    p.add_argument("--items", nargs="*", help="only these ids (default: all)")
    p.add_argument("--versions", nargs="*", default=list(VERSIONS), choices=list(VERSIONS))
    p.add_argument("--repeats", type=int, default=repeats)
    p.add_argument("--answer-model", default=TEST_MODEL)
    p.add_argument("--judge-model", default=TEST_MODEL, help="reads or grades the replies")
    p.add_argument("--helper-model", default=HELPER_MODEL, help="does the CHECK step")
    p.add_argument("--max-cost", type=float, default=2.0, help="stop above this estimated cost (dollars)")
    p.add_argument("--workers", type=int, default=4, help="conversations at the same time")
    p.add_argument("--resume", nargs="?", const="latest", metavar="CSV",
                   help="continue a run that stopped (default: the latest of this set); use the same options")
    p.add_argument("--fake", action="store_true", help="dry run with a fake model, no cost")
    p.add_argument("--tables", metavar="CSV", nargs="+", help="only show the tables of earlier runs")
    return p


def load_csv(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def pick(items: list[dict], ids: list[str] | None) -> list[dict]:
    """Ids can be shortened: m1 finds m1_postponed_interview."""
    if ids is None:
        return items
    found = [i for i in items if any(i["id"] == x or i["id"].startswith(x + "_") for x in ids)]
    missing = [x for x in ids if not any(i["id"] == x or i["id"].startswith(x + "_") for i in items)]
    if missing or not found:
        raise SystemExit(f"Not found in this set: {', '.join(missing) or '(nothing given)'}")
    return found


def run(args, test: str, fields: list[str], jobs: dict, tables, line, fake_reply: str) -> None:
    """jobs: {name: function(llm, helper, judge) -> row}. One row per conversation."""
    if args.fake:
        llm, helper, judge = FakeLLM(fake_reply), FakeLLM(), FakeLLM()
    else:
        USAGE.max_cost = args.max_cost
        llm = ClaudeLLM(args.answer_model)
        helper = ClaudeLLM(args.helper_model, effort="low")
        judge = ClaudeLLM(args.judge_model, effort="low")

    ending = f"_{test}-{args.set}{'_fake' if args.fake else ''}.csv"
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    out = folder / f"{datetime.now():%Y-%m-%d_%H%M%S}{ending}"
    done: dict[str, dict] = {}
    problems: list[str] = []
    cost_before = ""
    if args.resume:
        earlier = sorted(folder.glob("*" + ending))
        out = (earlier[-1] if earlier else None) if args.resume == "latest" else Path(args.resume)
        if out is None or not out.exists():
            raise SystemExit("There is no earlier run to continue.")
        done = {r["job"]: r for r in load_csv(out)}
        cost_file = out.with_suffix(".cost.txt")
        cost_before = cost_file.read_text() + "--- continued ---\n" if cost_file.exists() else ""
        print(f"Continuing {out.name}: {len(done)} conversations are already done.")
    order = {name: i for i, name in enumerate(jobs)}

    def save() -> None:
        with out.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["job"] + fields)
            writer.writeheader()
            writer.writerows(sorted(done.values(), key=lambda r: order.get(r["job"], len(order))))
        if not args.fake:
            out.with_suffix(".cost.txt").write_text(
                f"{cost_before}answer={args.answer_model} judge={args.judge_model} helper={args.helper_model} "
                f"repeats={args.repeats}\n{USAGE.report()}\n" + "".join(f"  {p}\n" for p in problems))

    def add(row: dict) -> str:
        done[row["job"]] = row
        save()
        return line(row)

    def start(name, job):
        return lambda: {"job": name, **job(llm, helper, judge)}

    todo = {name: start(name, job) for name, job in jobs.items() if name not in done}
    problems += run_jobs(todo, add, args.workers)
    if not done:
        raise SystemExit("No results.")
    save()
    print("\n" + tables(load_csv(out)))
    declined = sum("(declined" in r.get("again", "") for r in done.values())
    if declined:
        print(f"\nEXTRA STEP DECLINED by the API: {declined} of {len(done)} conversations (answered without it).")
    if problems:
        print(f"\nATTENTION: not complete, {len(problems)} problem(s). The tables leave out the missing conversations.")
    if not args.fake:
        print("\nCost\n" + USAGE.report())
    print(f"\nSaved {len(done)} conversations to {out}")
