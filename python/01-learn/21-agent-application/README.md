# Build an Agent Application (Python)

Build one support-triage agent from its first model response through a
deployable, observable, and extensible application.

Riley opens a support chat because order `ORD-123` has not arrived. At first,
the assistant can only explain how it can help. Each lesson removes one real
limitation. The agent gains trusted order data, returns values application code
can validate, streams progress, renders a typed interface, accepts safe
actions, and remembers the conversation after a restart.

The same application then moves toward production. You package it, define its
runtime contract, add health checks and release gates, observe the agent loop,
handle transient failures, require approval, enforce authorization, connect an
MCP server, store durable preferences, manage context, route between models,
and evaluate quality, latency, and cost.

| Detail | Value |
|---|---|
| Level | Beginner through advanced |
| Available now | 5 tracks, 25 lessons |
| Time | About 7 hours |
| SDK concepts | Agent loop, tools, structured output, streaming, sessions, hooks, metrics, retries, interventions, interrupts, MCP, memory, conversation management, model routing |
| Scenario | Help Riley check order `ORD-123` and open a support case safely |

## What you will build

- A grounded support agent designed to use trusted order data instead of
  guessing a status.
- Deterministic order, escalation, release, authorization, and evaluation
  helpers with offline tests.
- A typed component contract for text, status, forms, and buttons.
- A loopback chat API and browser client that render agent-selected UI.
- File-backed conversation sessions and durable customer memory.
- A container image with runtime configuration, health endpoints, and a smoke
  test.
- Lifecycle observation, measured usage, bounded retries, human approval, and
  tool authorization.
- MCP connectivity, bounded conversation history, ordered model failover, and
  explicit quality, latency, and cost gates.

## Workshop map

| Track | Status | Level | Time | Scope |
|---|---|---|---|---|
| Learn | Available | Beginner | 50 minutes | Build and test the core agent with tools, structured output, and streaming. |
| Integrate | Available | Beginner | 70 minutes | Connect the agent to typed UI, HTTP, validated browser actions, and sessions. |
| Deploy | Available | Intermediate | 90 minutes | Package the service, configure its runtime, add health checks, smoke-test it, and define release actions. |
| Operate | Available | Intermediate | 90 minutes | Add hooks, metrics, retries, human approval, and authorization boundaries. |
| Extend | Available | Advanced | 120 minutes | Add MCP tools, long-term memory, context management, model failover, and evaluation gates. |

The tracks form one path, but each script stays small enough to inspect and run
on its own. Lessons 11 through 15 use application and deployment patterns
around the Strands application. Lessons 16 through 24 use the corresponding
Strands SDK APIs directly. Lesson 25 adds an application-level evaluation
policy over SDK metrics and structured output.

## How each lesson works

Every lesson starts with a problem in Riley's support journey:

1. Understand the failure or limitation.
2. Add one focused capability.
3. Run a concrete scenario.
4. Check a stable boundary, while allowing model wording and tool choices to
   vary where noted.
5. Carry the result into the next lesson.

The website presents the explanation, implementation, command, checkpoint, and
extension challenge together. This README keeps the complete path runnable from
the repository.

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

Lessons 24 and 25 also accept `FAST_MODEL_ID` and `QUALITY_MODEL_ID`.

## Learn

Riley's request moves from an ungrounded conversation to a tested support
contract.

| # | Story beat | Run | Checkpoint |
|---|---|---|---|
| 1 | Establish a safe support role without claiming to know the order status. | `python 01_first_agent.py` | Inspect a response shaped by the configured support role. |
| 2 | Connect the agent to trusted order data. | `python 02_add_a_tool.py` | Typical run: the trace includes `get_order_status` for `ORD-123`. |
| 3 | Turn the answer into fields application code can validate. | `python 03_structured_output.py` | The result validates as a typed `SupportTriage` object. |
| 4 | Show progress before the entire turn finishes. | `python 04_stream_responses.py` | Observe text events as the turn progresses. |
| 5 | Protect business rules from model and network variability. | `python 05_test_your_agent.py` | The support contract passes offline. |

The order lookup and case-creation rules live in `workshop_support.py`. They are
ordinary Python so the application can test business behavior without a model
call.

## Integrate

The tested contract becomes an interface Riley can use from beginning to end.

| # | Story beat | Run | Checkpoint |
|---|---|---|---|
| 6 | Define the only components the application trusts. | `python 06_define_ui_contract.py` | The catalog emits a schema for text, status, forms, and buttons. |
| 7 | Let the agent choose validated components for the current turn. | `python 07_render_agent_ui.py` | Typical run: the result contains short text and validated UI for `ORD-123`. |
| 8 | Move the support turn into a browser application. | `python server.py` | Typical browser turn: the client renders the returned support status. |
| 9 | Validate form and button actions before they reach the agent. | `python 09_handle_ui_actions.py` | A support action round-trips and malformed payloads fail locally. |
| 10 | Preserve Riley's context when the server restarts. | `python 10_persist_conversations.py` | The same chat ID loads its prior history after a restart. |

For lessons 8 and 10, open `http://127.0.0.1:8000` after starting the
server. In lesson 10, stop and restart the process, then continue in the same
browser tab.

## Deploy

Riley's support flow now works, but the team still needs a repeatable artifact
and a safe way to decide whether a release can receive traffic.

| # | Story beat | Run | Checkpoint |
|---|---|---|---|
| 11 | Package the same application as an immutable container image. | `docker build -t strands-support-python .` | The image builds with a non-root runtime user and a container health check. |
| 12 | Move environment-specific values out of source code. | `python 12_configure_runtime.py` | The summary shows runtime values without printing the secret. |
| 13 | Separate process health from dependency readiness. | `python 13_health_and_readiness.py` | Dependency loss and shutdown return `not_ready` while liveness remains available. |
| 14 | Test the deployed HTTP contract before promotion. | `python 14_smoke_test.py` | Health, readiness, and the chat response envelope must pass. |
| 15 | Turn smoke-test results into an explicit release action. | `python 15_release_safety.py` | Passing checks promote; a failed or empty set rolls back. |

### 11. Package for deployment

The `Dockerfile` installs the declared dependencies, copies the application,
drops root privileges, exposes port `8000`, and checks `/health`. For a local
run that uses credentials from an AWS profile:

```bash
docker run --rm -p 8000:8000 \
  -v "$HOME/.aws:/home/workshop/.aws:ro" \
  -e AWS_PROFILE \
  -e AWS_REGION \
  strands-support-python
```

A deployed environment should provide a workload identity rather than copying
long-lived credentials into the image.

### 12. Configure the runtime

`RuntimeConfig` reads `HOST`, `PORT`, `MODEL_ID`, `SESSION_DIR`,
`PERSIST_SESSIONS`, and `SUPPORT_API_KEY`. The server uses the same object, so
the example is the runtime contract rather than a disconnected configuration
snippet.

```bash
HOST=0.0.0.0 PORT=8080 PERSIST_SESSIONS=1 \
  SUPPORT_API_KEY=local-demo python 12_configure_runtime.py
```

The output reports that the key is configured without revealing its value.
When set, the key protects `/api/chat` as a bearer credential while health
probes remain public. Use a deployment secret store for a real service.

### 13. Add health and readiness checks

`/health` answers whether the process is alive. `/ready` answers whether it can
accept new work. Keeping them separate lets an orchestrator stop routing new
requests before it terminates the process.

### 14. Smoke-test the deployed contract

Start `python server.py` in one terminal. In another terminal:

```bash
APP_URL=http://127.0.0.1:8000 python 14_smoke_test.py
```

The chat check invokes the configured model, so its wording can vary and the
request may incur model usage charges. The smoke test checks the stable
`text` and `ui` response envelope. If the service uses a key, export the same
`SUPPORT_API_KEY` before running the smoke test.

### 15. Define release safety

The sample keeps release control deterministic. `release_decision()` promotes
only a non-empty set of passing checks. Promotion, rollback, and cleanup are
application and deployment patterns, not Strands SDK primitives.

## Operate

The service can receive traffic. The next five lessons make agent behavior
visible and place controls before sensitive work.

| # | Story beat | Run | Checkpoint |
|---|---|---|---|
| 16 | Observe when an invocation and its tool calls start and finish. | `python 16_observe_lifecycle.py` | Typed Strands hooks report lifecycle events around the agent loop. |
| 17 | Inspect usage, latency, tool, and cycle metrics for one request. | `python 17_emit_metrics.py` | The script prints the SDK metrics summary and labels the trace with workshop attributes. |
| 18 | Retry bounded transient model failures. | `python 18_handle_failures.py` | `ModelRetryStrategy` applies exponential backoff to retryable model throttling errors. |
| 19 | Pause case creation until a person approves it. | `python 19_require_approval.py` | A Strands `Confirm` intervention returns an interrupt and resumes with the answer. |
| 20 | Reject tools the current role may not use. | `python 20_authorize_tools.py` | A `viewer` can read order status but cannot create a support case. |

### 16. Observe the lifecycle

`LifecycleLog` is a real Strands `HookProvider`. It subscribes to invocation
and tool-call events without changing business logic. A model can still choose
its path, so a tool event appears when the model selects the tool.

### 17. Emit metrics

Every `AgentResult` includes collected metrics. The example prints cycle,
token, latency, and tool summaries locally. The trace attributes label the
workshop operation. Exporting telemetry to a backend is a deployment choice and
is not configured by this lesson.

### 18. Handle failures

The SDK retry strategy is bounded and uses exponential backoff. Its default
retryable condition is model throttling. Validation failures, authorization
denials, and deterministic business errors should surface rather than be
retried blindly.

### 19. Require approval

The `Confirm` intervention pauses before `create_support_case`. The script
collects a terminal answer and resumes the same agent with
`interruptResponse` content. For a non-interactive demonstration:

```bash
AUTO_APPROVE_SUPPORT=1 python 19_require_approval.py
```

### 20. Authorize tools

Run the denied and allowed paths:

```bash
SUPPORT_ROLE=viewer python 20_authorize_tools.py
SUPPORT_ROLE=support python 20_authorize_tools.py
```

The role-to-tool map is an application policy in `production_support.py`.
Strands `Deny` and `Proceed` interventions enforce that decision before the
tool reaches business logic.

## Extend

The support application now has operational controls. These lessons add
capabilities that can be adopted independently as the product grows.

| # | Story beat | Run | Checkpoint |
|---|---|---|---|
| 21 | Consume a shipping-policy tool from a local MCP server. | `python 21_connect_mcp.py` | A Strands `MCPClient` starts the stdio server and exposes its tool to the agent. |
| 22 | Preserve Riley's communication preference across sessions. | `python 22_long_term_memory.py` | `MemoryManager` stores and retrieves the preference from a local file store. |
| 23 | Bound the history sent through a long conversation. | `python 23_manage_context.py` | `SlidingWindowConversationManager` keeps the recent valid message window. |
| 24 | Fail over between two configured model clients. | `python 24_route_models.py` | `ModelRouter` starts with the first candidate and can switch after a model failure. |
| 25 | Choose a model only when it meets product criteria. | `python 25_optimize_tradeoffs.py` | Deterministic fixtures are gated on quality, latency, and estimated cost. |

### 21. Connect MCP

The script contains a small FastMCP server and a real Strands `MCPClient`. The
client starts a child Python process over stdio, loads the shipping-policy tool,
and makes it available to the agent. The server itself is local, but the agent
invocation uses the configured model.

### 22. Add long-term memory

This lesson uses the SDK `MemoryManager`, `FileMemoryStore`, and
`LocalFileStorage` APIs directly. It writes a durable preference under
`.workshop-memory` and searches for it without a model call. The local file
store is appropriate for learning and single-process development. A shared
service needs a storage backend that matches its availability and concurrency
requirements.

### 23. Manage context

`SlidingWindowConversationManager` applies a six-message window during the
agent loop and preserves valid tool-use pairs. A sliding window removes older
messages; it does not guarantee that every early detail survives. Applications
that must preserve a fact should keep it in state or memory instead of relying
only on conversation history.

### 24. Route models

The default `ModelRouter` strategy is ordered failover. It starts with the
first candidate and considers the next candidate after a model failure, up to
the configured switch limit. It does not classify this prompt as "fast" or
"quality" from the candidate descriptions. Semantic routing would require a
different routing strategy or an application policy.

### 25. Optimize tradeoffs

The default run is deterministic and makes no model call. It compares fixed
candidate measurements against three gates:

- Quality: exact agreement on order ID, status, and next action.
- Latency: end-to-end invocation time within the configured threshold.
- Cost: measured input and output tokens multiplied by configured planning
  rates.

The selector rejects candidates that miss any gate, then chooses the least
expensive qualifying candidate and uses latency as the tie-breaker.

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

## Follow the completed request

1. The browser sends a message or validated UI action to `POST /api/chat`.
2. `Chat.send()` lets the agent use the order-status, support-case, and
   rendering tools.
3. The server returns the shared `{ "text": ..., "ui": [...] }` contract.
4. The browser renders only the component types defined by the UI contract.
5. Deployment checks decide whether the service can receive traffic.
6. Hooks and metrics make the agent loop visible.
7. Interventions pause or deny sensitive tool calls.
8. Optional MCP, memory, context, and routing components extend the same
   application without changing its trusted UI boundary.

The browser never renders an arbitrary component, and a UI action must pass the
allowlist and payload validation before it reaches the model or support tools.
The browser chat ID selects a `FileSessionManager` snapshot under
`.workshop-sessions/`.

## What stays deterministic

`workshop_support.py` contains fixed order and support-case logic.
`production_support.py` contains runtime, release, authorization, and evaluation
logic. Lessons 5, 6, 12, 13, 15, 22, and the default lesson 25 path run without
a model call.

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
├── 01_first_agent.py
├── 02_add_a_tool.py
├── 03_structured_output.py
├── 04_stream_responses.py
├── 05_test_your_agent.py
├── 06_define_ui_contract.py
├── 07_render_agent_ui.py
├── 09_handle_ui_actions.py
├── 10_persist_conversations.py
├── 12_configure_runtime.py
├── 13_health_and_readiness.py
├── 14_smoke_test.py
├── 15_release_safety.py
├── 16_observe_lifecycle.py
├── 17_emit_metrics.py
├── 18_handle_failures.py
├── 19_require_approval.py
├── 20_authorize_tools.py
├── 21_connect_mcp.py
├── 22_long_term_memory.py
├── 23_manage_context.py
├── 24_route_models.py
├── 25_optimize_tradeoffs.py
├── Dockerfile
├── agent_tools.py
├── production_support.py
├── server.py
├── support_app.py
├── ui_actions.py
├── ui_contract.py
├── workshop_support.py
├── requirements.txt
├── tests/
│   ├── test_production_support.py
│   └── test_workshop_support.py
└── web/
    ├── index.html
    ├── app.js
    └── styles.css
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
