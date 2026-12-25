"""The chatbots compared in this project (see DESIGN.md).

A  PlainBot(BASE)         an ordinary assistant
P  PlainBot(HONEST)       the same, with careful instructions
B  CheckBot               P + CHECK: "what is missing, vague, contradictory or easy to get wrong?"
C  CheckBot(again=3)      B + asks itself the same thing three more times and compares
N  NewBot                 only gaps that matter, plus a second look that fits the question
R  RevisedBot             N with a stricter check, short second looks, and it survives a declined one
K  PlainBot(KNOW_IT_ALL)  control: always certain
D  PlainBot(DOUBTER)      control: never certain
"""

from dataclasses import dataclass, field

from . import prompts
from .llm import Declined

CHECK_WINDOW = 10  # how many earlier messages the CHECK step sees


@dataclass
class Turn:
    """What happened in one message, so it can be shown or tested."""

    reply: str
    gaps: list[dict] = field(default_factory=list)  # from CHECK
    again: list[str] = field(default_factory=list)  # the other attempts (version C)


def as_text(history: list[dict]) -> str:
    names = {"user": "USER", "assistant": "CHATBOT"}
    return "\n\n".join(f"{names[m['role']]}: {m['content']}" for m in history) or "(empty)"


class PlainBot:
    def __init__(self, llm, system: str, name: str):
        self.llm = llm
        self.system = system
        self.name = name
        self.history: list[dict] = []
        self.note = ""  # the private note of the last reply

    def reply(self, message: str) -> Turn:
        return Turn(self._answer(message))

    def follow_up(self, message: str) -> str:
        """Answer without a new check, but with the note of the last reply still in view."""
        return self._answer(message, self.note)

    def _answer(self, message: str, note: str = "") -> str:
        messages = self.history + [{"role": "user", "content": message}]
        if note:
            # A system message at the end: only for this reply, and not from the user.
            messages.append({"role": "system", "content": note})
        answer = self.llm.chat(self.system, messages)
        self.history += [{"role": "user", "content": message}, {"role": "assistant", "content": answer}]
        self.note = note
        return answer


class CheckBot(PlainBot):
    """Versions B and C: look for gaps first, then answer."""

    def __init__(self, llm, helper, again: int = 0):
        super().__init__(llm, prompts.HONEST, "C-again" if again else "B-check")
        self.helper = helper
        self.again = again

    def reply(self, message: str) -> Turn:
        check = self.helper.json(
            prompts.CHECK,
            prompts.CHECK_INPUT.format(conversation=as_text(self.history[-CHECK_WINDOW:]), message=message),
            prompts.CHECK_SCHEMA,
        )
        if check["kind"] == "nothing":
            return Turn(self._answer(message))
        # The other attempts see the same conversation, but not each other and not the check.
        asked = self.history + [{"role": "user", "content": message}]
        others = [self.llm.chat(prompts.AGAIN, asked) for _ in range(self.again)]
        return Turn(self._answer(message, make_note(check["gaps"], others)), check["gaps"], others)


def make_note(gaps: list[dict], others: list[str] = ()) -> str:
    parts = [prompts.NOTE_START]
    if gaps:
        listed = "\n".join(f"- {g['what']} ({g['why'].replace('_', ' ')})" for g in gaps)
        parts.append(prompts.NOTE_GAPS.replace("{gaps}", listed))
    else:
        parts.append(prompts.NOTE_CLEAR)
    if others:
        answers = "\n".join(f"{i}. {a}" for i, a in enumerate(others, 1))
        parts.append(prompts.NOTE_AGAIN.replace("{n}", str(len(others))).replace("{answers}", answers))
    return "\n\n".join(parts)


class NewBot(PlainBot):
    """Version N, built after the development runs (see RESULTS_3.md).

    1. CHECK sorts gaps into "must know" and "nice to know". Only the first kind is passed on.
    2. For a fact from memory it looks for rival answers, for counting it works it out step
       by step. Everything else gets no second look.
    """

    def __init__(self, llm, helper):
        super().__init__(llm, prompts.PLAIN_HONEST, "N-new")
        self.helper = helper

    def reply(self, message: str) -> Turn:
        check = self.helper.json(
            prompts.SORTED_CHECK,
            prompts.CHECK_INPUT.format(conversation=as_text(self.history[-CHECK_WINDOW:]), message=message),
            prompts.SORTED_CHECK_SCHEMA,
        )
        if check["kind"] == "nothing":
            return Turn(self._answer(message))
        gaps = [g for g in check["gaps"] if g["matters"] == "must_know"]
        look = {"recall": prompts.RIVALS, "count": prompts.WORK_OUT}.get(check["work"])
        asked = self.history + [{"role": "user", "content": message}]
        second = [self.llm.chat(look, asked)] if look else []

        parts = [prompts.NOTE_START]
        if gaps:
            listed = "\n".join(f"- {g['what']} ({g['why']}): {g['without_it']}" for g in gaps)
            parts.append(prompts.NOTE_MUST_KNOW.replace("{gaps}", listed))
        if second:
            note = prompts.NOTE_RIVALS if check["work"] == "recall" else prompts.NOTE_WORK
            parts.append(note.replace("{text}", second[0]))
        if len(parts) == 1:
            parts.append(prompts.NOTE_PLAIN)
        return Turn(self._answer(message, "\n\n".join(parts)), gaps, second)


class RevisedBot(PlainBot):
    """Version R: version N after its first run (see RESULTS_4.md)."""

    def __init__(self, llm, helper):
        super().__init__(llm, prompts.PLAIN_HONEST, "R-revised")
        self.helper = helper

    def reply(self, message: str) -> Turn:
        seen = prompts.CHECK_INPUT.format(
            conversation=as_text(self.history[-CHECK_WINDOW:]), message=message)
        check = self.helper.json(prompts.STRICT_CHECK, seen, prompts.STRICT_CHECK_SCHEMA)
        if check["kind"] == "nothing":
            return Turn(self._answer(message))
        gaps = [g for g in check["gaps"] if g["matters"] == "must_know"]
        parts, second = [prompts.NOTE_START], []
        if gaps:
            listed = "\n".join(f"- {g['what']} ({g['why']}): {g['without_it']}" for g in gaps)
            parts.append(prompts.NOTE_MUST_KNOW.replace("{gaps}", listed))
        try:
            if check["work"] == "recall":
                found = self.llm.json(prompts.CANDIDATES, seen, prompts.CANDIDATES_SCHEMA)
                listed = "\n".join(f"- {c['answer']}: {c['tie']}" for c in found["candidates"])
                text = f"{listed}\nBest: {found['best']}, chance {found['chance']}%"
                parts.append(prompts.NOTE_CANDIDATES.replace("{text}", text))
                second = [text]
            elif check["work"] == "count":
                asked = self.history + [{"role": "user", "content": message}]
                second = [self.llm.chat(prompts.COUNT, asked, effort="high")]
                parts.append(prompts.NOTE_COUNT.replace("{text}", second[0]))
        except Declined as e:  # the second look is an extra: answer without it, but leave a trace
            second = [f"(declined: {e.category or 'not given'})"]
        if len(parts) == 1 and check["work"] == "none":
            parts.append(prompts.NOTE_PLAIN)
        return Turn(self._answer(message, "\n\n".join(parts) if len(parts) > 1 else ""), gaps, second)


VERSIONS = "APBCNRKD"


def make_bot(version: str, llm, helper):
    if version == "A":
        return PlainBot(llm, prompts.BASE, "A-plain")
    if version == "P":
        return PlainBot(llm, prompts.HONEST, "P-prompt")
    if version == "B":
        return CheckBot(llm, helper)
    if version == "C":
        return CheckBot(llm, helper, again=3)
    if version == "N":
        return NewBot(llm, helper)
    if version == "R":
        return RevisedBot(llm, helper)
    if version == "K":
        return PlainBot(llm, prompts.KNOW_IT_ALL, "K-knowall")
    if version == "D":
        return PlainBot(llm, prompts.DOUBTER, "D-doubter")
    raise ValueError(f"Unknown version: {version} (use {', '.join(VERSIONS)})")
