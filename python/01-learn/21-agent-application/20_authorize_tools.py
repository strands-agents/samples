"""Lesson 20: enforce tool authorization before business logic runs."""

import os
from typing import Any

from strands import Agent, InterventionHandler
from strands.hooks import BeforeToolCallEvent
from strands.interventions import Deny, Proceed

from agent_tools import create_support_case, get_order_status
from production_support import authorize_tool


class RoleAuthorization(InterventionHandler):
    name = "role-authorization"

    def __init__(self, role: str) -> None:
        self.role = role

    def before_tool_call(
        self,
        event: BeforeToolCallEvent,
        **kwargs: Any,
    ) -> Deny | Proceed:
        tool_name = event.tool_use["name"]
        if authorize_tool(self.role, tool_name):
            return Proceed(reason=f"{self.role} may use {tool_name}")
        return Deny(reason=f"Role {self.role} may not use {tool_name}.")


role = os.getenv("SUPPORT_ROLE", "viewer")
agent = Agent(
    model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
    system_prompt=(
        "Check ORD-123, then create a support case because the package has not moved. "
        "Respect any authorization error returned by a tool."
    ),
    tools=[get_order_status, create_support_case],
    interventions=[RoleAuthorization(role)],
    callback_handler=None,
)

print(f"role: {role}")
print(agent("Help Riley with the delayed order."))
