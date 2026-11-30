"""Lesson 24: route between configured models with ordered failover."""

import os

from strands import Agent
from strands.models import BedrockModel, ModelRouter, RoutingCandidate

from agent_tools import get_order_status

fast_model = BedrockModel(
    model_id=os.getenv("FAST_MODEL_ID", "global.anthropic.claude-haiku-4-5-20251001-v1:0")
)
quality_model = BedrockModel(
    model_id=os.getenv("QUALITY_MODEL_ID", "global.anthropic.claude-sonnet-4-6")
)

router = ModelRouter(
    [
        RoutingCandidate(
            model=fast_model,
            name="fast",
            description="Short order-status responses.",
        ),
        RoutingCandidate(
            model=quality_model,
            name="quality",
            description="Detailed support reasoning and fallback.",
        ),
    ],
    max_switches=1,
)

agent = Agent(
    model=router,
    system_prompt="Use the order-status tool before discussing an order.",
    tools=[get_order_status],
    callback_handler=None,
)

print(agent("Give Riley a concise status update for ORD-123."))
