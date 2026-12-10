# Ship and Run Apps with Floo MCP

A Strands agent that connects to Floo's remote MCP server to build and run production web apps: hosting, Postgres, auth, scheduled jobs and storage, managed through MCP.

## Overview

[Floo](https://getfloo.com/) is a platform for building and running production web apps with your agent. Its remote MCP server at `https://api.getfloo.com/mcp` (Streamable HTTP) exposes 40 tools for creating and deploying apps, provisioning Postgres, configuring auth, scheduled jobs and storage, and reading logs. This sample connects a Strands agent to that server with `MCPClient` and the `streamablehttp_client` transport, authenticated with a Floo API key, so a single prompt can inspect, build, and deploy an app on Floo.

| Information            | Details                                                    |
|------------------------|------------------------------------------------------------|
| **Agent Architecture** | Single-agent                                               |
| **Native Tools**       | None                                                       |
| **Custom Tools**       | None                                                       |
| **MCP Servers**        | Floo (`https://api.getfloo.com/mcp`, Streamable HTTP)      |
| **Use Case Vertical**  | Developer tools / deployment                               |
| **Complexity**         | Basic                                                      |
| **Model Provider**     | Amazon Bedrock                                             |
| **SDK Used**           | Strands Agents SDK, MCP Python SDK                         |

### Key Features

- Remote MCP over Streamable HTTP, no local server to install or run
- Bearer auth with a Floo API key (`FLOO_KEY`), the same pattern the Exa sample uses for its API key
- All Floo tools are loaded dynamically with `list_tools_sync()`, so new Floo tools appear without code changes

## Prerequisites

1. **Python 3.11+** - Required Python version
2. **[uv](https://docs.astral.sh/uv/getting-started/installation/)** - Fast Python package manager
3. **AWS Credentials** - Configure AWS CLI for Amazon Bedrock access:
   ```bash
   aws configure
   ```
4. **Floo API Key** - Get one from your Floo account settings, and see the [Floo MCP guide](https://getfloo.com/docs/guides/mcp)

## Getting Started

1. Copy the `.env.example` file to `.env`:
   ```bash
   cp .env.example .env
   ```

2. Edit the `.env` file and add your Floo API key:
   ```bash
   FLOO_KEY=your-floo-api-key-here
   ```

3. Run the agent:

   **Using uv (recommended)**
   ```bash
   uv run floo_agent.py

   # Or with a specific query
   uv run floo_agent.py "List my Floo apps and their latest deploy status"
   ```

   **Using pip**
   ```bash
   pip install strands-agents mcp boto3 python-dotenv
   python floo_agent.py
   ```

## Usage Options

### Interactive Mode

Run without arguments and choose option 2 to enter interactive mode, then ask for app changes in plain language, for example "create a new app called notes-api and deploy it".

### Single Query Mode

Pass your request as an argument:

```bash
uv run floo_agent.py "Show the recent logs for my app"
```

## Project Structure

```
floo/
├── floo_agent.py    # Main agent wired to the Floo MCP server
├── .prompt          # System prompt for the agent
├── .env.example     # Environment variables template (FLOO_KEY)
├── pyproject.toml   # Project dependencies (uv)
└── README.md        # This file
```

## Dependencies

- **strands-agents** - Strands Agents open source framework
- **mcp** - MCP Python SDK (`streamablehttp_client` transport)
- **boto3** - AWS SDK for Amazon Bedrock integration
- **python-dotenv** - Loads `FLOO_KEY` from `.env`

## Resources

- [Strands Agents SDK](https://strandsagents.com)
- [Strands MCP tools guide](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/tools/mcp-tools/)
- [Floo MCP guide](https://getfloo.com/docs/guides/mcp)
- [Amazon Bedrock](https://aws.amazon.com/bedrock/)

## Security

This sample uses [Amazon Bedrock](https://aws.amazon.com/bedrock/) for model inference. This is a non-production example.

### Credential Management

Store API keys (such as `FLOO_KEY`) securely using environment variables and never commit them to source control. For production deployments, consider using [AWS Secrets Manager](https://aws.amazon.com/secrets-manager/) to manage sensitive credentials.

### Third-Party Services

[Floo](https://getfloo.com/) is a third-party service. Review Floo's terms of service before using it. Floo offers a 7-day free trial.

## Disclaimer

This sample is provided for educational and demonstration purposes only. It is not intended for production use without further development, testing, and hardening.
