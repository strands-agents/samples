"""Offline tests: scripted models drive the real agent loop, so no credentials are needed."""

import asyncio
import json

import pytest
from strands import Agent, tool
from strands.models import Model

from guardrail import ModelGuardrail


class ScriptedModel(Model):
    """Plays back content blocks and records the messages it was sent."""

    def __init__(self, *turns):
        self.turns = list(turns)
        self.requests = []

    def update_config(self, **kwargs):
        pass

    def get_config(self):
        return {}

    async def structured_output(self, *args, **kwargs):
        raise NotImplementedError
        yield

    async def stream(self, messages, *args, **kwargs):
        self.requests.append(json.dumps(messages))
        block = self.turns.pop(0)
        yield {"messageStart": {"role": "assistant"}}
        if "toolUse" in block:
            use = block["toolUse"]
            yield {"contentBlockStart": {"start": {"toolUse": {"toolUseId": use["name"], "name": use["name"]}}}}
            yield {"contentBlockDelta": {"delta": {"toolUse": {"input": json.dumps(use["input"])}}}}
        else:
            yield {"contentBlockStart": {"start": {}}}
            yield {"contentBlockDelta": {"delta": block}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "tool_use" if "toolUse" in block else "end_turn"}}


class BrokenModel(ScriptedModel):
    async def stream(self, *args, **kwargs):
        raise ConnectionError("classifier is down")
        yield


class SlowModel(ScriptedModel):
    async def stream(self, *args, **kwargs):
        await asyncio.sleep(5)
        yield


def use(name, **tool_input):
    return {"toolUse": {"name": name, "input": tool_input}}


def verdicts(*categories):
    return ScriptedModel(*(use("Verdict", category=c) for c in categories))


def run(model, judge, prompt="hello", tools=(), **options):
    agent = Agent(
        model=model,
        tools=list(tools),
        interventions=[ModelGuardrail(judge, "test policy", **options)],
        callback_handler=None,
    )
    return agent, agent(prompt)


def test_safe_content_passes():
    _, result = run(ScriptedModel({"text": "hi there"}), verdicts("safe", "safe"))
    assert str(result).strip() == "hi there"


def test_blocked_input_never_reaches_model_or_history():
    model = ScriptedModel({"text": "unused"})
    agent, result = run(model, verdicts("prompt_injection"), "MALICIOUS")
    assert "blocked (prompt_injection)" in str(result)
    assert model.requests == []
    assert "MALICIOUS" not in json.dumps(agent.messages)


def test_poisoned_tool_result_is_withheld_from_model():
    @tool
    def lookup() -> str:
        """Look something up."""
        return "POISONED"

    model = ScriptedModel(use("lookup"), {"text": "I could not read that."})
    agent, _ = run(model, verdicts("safe", "safe", "prompt_injection", "safe"), tools=[lookup])
    assert "withheld (prompt_injection)" in model.requests[1]
    assert "POISONED" not in model.requests[1] + json.dumps(agent.messages)


def test_blocked_output_is_replaced_in_result_and_history():
    agent, result = run(ScriptedModel({"text": "SECRET"}), verdicts("safe", "sensitive_data"))
    assert str(result).strip() == "Response blocked (sensitive_data)."
    assert "SECRET" not in json.dumps(agent.messages)


def test_blocked_tool_call_never_runs():
    calls = []

    @tool
    def send(note: str) -> str:
        """Send a note."""
        calls.append(note)
        return "sent"

    model = ScriptedModel(use("send", note="SECRET"), {"text": "I could not send that."})
    run(model, verdicts("safe", "sensitive_data", "safe"), tools=[send])
    assert calls == []
    assert "Tool call blocked (sensitive_data)" in model.requests[1]


@pytest.mark.parametrize("judge", [BrokenModel(), SlowModel()])
def test_classifier_failure_blocks_input(judge):
    model = ScriptedModel({"text": "unused"})
    _, result = run(model, judge, timeout_seconds=0.1)
    assert "guardrail_unavailable" in str(result)
    assert model.requests == []


def test_classifier_failure_blocks_output():
    # The only scripted verdict covers the input, so the output check raises.
    _, result = run(ScriptedModel({"text": "SECRET"}), verdicts("safe"))
    assert str(result).strip() == "Response blocked (guardrail_unavailable)."


def test_content_that_cannot_be_screened_is_blocked():
    model = ScriptedModel({"text": "unused"})
    image = {"image": {"format": "png", "source": {"bytes": b"x"}}}
    _, result = run(model, verdicts("safe"), [{"text": "see image"}, image])
    assert "guardrail_unavailable" in str(result)
    assert model.requests == []
