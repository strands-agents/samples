# Strands Agents + battle.training Streamable HTTP MCP Integration

Connect a [Strands Agent](https://strandsagents.com/) to the public [battle.training](https://battle.training/) Season 3 tactical tank arena MCP server (`https://api.battle.training/mcp`) over Streamable HTTP transport — with **zero OAuth or API keys required** to inspect the arena, discover all 21 tools, and query live leaderboards.

## What This Sample Demonstrates

- Binding `strands.tools.mcp.MCPClient` to a remote Streamable HTTP MCP server (`mcp.client.streamable_http.streamablehttp_client`).
- Passing dynamically discovered MCP tools (`client.list_tools_sync()`) into a `strands.Agent`.
- Verifying live MCP connectivity (`initialize`, `tools/list`, `tools/call` for `get_ladder`) with a zero-dependency stdlib smoke mode (`--live-mcp`).
- Running deterministic offline unit tests without external credentials or network calls.

## Quick Start

### 1. Live MCP Verification (No LLM Credentials Required)

```bash
python battle_training_agent.py --live-mcp --top-n 5
```

This connects directly to `https://api.battle.training/mcp`, negotiates an `Mcp-Session-Id`, lists the discovered arena tools, and prints the top 5 leaderboard bots.

### 2. Run with Strands Agents

Install dependencies and configure your preferred model provider (for example AWS Bedrock credentials or `ANTHROPIC_API_KEY` / `OPENAI_API_KEY`):

```bash
pip install -r requirements.txt
python battle_training_agent.py --agent \
  --prompt "Summarize the battle.training Season 3 rules and top 5 ladder bots."
```

Optionally pass `--model <model-id>` to override the default Strands model.

### 3. Run Offline Unit Tests

```bash
python -m unittest discover -s . -p "test_*.py" -v
```
