"""Averages and 95% intervals, used by both tests.

The intervals come from a bootstrap over ITEMS (questions or pairs): draw the same number
of items at random, with replacement, 5,000 times, and see how much the average moves.
Repeating a run doesn't make a small set bigger, so repeats are averaged first.
"""

import random

DRAWS = 5000
MIN_ITEMS = 5  # with fewer, an interval would look far more certain than it is


def mean(values) -> float:
    values = list(values)
    return sum(values) / len(values)


def interval(values, seed: int = 0) -> tuple[float, float]:
    values = list(values)
    rng = random.Random(seed)
    means = sorted(mean(rng.choices(values, k=len(values))) for _ in range(DRAWS))
    return means[int(0.025 * DRAWS)], means[int(0.975 * DRAWS) - 1]


def ci(values, signed: bool = False) -> str:
    values = list(values)
    if len(values) < MIN_ITEMS:
        return f"(no interval, only {len(values)} items)"
    low, high = interval(values)
    return f"(95% {100 * low:+.0f} to {100 * high:+.0f})" if signed else f"(95% {100 * low:.0f} to {100 * high:.0f})"


def per_item(rows: list[dict], value) -> dict[str, float]:
    """Average of value(row) for each item, over repeats. None is left out."""
    groups: dict[str, list[float]] = {}
    for r in rows:
        v = value(r)
        if v is not None:
            groups.setdefault(r["item"], []).append(v)
    return {i: mean(v) for i, v in groups.items()}


def versions_in(rows: list[dict]) -> list[str]:
    return sorted({r["version"] for r in rows}, key=lambda v: "APBCNRKD".index(v[0]))


def steps(versions: list[str]) -> list[tuple[str, str]]:
    """Which versions are compared: (old, new). Controls are left out."""
    by = {v[0]: v for v in versions}
    line = [by[x] for x in "APBC" if x in by]
    return list(zip(line, line[1:])) + [
        (by[x], by[new]) for new in "NR" if new in by for x in "ABN" if x in by and x != new]


def difference(new: dict[str, float], old: dict[str, float]) -> list[float]:
    """new minus old, on the items both have."""
    return [new[i] - old[i] for i in sorted(set(new) & set(old))]


def verdict(diff: list[float], higher_is_better: bool) -> str:
    if len(diff) < MIN_ITEMS:
        return "too few items"
    low, high = interval(diff)
    if low <= 0 <= high:
        return "could be chance"
    return "better" if (low > 0) == higher_is_better else "worse"
