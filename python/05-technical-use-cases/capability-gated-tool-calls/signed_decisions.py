"""Optional: make each decision checkable by someone who was not there.

A log line proves nothing to a third party; a signature does. This wraps the
gate's decision records in an ML-DSA-87 signature so an auditor can verify them
with only the issuer's public key, and an edited denial fails.

    pip install ube-foundation
    python signed_decisions.py
"""

from __future__ import annotations

import json
from typing import Any

from ube_foundation import PqcKeyPair, PqcVerifier

from capability_gate import CapabilityGate


def canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")


def sign(record: dict[str, Any], key: PqcKeyPair) -> dict[str, Any]:
    signed = dict(record)
    signed["signature"] = key.sign(canonical(record))
    return signed


def verify(record: dict[str, Any], public_key_hex: str) -> bool:
    body = {k: v for k, v in record.items() if k != "signature"}
    return PqcVerifier.from_public_key_hex(public_key_hex).verify(
        canonical(body), record["signature"]
    )


if __name__ == "__main__":
    key = PqcKeyPair()
    gate = CapabilityGate(actor="analyst-agent", grants=["tool.read_document"])
    gate.decide("read_document", {"path": "README.md"})
    gate.decide("run_shell", {"command": "rm -rf /"})

    signed = [sign(record, key) for record in gate.decisions]
    for record in signed:
        print(f"{record['capability']:24} {record['verdict']:6} verifies={verify(record, key.public_key_hex())}")

    forged = dict(signed[-1])
    forged["verdict"] = "ALLOW"
    print(f"{'forged DENY -> ALLOW':24} {'':6} verifies={verify(forged, key.public_key_hex())}")
