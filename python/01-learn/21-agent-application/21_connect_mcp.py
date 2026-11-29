"""Lesson 21: expose a local shipping-policy tool through MCP."""

from __future__ import annotations

import os
import sys

from mcp import StdioServerParameters, stdio_client
from mcp.server.fastmcp import FastMCP
from strands import Agent
from strands.tools.mcp import MCPClient

server = FastMCP("shipping-policy")


@server.tool()
def shipping_policy(status: str) -> str:
    """Return the support policy for an order status."""

    if status.lower() == "in transit":
        return "Wait through the expected delivery date, then offer support escalation."
    return "Confirm the order record before recommending a next action."


def run_client() -> None:
    parameters = StdioServerParameters(
        command=sys.executable,
        args=[str(__file__), "--server"],
    )
    with MCPClient(lambda: stdio_client(parameters)) as mcp_client:
        agent = Agent(
            model=os.getenv("MODEL_ID", "global.anthropic.claude-sonnet-4-6"),
            system_prompt="Use the MCP shipping-policy tool before recommending a next action.",
            tools=[mcp_client],
            callback_handler=None,
        )
        print(agent("What should Riley do while ORD-123 is in transit?"))


if __name__ == "__main__":
    if "--server" in sys.argv:
        server.run(transport="stdio")
    else:
        run_client()
