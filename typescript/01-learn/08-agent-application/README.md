# Build an Agent Application (TypeScript)

Build one support application from its first agent loop through deployment,
operations, and advanced integrations.

Riley opens a support chat because order `ORD-123` has not arrived. The first
version can only explain how it can help. Each lesson removes a production
constraint: the agent gains trusted order data, returns validated values,
streams progress, renders an interactive interface, survives restarts, runs in
a container, exposes service health, emits operational signals, protects
write actions, and connects to external capabilities.

This is one continuous project rather than a collection of unrelated
snippets. You can stop after any track with a useful checkpoint, or complete
all five tracks for the full application lifecycle.

| Detail | Value |
|---|---|
| Level | Beginner through advanced |
| Available now | 5 tracks, 25 lessons |
| Time | About 7 hours |
| SDK concepts | Agents, tools, structured output, streaming, hooks, metrics, retry strategies, interventions, MCP, memory, conversation management, model routing |
| Scenario | Help Riley check order `ORD-123`, request support, and safely operate the application |

## What you will build

- A grounded support agent that uses trusted order data instead of guessing a
  shipment status.
- Deterministic order and escalation tools with offline tests.
- A typed component contract for text, status, forms, and buttons.
- An Express chat API and browser client that render agent-selected UI.
- File-backed sessions and a container-ready production build.
- Health, readiness, smoke-test, release, observability, and failure-handling
  patterns.
- Human approval and role-based authorization around sensitive tools.
- MCP tools, long-term memory, conversation-window management, model fallback,
  and task-specific operating profiles.

## Workshop map

| Track | Level | Time | Outcome |
|---|---|---|---|
| Learn | Beginner | 50 minutes | Build and test the core agent with tools, structured output, and streaming. |
| Integrate | Beginner | 70 minutes | Connect the agent to typed UI, HTTP, validated browser actions, and sessions. |
| Deploy | Intermediate | 90 minutes | Package the application, configure its runtime, expose health, smoke test a release, and preserve a rollback path. |
| Operate | Intermediate | 90 minutes | Observe lifecycle events, inspect metrics, retry transient failures, require approval, and enforce tool authorization. |
| Extend | Advanced | 120 minutes | Connect MCP, store durable memory, manage context, route between models, and evaluate operating tradeoffs. |

## How each lesson works

Every lesson advances Riley's support request and introduces one boundary at a
time. The lesson pages use the same structure:

- **Build it** explains the problem and the implementation together.
- **Run and verify** gives the command, an observable checkpoint, and a next
  experiment.

Run the lessons independently when you need a focused example. Follow them in
order when you want the full workshop story.

## Prerequisites

- Node.js 22 or later
- AWS credentials with access to Amazon Bedrock for lessons that invoke a
  model
- Model access for the configured model or inference profile
- Docker for lesson 11

## Setup

```bash
cd typescript/01-learn/08-agent-application
npm install
```

Live model lessons use `global.anthropic.claude-sonnet-4-6` by default.
Override it when needed:

```bash
export MODEL_ID=your-model-or-inference-profile-id
```

Model output can vary between runs. The workshop keeps business rules, input
validation, authorization policy, and release decisions deterministic.

## Learn

Riley's request moves from an ungrounded conversation to a tested support
contract.

| # | Lesson | Story beat | Run | Checkpoint |
|---|---|---|---|---|
| 1 | Create your first agent | Establish a safe support role without claiming to know the order status. | `npm run lesson:1` | Inspect a response shaped by the configured support role. |
| 2 | Add a tool | Connect the agent to trusted order data. | `npm run lesson:2` | A typical run includes `get_order_status` for `ORD-123`. |
| 3 | Return structured output | Turn the answer into fields application code can validate. | `npm run lesson:3` | The result validates against the `supportTriageSchema` Zod schema. |
| 4 | Stream responses | Show progress before the entire turn finishes. | `npm run lesson:4` | Observe text events while the turn is in progress. |
| 5 | Test deterministic behavior | Protect business rules from model and network variability. | `npm run lesson:5` | The support contract passes offline. |

## Integrate

The tested contract becomes an interface Riley can use from beginning to end.

| # | Lesson | Story beat | Run | Checkpoint |
|---|---|---|---|---|
| 6 | Define a UI contract | Define the only components the application trusts. | `npm run lesson:6` | The catalog emits schemas for text, status, forms, and buttons. |
| 7 | Render agent UI | Let the agent select validated components for the current turn. | `npm run lesson:7` | A typical result contains short text and valid UI for `ORD-123`. |
| 8 | Serve an interactive app | Move the support turn into a browser application. | `npm run lesson:8` | The client renders the returned support status. |
| 9 | Handle UI actions | Validate form and button actions before they reach the agent. | `npm run lesson:9` | A support action round-trips and malformed payloads fail locally. |
| 10 | Persist conversations | Preserve Riley's context when the server restarts. | `npm run lesson:10` | The same chat ID loads its prior history after a restart. |

For lessons 8 and 10, open `http://127.0.0.1:8000` after starting the
server. In lesson 10, stop and restart the process, then continue in the same
browser tab.

## Deploy

The working application becomes an artifact with explicit runtime and release
contracts. These lessons are provider-neutral, so the same container can be
placed behind the deployment service your team selects later.

| # | Lesson | Story beat | Run | Checkpoint |
|---|---|---|---|---|
| 11 | Package for deployment | Build the application and browser assets into a non-root container. | `npm run lesson:11` | Run the printed `docker build` command and inspect the final image. |
| 12 | Configure the runtime | Parse environment values once and avoid exposing secrets in diagnostics. | `npm run lesson:12` | The printed public configuration omits the bearer-token value. |
| 13 | Add health and readiness | Separate process health from traffic readiness and draining. | `npm run lesson:13` | Observe `starting`, `ready`, and `draining` transitions. |
| 14 | Smoke test the service | Probe the service and make one bounded support request before promotion. | `APP_URL=http://127.0.0.1:8000 npm run lesson:14` | Health and readiness succeed, then `{ text, ui }` validates without asserting model wording. |
| 15 | Release safely | Make promotion, rollback, log retention, and cleanup explicit. | `IMAGE_TAG=support-app:sha-123 npm run lesson:15` | A passing check promotes; `SMOKE_CHECKS_PASSED=0` selects rollback. |

To exercise the production build without Docker:

```bash
npm run compile
HOST=127.0.0.1 PORT=8000 npm run start:prod
```

Set `PERSIST_SESSIONS=1` to retain chat snapshots, `SESSION_DIR` to choose
their location, and `SUPPORT_API_TOKEN` to require a bearer token on `/api`
routes. The token must contain at least 16 characters. Health endpoints remain
available to platform probes.

Lesson 14 expects a running server. It sends one model-backed chat request, so
it can incur model usage. The request has a timeout and validates the response
contract rather than exact model text. If the API uses a token, export the
same `SUPPORT_API_TOKEN` before running the smoke test.

## Operate

The deployed application gains evidence about its work and boundaries around
failure and sensitive actions.

| # | Lesson | Story beat | Run | Checkpoint |
|---|---|---|---|---|
| 16 | Observe the lifecycle | Record initialization, invocation, and tool events around Riley's request. | `npm run lesson:16` | Real Strands hooks report the invocation and `get_order_status` lifecycle. |
| 17 | Emit metrics | Inspect the SDK metrics and traces returned with an invocation. | `npm run lesson:17` | Review token, cycle, latency, tool, and trace data available for export. |
| 18 | Handle failures | Bound retries for transient model failures. | `npm run lesson:18` | The real SDK retry strategy succeeds or reports the exhausted retry budget. |
| 19 | Require approval | Pause a write-capable tool until an operator decides. | `npm run lesson:19` | The real human-in-the-loop intervention denies by default. |
| 20 | Authorize tools | Apply a deterministic role policy before any tool call. | `npm run lesson:20` | A viewer can read order status but cannot create a case. |

Lesson 19 reads its decision from the environment so the result is repeatable
in a terminal or CI job:

```bash
APPROVE_SUPPORT_CASE=1 npm run lesson:19
```

Lesson 20 defaults to the `viewer` role. Run it with the write-capable role:

```bash
SUPPORT_ROLE=support-agent npm run lesson:20
```

Lessons 16, 19, and 20 use the TypeScript SDK's hook and intervention APIs.
The authorization rule itself remains application policy because the SDK
cannot know which business roles should access your tools.

## Extend

Riley's support flow connects to capabilities that become useful as the
application and conversation grow.

| # | Lesson | Story beat | Run | Checkpoint |
|---|---|---|---|---|
| 21 | Connect MCP | Start a local MCP policy server and expose its filtered, prefixed tool to an agent. | `npm run lesson:21` | The real `McpClient` invokes the tool through the agent, then the model uses it in a support answer. |
| 22 | Add long-term memory | Store a durable communication preference and retrieve it with a related query. | `npm run lesson:22` | The real `MemoryManager` and `FileMemoryStore` return Riley's saved preference. |
| 23 | Manage context | Bound retained conversation history while preserving recent support context. | `npm run lesson:23` | The real sliding-window manager limits the active message window. |
| 24 | Route models | Start with a preferred model and switch to a fallback after a model failure. | `npm run lesson:24` | The real `ModelRouter` allows at most one successful model switch. |
| 25 | Optimize tradeoffs | Evaluate explicit quality, latency, and estimated-cost criteria for each task. | `npm run lesson:25` | A deterministic benchmark fixture selects a profile, then live SDK metrics are reported separately. |

Lesson 21 uses a self-contained stdio server in
`src/mcp-support-server.ts`. It first invokes the MCP tool through the agent's
tool registry for a deterministic connection check. It then performs a model
turn, whose wording and tool path can vary. Run
`MCP_TOOL_ONLY=1 npm run lesson:21` to verify only the local transport and
agent tool registration without a model call.

Lesson 22 uses a local file store and does not call a model. Lesson 24 uses
`FallbackStrategy`: it begins with the first candidate and considers the next
candidate only after an unhandled model failure. It does not choose a model
based on prompt complexity, price, or quality. If both environment variables
point to the same model, a fallback may not be externally visible.

Lesson 25 uses fixed benchmark observations so its selection is repeatable.
The fixture is teaching data, not a claim about a named model's actual
performance or price. Replace it with measurements from representative
evaluation cases before making a production choice. The model invocation
prints observed elapsed time and SDK metrics separately from the fixture.

Use separate configured models when you want to exercise routing or compare
profiles:

```bash
PRIMARY_MODEL_ID=your-primary-model \
FALLBACK_MODEL_ID=your-fallback-model \
npm run lesson:24

SUPPORT_TASK=escalation-summary \
QUALITY_MODEL_ID=your-quality-model \
npm run lesson:25
```

## Follow the completed request

1. The browser sends a message or validated UI action to `POST /api/chat`.
2. `SupportChat.send()` lets the agent use the order-status, support-case, and
   rendering tools.
3. The server returns the shared `{ text, ui }` contract.
4. The browser renders only component types defined by the UI contract.
5. Runtime probes and smoke tests decide when the process can receive traffic.
6. Hooks, metrics, retries, approvals, and authorization expose and constrain
   agent behavior.
7. Optional MCP, memory, context, and routing features extend the same
   application without changing its core support contract.

The request schema limits chat IDs and message length. The browser never
renders an arbitrary component, and a UI action must pass the allowlist and
payload validation before it reaches the model or support tools. When
persistence is enabled, the browser chat ID selects a `SessionManager`
snapshot in `LocalFileStorage`.

## What stays deterministic

`src/support.ts` contains the fixed order and support-case logic shared by the
tools and tests. Runtime parsing, readiness transitions, smoke-response
validation, release decisions, role authorization, and task-profile
evaluation also have offline tests.

Lessons 1 through 4, 7 through 10, 14, 16 through 21, and 23 through 25 can
call your configured model. Their wording and exact tool path can vary.
Lesson 22 uses local storage. The typed and policy boundaries validate results
before the application uses them.

Run the full local verification:

```bash
npm run check
npm run compile
```

## Project structure

```text
08-agent-application/
├── src/
│   ├── 01_first_agent.ts
│   ├── 02_add_a_tool.ts
│   ├── 03_structured_output.ts
│   ├── 04_stream_responses.ts
│   ├── 05_test_your_agent.ts
│   ├── 06_define_ui_contract.ts
│   ├── 07_render_agent_ui.ts
│   ├── 09_handle_ui_actions.ts
│   ├── 10_persist_conversations.ts
│   ├── 12_configure_runtime.ts
│   ├── 13_health_and_readiness.ts
│   ├── 14_smoke_test.ts
│   ├── 15_release_safety.ts
│   ├── 16_observe_lifecycle.ts
│   ├── 17_emit_metrics.ts
│   ├── 18_handle_failures.ts
│   ├── 19_require_approval.ts
│   ├── 20_authorize_tools.ts
│   ├── 21_connect_mcp.ts
│   ├── 22_long_term_memory.ts
│   ├── 23_manage_context.ts
│   ├── 24_route_models.ts
│   ├── 25_optimize_tradeoffs.ts
│   ├── mcp-support-server.ts
│   ├── server.ts
│   ├── support-chat.ts
│   ├── support.ts
│   ├── tools.ts
│   ├── ui-actions.ts
│   └── ui.ts
├── tests/
│   ├── production.test.ts
│   └── support.test.ts
├── web/
│   ├── index.html
│   ├── app.js
│   └── styles.css
├── Dockerfile
├── package.json
├── tsconfig.build.json
└── tsconfig.json
```

Lesson 11 lives in `Dockerfile` because the lesson artifact is the package
definition itself.

## Cost and cleanup

Model-invoking lessons can incur Amazon Bedrock usage charges. The workshop
does not provision persistent AWS resources.

Remove these local artifacts when you finish:

- `.strands/` contains lesson 22 memory.
- `.workshop-sessions/` contains lesson 10 and server session snapshots.
- `dist/` contains compiled production JavaScript.
- The `strands-support-typescript` container image can be removed if you no
  longer need the deployment exercise.

## Next steps

- [TypeScript SDK tutorials](../)
- [Strands Agents documentation](https://strandsagents.com/)
