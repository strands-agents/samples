"""Capability-gated tool calls: the model asks, the engine decides.

Every tool call passes a hook before it runs. The hook checks the caller's
capability for that tool against a policy held outside the model, and a call the
caller does not hold is cancelled with the reason. Each decision is signed with
ML-DSA-87 and can be checked later by anyone holding the issuer's public key.

Run the offline demo (no model, no AWS credentials):

    python capability_gate.py --demo

Run the agent against Amazon Ergo on Bedrock:

    python capability_gate.py
"""

from __future__ import annotations

import argparse
import json
from typing import Any

from strands import Agent, tool
from strands.hooks.events import BeforeToolCallEvent
from strands.models import BedrockModel
from strands.plugins import Plugin, hook
from ube_foundation import PqcKeyPair, PqcVerifier, TrustEngine

MODEL_ID = "amazon-ergo-1-0"


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


class CapabilityGate(Plugin):
    """Cancels tool calls the caller has no capability for, and signs the decision."""

    name = "capability-gate"

    def __init__(self, actor: str, grants: list[str]) -> None:
        self.actor = actor
        self.key = PqcKeyPair()
        self.engine = TrustEngine()
        self.engine.register_pqc_identity_key(actor, self.key.get_public_key_bytes())
        for capability in grants:
            self.engine.grant(actor, capability)
        self.decisions: list[dict[str, Any]] = []
        super().__init__()

    def public_key_hex(self) -> str:
        return self.key.public_key_hex()

    def decide(self, tool_name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
        request = {
            "id": f"{self.actor}-{len(self.decisions)}",
            "actor": self.actor,
            "capability": f"tool.{tool_name}",
            "action": "invoke",
            "input": tool_input,
        }
        verdict = json.loads(self.engine.evaluate(json.dumps(request)))
        record = {
            "schema": "nti.decision/1",
            "request": request,
            "verdict": verdict["decision"].upper(),
            "reason": verdict["reason"],
        }
        record["signature"] = self.key.sign(canonical(record))
        self.decisions.append(record)
        return record

    @hook
    def before_tool_call(self, event: BeforeToolCallEvent) -> None:
        record = self.decide(event.tool_use["name"], event.tool_use.get("input") or {})
        if record["verdict"] != "ALLOW":
            event.cancel_tool = (
                f"Denied by NTI: {record['request']['capability']} ({record['reason']})"
            )


def verify(record: dict[str, Any], public_key_hex: str) -> bool:
    body = {k: v for k, v in record.items() if k != "signature"}
    return PqcVerifier.from_public_key_hex(public_key_hex).verify(
        canonical(body), record["signature"]
    )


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

    print("\nverify with the public key only:")
    for record in gate.decisions:
        print(f"  {record['request']['capability']:24} {verify(record, gate.public_key_hex())}")

    forged = dict(gate.decisions[-1])
    forged["verdict"] = "ALLOW"
    print(f"  {'forged DENY -> ALLOW':24} {verify(forged, gate.public_key_hex())}")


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
        print(f"  {record['request']['capability']:24} {record['verdict']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--demo", action="store_true", help="run without a model")
    args = parser.parse_args()
    demo() if args.demo else run_agent()
