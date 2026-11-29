"""Lesson 16: observe the agent loop with typed lifecycle hooks."""

import os

from strands import Agent
from strands.hooks import (
    AfterInvocationEvent,
    AfterToolCallEvent,
    BeforeInvocationEvent,
    BeforeToolCallEvent,
    HookProvider,
    HookRegistry,
)

from agent_tools import get_order_status


class LifecycleLog(HookProvider):
    def register_hooks(self, registry: HookRegistry) -> None:
        registry.add_callback(BeforeInvocationEvent, self.before_invocation)
        registry.add_callback(BeforeToolCallEvent, self.before_tool)
        registry.add_callback(AfterToolCallEvent, self.after_tool)
        registry.add_callback(AfterInvocationEvent, self.after_invocation)

    def before_invocation(self, event: BeforeInvocationEvent) -> None:
        print(f"invocation started: {event.agent.name}")

    def before_tool(self, event: BeforeToolCallEvent) -> None:
        print(f"tool selected: {event.tool_use['name']}")

    def after_tool(self, event: AfterToolCallEvent) -> None:
        print(f"tool completed: {event.tool_use['name']}")

    def after_invocation(self, event: AfterInvocationEvent) -> None:
        print(f"invocation completed: {event.agent.name}")


agent = Agent(
    model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
    system_prompt="Use the order-status tool before discussing an order.",
    tools=[get_order_status],
    hooks=[LifecycleLog()],
    callback_handler=None,
)

result = agent("Where is ORD-123?")
print(result)
