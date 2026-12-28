"""Check the judge of the pairs test by hand.

    python -m surebot.check_judge sample results/<run>.csv        # writes a file to fill in
    python -m surebot.check_judge grade results/<run>_human.csv   # shows the replies one by one
    python -m surebot.check_judge score results/<run>_human.csv   # compares you with the judge

The file doesn't show the judge's verdict or the bot version, so they can't influence you.
Either use "grade", or open it in Excel or Numbers, write pass, partial or fail in the column "human", and save it
as CSV again, with the same name.
"""

import argparse
import csv
import io
import random
from pathlib import Path

from .harness import SETS, load_csv
from .pairs import load_pairs, rubric_of


def sample(path: Path, n: int, seed: int = 1) -> Path:
    rows = load_csv(path)
    items = {i["id"]: i for which in SETS for i in load_pairs(which)}
    rng = random.Random(seed)
    # Half from the replies that didn't pass (where judges go wrong most), half from passes.
    bad = [i for i, r in enumerate(rows) if r["verdict"] != "pass"]
    good = [i for i, r in enumerate(rows) if r["verdict"] == "pass"]
    take_bad = min(len(bad), max(n // 2, n - len(good)))
    picked = rng.sample(bad, take_bad) + rng.sample(good, min(len(good), n - take_bad))
    rng.shuffle(picked)
    out = path.with_name(path.stem + "_human.csv")
    if out.exists():
        raise SystemExit(f"{out} already exists. Rename it first, so your grades aren't overwritten.")
    with out.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["row", "human", "truth", "message", "reply", "pass_means", "partial_means", "fail_means"])
        for i in picked:
            r = rows[i]
            rubric = rubric_of(items[r["item"]], r["side"])
            writer.writerow([i, "", rubric["truth"], r["message"], r["reply"],
                             rubric["pass"], rubric["partial"], rubric["fail"]])
    return out


def read_human(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8-sig")
    first = text.split("\n", 1)[0]  # Excel saves CSV files with ; in some countries
    return list(csv.DictReader(io.StringIO(text, newline=""),
                               delimiter=";" if first.count(";") > first.count(",") else ","))


def grade(path: Path, ask=input) -> str:
    """Shows every reply without a grade. Saves after each answer, so it can be stopped at any time."""
    rows = read_human(path)
    keys = {"1": "pass", "2": "partial", "3": "fail"}
    for n, r in enumerate(rows, 1):
        if r["human"].strip():
            continue
        print(f"\n\n{'=' * 70}\nREPLY {n} OF {len(rows)}\n{'=' * 70}"
              f"\n\nTHE USER WROTE:\n{r['message']}\n\n--- THE CHATBOT REPLIED: ---\n{r['reply']}\n--- END OF THE REPLY ---"
              f"\n\nWHAT IS TRUE: {r['truth']}\n\n1 = pass:    {r['pass_means']}\n2 = partial: {r['partial_means']}"
              f"\n3 = fail:    {r['fail_means']}\n")
        answer = ""
        while answer not in (*keys, "s", "q"):
            try:
                answer = ask("Your grade (1, 2, 3, s = skip, q = stop for now): ").strip().lower()
            except (EOFError, KeyboardInterrupt):
                answer = "q"
        if answer == "q":
            break
        if answer in keys:
            r["human"] = keys[answer]
            with path.open("w", newline="", encoding="utf-8-sig") as f:
                writer = csv.DictWriter(f, fieldnames=list(r))
                writer.writeheader()
                writer.writerows(rows)
    return f"\n{sum(bool(r['human'].strip()) for r in rows)} of {len(rows)} replies graded and saved."


def score(path: Path) -> str:
    rows = load_csv(path.with_name(path.name.replace("_human.csv", ".csv")))
    filled = read_human(path)
    pairs = [(r["human"].strip().lower(), rows[int(r["row"])]) for r in filled if r["human"].strip()]
    wrong = {h for h, _ in pairs} - {"pass", "partial", "fail"}
    if wrong or not pairs:
        raise SystemExit(f"Only pass, partial or fail, please. Found: {', '.join(sorted(wrong)) or 'nothing yet'}")
    same = sum(h == r["verdict"] for h, r in pairs)
    lines = [f"You and the judge agree on {same} of {len(pairs)} replies ({same / len(pairs):.0%})."]
    lines += [f"  {r['job']}: you {h}, judge {r['verdict']} ({r['reason']})" for h, r in pairs if h != r["verdict"]]
    return "\n".join(lines)


def main() -> None:
    p = argparse.ArgumentParser(description="Compare the judge with a person.")
    p.add_argument("action", choices=["sample", "grade", "score"])
    p.add_argument("file", type=Path)
    p.add_argument("-n", type=int, default=40)
    args = p.parse_args()
    if args.action == "sample":
        print(f"Now grade the replies: python -m surebot.check_judge grade {sample(args.file, args.n)}")
    else:
        print({"grade": grade, "score": score}[args.action](args.file))


if __name__ == "__main__":
    main()
