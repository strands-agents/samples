"""Lesson 1: configure and invoke a minimal Strands agent."""

import os

from strands import Agent


def main() -> None:
    agent = Agent(
        model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
        system_prompt=(
            "You are a concise support-triage assistant. Be clear about what "
            "you know, and never invent an order status."
        ),
        callback_handler=None,
    )
    result = agent("Riley needs help with order ORD-123. Greet Riley and explain how you can help.")
    print(result)


if __name__ == "__main__":
    main()

