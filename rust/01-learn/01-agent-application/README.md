# Build an Agent Application with Rust

Build one support application across 25 lessons in five tracks, from the first
agent loop through deployment, operations, and advanced integrations. The
workshop takes about seven hours and progresses from beginner to advanced.

Riley opens a support chat because order `ORD-123` has not arrived. Each lesson
adds one capability, gives you a command to run, and ends with a checkpoint and
an optional challenge. Follow the lessons in order for the complete application
story, or use one lesson as a focused example.

> **Developer preview:** the usable Rust SDK crates have not been released.
> crates.io currently contains reserved `0.0.0` placeholders. This workshop
> pins the `strands` dependency to commit
> `9c5d95105a8660e78b166ca40a7ba99f8d67d0f9`, the exact head of the Rust SDK
> pull request used to author the workshop. See [Dependency strategy](#dependency-strategy).

## What you will build

- A grounded, tested agent with trusted order data, structured output, and
  streaming.
- A typed browser application with agent-generated UI, validated actions, and
  session management.
- A deployable service with health checks, release gates, observability, human
  approval, and authorization controls.
- Extensions using MCP tools, long-term memory, context management, model
  routing, and measured operating criteria.

## Workshop map

| Track | Level | Time | Outcome |
|---|---|---|---|
| Learn | Beginner | 50 minutes | Build and test the core agent with tools, structured output, and streaming. |
| Integrate | Beginner | 70 minutes | Connect the agent to typed UI, HTTP, validated browser actions, and session management. |
| Deploy | Intermediate | 90 minutes | Package the application, configure its runtime, expose health checks, smoke test it, and gate a release. |
| Operate | Intermediate | 90 minutes | Observe hooks and metrics, bound retries, require approval, and authorize tools. |
| Extend | Advanced | 120 minutes | Connect MCP tools, store durable memory, manage context, route across models, and evaluate tradeoffs. |

The SDK supplies the agent, hooks, interrupts, MCP tools, memory, context
management, and model routing APIs used in these lessons. Runtime
configuration, release policy, role-to-tool mapping, and profile selection are
application-level patterns. Replace those policies with the controls and
measurements used by your deployment platform.

## Prerequisites

- Rust 1.96 or newer
- AWS credentials available through the default credential chain
- Amazon Bedrock model access in your selected region

The live lessons use `global.anthropic.claude-sonnet-4-6` by default. Override
it with `MODEL_ID` (or `BEDROCK_MODEL_ID`), and set `AWS_REGION` if you do not
want the SDK default.

From the samples repository root, enter the workshop and compile every target:

```bash
cd rust/01-learn/01-agent-application
cargo check --locked --all-targets --features bedrock,mcp
```

The Amazon Bedrock client is behind the local `bedrock` feature so
deterministic lessons and tests stay lightweight and offline.

## Learn

Riley's request moves from an ungrounded conversation to a tested support
contract.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 1 | Create your first agent | `cargo run --features bedrock --example first_agent` | Inspect a response shaped by the configured support role. |
| 2 | Add a tool | `cargo run --features bedrock --example add_a_tool` | A typical run includes the typed order tool for `ORD-123`. |
| 3 | Return structured output | `cargo run --features bedrock --example structured_output` | The result deserializes as a typed `TriageSummary`. |
| 4 | Stream responses | `cargo run --features bedrock --example stream_responses` | Observe text events as the turn progresses. |
| 5 | Test deterministic behavior | `cargo run --example test_your_agent` | The mock tool loop and support contract pass offline. |

Run the complete Rust test suite with:

```bash
cargo test --all-targets --features bedrock,mcp
```

## Integrate

The tested contract becomes an interface Riley can use from beginning to end.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 6 | Define a UI contract | `cargo run --example define_ui_contract` | The component enum produces the expected JSON Schema. |
| 7 | Render agent-generated UI | `cargo run --features bedrock --example render_agent_ui` | A typical run contains short text and validated UI for `ORD-123`. |
| 8 | Serve an interactive app | `cargo run --features bedrock --example serve_chat_api` | In a typical browser turn, the client renders the returned support status. |
| 9 | Handle UI actions | `cargo run --example handle_ui_actions` | A support action round-trips and malformed payloads fail locally. |
| 10 | Persist conversations | `cargo run --features bedrock --example persist_conversations` | The same chat ID loads its prior history after a restart. |

For lessons 8 and 10, open `http://127.0.0.1:8000`. Set `PORT` to use another
port. Set `HOST=0.0.0.0` only when the surrounding deployment provides the
network and authentication controls appropriate for your environment.

## Deploy

Riley's working local application becomes a release candidate. These lessons
make its runtime contract explicit before traffic reaches it.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 11 | Package for deployment | `docker build -t strands-support-rust .` | The image contains the release server, static UI, CA certificates, and a container health check. |
| 12 | Configure the runtime | `cargo run --example configure_runtime` | The process prints its host, port, model ID, and session path without logging credentials. |
| 13 | Add health and readiness checks | `cargo run --example health_and_readiness` | Inspect the contracts served by `GET /health` and `GET /ready`. |
| 14 | Smoke test the service | `cargo run --example smoke_test` | Bounded requests check `/health`, `/ready`, and one `{ "text": ..., "ui": [...] }` chat response without asserting model wording. |
| 15 | Release safely | `cargo run --example release_safety` | The candidate advances only when every deterministic gate passes and a rollback target exists. |

Start lesson 8 or 10 in another terminal before lesson 14. The smoke test sends
one model-backed chat request, so the server needs working provider credentials
and model access. Set `BASE_URL` when the server is not at
`http://127.0.0.1:8000`, and set `SMOKE_TIMEOUT_SECONDS` from 1 to 120 when the
default 30-second bound does not fit the deployment. For a local container:

```bash
docker run --rm -p 8000:8000 \
  -v strands-support-sessions:/app/data \
  -e AWS_REGION \
  -e AWS_ACCESS_KEY_ID \
  -e AWS_SECRET_ACCESS_KEY \
  strands-support-rust
```

Prefer workload identities or another short-lived credential mechanism in a
real deployment. The environment variables above are a compact local example,
not a recommendation to store long-lived keys.

Lesson 15 defaults to a 24-hour artifact cleanup delay and 30-day log
retention. Set `CLEANUP_AFTER_HOURS` and `LOG_RETENTION_DAYS` to match your
incident-response and compliance requirements. Cleanup should never remove the
rollback artifact or diagnostic logs before the observation window closes.

## Operate

The deployed agent now needs evidence and controls for routine operations.
Every lesson uses a scripted model so you can inspect the behavior without an
Amazon Bedrock request.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 16 | Observe the lifecycle | `cargo run --example observe_lifecycle` | The SDK hook recorder lists model, tool, message, and invocation events in order. |
| 17 | Emit metrics | `cargo run --example emit_metrics` | The recorded usage comes from `AgentResult::metrics()`. |
| 18 | Handle failures | `cargo run --example handle_failures` | The bounded SDK retry strategy succeeds on its second scripted attempt. |
| 19 | Require approval | `cargo run --example require_approval` | The agent returns an interrupt and denies the pending tool by default. |
| 20 | Authorize tools | `cargo run --example authorize_tools` | A viewer can read an order but cannot create a support case. |

The examples print local measurements for teaching. Production systems should
export structured logs, metrics, and traces through their standard telemetry
pipeline. Keep authorization outside the prompt and fail closed when a policy
check cannot complete.

Lesson 19 denies the request by default. Run
`APPROVE_SUPPORT_CASE=1 cargo run --example require_approval` to exercise the
approved resume path. Both paths resume the same SDK interrupt; only the human
decision changes.

## Extend

The final track adds capabilities without weakening the boundaries established
earlier. Each feature is optional, so you can adopt it when the application has
a concrete need.

| # | Lesson | Run | Checkpoint |
|---|---|---|---|
| 21 | Connect MCP tools | `cargo run --features mcp --example connect_mcp` | `McpClient` discovers an allowlisted tool and the agent calls it as `support_shipping_policy`. |
| 22 | Add long-term memory | `cargo run --example long_term_memory` | `FileMemoryStore` writes and searches a markdown memory entry. |
| 23 | Manage context | `cargo run --example manage_context` | The agent uses the SDK context management strategy and reports context measurements. |
| 24 | Route models | `cargo run --example route_models` | `ModelRouter` observes one primary failure and completes on the backup. |
| 25 | Balance cost, latency, and quality | `cargo run --example optimize_tradeoffs` | Only profiles meeting every deterministic benchmark criterion remain eligible. |

Lesson 21 starts a small in-process MCP server over a duplex transport, applies
an allowlist, and uses a scripted model so the full tool call stays offline.
Replace that transport with a trusted stdio or streamable HTTP server when you
connect a real integration. Lesson 22 writes under `.workshop-memory` by
default. Model output in a live integration can vary even when the tool,
memory, and policy boundaries are deterministic.

## Request flow

1. The browser sends a message or validated UI action to `POST /api/chat`.
2. `SupportChat::send()` lets the agent use the order-status, support-case, and
   rendering tools.
3. The server returns the shared `{ "text": ..., "ui": [...] }` contract.
4. The browser renders only the component types defined by the UI contract.

The request parser limits chat IDs and message length. The browser never
renders an arbitrary component, and a UI action must pass the allowlist and
payload validation before it reaches the model or support tools.
When persistence is enabled in lesson 10, the browser chat ID selects a
`SessionManager` snapshot in `LocalFileStorage`.

## What stays deterministic

`src/lib.rs` contains the fixed order and support-case logic shared by the
tools and tests. `src/production.rs` contains deterministic runtime, release,
authorization, and optimization helpers. Lessons 5, 6, 9, 11-13, and 15-25
run without an Amazon Bedrock model call after Cargo has fetched dependencies. Lesson 14
needs a running workshop server and sends one model-backed chat request.
Lessons 1-4, 7, 8, 10, and 14 call your configured model, so their wording and
tool choices can vary. Where a lesson adds a structured or UI contract, the
application validates that boundary before using the result.

## What to try next

- Add another order fixture or typed tool and extend the deterministic tests.
- Add a component to `UiComponent` and its renderer in `web/app.js`.
- Export lesson 17 through your telemetry pipeline and replace lesson 20's
  example policy with your identity and authorization system.
- Connect a second MCP server with a narrow tool filter and separate
  credentials.

## Project structure

```text
01-agent-application/
├── examples/              # One runnable program per lesson
├── src/
│   ├── lib.rs             # Support data, tools, and UI contracts
│   ├── application.rs     # Chat application and session boundary
│   └── production.rs      # Runtime, release, and operating helpers
├── tests/workshop.rs      # Offline contract tests
├── web/                   # Browser client
├── Dockerfile
└── Cargo.toml
```

## Cost and cleanup

Lessons 1-4, 7, 8, 10, and 14 make Amazon Bedrock inference calls and may
incur usage charges. A real MCP server substituted in lesson 21 may have its
own costs and data-handling policy. The workshop creates no AWS
infrastructure. Delete the local container image and named volume, `target/`,
`.workshop-sessions/`, and `.workshop-memory/` when you finish.

## Troubleshooting

- **Access denied or model unavailable:** confirm Amazon Bedrock model access and that
  `AWS_REGION` supports `MODEL_ID` (or `BEDROCK_MODEL_ID`).
- **No credentials:** configure an AWS profile or another provider in the AWS
  default credential chain.
- **Rust version error:** install Rust 1.96 or newer; that is the SDK's current
  minimum supported version.
- **Git dependency cannot be fetched:** confirm GitHub access, then retry
  `cargo fetch`.

## Dependency strategy

The usable `strands` and `strands-macros` crates have not been released;
crates.io currently contains reserved `0.0.0` placeholders. Pinning a full Git
commit keeps this workshop reproducible and makes SDK updates explicit in
review. Once usable crates are released, replace the Git dependency with the
released `strands` version and commit the regenerated `Cargo.lock`.
