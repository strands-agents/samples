"""Strands Agent connected to Magic Hour's hosted Streamable HTTP MCP server."""

from __future__ import annotations

import argparse
import os
import sys

from dotenv import load_dotenv
from mcp.client.streamable_http import streamablehttp_client
from strands import Agent
from strands.tools.mcp import MCPClient

DEFAULT_MAGIC_HOUR_MCP_URL = "https://mcp.magichour.ai/?profile=core"

SYSTEM_PROMPT = (
    "You create and edit AI images, videos, and audio using Magic Hour MCP tools. "
    "Call each creation tool at most once per user request because generation bills credits. "
    "When given an existing project ID for a status check, use only the matching wait tool. "
    "Omit resolution unless the user explicitly asks for a specific resolution so each tool uses its default. "
    "Retain the returned project ID, poll with the matching wait_for_*_project tool until a terminal state, "
    "and return the exact signed download URL."
)


def build_mcp_client(mcp_url: str, api_key: str) -> MCPClient:
    """Create a Strands MCPClient for Magic Hour's hosted Streamable HTTP endpoint."""
    return MCPClient(
        lambda: streamablehttp_client(
            url=mcp_url,
            headers={"Authorization": f"Bearer {api_key}"} if api_key else {},
        )
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run a Strands Agent with Magic Hour's hosted Streamable HTTP MCP server."
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        help="Optional single prompt to run. Omit to start an interactive session.",
    )
    parser.add_argument(
        "--list-tools",
        action="store_true",
        help="List public tools without sending a Magic Hour key or invoking a model.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = parse_args(argv)

    api_key = "" if args.list_tools else os.getenv("MAGIC_HOUR_API_KEY", "").strip()
    if not args.list_tools and not api_key:
        print(
            "Error: MAGIC_HOUR_API_KEY is required. "
            "Create one at https://magichour.ai/developer?tab=api-keys",
            file=sys.stderr,
        )
        return 1

    mcp_url = os.getenv("MAGIC_HOUR_MCP_URL", DEFAULT_MAGIC_HOUR_MCP_URL).strip()
    if mcp_url not in (DEFAULT_MAGIC_HOUR_MCP_URL, "https://mcp.magichour.ai/", "https://mcp.magichour.ai"):
        print(
            "Error: Use https://mcp.magichour.ai/ or https://mcp.magichour.ai/?profile=core.",
            file=sys.stderr,
        )
        return 1

    mcp_client = build_mcp_client(mcp_url, api_key)

    with mcp_client:
        tools = mcp_client.list_tools_sync()
        if not tools:
            print(
                f"Error: No tools discovered from Magic Hour MCP server at {mcp_url}. "
                "Check the endpoint and network connection.",
                file=sys.stderr,
            )
            return 1

        if args.list_tools:
            print(f"Discovered {len(tools)} Magic Hour MCP tools from {mcp_url}:")
            for tool in tools:
                print(f"  - {tool.tool_name}")
            return 0

        agent = Agent(system_prompt=SYSTEM_PROMPT, tools=tools)

        if args.prompt:
            agent(args.prompt)
            return 0

        print("Magic Hour MCP Agent ready. Type 'exit' or 'quit' to stop.")
        while True:
            try:
                user_input = input("\nYou: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                return 0

            if not user_input:
                continue
            if user_input.lower() in {"exit", "quit"}:
                return 0

            agent(user_input)


if __name__ == "__main__":
    raise SystemExit(main())
