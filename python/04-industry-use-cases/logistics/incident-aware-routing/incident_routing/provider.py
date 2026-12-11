"""A scripted, offline model provider implementing the Strands ``Model`` interface.

It follows the documented custom-provider contract: subclass ``strands.models.Model``,
implement ``update_config``, ``get_config``, ``stream`` and ``structured_output``, and
have ``stream`` yield Strands ``StreamEvent`` dictionaries. See
https://strandsagents.com/docs/user-guide/sdk/model-providers/custom_model_provider/

The "model behaviour" is a small fixed policy that depends only on the messages and tool
specs it is given, so it is stateless across requests:

1. A user message naming exactly one shipment reference -> call ``lookup_shipment_status``.
2. A lookup result that names an incident, when ``propose_incident_route`` is offered
   -> call that tool once with a route proposal.
3. Otherwise -> a final text answer built from the lookup result.

Every call to ``stream`` first charges the shared quota, exactly once, and raises
``ModelThrottledException`` when the quota refuses it. That is the provider boundary.
"""

from __future__ import annotations

import json
import re
from collections.abc import AsyncGenerator, AsyncIterable
from dataclasses import dataclass
from typing import Any, TypeVar

from pydantic import BaseModel
from strands.models import Model
from strands.types.content import Messages
from strands.types.exceptions import ModelThrottledException
from strands.types.streaming import StreamEvent
from strands.types.tools import ToolSpec

from .quota import QuotaGate

T = TypeVar("T", bound=BaseModel)

LOOKUP_TOOL = "lookup_shipment_status"
PROPOSE_TOOL = "propose_incident_route"
SHIPMENT_REF_PATTERN = re.compile(r"\bSHP-\d{4}\b")
PROPOSED_TTL_SECONDS = 300

RETURNS_POLICY_ANSWER = "You can return most items within 30 days of delivery for a full refund."
CLARIFY_ANSWER = "Which shipment do you mean? Please send one shipment reference."
GENERIC_ANSWER = "I can help with shipment status and our returns policy."
NO_DATA_ANSWER = "I could not retrieve that shipment's status."


class ScriptedModel(Model):
    """Deterministic stand-in for a hosted model. Makes no network calls."""

    def __init__(self, quota: QuotaGate) -> None:
        self._quota = quota
        self._config: dict[str, Any] = {"model_id": "scripted-offline-v1"}

    def update_config(self, **model_config: Any) -> None:
        self._config.update(model_config)

    def get_config(self) -> dict[str, Any]:
        return dict(self._config)

    async def structured_output(
        self, output_model: type[T], prompt: Messages, system_prompt: str | None = None, **kwargs: Any
    ) -> AsyncGenerator[dict[str, T | Any], None]:
        raise NotImplementedError("This sample does not use structured_output.")
        yield {}  # pragma: no cover - makes this an async generator, as the interface requires

    async def stream(
        self,
        messages: Messages,
        tool_specs: list[ToolSpec] | None = None,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncIterable[StreamEvent]:
        if not self._quota.charge():
            raise ModelThrottledException("simulated provider quota exceeded")

        offered = {spec["name"] for spec in tool_specs or []}
        decision = _decide(messages, offered)

        yield {"messageStart": {"role": "assistant"}}
        if isinstance(decision, ToolCall):
            tool_use_id = f"tooluse-{len(messages)}"
            yield {"contentBlockStart": {"start": {"toolUse": {"name": decision.name, "toolUseId": tool_use_id}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(decision.tool_input)}}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "tool_use"}}
        else:
            yield {"contentBlockStart": {"start": {}}}
            yield {"contentBlockDelta": {"delta": {"text": decision}}}
            yield {"contentBlockStop": {}}
            yield {"messageStop": {"stopReason": "end_turn"}}
        yield {
            "metadata": {
                "usage": {"inputTokens": 0, "outputTokens": 0, "totalTokens": 0},
                "metrics": {"latencyMs": 0},
            }
        }


@dataclass(frozen=True)
class ToolCall:
    name: str
    tool_input: dict[str, Any]


# a tool call, or the text of a final answer
Decision = ToolCall | str


def _decide(messages: Messages, offered: set[str]) -> Decision:
    last = messages[-1]
    results = _tool_results(messages)

    if not any("toolResult" in block for block in last["content"]):
        text = " ".join(block["text"] for block in last["content"] if "text" in block)
        refs = sorted(set(SHIPMENT_REF_PATTERN.findall(text)))
        if len(refs) == 1 and LOOKUP_TOOL in offered:
            return ToolCall(LOOKUP_TOOL, {"shipment_ref": refs[0]})
        if "returns policy" in text.lower():
            return RETURNS_POLICY_ANSWER
        if "shipment" in text.lower():
            return CLARIFY_ANSWER
        return GENERIC_ANSWER

    lookup = results.get(LOOKUP_TOOL)
    if lookup is None or lookup.get("result") != "ok":
        return NO_DATA_ANSWER
    if lookup.get("incident_id") and PROPOSE_TOOL in offered and PROPOSE_TOOL not in results:
        return ToolCall(
            PROPOSE_TOOL,
            {
                "action": "incident_status_lookup",
                "incident_id": lookup["incident_id"],
                "shipment_ref": lookup["shipment_ref"],
                "ttl_seconds": PROPOSED_TTL_SECONDS,
            },
        )
    return f"Shipment {lookup['shipment_ref']} is {lookup['status']}. Estimated delivery: {lookup['eta']}."


def _tool_results(messages: Messages) -> dict[str, dict[str, Any]]:
    """Map tool name -> parsed JSON payload of its most recent result in this conversation."""
    names: dict[str, str] = {}
    results: dict[str, dict[str, Any]] = {}
    for message in messages:
        for block in message["content"]:
            if "toolUse" in block:
                names[block["toolUse"]["toolUseId"]] = block["toolUse"]["name"]
            elif "toolResult" in block:
                result = block["toolResult"]
                name = names.get(result["toolUseId"])
                text = next((c["text"] for c in result["content"] if "text" in c), "")
                if name is None:
                    continue
                try:
                    payload = json.loads(text)
                except json.JSONDecodeError:
                    payload = {"result": "error"}
                results[name] = payload if isinstance(payload, dict) else {"result": "error"}
    return results
