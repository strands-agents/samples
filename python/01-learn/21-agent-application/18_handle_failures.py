"""Lesson 18: configure bounded retries for transient model failures."""

import os

from strands import Agent, ModelRetryStrategy

from agent_tools import get_order_status

retry_strategy = ModelRetryStrategy(
    max_attempts=3,
    initial_delay=1,
    max_delay=4,
)

agent = Agent(
    model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
    system_prompt="Use the order-status tool before discussing an order.",
    tools=[get_order_status],
    retry_strategy=retry_strategy,
    callback_handler=None,
)

try:
    result = agent("Check ORD-123 and explain the next action.")
except Exception as error:
    print(f"request failed after the retry policy finished: {type(error).__name__}")
    raise
else:
    print(result)
