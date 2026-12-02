# Capability-gated tool calls

A Strands agent whose tool calls are authorised outside the model: a capability
the caller does not hold is cancelled before the tool runs, and the reason lands
in the transcript instead of in a log nobody reads.

## Overview

### Sample Details

| Information            | Details                              |
|------------------------|--------------------------------------|
| **Agent Architecture** | Single-agent                         |
| **Native Tools**       | None                                 |
| **Custom Tools**       | `read_document`, `run_shell`         |
| **MCP Servers**        | None                                 |
| **Use Case Vertical**  | Security / agent governance          |
| **Complexity**         | Basic                                |
| **Model Provider**     | Amazon Bedrock (Amazon Ergo-1.0)     |
| **SDK Used**           | Strands Agents SDK                   |

### Architecture

```
user turn
   |
   v
model  --tool call-->  BeforeToolCallEvent
                            |
                            v
                   CapabilityGate (grants held by the application)
                            |
                 ALLOW -----+----- DENY -> event.cancel_tool = reason
                    |                        (tool never runs)
                    v
              tool executes
```

### Key Features

- The grant lives in the application, not in the system prompt, so a prompt
  injection or a fine-tuned model that no longer refuses anything cannot mint a
  capability it was never given.
- `event.cancel_tool` stops the call before it executes, rather than filtering
  its output afterwards.
- `plugins=[gate]` is the only wiring: no subclassing, no monkeypatching, no
  changes to the SDK.

## Prerequisites

- Python **3.10+**
- AWS credentials with Amazon Bedrock access to `amazon-ergo-1-0` (agent run
  only; the offline demo needs no credentials)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run the gate without a model, to see the decision and the cancellation:

```bash
python capability_gate.py --demo
```

```
read_document  ALLOW  granted
run_shell      DENY   no cap
               cancelled: Denied: tool.run_shell (no cap)

2 decisions recorded for analyst-agent
```

Run the agent against Amazon Ergo on Bedrock:

```bash
cp .env.example .env
python capability_gate.py
```

The agent is granted `tool.read_document` only. When it tries `run_shell`, the
call is cancelled and the transcript carries the denial reason.

## Optional: signed decisions

`capability_gate.py` records what it decided. If a decision has to be checkable
by someone who was not running the process, sign the record:
`signed_decisions.py` wraps each one in an ML-DSA-87 signature, verifies with
only the issuer's public key, and shows that an edited denial fails.

```bash
pip install ube-foundation
python signed_decisions.py
```

This is separate on purpose: the gate is the pattern, signing is one way to make
it auditable.

## Cleanup

No infrastructure is created. Delete the virtual environment when finished.
