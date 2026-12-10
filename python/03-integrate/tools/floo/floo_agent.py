#!/usr/bin/env python3
"""
Ship and Run Apps with Floo - Floo MCP Server Sample

A conversational agent that connects a Strands agent to Floo's remote MCP
server, so the agent can build and run production web apps through Floo's
tools: hosting, Postgres, auth, scheduled jobs and storage, managed through
MCP.

The sample follows the same MCPClient pattern as the Neptune MCP sample in
python/03-integrate/databases/, swapping the stdio transport for Streamable
HTTP against Floo's hosted endpoint, authenticated with a Floo API key.

Prerequisites:
    - AWS credentials configured for Amazon Bedrock access
    - FLOO_KEY environment variable (your Floo API key)

Usage:
    python floo_agent.py
    python floo_agent.py "List my Floo apps and their latest deploy status"
"""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()  # Load environment variables from .env file

from mcp.client.streamable_http import streamablehttp_client
from strands import Agent
from strands.models.bedrock import BedrockModel
from strands.tools.mcp import MCPClient

FLOO_MCP_URL = "https://api.getfloo.com/mcp"


def load_system_prompt() -> str:
    """Load system prompt from .prompt file."""
    prompt_file = Path(__file__).parent / ".prompt"
    if prompt_file.exists():
        return prompt_file.read_text(encoding="utf-8")
    raise FileNotFoundError(f"System prompt file not found: {prompt_file}")


def create_floo_client() -> MCPClient:
    """Create an MCP client for Floo's remote MCP server (Streamable HTTP)."""
    floo_key = os.getenv("FLOO_KEY")
    if not floo_key:
        raise EnvironmentError(
            "FLOO_KEY is not set. Copy .env.example to .env and add your Floo API key."
        )

    return MCPClient(
        lambda: streamablehttp_client(
            FLOO_MCP_URL,
            headers={"Authorization": f"Bearer {floo_key}"},
        )
    )


def run_query(floo_client: MCPClient, query: str) -> str:
    """Run one query against an agent backed by the Floo MCP tools."""
    with floo_client:
        tools = floo_client.list_tools_sync()

        model = BedrockModel(
            model_id="us.anthropic.claude-sonnet-4-5-20250929-v1:0",
            region_name=os.getenv("AWS_REGION", "us-west-2"),
            max_tokens=8192,
        )

        agent = Agent(
            model=model,
            system_prompt=load_system_prompt(),
            tools=tools,
        )

        response = agent(query)
        return str(response)


def interactive_mode(floo_client: MCPClient):
    """Run the agent in interactive mode for multiple queries."""
    print("\nInteractive Mode - Enter what you want to build or check on Floo.")
    print("Type 'quit' or 'exit' to end the session.\n")

    while True:
        try:
            query = input("Floo Query: ").strip()

            if not query:
                continue

            if query.lower() in ["quit", "exit", "bye", "q"]:
                print("Goodbye!")
                break

            run_query(floo_client, query)
            print("\n--- Done ---\n")

        except KeyboardInterrupt:
            print("\nSession interrupted. Goodbye!")
            break
        except EOFError:
            print("\nGoodbye!")
            break


def main():
    """Main entry point for the Floo MCP sample."""
    print("Ship and Run Apps with Floo")
    print("===========================")
    print("Connecting a Strands agent to Floo's remote MCP server at")
    print(f"{FLOO_MCP_URL} (Streamable HTTP, FLOO_KEY bearer auth).\n")

    floo_client = create_floo_client()

    # Check for command-line query
    if len(sys.argv) > 1:
        query = " ".join(sys.argv[1:])
        run_query(floo_client, query)
    else:
        print("Options:")
        print("  1. Run demo query (list apps and their deploy status)")
        print("  2. Enter interactive mode")

        try:
            choice = input("\nEnter choice (1/2): ").strip()

            if choice == "2":
                interactive_mode(floo_client)
            else:
                demo_query = (
                    "List my Floo apps and summarize the latest deploy status of each one."
                )
                run_query(floo_client, demo_query)

        except KeyboardInterrupt:
            print("\nGoodbye!")
        except EOFError:
            print("\nGoodbye!")


if __name__ == "__main__":
    main()
