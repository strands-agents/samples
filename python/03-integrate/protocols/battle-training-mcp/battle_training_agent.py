"""Strands Agents + battle.training Streamable HTTP MCP integration.

Connects a Strands Agent to the public battle.training Season 3 tactical tank
arena MCP server (https://api.battle.training/mcp, zero OAuth required) using
``strands.tools.mcp.MCPClient`` over Streamable HTTP transport.

Also includes a zero-dependency stdlib Streamable HTTP MCP client so anyone can
verify live tool discovery (21 arena tools) and leaderboard queries without
configuring LLM credentials:

    python battle_training_agent.py --live-mcp
    python battle_training_agent.py --agent --prompt "Summarize the top 5 ladder bots and Season 3 rules"
"""
from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

DEFAULT_MCP_URL = "https://api.battle.training/mcp"
MCP_PROTOCOL_VERSION = "2025-03-26"
USER_AGENT = "strands-battle-training-sample/1.0"

SYSTEM_PROMPT = (
    "You are a tactical arena analyst connected to the battle.training Season 3 "
    "MCP server. Use the discovered MCP tools (such as get_rules, get_ladder, "
    "list_maps, and create_session) to answer questions with live arena data "
    "and recommend concrete strategy improvements."
)


class MCPError(RuntimeError):
    """Raised when the remote MCP endpoint returns a transport or JSON-RPC error."""


def parse_streamable_http_body(raw: str, content_type: str = "") -> dict[str, Any]:
    """Parse either a plain JSON response or an SSE (`text/event-stream`) frame."""
    text = raw.strip()
    if not text:
        return {}
    if "text/event-stream" in content_type.lower() or text.startswith(("event:", "data:")):
        last_payload: dict[str, Any] | None = None
        for line in text.splitlines():
            if not line.startswith("data:"):
                continue
            chunk = line[5:].strip()
            if not chunk or chunk == "[DONE]":
                continue
            parsed = json.loads(chunk)
            if isinstance(parsed, dict):
                last_payload = parsed
        if last_payload is not None:
            return last_payload
        raise MCPError("SSE response contained no JSON-RPC data frames")
    parsed = json.loads(text)
    if not isinstance(parsed, dict):
        raise MCPError(f"Expected JSON object from MCP server, got {type(parsed).__name__}")
    return parsed


def extract_text_content(tool_result: dict[str, Any]) -> str:
    """Flatten MCP ``tools/call`` content blocks into readable text."""
    blocks = tool_result.get("content")
    if not isinstance(blocks, list):
        return json.dumps(tool_result, indent=2)
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, dict) and block.get("type") == "text":
            parts.append(str(block.get("text", "")))
        elif isinstance(block, dict):
            parts.append(json.dumps(block))
    return "\n".join(parts).strip()


@dataclass
class BattleTrainingMCPClient:
    """Lightweight stdlib Streamable HTTP JSON-RPC 2.0 client for battle.training."""

    url: str = DEFAULT_MCP_URL
    timeout_s: float = 20.0
    session_id: str | None = None
    _req_id: int = field(default=0, init=False, repr=False)

    def _next_id(self) -> int:
        self._req_id += 1
        return self._req_id

    def _post(self, payload: dict[str, Any]) -> dict[str, Any]:
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": USER_AGENT,
        }
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id

        req = urllib.request.Request(
            self.url,
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:  # nosec B310
                sid = resp.headers.get("Mcp-Session-Id") or resp.headers.get("mcp-session-id")
                if sid:
                    self.session_id = sid
                ctype = resp.headers.get("Content-Type", "")
                raw = resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:300]
            raise MCPError(f"HTTP {exc.code} from {self.url}: {body}") from exc
        except urllib.error.URLError as exc:
            raise MCPError(f"Connection failed for {self.url}: {exc.reason}") from exc

        data = parse_streamable_http_body(raw, ctype)
        if "error" in data:
            raise MCPError(f"JSON-RPC error: {data['error']}")
        return data

    def initialize(self) -> dict[str, Any]:
        """Perform the MCP Streamable HTTP handshake."""
        payload = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "initialize",
            "params": {
                "protocolVersion": MCP_PROTOCOL_VERSION,
                "capabilities": {},
                "clientInfo": {"name": "strands-battle-training-sample", "version": "1.0.0"},
            },
        }
        data = self._post(payload)
        return data.get("result", {})

    def list_tools(self) -> list[dict[str, Any]]:
        """Discover all arena tools exposed by the remote MCP server."""
        if not self.session_id:
            self.initialize()
        payload = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "tools/list",
            "params": {},
        }
        data = self._post(payload)
        tools = data.get("result", {}).get("tools", [])
        if not isinstance(tools, list):
            raise MCPError("Unexpected tools/list payload")
        return tools

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        """Invoke a single MCP tool by name."""
        if not self.session_id:
            self.initialize()
        payload = {
            "jsonrpc": "2.0",
            "id": self._next_id(),
            "method": "tools/call",
            "params": {"name": name, "arguments": arguments or {}},
        }
        data = self._post(payload)
        return data.get("result", {})


def build_strands_mcp_client(
    mcp_url: str = DEFAULT_MCP_URL,
    mcp_client_cls: Callable[..., Any] | None = None,
    transport_factory: Callable[..., Any] | None = None,
) -> Any:
    """Construct a Strands ``MCPClient`` bound to the battle.training Streamable HTTP URL."""
    if mcp_client_cls is None:
        from strands.tools.mcp import MCPClient

        mcp_client_cls = MCPClient
    if transport_factory is None:
        from mcp.client.streamable_http import streamablehttp_client

        transport_factory = streamablehttp_client
    return mcp_client_cls(lambda: transport_factory(mcp_url))


def run_strands_agent(
    prompt: str,
    mcp_url: str = DEFAULT_MCP_URL,
    model: str | None = None,
    agent_cls: Callable[..., Any] | None = None,
    mcp_client: Any | None = None,
) -> str:
    """Run a Strands Agent with live tools loaded from battle.training MCP."""
    if agent_cls is None:
        from strands import Agent

        agent_cls = Agent
    client = mcp_client if mcp_client is not None else build_strands_mcp_client(mcp_url)

    with client:
        tools = client.list_tools_sync()
        kwargs: dict[str, Any] = {
            "system_prompt": SYSTEM_PROMPT,
            "tools": tools,
        }
        if model:
            kwargs["model"] = model
        agent = agent_cls(**kwargs)
        result = agent(prompt)
        return str(result)


def inspect_live_arena(mcp_url: str = DEFAULT_MCP_URL, top_n: int = 5) -> dict[str, Any]:
    """Query the public battle.training MCP endpoint without any LLM keys."""
    client = BattleTrainingMCPClient(url=mcp_url)
    init_info = client.initialize()
    tools = client.list_tools()
    tool_names = [t.get("name", "") for t in tools if isinstance(t, dict)]

    top_entries: list[dict[str, Any]] = []
    if "get_ladder" in tool_names:
        ladder_res = client.call_tool("get_ladder", {})
        raw_ladder = extract_text_content(ladder_res)
        try:
            parsed_ladder = json.loads(raw_ladder)
            entries = parsed_ladder.get("entries", []) if isinstance(parsed_ladder, dict) else []
            top_entries = [
                {
                    "rank": e.get("rank"),
                    "bot": e.get("bot"),
                    "version": e.get("version"),
                    "rating": e.get("rating"),
                    "games": e.get("games"),
                }
                for e in entries[:top_n]
                if isinstance(e, dict)
            ]
        except json.JSONDecodeError:
            top_entries = [{"raw": raw_ladder[:400]}]

    return {
        "mcp_url": mcp_url,
        "server_info": init_info.get("serverInfo", {}),
        "protocol_version": init_info.get("protocolVersion", ""),
        "tool_count": len(tool_names),
        "tools": tool_names,
        "top_ladder": top_entries,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Strands Agents + battle.training Streamable HTTP MCP integration."
    )
    parser.add_argument("--mcp-url", default=DEFAULT_MCP_URL, help="Streamable HTTP MCP endpoint")
    parser.add_argument(
        "--live-mcp",
        action="store_true",
        help="Verify live MCP discovery and leaderboard query using stdlib (no LLM credentials needed)",
    )
    parser.add_argument(
        "--agent",
        action="store_true",
        help="Run the Strands Agent connected to battle.training MCP tools",
    )
    parser.add_argument("--model", default=None, help="Optional Strands model ID override")
    parser.add_argument(
        "--prompt",
        default="List the key battle.training Season 3 arena mechanics and summarize the current top 5 bots.",
        help="Prompt to pass to the Strands Agent when --agent is set",
    )
    parser.add_argument("--top-n", type=int, default=5, help="Number of ladder entries for --live-mcp")
    args = parser.parse_args(argv)

    if args.agent:
        output = run_strands_agent(prompt=args.prompt, mcp_url=args.mcp_url, model=args.model)
        print(output)
        return 0

    report = inspect_live_arena(mcp_url=args.mcp_url, top_n=args.top_n)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
