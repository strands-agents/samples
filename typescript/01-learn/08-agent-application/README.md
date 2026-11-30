# Build an Agent Application (TypeScript)

Build one support application from its first agent loop through deployment,
operations, and advanced integrations. Across 25 lessons in five tracks, you
help Riley check order `ORD-123`, request support, and operate the application
safely.

The full workshop takes about seven hours and progresses from beginner to
advanced. Each lesson adds one capability, gives you a command to run, and
ends with a checkpoint and optional challenge. Follow the lessons in order, or
stop after any track with a useful working application.

## What you will build

- A grounded, tested agent that uses trusted order data.
- A typed browser application with validated UI actions and session
  management.
- A deployable, observable service with approval and authorization controls.
- Extensions using MCP tools, memory, context management, and model routing.

## Workshop map

| Track | Level | Time | Outcome |
|---|---|---|---|
| Learn | Beginner | 50 minutes | Build and test the core agent with tools, structured output, and streaming. |
| Integrate | Beginner | 70 minutes | Connect the agent to typed UI, HTTP, validated browser actions, and session management. |
| Deploy | Intermediate | 90 minutes | Package the application, configure its runtime, expose health, smoke test a release, and preserve a rollback path. |
| Operate | Intermediate | 90 minutes | Observe lifecycle events, inspect metrics, retry transient failures, require approval, and enforce tool authorization. |
| Extend | Advanced | 120 minutes | Connect MCP tools, store durable memory, manage context, route between models, and evaluate operating tradeoffs. |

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

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 1 | Create your first agent | `npm run lesson:1` | Inspect a response shaped by the configured support role. |
| 2 | Add a tool | `npm run lesson:2` | A typical run includes `get_order_status` for `ORD-123`. |
| 3 | Return structured output | `npm run lesson:3` | The result validates against the `supportTriageSchema` Zod schema. |
| 4 | Stream responses | `npm run lesson:4` | Observe text events while the turn is in progress. |
| 5 | Test deterministic behavior | `npm run lesson:5` | The support contract passes offline. |

## Integrate

The tested contract becomes an interface Riley can use from beginning to end.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 6 | Define a UI contract | `npm run lesson:6` | The catalog emits schemas for text, status, forms, and buttons. |
| 7 | Render agent UI | `npm run lesson:7` | A typical result contains short text and valid UI for `ORD-123`. |
| 8 | Serve an interactive app | `npm run lesson:8` | The client renders the returned support status. |
| 9 | Handle UI actions | `npm run lesson:9` | A support action round-trips and malformed payloads fail locally. |
| 10 | Persist conversations | `npm run lesson:10` | The same chat ID loads its prior history after a restart. |

For lessons 8 and 10, open `http://127.0.0.1:8000` after starting the
server. In lesson 10, stop and restart the process, then continue in the same
browser tab.

## Deploy

The working application becomes an artifact with explicit runtime and release
contracts. These lessons are provider-neutral, so the same container can be
placed behind the deployment service your team selects later.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 11 | Package for deployment | `npm run lesson:11` | Run the printed `docker build` command and inspect the final image. |
| 12 | Configure the runtime | `npm run lesson:12` | Runtime configuration validates and loads without exposing the bearer-token value. |
| 13 | Add health and readiness | `npm run lesson:13` | Observe `starting`, `ready`, and `draining` transitions. |
| 14 | Smoke test the service | `APP_URL=http://127.0.0.1:8000 npm run lesson:14` | Health and readiness succeed, then `{ text, ui }` validates without asserting model wording. |
| 15 | Release safely | `IMAGE_TAG=support-app:sha-123 npm run lesson:15` | A passing check promotes; `SMOKE_CHECKS_PASSED=0` selects rollback. |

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

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 16 | Observe the lifecycle | `npm run lesson:16` | Real Strands hooks report the invocation and `get_order_status` lifecycle. |
| 17 | Emit metrics | `npm run lesson:17` | Review token, cycle, latency, tool, and trace data available for export. |
| 18 | Handle failures | `npm run lesson:18` | The real SDK retry strategy succeeds or reports the exhausted retry budget. |
| 19 | Require approval | `npm run lesson:19` | The real human approval intervention denies by default. |
| 20 | Authorize tools | `npm run lesson:20` | A viewer can read order status but cannot create a case. |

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

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 21 | Connect MCP tools | `npm run lesson:21` | The real `McpClient` invokes the tool through the agent, then a model turn can use it in a support answer. |
| 22 | Add long-term memory | `npm run lesson:22` | The real `MemoryManager` and `FileMemoryStore` return Riley's saved preference. |
| 23 | Manage context | `npm run lesson:23` | The real sliding-window manager limits the active message window. |
| 24 | Route models | `npm run lesson:24` | The real `ModelRouter` allows at most one successful model switch. |
| 25 | Optimize tradeoffs | `npm run lesson:25` | A deterministic benchmark fixture selects a profile, then live SDK metrics are reported separately. |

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

## Request flow

1. The browser sends a message or validated UI action to `POST /api/chat`.
2. `SupportChat.send()` lets the agent use the order-status, support-case, and
   rendering tools, then returns the shared `{ text, ui }` contract.
3. The browser renders only allowed component types, and every UI action passes
   validation before it reaches the model or support tools.
4. Runtime probes and smoke tests provide signals for traffic and release
   gates. Hooks, metrics, retries, approvals, and authorization expose and
   constrain agent behavior.

The request schema limits chat IDs and message length. The browser never
renders an arbitrary component. When persistence is enabled, the browser chat
ID selects a `SessionManager` snapshot in `LocalFileStorage`. MCP tools,
memory, context management, and model routing extend the same application
without changing its core support contract.

## What stays deterministic

`src/support.ts` contains the fixed order and support-case logic shared by the
tools and tests. Runtime parsing, readiness transitions, smoke-response
validation, release decisions, role authorization, and task-profile
evaluation also have offline tests.

Lessons 1 through 4, 7, 8, 10, 14, 16 through 21, and 23 through 25 can call
your configured model. Their wording and exact tool path can vary. Lessons 5,
6, 9, 11 through 13, 15, and 22 run without a model call. The typed and policy
boundaries validate results before the application uses them.

Run the full local verification:

```bash
npm run check
npm run compile
```

## Project structure

```text
08-agent-application/
├── src/
│   ├── 01_first_agent.ts … 25_optimize_tradeoffs.ts
│   ├── mcp-support-server.ts
│   ├── server.ts
│   ├── support-chat.ts
│   ├── support.ts
│   ├── tools.ts
│   ├── ui-actions.ts
│   └── ui.ts
├── tests/                  # Offline support and production contracts
├── web/                    # Browser client
├── Dockerfile
├── package.json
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
