"""Lesson 3: validate the agent's answer as typed structured output."""

from pydantic import BaseModel, Field

from agent_factory import build_agent
from agent_tools import get_order_status


class SupportTriage(BaseModel):
    customer: str = Field(description="Customer name")
    order_id: str = Field(description="Normalized order id")
    status: str = Field(description="Current order status")
    next_action: str = Field(description="Recommended customer action")


def main() -> None:
    agent = build_agent(
        instructions="Use the order tool, then return a concise support triage record.",
        tools=[get_order_status],
    )
    result = agent(
        "Create a support triage record for Riley and order ORD-123.",
        structured_output_model=SupportTriage,
    )
    triage = result.structured_output
    if triage is None:
        raise RuntimeError("The model did not return structured output")
    print(triage.model_dump_json(indent=2))


if __name__ == "__main__":
    main()
