"""Lesson 23: offload a large tool result with automatic context management."""

from agent_factory import build_agent
from agent_tools import get_order_status


def count_offloaded(value: object) -> int:
    """Count context-manager placeholders in a nested message value."""

    if isinstance(value, dict):
        return int("offloaded" in value) + sum(count_offloaded(item) for item in value.values())
    if isinstance(value, list):
        return sum(count_offloaded(item) for item in value)
    return 0


agent = build_agent(
    instructions="Keep support answers concise and use trusted order data.",
    tools=[get_order_status],
    context_manager="auto",
)

# Seed a valid prior tool exchange with a deliberately oversized result. The
# next invocation always crosses auto mode's tool-result threshold, independent
# of the live model's wording or tool choice.
agent.messages.extend(
    [
        {
            "role": "user",
            "content": [{"text": "Load the carrier event history for ORD-123."}],
        },
        {
            "role": "assistant",
            "content": [
                {
                    "toolUse": {
                        "toolUseId": "history-1",
                        "name": "get_order_status",
                        "input": {"order_id": "ORD-123"},
                    }
                }
            ],
        },
        {
            "role": "user",
            "content": [
                {
                    "toolResult": {
                        "toolUseId": "history-1",
                        "status": "success",
                        "content": [{"text": "carrier scan event " * 4_000}],
                    }
                }
            ],
        },
    ]
)

print(agent("Summarize the current order and next action in one sentence."))
print(f"context placeholders created: {count_offloaded(agent.messages)}")
