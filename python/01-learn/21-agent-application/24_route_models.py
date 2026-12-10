"""Lesson 24: route between configured models with ordered failover."""

import os

from strands.models import ModelRouter, RoutingCandidate

from agent_factory import build_agent, build_sdk_model, default_model_id, load_model_settings
from agent_tools import get_order_status

fast_model = build_sdk_model(
    load_model_settings(model_id=os.getenv("FAST_MODEL_ID", default_model_id("fast")))
)
quality_model = build_sdk_model(
    load_model_settings(model_id=os.getenv("QUALITY_MODEL_ID", default_model_id("quality")))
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

agent = build_agent(
    model=router,
    instructions="Use the order-status tool before discussing an order.",
    tools=[get_order_status],
)

print(agent("Give Riley a concise status update for ORD-123."))
