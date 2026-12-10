"""Lesson 14: verify a deployed support service through its public contract."""

from __future__ import annotations

import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from production_support import SmokeResult, release_decision


def request_json(
    base_url: str,
    path: str,
    *,
    method: str = "GET",
    payload: dict[str, str] | None = None,
    api_key: str | None = None,
) -> tuple[int, dict]:
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    headers = {"content-type": "application/json"}
    if api_key is not None:
        headers["authorization"] = f"Bearer {api_key}"
    request = Request(
        f"{base_url.rstrip('/')}{path}",
        data=body,
        method=method,
        headers=headers,
    )
    with urlopen(request, timeout=30) as response:
        return response.status, json.load(response)


def main() -> None:
    base_url = os.getenv("APP_URL", "http://127.0.0.1:8000")
    api_key = os.getenv("SUPPORT_API_KEY")
    checks: list[SmokeResult] = []

    try:
        status, body = request_json(base_url, "/health")
        checks.append(SmokeResult("liveness", status == 200 and body.get("status") == "ok", str(body)))

        status, body = request_json(base_url, "/ready")
        checks.append(SmokeResult("readiness", status == 200 and body.get("status") == "ready", str(body)))

        status, body = request_json(base_url, "/ping")
        checks.append(
            SmokeResult(
                "AgentCore health contract",
                status == 200 and body.get("status") == "Healthy",
                str(body),
            )
        )

        status, body = request_json(
            base_url,
            "/api/chat",
            method="POST",
            payload={"chat": "smoke-test", "message": "Briefly explain how you can help with an order."},
            api_key=api_key,
        )
        checks.append(SmokeResult("chat contract", status == 200 and "text" in body and "ui" in body, str(body)))
    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        checks.append(SmokeResult("service request", False, str(error)))

    for check in checks:
        print(f"{'PASS' if check.passed else 'FAIL'} {check.name}: {check.detail}")

    decision = release_decision(checks)
    print(f"release decision: {decision}")
    if decision != "promote":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
