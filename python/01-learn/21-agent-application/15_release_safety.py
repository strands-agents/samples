"""Lesson 15: make promotion, rollback, and cleanup explicit."""

from dataclasses import asdict
from pathlib import Path

from production_support import SmokeResult, release_decision

checks = [
    SmokeResult("liveness", True, "GET /health returned 200"),
    SmokeResult("readiness", True, "GET /ready returned 200"),
    SmokeResult("AgentCore health contract", True, "GET /ping returned Healthy"),
    SmokeResult("chat contract", True, "POST /api/chat returned text and ui"),
]

print({"checks": [asdict(check) for check in checks]})
print({"decision": release_decision(checks)})
print(
    {
        "rollback": "restore the previous immutable image tag",
        "cleanup": [
            str(Path(".workshop-sessions")),
            str(Path(".workshop-memory")),
            "the failed image tag after rollback verification",
        ],
    }
)
