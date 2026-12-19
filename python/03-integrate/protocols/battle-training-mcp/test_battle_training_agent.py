"""Offline unit tests for the Strands Agents + battle.training MCP sample."""
from __future__ import annotations

import json
import unittest
from typing import Self
from unittest.mock import MagicMock, patch

from battle_training_agent import (
    DEFAULT_MCP_URL,
    BattleTrainingMCPClient,
    MCPError,
    build_strands_mcp_client,
    extract_text_content,
    parse_streamable_http_body,
    run_strands_agent,
)


class FakeHTTPResponse:
    def __init__(self, body: str, content_type: str = "application/json", session_id: str | None = None):
        self._body = body.encode("utf-8")
        self.headers = {"Content-Type": content_type}
        if session_id:
            self.headers["Mcp-Session-Id"] = session_id

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *args: object) -> None:
        return None


class TestBattleTrainingStrandsSample(unittest.TestCase):
    def test_parse_plain_json_and_sse_frames(self) -> None:
        plain = parse_streamable_http_body('{"jsonrpc":"2.0","id":1,"result":{"ok":true}}')
        self.assertEqual(plain["result"]["ok"], True)

        sse = (
            "event: message\n"
            'data: {"jsonrpc":"2.0","id":1,"result":{"tools":[{"name":"get_ladder"}]}}\n\n'
        )
        parsed = parse_streamable_http_body(sse, "text/event-stream")
        self.assertEqual(parsed["result"]["tools"][0]["name"], "get_ladder")

        with self.assertRaises(MCPError):
            parse_streamable_http_body("event: ping\n\n", "text/event-stream")

    def test_extract_text_content(self) -> None:
        res = {"content": [{"type": "text", "text": "Rank 1: bot-a"}, {"type": "text", "text": "Rank 2: bot-b"}]}
        self.assertEqual(extract_text_content(res), "Rank 1: bot-a\nRank 2: bot-b")

    def test_mcp_client_handshake_and_session_header(self) -> None:
        responses = [
            FakeHTTPResponse(
                json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"serverInfo": {"name": "battle.training"}}}),
                session_id="sess-123",
            ),
            FakeHTTPResponse(
                json.dumps({"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "get_ladder"}, {"name": "get_rules"}]}}),
            ),
        ]
        captured_headers: list[dict[str, str]] = []

        def fake_urlopen(req, timeout=20.0):
            captured_headers.append(dict(req.header_items()))
            return responses.pop(0)

        client = BattleTrainingMCPClient(url=DEFAULT_MCP_URL)
        with patch("urllib.request.urlopen", side_effect=fake_urlopen):
            init_res = client.initialize()
            tools = client.list_tools()

        self.assertEqual(init_res["serverInfo"]["name"], "battle.training")
        self.assertEqual(client.session_id, "sess-123")
        self.assertEqual([t["name"] for t in tools], ["get_ladder", "get_rules"])
        self.assertEqual(captured_headers[1].get("Mcp-session-id"), "sess-123")

    def test_build_strands_mcp_client_binds_transport_url(self) -> None:
        seen: dict[str, object] = {}

        class FakeMCPClient:
            def __init__(self, transport_callable):
                seen["transport_result"] = transport_callable()

        def fake_transport(url: str) -> str:
            return f"streamable:{url}"

        build_strands_mcp_client(
            mcp_url="https://api.battle.training/mcp",
            mcp_client_cls=FakeMCPClient,
            transport_factory=fake_transport,
        )
        self.assertEqual(seen["transport_result"], "streamable:https://api.battle.training/mcp")

    def test_run_strands_agent_loads_mcp_tools(self) -> None:
        fake_tools = ["tool_get_ladder", "tool_get_rules"]
        fake_mcp = MagicMock()
        fake_mcp.__enter__.return_value = fake_mcp
        fake_mcp.list_tools_sync.return_value = fake_tools

        captured: dict[str, object] = {}

        class FakeAgent:
            def __init__(self, **kwargs):
                captured["init"] = kwargs

            def __call__(self, prompt: str) -> str:
                captured["prompt"] = prompt
                return "Top bot: extra-vanguard"

        out = run_strands_agent(
            prompt="Check ladder",
            model="us.anthropic.claude-sonnet-4-20250514-v1:0",
            agent_cls=FakeAgent,
            mcp_client=fake_mcp,
        )
        self.assertEqual(out, "Top bot: extra-vanguard")
        self.assertEqual(captured["init"]["tools"], fake_tools)
        self.assertEqual(captured["init"]["model"], "us.anthropic.claude-sonnet-4-20250514-v1:0")
        self.assertEqual(captured["prompt"], "Check ladder")


if __name__ == "__main__":
    unittest.main()
