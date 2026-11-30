"""Lesson 2: give the agent a deterministic order-status tool."""

import os

from strands import Agent

from agent_tools import get_order_status


def main() -> None:
    agent = Agent(
        model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
        system_prompt=(
            "You are a concise support-triage assistant. Always use "
            "get_order_status before discussing an order."
        ),
        tools=[get_order_status],
        callback_handler=None,
    )
    result = agent("Riley asks: where is order ORD-123, and what should I do next?")
    print(result)


if __name__ == "__main__":
    main()

