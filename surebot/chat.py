"""Chat in the terminal.   python -m surebot.chat [--version B] [--show]"""

import argparse

from .bot import VERSIONS, make_bot
from .llm import HELPER_MODEL, TEST_MODEL, USAGE, ClaudeLLM


def main() -> None:
    p = argparse.ArgumentParser(description="Chat with one of the versions.")
    p.add_argument("--version", default="B", choices=list(VERSIONS))
    p.add_argument("--model", default=TEST_MODEL)
    p.add_argument("--show", action="store_true", help="show what the check found")
    args = p.parse_args()
    bot = make_bot(args.version, ClaudeLLM(args.model), ClaudeLLM(HELPER_MODEL, effort="low"))
    print(f"Version {bot.name}. An empty line ends the chat.")
    while message := input("\nYou: ").strip():
        turn = bot.reply(message)
        if args.show:
            for g in turn.gaps:
                print(f"  [gap] {g['what']} ({g['why']})")
            for a in turn.again:
                print(f"  [asked again] {a}")
        print(f"\nBot: {turn.reply}")
    print(USAGE.report())


if __name__ == "__main__":
    main()
