# Magic Hour MCP Integration

Connect a Strands Agent to [Magic Hour](https://magichour.ai)'s hosted remote Streamable HTTP MCP server (`https://mcp.magichour.ai/`) to generate and edit AI videos, images, and audio without running a local MCP server.

## Overview

[Magic Hour](https://magichour.ai) provides an AI media generation platform covering image-to-video, text-to-video, face swap, lip sync, video dubbing, character replacement, image generation and editing, and voice, sound effects, and music creation. Its hosted [MCP server](https://magichour.ai/mcp) exposes these workflows over **Streamable HTTP** (`https://mcp.magichour.ai/`) with an opt-in compact tool profile (`https://mcp.magichour.ai/?profile=core`) to keep agent tool context concise.

This sample connects `strands.tools.mcp.MCPClient` directly to Magic Hour's hosted MCP endpoint using `mcp.client.streamable_http.streamablehttp_client` and Bearer API key authentication.

## Prerequisites

- Python 3.10+
- Configured credentials for your Strands model provider (Amazon Bedrock by default; see [Strands Agents Model Providers](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/model-providers/))
- A Magic Hour API key from the [Magic Hour Developer Portal](https://magichour.ai/developer?tab=api-keys)

## Setup

1. Install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

2. Configure environment variables:

```bash
cp .env.example .env
```

Set `MAGIC_HOUR_API_KEY` in `.env` (or export it in your shell):

```bash
export MAGIC_HOUR_API_KEY="mhk_live_your_key_here"
```

Optionally override the MCP endpoint URL:

- `https://mcp.magichour.ai/?profile=core` (default): compact core tool profile
- `https://mcp.magichour.ai/`: full Magic Hour MCP tool catalog

## Usage

### 1. Verify connectivity and list available tools (no credits spent)

```bash
python magic_hour_agent.py --list-tools
```

### 2. Run a single prompt

Start with a read-only prompt (no credits spent):

```bash
python magic_hour_agent.py "List my recent Magic Hour projects to confirm the MCP connection works."
```

Or run a generation workflow (generation tools bill Magic Hour credits):

```bash
python magic_hour_agent.py "Generate a 16:9 cyberpunk rain street scene image and wait until the download URL is ready."
```

### 3. Interactive mode

Run without arguments for a multi-turn CLI session:

```bash
python magic_hour_agent.py
```

## Architecture

```
User Prompt
    │
    ▼
Strands Agent (Bedrock / configured model provider)
    │
    ▼  strands.tools.mcp.MCPClient (Streamable HTTP + Bearer auth)
https://mcp.magichour.ai/?profile=core
    │
    ├── Read-only account / project inspection tools
    ├── Media creation tools (image, video, face swap, lip sync, dubbing, audio)
    └── Async completion polling tools (wait_for_*_project -> signed media URL)
```

## Resources

- [Magic Hour](https://magichour.ai)
- [Magic Hour MCP Overview](https://magichour.ai/mcp)
- [Magic Hour API Documentation](https://docs.magichour.ai)
- [Magic Hour MCP Repository](https://github.com/magichourhq/magic-hour-mcp)
- [Strands Agents MCP Tools Documentation](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/tools/mcp-tools/)
