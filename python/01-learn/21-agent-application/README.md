# Build an Agent Application (Python)

Build one support application from its first agent loop through deployment,
operations, and advanced integrations.

Riley opens a support chat because order `ORD-123` has not arrived. Across 25
lessons and five tracks, you add trusted data, structured output, streaming, a
typed browser interface, session management, deployment checks, operational
controls, and advanced integrations. The complete path takes about seven hours
and progresses from beginner to advanced.

Each lesson adds one capability, gives you a command to run, and ends with a
checkpoint and an optional challenge.

## What you will build

- A grounded, tested support agent that uses trusted order data.
- A typed browser application with validated actions and session management.
- A deployable, observable service with approval and authorization controls.
- Extensions using MCP tools, memory, context management, and model routing.

## Workshop map

| Track | Level | Time | Outcome |
|---|---|---|---|
| Learn | Beginner | 50 minutes | Build and test the core agent with tools, structured output, and streaming. |
| Integrate | Beginner | 70 minutes | Connect the agent to typed UI, HTTP, validated browser actions, and session management. |
| Deploy | Intermediate | 90 minutes | Package the service, configure its runtime, add health checks, smoke-test it, and define release actions. |
| Operate | Intermediate | 90 minutes | Add hooks, metrics, retries, human approval, and authorization boundaries. |
| Extend | Advanced | 120 minutes | Add MCP tools, long-term memory, context management, model routing, and evaluation gates. |

## Prerequisites

- Python 3.10 or later
- AWS credentials with access to Amazon Bedrock
- Model access for the configured model in your AWS Region
- Docker for lesson 11

## Setup

```bash
cd python/01-learn/21-agent-application
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The live lessons use `global.anthropic.claude-sonnet-4-6` by default. Override
it when needed:

```bash
export MODEL_ID=your-model-or-inference-profile-id
```

Lessons 24 and 25 use `FAST_MODEL_ID` and `QUALITY_MODEL_ID` instead.

## Learn

Riley's request moves from an ungrounded conversation to a tested support
contract.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 1 | Create your first agent | `python 01_first_agent.py` | Inspect a response shaped by the configured support role. |
| 2 | Add a tool | `python 02_add_a_tool.py` | A typical run includes `get_order_status` for `ORD-123`. |
| 3 | Return structured output | `python 03_structured_output.py` | The result validates as a typed `SupportTriage` object. |
| 4 | Stream responses | `python 04_stream_responses.py` | Observe text events as the turn progresses. |
| 5 | Test deterministic behavior | `python 05_test_your_agent.py` | The support contract passes offline. |

The order lookup and case-creation rules live in `workshop_support.py`. They are
ordinary Python so the application can test business behavior without a model
call.

## Integrate

The tested contract becomes an interface Riley can use from beginning to end.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 6 | Define a UI contract | `python 06_define_ui_contract.py` | The catalog emits a schema for text, status, forms, and buttons. |
| 7 | Render agent UI | `python 07_render_agent_ui.py` | A typical run contains short text and validated UI for `ORD-123`. |
| 8 | Serve an interactive app | `python server.py` | A typical browser turn renders the returned support status. |
| 9 | Handle UI actions | `python 09_handle_ui_actions.py` | A support action round-trips, and malformed payloads fail locally. |
| 10 | Persist conversations | `python 10_persist_conversations.py` | The same chat ID loads its prior history after a restart. |

For lessons 8 and 10, open `http://127.0.0.1:8000` after starting the
server. In lesson 10, stop and restart the process, then continue in the same
browser tab.

## Deploy

Riley's support flow now works, but the team still needs a repeatable artifact
and a safe way to decide whether a release can receive traffic.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 11 | Package for deployment | `docker build -t strands-support-python .` | The image builds with a non-root runtime user and a container health check. |
| 12 | Configure the runtime | `python 12_configure_runtime.py` | The summary shows runtime values without printing the secret. |
| 13 | Add health and readiness | `python 13_health_and_readiness.py` | Dependency loss and shutdown return `not_ready` while liveness remains available. |
| 14 | Smoke-test the service | `python 14_smoke_test.py` | Health, readiness, and the chat response envelope pass. |
| 15 | Define release safety | `python 15_release_safety.py` | Passing checks promote; a failed or empty set rolls back. |

To run the image locally with credentials from an AWS profile:

```bash
docker run --rm -p 8000:8000 \
  -v "$HOME/.aws:/home/workshop/.aws:ro" \
  -e AWS_PROFILE \
  -e AWS_REGION \
  strands-support-python
```

A deployed environment should provide a workload identity and a secret store.
For lesson 14, start `python server.py` in one terminal, then run:

```bash
APP_URL=http://127.0.0.1:8000 python 14_smoke_test.py
```

The chat check invokes the configured model, so wording can vary and the
request may incur model usage charges. It validates the stable `text` and `ui`
response envelope. Export the service's `SUPPORT_API_KEY` before the smoke test
when authentication is enabled.

## Operate

The service can receive traffic. The next five lessons make agent behavior
visible and place controls before sensitive work.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 16 | Observe the lifecycle | `python 16_observe_lifecycle.py` | Typed Strands hooks report lifecycle events around the agent loop. |
| 17 | Emit metrics | `python 17_emit_metrics.py` | The script prints the SDK metrics summary and labels the trace with workshop attributes. |
| 18 | Handle failures | `python 18_handle_failures.py` | `ModelRetryStrategy` applies exponential backoff to retryable model throttling errors. |
| 19 | Require approval | `python 19_require_approval.py` | A Strands `Confirm` intervention returns an interrupt and resumes with the answer. |
| 20 | Authorize tools | `python 20_authorize_tools.py` | A `viewer` can read order status but cannot create a support case. |

Run lesson 19 non-interactively, then compare the denied and allowed roles in
lesson 20:

```bash
AUTO_APPROVE_SUPPORT=1 python 19_require_approval.py
SUPPORT_ROLE=viewer python 20_authorize_tools.py
SUPPORT_ROLE=support python 20_authorize_tools.py
```

## Extend

The support application now has operational controls. These lessons add
capabilities that can be adopted independently as the product grows.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 21 | Connect MCP tools | `python 21_connect_mcp.py` | `MCPClient` starts the stdio server and exposes its tool to the agent. |
| 22 | Add long-term memory | `python 22_long_term_memory.py` | `MemoryManager` stores and retrieves the preference from a local file store. |
| 23 | Manage context | `python 23_manage_context.py` | `SlidingWindowConversationManager` keeps the recent valid message window. |
| 24 | Route models | `python 24_route_models.py` | `ModelRouter` starts with the first candidate and can switch after a model failure. |
| 25 | Optimize tradeoffs | `python 25_optimize_tradeoffs.py` | Deterministic fixtures are gated on quality, latency, and estimated cost. |

Lesson 21 starts a local MCP server, but its agent invocation uses the
configured model. Lesson 22 writes durable memory under `.workshop-memory`
without a model call. Lesson 24 uses ordered failover rather than semantic
routing.

Lesson 25 makes no model call by default. It compares fixed candidate
measurements against three gates:

- Quality: case-insensitive agreement, after trimming whitespace, on order ID,
  status, and next action.
- Latency: end-to-end invocation time within the configured threshold.
- Cost: measured input and output tokens multiplied by configured planning
  rates.

The selector rejects candidates that miss any gate, then chooses the least
expensive qualifying candidate, the fastest candidate, and finally the
highest-quality candidate.

Run an optional live measurement for the selected profile:

```bash
RUN_LIVE_EVALUATION=1 python 25_optimize_tradeoffs.py
```

The default rates are workshop inputs, not a provider price list or billing
record. Set `FAST_INPUT_COST`, `FAST_OUTPUT_COST`, `QUALITY_INPUT_COST`, and
`QUALITY_OUTPUT_COST` to values appropriate for your environment. A single
live request is useful for learning the measurement path, but production model
selection should use a representative evaluation set and repeated latency
measurements.

## Request flow

1. The browser sends a message or validated UI action to `POST /api/chat`.
2. `Chat.send()` lets the agent use the order-status, support-case, and
   rendering tools.
3. The server returns the shared `{ "text": ..., "ui": [...] }` contract.
4. The browser renders only the component types defined by the UI contract.
5. Deployment and operational controls decide when the service can receive
   traffic and which tools may run.

The browser never renders an arbitrary component, and a UI action must pass the
allowlist and payload validation before it reaches the model or support tools.
When persistence is enabled, including in lesson 10, the browser chat ID
selects a `FileSessionManager` snapshot under `.workshop-sessions/`.

## What stays deterministic

`workshop_support.py` contains fixed order and support-case logic.
`production_support.py` contains runtime, release, authorization, and evaluation
logic. Lessons 5, 6, 9, 11 through 13, 15, 22, and the default lesson 25 path
run without a model call.

Live lessons call the configured model, so response wording, tool selection,
latency, and token usage can vary. Structured output, UI validation, authorization,
health responses, release decisions, and evaluation gates remain application
boundaries that can be tested independently.

## Test the deterministic boundaries

Run the full offline suite:

```bash
python -m unittest discover -s tests -v
```

Run only the deployment and evaluation helper tests:

```bash
python -m unittest discover -s tests -p 'test_production_support.py' -v
```

## Project structure

```text
21-agent-application/
├── Dockerfile
├── production_support.py
├── server.py
├── support_app.py
├── ui_contract.py
├── workshop_support.py
├── tests/
└── web/
```

Lesson 11 is the `Dockerfile`, so there is no separate
`11_package_for_deployment.py`.

## Cost and cleanup

Live model lessons may incur Amazon Bedrock usage charges. Lesson 14 invokes the
chat endpoint, and lesson 25 invokes a model only when
`RUN_LIVE_EVALUATION=1`.

The workshop creates no persistent AWS resources. Local state can include:

- `.workshop-sessions/` for conversation snapshots
- `.workshop-memory/` for durable preference memory
- the `strands-support-python` Docker image
- the `.venv/` virtual environment

Remove those local artifacts when you no longer need them.

## Next steps

- [Python SDK tutorials](../)
- [Strands Agents documentation](https://strandsagents.com/)
