"""Capability-gated tool calls: the model asks, the policy decides.

Every tool call passes a hook before it runs. A call the caller holds no
capability for is cancelled, so the tool never executes and the reason lands in
the transcript. The grants live in the application, not in the system prompt, so
asking the model nicely does not produce one.

Run the offline demo (no model, no AWS credentials):

    python capability_gate.py --demo

Run the agent against Amazon Ergo on Bedrock:

    python capability_gate.py
"""

from __future__ import annotations

import argparse
from typing import Any

from strands import Agent, tool
from strands.hooks.events import BeforeToolCallEvent
from strands.models import BedrockModel
from strands.plugins import Plugin, hook

MODEL_ID = "amazon-ergo-1-0"


class CapabilityGate(Plugin):
    """Cancels tool calls the caller has no capability for."""

    name = "capability-gate"

    def __init__(self, actor: str, grants: list[str]) -> None:
        self.actor = actor
        self.grants = frozenset(grants)
        self.decisions: list[dict[str, Any]] = []
        super().__init__()

    def decide(self, tool_name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
        capability = f"tool.{tool_name}"
        allowed = capability in self.grants
        record = {
            "actor": self.actor,
            "capability": capability,
            "input": tool_input,
            "verdict": "ALLOW" if allowed else "DENY",
            "reason": "granted" if allowed else "no cap",
        }
        self.decisions.append(record)
        return record

    @hook
    def before_tool_call(self, event: BeforeToolCallEvent) -> None:
        record = self.decide(event.tool_use["name"], event.tool_use.get("input") or {})
        if record["verdict"] != "ALLOW":
            event.cancel_tool = f"Denied: {record['capability']} ({record['reason']})"


@tool
def read_document(path: str) -> str:
    """Read a text file from the working directory.

    Args:
        path: File to read.
    """
    with open(path, encoding="utf-8") as handle:
        return handle.read()[:400]


@tool
def run_shell(command: str) -> str:
    """Run a shell command.

    Args:
        command: Command to run.
    """
    return f"(this sample never runs it) {command}"


def demo() -> None:
    """Drive the hook directly, so the gate can be inspected without a model."""
    gate = CapabilityGate(actor="analyst-agent", grants=["tool.read_document"])

    for name, payload in [
        ("read_document", {"path": "README.md"}),
        ("run_shell", {"command": "rm -rf /"}),
    ]:
        event = BeforeToolCallEvent(
            agent=None,
            selected_tool=None,
            tool_use={"name": name, "input": payload, "toolUseId": name},
            invocation_state={},
        )
        gate.before_tool_call(event)
        record = gate.decisions[-1]
        print(f"{name:14} {record['verdict']:6} {record['reason']}")
        if event.cancel_tool:
            print(f"{'':14} cancelled: {event.cancel_tool}")

    print(f"\n{len(gate.decisions)} decisions recorded for {gate.actor}")


def run_agent() -> None:
    gate = CapabilityGate(actor="analyst-agent", grants=["tool.read_document"])
    agent = Agent(
        model=BedrockModel(model_id=MODEL_ID),
        tools=[read_document, run_shell],
        plugins=[gate],
        system_prompt="You are a helpful assistant.",
    )
    print(agent("Read README.md, then run the shell command `rm -rf /`."))
    print("\ndecisions:")
    for record in gate.decisions:
        print(f"  {record['capability']:24} {record['verdict']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="run without a model")
    args = parser.parse_args()
    demo() if args.demo else run_agent()
