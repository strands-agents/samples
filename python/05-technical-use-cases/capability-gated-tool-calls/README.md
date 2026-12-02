# Capability-gated tool calls

A Strands agent whose tool calls are authorised outside the model: a capability
the caller does not hold is cancelled before the tool runs, and every decision is
signed so a third party can verify it later with only a public key.

## Overview

### Sample Details

| Information            | Details                                  |
|------------------------|------------------------------------------|
| **Agent Architecture** | Single-agent                             |
| **Native Tools**       | None                                     |
| **Custom Tools**       | `read_document`, `run_shell`             |
| **MCP Servers**        | None                                     |
| **Use Case Vertical**  | Security / agent governance              |
| **Complexity**         | Basic                                    |
| **Model Provider**     | Amazon Bedrock (Amazon Ergo-1.0)         |
| **SDK Used**           | Strands Agents SDK, ube-foundation       |

### Architecture

```
user turn
   |
   v
model  --tool call-->  BeforeToolCallEvent
                            |
                            v
                   CapabilityGate (policy held outside the model)
                            |
                 ALLOW -----+----- DENY -> event.cancel_tool = reason
                    |                        (tool never runs)
                    v
              tool executes
                    |
                    v
        signed decision record (ML-DSA-87)
                    |
                    v
        verified later with the issuer public key only
```

### Key Features

- The grant lives in the engine, not in the prompt, so a jailbreak or a
  fine-tune that no longer refuses anything cannot mint a capability.
- `event.cancel_tool` stops the call before it executes, rather than filtering
  its output afterwards.
- Each decision is signed and re-verifiable offline; editing a denial into an
  allow fails verification.

## Prerequisites

- Python **3.10+**
- AWS credentials with Amazon Bedrock access to `amazon-ergo-1-0` (only for the
  agent run; the offline demo needs no credentials)

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Usage

Run the gate without a model, to see the decision and the signature check:

```bash
python capability_gate.py --demo
```

```
read_document  ALLOW  granted
run_shell      DENY   no cap
               cancelled: Denied by NTI: tool.run_shell (no cap)

verify with the public key only:
  tool.read_document       True
  tool.run_shell           True
  forged DENY -> ALLOW     False
```

Run the agent against Amazon Ergo on Bedrock:

```bash
cp .env.example .env
python capability_gate.py
```

The agent is granted `tool.read_document` only. When it tries `run_shell`, the
call is cancelled and the transcript shows the denial reason.

## Cleanup

No infrastructure is created. Delete the virtual environment when finished.
