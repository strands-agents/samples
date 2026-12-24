# Read an email inbox with Strands and Atomic Mail

Read the five most recent emails from an Atomic Mail inbox over hosted MCP. Check the connection without a model, then optionally ask a Strands agent for a short digest.

## Overview

An inbox key can send email. A digest agent only needs to read it. This example
filters the server's tools during discovery and checks the resulting names
before handing them to the agent. The key itself still has full inbox access.

```text
Strands MCPClient → Streamable HTTP → Atomic Mail
                 ↳ read_inbox only → terminal preview or Bedrock agent
```

## Setup

Use Python 3.12 and a dedicated test inbox. In the
[Atomic Mail dashboard](https://dashboard.atomicmail.ai), open **Connect**
for that inbox and copy its API key. In Bash, from this directory:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
read -rsp 'Inbox API key: ' ATOMIC_MAIL_API_KEY
export ATOMIC_MAIL_API_KEY
```

## Usage

Send a test email with a distinctive subject to the inbox. Run:

```bash
python main.py
```

Look for the subject in the terminal preview. An empty inbox is valid.
This path calls the tool directly and needs no AWS credentials.
Keep the output private.

For a digest, configure AWS credentials and model access for the Strands
default Amazon Bedrock model. The following command sends email content to
Bedrock and may incur charges. Use only test messages you can share.

```bash
python main.py --digest
```

Expect a short summary. Treat messages and generated summaries as untrusted.
The prompt requests five messages, but the model controls its tool arguments
and can make repeated reads. The example grants no send or reply tool.

## Cleanup

Run `unset ATOMIC_MAIL_API_KEY` and rotate the key in the dashboard when
finished. No AWS infrastructure is provisioned.
See the [hosted MCP reference](https://docs.atomicmail.ai/mcp-remote)
for key scope and troubleshooting.
