<div align="center">
  <div>
    <a href="https://strandsagents.com">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="https://strandsagents.com/latest/assets/wordmark-github-dark.svg">
        <img src="https://strandsagents.com/latest/assets/wordmark-github-light.svg" alt="Strands" width="320">
      </picture>
    </a>
  </div>

  <h1>
    Strands Agents Samples
  </h1>

  <h2>
    A model-driven approach to building AI agents in just a few lines of code.
  </h2>

  <div align="center">
    <a href="https://github.com/strands-agents/samples/graphs/commit-activity"><img alt="GitHub commit activity" src="https://img.shields.io/github/commit-activity/m/strands-agents/samples"/></a>
    <a href="https://github.com/strands-agents/samples/issues"><img alt="GitHub open issues" src="https://img.shields.io/github/issues/strands-agents/samples"/></a>
    <a href="https://github.com/strands-agents/samples/pulls"><img alt="GitHub open pull requests" src="https://img.shields.io/github/issues-pr/strands-agents/samples"/></a>
    <a href="https://github.com/strands-agents/samples/blob/main/LICENSE"><img alt="License" src="https://img.shields.io/github/license/strands-agents/samples"/></a>
    <a href="https://discord.gg/strands"><img alt="Strands Discord" src="https://img.shields.io/badge/Discord-Strands-5865F2?logo=discord&logoColor=white"/></a>
  </div>
  
  <p>
    <a href="https://strandsagents.com/">Documentation</a>
    ◆ <a href="https://github.com/strands-agents/samples">Samples</a>
    ◆ <a href="https://github.com/strands-agents/harness-sdk/tree/main/strands-cli">CLI</a>
    ◆ <a href="https://github.com/strands-agents/harness-sdk/tree/main/strands-mcp">MCP Server</a>
    <br>
    Harness (<a href="https://github.com/strands-agents/harness-sdk/tree/main/harness-py">Python</a>, <a href="https://github.com/strands-agents/harness-sdk/tree/main/harness-ts">TypeScript</a>)
    ◆ SDK (<a href="https://github.com/strands-agents/harness-sdk/tree/main/strands-py">Python</a>, <a href="https://github.com/strands-agents/harness-sdk/tree/main/strands-ts">TypeScript</a>, <a href="https://github.com/strands-agents/harness-sdk/tree/main/strands-rs">Rust</a>)
    ◆ <a href="https://github.com/strands-agents/box">Box</a>
    ◆ <a href="https://github.com/strands-agents/shell">Shell</a>
    ◆ <a href="https://github.com/strands-agents/evals">Evals</a>
    ◆ <a href="https://github.com/strands-labs">Labs</a>
  </p>
</div>

Welcome to the Strands Agents Samples repository!

Explore easy-to-use examples to get started with <a href="https://strandsagents.com">Strands Agents</a>.

The examples in this repository are for **demonstration and educational purposes** only. They demonstrate concepts and techniques but are **not intended for direct use in production**. Always apply proper **security** and **testing** procedures before using in production environments.

## Quick Start

<table>
<tr>
<td width="40%" valign="top">

### <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg" width="24" height="24" alt="Python"/> Python

**Prerequisites:**
- Python 3.10 or higher
- pip package manager (not required when using the uv alternative below)
  - Verify with: `pip --version` or `pip3 --version`
  - Usually comes bundled with Python 3.4+ installers from python.org
  - If pip is missing, install using one of these methods:
    ```bash
    # Method 1 - Use Python's built-in module
    python -m ensurepip --upgrade

    # Method 2 - Download and run the official installer
    curl https://bootstrap.pypa.io/get-pip.py -o get-pip.py
    python get-pip.py
    ```

**Step 1: Create Virtual Environment**
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

**Step 2: Install**
```bash
pip install strands-agents
```

This installs the core SDK, which is all the first agent below needs. Many samples need additional packages, so check each sample's README and `requirements.txt` or `pyproject.toml` before running it.

**Alternative: Use uv**

If you prefer [uv](https://docs.astral.sh/uv/), install it using the [official installation instructions](https://docs.astral.sh/uv/getting-started/installation/) and follow these steps instead of Steps 1 and 2 above.

Create a virtual environment:
```bash
uv venv
```

Activate it on macOS/Linux (bash or zsh):
```bash
source .venv/bin/activate
```

Or on Windows (PowerShell):
```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks `Activate.ps1`, see Python's [Windows execution policy guidance](https://docs.python.org/3/library/venv.html#creating-virtual-environments) and follow any applicable organizational policies.

Then install the same package:
```bash
uv pip install strands-agents
```

**Your First Agent:**
```python
from strands import Agent

agent = Agent()
response = agent("Hello! Tell me a joke.")
print(response)
```

[Explore Python tutorials →](./python/01-learn/)

</td>
<td width="60%" valign="top">

### <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/typescript/typescript-original.svg" width="24" height="24" alt="TypeScript"/> TypeScript

**Prerequisites:**
- Node.js 18 or higher
- npm or yarn package manager

**Install:**
```bash
npm install @strands-agents/sdk
```

**Your First Agent:**
```typescript
import { Agent } from "@strands-agents/sdk";

async function main() {
    const agent = new Agent({
        systemPrompt: "You are a helpful assistant."
    });

    const response = await agent.invoke("Hello! Tell me a joke.");
    console.log(response.toString());
}

main();
```

[Explore TypeScript tutorials →](./typescript/01-learn/)

</td>
</tr>
</table>

## Build an Agent Application Workshop

Build the same support-triage application in Python, TypeScript, or Rust. The
workshop uses Strands Harness by default, then shows the direct Strands Harness
SDK equivalent where agent assembly differs. Application contracts, tests, UI,
deployment, and policy stay shared so the comparison focuses on real ownership
boundaries.

Learn introduces the agent loop, tools, structured output, and streaming.
Integrate connects the tested agent to typed UI, a local chat server, browser
actions, and persistent conversations. Deploy packages and verifies the
service, Operate adds observability and safety controls, and Extend covers MCP,
memory, context management, model routing, and evaluation.

The complete path contains 25 lessons across all five tracks.

- [Start in Python](./python/01-learn/21-agent-application/)
- [Start in TypeScript](./typescript/01-learn/08-agent-application/)
- [Start in Rust](./rust/01-learn/01-agent-application/)

Run any model-backed lesson with Harness, the recommended path:

```bash
STRANDS_IMPLEMENTATION=harness <lesson command>
```

Use the same lesson through direct SDK construction:

```bash
STRANDS_IMPLEMENTATION=sdk <lesson command>
```

Harness remains the default when the variable is omitted. The workshop
disables unrelated built-in execution tools so the support agent receives only
the capabilities introduced by the current lesson.

### Model Provider Setup

Select a provider with `MODEL_PROVIDER`, a model with `MODEL_ID`, and a
provider-specific endpoint with `MODEL_BASE_URL` when needed. Anthropic expects
its native API. OpenAI defaults use the provider's Responses path, while the
OpenRouter and Ollama adapters use OpenAI-compatible Chat APIs. TypeScript also
uses its Chat adapter when an OpenAI base URL is overridden. The language
guides document each adapter and the compile or offline validation performed;
verify live streaming, tools, and structured output with the exact endpoint
and model version you plan to deploy.

See the [Harness guide](https://strandsagents.com/docs/user-guide/harness/) and
[model provider guide](https://strandsagents.com/docs/user-guide/sdk/model-providers/)
for credentials and provider-specific options.

### Deployment and optional extensions

Docker and the shared HTTP contract are the portable baseline. Each language
also documents Amazon Bedrock AgentCore through `/ping` and `/invocations`,
plus suitable targets such as ECS, App Runner, EKS, EC2, Lambda, or Vercel.
Local file-backed sessions are for one process; ephemeral or multi-replica
deployments need a durable shared store or a stateless design.

The final lessons show where related Strands projects fit without making them
beginner defaults:

- [Shell](https://strandsagents.com/docs/user-guide/shell/) mediates approved
  command execution through native Python and Node.js APIs or its MCP server;
  [Box](https://strandsagents.com/docs/user-guide/box/) provides a stronger
  isolated runtime boundary.
- [Stash](https://strandsagents.com/docs/user-guide/stash/overview/) holds
  larger working files and multi-step artifacts. Python and TypeScript can add
  its `StrandsStash` memory manager directly; Rust can integrate through the
  Stash daemon or MCP boundary.
- [Evals](https://strandsagents.com/docs/user-guide/evals-sdk/) is a Python
  evaluation SDK. A custom task can call the shared HTTP contract for any
  language service, but this workshop does not include that runner.
- [Decider](https://strandsagents.com/docs/labs/strands-decider/overview/) is a
  separate decision service for bounded classification or routing. It does not
  replace deterministic authorization or the workshop HTTP contract.

The core workshop remains runnable without any of these optional projects.

## Explore the Repository

### <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg" width="20" height="20"/> Python Samples

- **[01-learn](./python/01-learn/)** - SDK tutorials covering fundamentals, multi-agent systems, and streaming
- **[02-deploy](./python/02-deploy/)** - Deployment patterns for Lambda, Fargate, and AgentCore
- **[03-integrate](./python/03-integrate/)** - Integrations with AWS services, databases, and third-party tools
- **[04-industry-use-cases](./python/04-industry-use-cases/)** - Industry applications (finance, healthcare, retail, productivity, etc.)
- **[05-technical-use-cases](./python/05-technical-use-cases/)** - Architectural patterns including Agentic RAG
- **[06-evaluate](./python/06-evaluate/)** - Evaluation tutorials and testing patterns
- **[07-ux-demos](./python/07-ux-demos/)** - Full-stack applications with user interfaces
- **[08-edge](./python/08-edge/)** - Edge device integrations including physical AI and robotics

### <img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/typescript/typescript-original.svg" width="20" height="20"/> TypeScript Samples

- **[01-learn](./typescript/01-learn/)** - SDK tutorials for the TypeScript SDK
- **[02-deploy](./typescript/02-deploy/)** - Deployment patterns for AgentCore

### Rust Samples

- **[01-learn](./rust/01-learn/)** - Rust SDK tutorials and the cross-language Build an Agent Application workshop

## Contributing ❤️

We welcome contributions! See our [Contributing Guide](CONTRIBUTING.md) for details on:
- Reporting bugs & features
- Development setup
- Contributing via Pull Requests
- Code of Conduct
- Reporting of security issues

## Stay in touch with the team
Come meet the Strands team and other users on [**Discord**](https://discord.com/invite/strands)

## License

This project is licensed under the Apache License 2.0 - see the [LICENSE](LICENSE) file for details.

## Security

See [CONTRIBUTING](CONTRIBUTING.md#security-issue-notifications) for more information.
