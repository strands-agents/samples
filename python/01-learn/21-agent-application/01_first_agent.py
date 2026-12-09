"""Lesson 1: configure and invoke a minimal Strands agent."""

from agent_factory import build_agent


def main() -> None:
    agent = build_agent(
        instructions=(
            "You are a concise support-triage assistant. Be clear about what "
            "you know, and never invent an order status."
        ),
    )
    result = agent("Riley needs help with order ORD-123. Greet Riley and explain how you can help.")
    print(result)


if __name__ == "__main__":
    main()
