"""Lesson 17: inspect the metrics collected for one agent invocation."""

import json

from strands.telemetry import metrics_to_string

from agent_factory import build_agent
from agent_tools import get_order_status

agent = build_agent(
    instructions="Use the order-status tool before discussing an order.",
    tools=[get_order_status],
    trace_attributes={"workshop.track": "operate", "workshop.lesson": "emit-metrics"},
)

result = agent("Give Riley the latest status for ORD-123.")
print(result)
print(metrics_to_string(result.metrics))
print(json.dumps(result.metrics.get_summary(), indent=2, default=str))
