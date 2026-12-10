"""Lesson 19: pause a sensitive tool call for human approval."""

import os
from typing import Any

from strands import InterventionHandler
from strands.hooks import BeforeToolCallEvent
from strands.interventions import Confirm, Proceed

from agent_factory import build_agent
from agent_tools import create_support_case, get_order_status


class SupportCaseApproval(InterventionHandler):
    name = "support-case-approval"

    def before_tool_call(
        self,
        event: BeforeToolCallEvent,
        **kwargs: Any,
    ) -> Confirm | Proceed:
        if event.tool_use["name"] != "create_support_case":
            return Proceed()
        return Confirm(
            prompt="Approve creating a support case for Riley?",
            reason="Support-case creation changes external state.",
            response=True if os.getenv("AUTO_APPROVE_SUPPORT") == "1" else None,
        )


agent = build_agent(
    instructions=(
        "Use the order-status tool, then create a support case for ORD-123 "
        "because the package has not moved."
    ),
    tools=[get_order_status, create_support_case],
    interventions=[SupportCaseApproval()],
)

result = agent("Open the support case.")
if result.interrupts:
    approval = input("Approve the support case? [y/N] ").strip().lower()
    responses = [
        {
            "interruptResponse": {
                "interruptId": interrupt.id,
                "response": approval in {"y", "yes"},
            }
        }
        for interrupt in result.interrupts
    ]
    result = agent(responses)

print(result)
