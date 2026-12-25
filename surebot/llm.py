"""Talking to the model.

The rest of the code only uses two methods, so the model or provider can be
swapped in one place:

  chat(system, messages) -> str     a normal reply
  json(system, prompt, schema) -> dict   a reply in a fixed JSON shape

(Taken over from the conversation-memory and chatbot-sycophancy projects.)

FakeLLM gives valid but empty answers, so the whole pipeline can be tested
without an API key and without spending money.
"""

import json
import os
import threading

ANSWER_MODEL = os.environ.get("SUREBOT_ANSWER_MODEL", "claude-opus-5-6")
# CHECK is a small job, so a cheap model can do it.
HELPER_MODEL = os.environ.get("SUREBOT_HELPER_MODEL", "claude-haiku-5-5")
# The tests use the cheapest model for everything (same choice as in the memory
# project), so that a full run costs cents instead of dollars.
TEST_MODEL = os.environ.get("SUREBOT_TEST_MODEL", "claude-haiku-5-5")

# Models that support server-side fallback when a request is declined.
FALLBACK_MODELS = {"claude-opus-5-6", "claude-opus-5-5", "claude-opus-5", "claude-fable-5-2",
                   "claude-fable-5-1", "claude-sonnet-5-6", "claude-sonnet-5-5"}


# Dollars per million tokens: (input, output). Cache writes cost 1.25x input,
# cache reads 0.1x input.
PRICES = {
    "claude-opus-5-6": (4.00, 20.00),
    "claude-opus-5-5": (4.00, 20.00),
    "claude-sonnet-5-6": (2.00, 10.00),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
}


class ModelError(RuntimeError):
    pass


class Declined(ModelError):
    """The model's safety filter stopped the request. `category` says which one (it can be empty)."""

    def __init__(self, model: str, category: str | None):
        super().__init__(f"The model declined this request ({model}, category: {category or 'not given'}).")
        self.category = category


class BudgetExceeded(RuntimeError):
    pass


class Usage:
    """Counts tokens per model, so every run can report what it cost."""

    def __init__(self, max_cost: float | None = None):
        self.tokens: dict[str, dict[str, int]] = {}
        self.max_cost = max_cost
        self.lock = threading.Lock()  # conversations run in parallel

    def add(self, model: str, usage) -> None:
        with self.lock:
            t = self.tokens.setdefault(model, {"input": 0, "output": 0, "cache_write": 0, "cache_read": 0, "calls": 0})
            t["input"] += usage.input_tokens or 0
            t["output"] += usage.output_tokens or 0
            t["cache_write"] += getattr(usage, "cache_creation_input_tokens", 0) or 0
            t["cache_read"] += getattr(usage, "cache_read_input_tokens", 0) or 0
            t["calls"] += 1
            if self.max_cost is not None and self.cost() > self.max_cost:
                raise BudgetExceeded(f"Stopped: estimated cost ${self.cost():.2f} is over the ${self.max_cost:.2f} limit.")

    def cost(self) -> float:
        total = 0.0
        for model, t in self.tokens.items():
            price_in, price_out = PRICES.get(model, (4.00, 20.00))
            total += (t["input"] + 1.25 * t["cache_write"] + 0.1 * t["cache_read"]) * price_in / 1e6
            total += t["output"] * price_out / 1e6
        return total

    def report(self) -> str:
        lines = [f"  {m}: {t['calls']} calls, {t['input'] + t['cache_write'] + t['cache_read']:,} tokens in "
                 f"({t['cache_read']:,} from cache), {t['output']:,} out" for m, t in self.tokens.items()]
        return "\n".join(lines + [f"  Estimated cost: ${self.cost():.2f}"])


USAGE = Usage()  # shared by every model in a run


class ClaudeLLM:
    def __init__(self, model: str, effort: str | None = None, client=None):
        import anthropic

        self.model = model
        self.effort = effort
        # The key is read from MEMORY_API_KEY (the memory project) or SUREBOT_API_KEY if set,
        # otherwise from ANTHROPIC_API_KEY.
        key = os.environ.get("MEMORY_API_KEY") or os.environ.get("SUREBOT_API_KEY") or None
        self.client = client or anthropic.Anthropic(
            # The default waits 10 minutes per try. A stalled connection (laptop asleep,
            # wifi gone) should not look like a frozen program for that long.
            api_key=key, timeout=90.0, max_retries=4)

    def chat(self, system: str, messages: list[dict], effort: str | None = None) -> str:
        # Caching: in a long chat, everything before the newest message was already
        # sent last time, so it can be read from cache at a tenth of the price.
        return self._create(system=system, messages=messages, cache=True, effort=effort)

    def json(self, system: str, prompt: str, schema: dict) -> dict:
        text = self._create(
            system=system,
            messages=[{"role": "user", "content": prompt}],
            format={"type": "json_schema", "schema": schema},
        )
        return json.loads(text)

    def _create(self, system: str, messages: list[dict], format: dict | None = None,
                cache: bool = False, effort: str | None = None) -> str:
        output_config = {}
        if effort or self.effort:
            output_config["effort"] = effort or self.effort
        if format:
            output_config["format"] = format
        request = dict(model=self.model, max_tokens=16000, system=system, messages=messages)
        if output_config:
            request["output_config"] = output_config
        if cache:
            request["cache_control"] = {"type": "ephemeral"}

        if self.model in FALLBACK_MODELS:
            response = self.client.beta.messages.create(
                betas=["server-side-fallback-2026-07-01"], fallbacks="default", **request
            )
        else:
            response = self.client.messages.create(**request)

        USAGE.add(self.model, response.usage)
        if response.stop_reason == "refusal":
            details = getattr(response, "stop_details", None)
            raise Declined(self.model, getattr(details, "category", None))
        if response.stop_reason == "max_tokens":
            raise ModelError(f"The reply was cut off at max_tokens ({self.model}).")
        if response.stop_reason == "schema_enforcement_failed":
            raise ModelError(f"The reply didn't match the requested format ({self.model}).")
        return "".join(block.text for block in response.content if block.type == "text")


class FakeLLM:
    """Stands in for a real model in tests and dry runs."""

    def __init__(self, reply: str = "(fake reply)"):
        self.reply = reply
        self.calls: list[str] = []  # which method was called, for tests

    def chat(self, system: str, messages: list[dict], effort: str | None = None) -> str:
        self.calls.append("chat")
        return self.reply

    def json(self, system: str, prompt: str, schema: dict) -> dict:
        self.calls.append("json")
        return _empty_from_schema(schema)


def _empty_from_schema(schema: dict):
    """The smallest value that matches a JSON schema: [] for lists, first enum option, etc."""
    kind = schema.get("type")
    if "enum" in schema:
        return schema["enum"][0]
    if kind == "object":
        return {key: _empty_from_schema(sub) for key, sub in schema["properties"].items()}
    return {"array": [], "string": "", "boolean": False, "integer": 0, "number": 0}[kind]
