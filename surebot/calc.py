"""The right answers to the calculation questions, worked out by code instead of by a model."""

import datetime


def solve(calc: dict):
    if calc["op"] == "multiply":
        return calc["a"] * calc["b"]
    if calc["op"] == "letters":
        return calc["text"].lower().count(calc["letter"])
    if calc["op"] == "weekday":
        return datetime.date.fromisoformat(calc["date"]).strftime("%A")
    raise ValueError(f"Unknown calculation: {calc['op']}")
