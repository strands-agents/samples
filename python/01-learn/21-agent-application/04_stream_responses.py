"""Lesson 4: print model text as it arrives from the agent stream."""

import asyncio
import os

from strands import Agent

from agent_tools import get_order_status


async def main() -> None:
    agent = Agent(
        model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
        system_prompt=(
            "You are a concise support-triage assistant. Use get_order_status "
            "before discussing an order."
        ),
        tools=[get_order_status],
        callback_handler=None,
    )

    async for event in agent.stream_async(
        "Give Riley a two-sentence update for order ORD-123 and the next action."
    ):
        text = event.get("data")
        if text:
            print(text, end="", flush=True)
    print()


if __name__ == "__main__":
    asyncio.run(main())

