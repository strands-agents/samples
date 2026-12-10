"""Lesson 2: give the agent a deterministic order-status tool."""

from agent_factory import build_agent
from agent_tools import get_order_status


def main() -> None:
    agent = build_agent(
        instructions=(
            "You are a concise support-triage assistant. Always use "
            "get_order_status before discussing an order."
        ),
        tools=[get_order_status],
    )
    result = agent("Riley asks: where is order ORD-123, and what should I do next?")
    print(result)


if __name__ == "__main__":
    main()
