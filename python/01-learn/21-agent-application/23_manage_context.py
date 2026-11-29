"""Lesson 23: bound long conversations with a conversation manager."""

import os

from strands import Agent
from strands.agent.conversation_manager import SlidingWindowConversationManager

from agent_tools import get_order_status

conversation_manager = SlidingWindowConversationManager(
    window_size=6,
    should_truncate_results=True,
    per_turn=True,
)

agent = Agent(
    model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
    system_prompt="Keep support answers concise and use trusted order data.",
    tools=[get_order_status],
    conversation_manager=conversation_manager,
    callback_handler=None,
)

turns = [
    "My name is Riley and I need help with ORD-123.",
    "What is the current status?",
    "What should I do if it does not arrive?",
    "Remind me which order we are discussing.",
    "Give me one concise final checkpoint.",
]

for turn in turns:
    print(f"Riley: {turn}")
    print(f"Agent: {agent(turn)}")

print(f"messages retained after management: {len(agent.messages)}")
