# Magic Hour MCP Integration

Connect a Strands Agent to [Magic Hour](https://magichour.ai)'s hosted remote Streamable HTTP MCP server (`https://mcp.magichour.ai/`) to generate and edit AI videos, images, and audio without running a local MCP server.

## Overview

[Magic Hour](https://magichour.ai) provides an AI media generation platform covering image-to-video, text-to-video, face swap, lip sync, video dubbing, character replacement, image generation and editing, and voice, sound effects, and music creation. Its hosted [MCP server](https://magichour.ai/mcp) exposes these workflows over **Streamable HTTP** (`https://mcp.magichour.ai/`) with an opt-in compact tool profile (`https://mcp.magichour.ai/?profile=core`) to keep agent tool context concise.

This sample connects `strands.tools.mcp.MCPClient` directly to Magic Hour's hosted MCP endpoint using `mcp.client.streamable_http.streamablehttp_client` and Bearer API key authentication.

## Prerequisites

Use Python 3.10 or later. You can list the tools before setting up either account.
To run prompts, configure a [Strands model provider](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/model-providers/) (Amazon Bedrock by default) and get a [Magic Hour API key](https://magichour.ai/developer?tab=api-keys).

## Setup

Install the dependencies and list the public tools.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python magic_hour_agent.py --list-tools
```

This checks the connection without sending an API key or calling a model. Discovery alone cannot verify your key.

For prompts, copy the example and set `MAGIC_HOUR_API_KEY` in the local `.env` file. Keep that file private.

```bash
cp .env.example .env
```

The default `MAGIC_HOUR_MCP_URL` is `https://mcp.magichour.ai/?profile=core`. It includes `ping`, creation tools and project waits. Use `https://mcp.magichour.ai/` for the full catalog, including credit estimates and `list_video_projects`.

## Usage

### Run a single prompt

Your model provider may charge for prompts. This first prompt uses a read-only tool available in both catalogs. It does not spend Magic Hour credits.

```bash
python magic_hour_agent.py "Call only ping and report whether the Magic Hour server responded."
```

This optional image generation spends Magic Hour credits. Save the project ID before retrying a timed-out wait.

```bash
python magic_hour_agent.py "Generate a 16:9 cyberpunk rain street scene image once. Report the project ID and wait until the download URL is ready."
```

### Resume a project

Replace `YOUR_IMAGE_PROJECT_ID` with the saved ID. If you lost the ID, check [My Library](https://magichour.ai/my-library) before starting another generation.

```bash
python magic_hour_agent.py "Call only wait_for_image_project with id YOUR_IMAGE_PROJECT_ID. Report the status and return the exact URL if complete."
```

Use `wait_for_video_project` or `wait_for_audio_project` for the corresponding media type. Keep signed URLs private.

### Interactive mode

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
- [Strands MCP client example](https://docs.magichour.ai/integration/strands-agents) (the full example creates an image if you have no saved project)
- [Magic Hour API Documentation](https://docs.magichour.ai)
- [Magic Hour MCP Repository](https://github.com/magichourhq/magic-hour-mcp)
- [Strands Agents MCP Tools Documentation](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/tools/mcp-tools/)
