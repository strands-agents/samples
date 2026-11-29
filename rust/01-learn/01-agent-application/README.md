# Build an Agent Application with Rust

Build a support-triage agent, add tools and structured output, then turn it into
an interactive application with typed UI and persistent sessions.

Riley opens a support chat because order `ORD-123` has not arrived. At first,
the assistant can only explain how it can help. Each lesson removes one real
limitation: it gains trusted order data, returns values application code can
validate, streams progress, renders a useful interface, accepts safe actions,
and remembers the conversation after a restart.

This is one continuous project rather than 25 disconnected examples. By the
end, Riley can check the shipment, request help, submit an escalation reason,
receive case `CASE-123`, and continue the same conversation later. You then
package that application, add release gates and operating controls, and extend
it with MCP, memory, context management, and model routing.

> **Developer preview:** the Rust SDK crates are not published yet. This
> workshop pins the `strands` dependency to commit
> `9c5d95105a8660e78b166ca40a7ba99f8d67d0f9`, the exact head of the Rust SDK
> pull request used to author the workshop. See [Dependency strategy](#dependency-strategy).

| Detail | Value |
|---|---|
| Level | Beginner through advanced |
| Available now | 5 tracks, 25 lessons |
| Time | About 7 hours |
| SDK concepts | Agent loop, tools, structured output, streaming, testing, generated UI, sessions, hooks, interrupts, MCP tools, memory, context management, model routing |
| Scenario | Help Riley check order `ORD-123` and open a support case |

## What you will build

- A grounded support agent designed to use trusted order data instead of
  guessing a status.
- Typed order and escalation tools with offline tests.
- A Serde and JSON Schema component contract for text, status, forms, and buttons.
- An Axum chat API and browser client that render agent-selected UI.
- Validated browser actions and file-backed conversation sessions.
- A container image with runtime configuration, health endpoints, smoke checks,
  and release gates.
- Lifecycle hooks, agent metrics, bounded retries, human approval, and
  authorization boundaries.
- MCP tool discovery, durable memory, automatic context management, model
  fallback, and a measurable optimization policy.

## Workshop map

| Track | Status | Level | Time | Scope |
|---|---|---|---|---|
| Learn | Available | Beginner | 50 minutes | Build and test the core agent with tools, structured output, and streaming. |
| Integrate | Available | Beginner | 70 minutes | Connect the agent to typed UI, HTTP, validated browser actions, and sessions. |
| Deploy | Available | Intermediate | 90 minutes | Package the application, validate runtime configuration, publish health endpoints, run a smoke check, and gate a release. |
| Operate | Available | Intermediate | 90 minutes | Observe hooks, read agent metrics, bound retries, pause for approval, and authorize tools. |
| Extend | Available | Advanced | 120 minutes | Discover MCP tools, keep durable memory, manage context, route across models, and evaluate tradeoffs. |

The SDK supplies the agent, hook, interrupt, MCP, memory, context-management,
and routing APIs in these lessons. Runtime configuration, release policy,
role-to-tool mapping, and profile selection are application-level patterns.
Replace those policies with the controls and measurements used by your
deployment platform.

## How each lesson works

Each lesson opens with the next problem in Riley's story and a compact list of
the concepts you will use. The generated page then keeps the work in two
substantial sections:

- **Build it** combines the explanation with the complete implementation.
- **Run and verify** keeps the command, scenario, checkpoint, and extension
  challenge together.

You can run the examples independently, but the progression is clearest in
order.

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

The Bedrock SDK is behind the local `bedrock` feature so deterministic lessons
and tests stay lightweight and offline.

## Learn

Riley's request moves from an ungrounded conversation to a tested support
contract.

| # | Story beat | Run | Expected result |
|---|---|---|---|
| 1 | Establish a safe support role without claiming to know the order status. | `cargo run --features bedrock --example first_agent` | Inspect a response shaped by the configured support role. |
| 2 | Connect the agent to trusted order data. | `cargo run --features bedrock --example add_a_tool` | Typical run: the trace includes the typed order tool for `ORD-123`. |
| 3 | Turn the answer into fields application code can validate. | `cargo run --features bedrock --example structured_output` | The result deserializes as a typed `TriageSummary`. |
| 4 | Show progress before the entire turn finishes. | `cargo run --features bedrock --example stream_responses` | Observe text events as the turn progresses. |
| 5 | Protect business rules from model and network variability. | `cargo run --example test_your_agent` | The mock tool loop and support contract pass offline. |

Run the complete Rust test suite with:

```bash
cargo test --all-targets --features bedrock,mcp
```

## Integrate

The tested contract becomes an interface Riley can use from beginning to end.

| # | Story beat | Run | Expected result |
|---|---|---|---|
| 6 | Define the only components the application trusts. | `cargo run --example define_ui_contract` | The component enum produces the expected JSON Schema. |
| 7 | Let the agent choose validated components for the current turn. | `cargo run --features bedrock --example render_agent_ui` | Typical run: the result contains short text and validated UI for `ORD-123`. |
| 8 | Move the support turn into a browser application. | `cargo run --features bedrock --example serve_chat_api` | Typical browser turn: the client renders the returned support status. |
| 9 | Validate form and button actions before they reach the agent. | `cargo run --example handle_ui_actions` | A support action round-trips and malformed payloads fail locally. |
| 10 | Preserve Riley's context when the server restarts. | `cargo run --features bedrock --example persist_conversations` | The same chat ID loads its prior history after a restart. |

For lessons 8 and 10, open `http://127.0.0.1:8000`. Set `PORT` to use another
port. Set `HOST=0.0.0.0` only when the surrounding deployment provides the
network and authentication controls appropriate for your environment.

## Deploy

Riley's working local application becomes a release candidate. These lessons
make its runtime contract explicit before traffic reaches it.

| # | Story beat | Run | Expected result |
|---|---|---|---|
| 11 | Package the same server and browser assets as a non-root container. | `docker build -t strands-support-rust .` | The image contains the release server, static UI, CA certificates, and a container health check. |
| 12 | Validate environment configuration without logging credentials. | `cargo run --example configure_runtime` | The process prints its host, port, model ID, and session path. |
| 13 | Separate process liveness from dependency readiness. | `cargo run --example health_and_readiness` | Inspect the contracts served by `GET /health` and `GET /ready`. |
| 14 | Verify the deployed process through its public contracts. | `cargo run --example smoke_test` | Bounded requests check `/health`, `/ready`, and one `/api/chat` response shaped as `{ "text": ..., "ui": [...] }` without asserting model wording. |
| 15 | Require a digest, passing tests, a passing smoke check, and a rollback target. | `cargo run --example release_safety` | The candidate is promoted only when every deterministic gate passes, with rollback, cleanup, and log-retention guidance. |

Start lesson 8 or 10 in another terminal before lesson 14. The smoke test makes
one model call, so the server needs working provider credentials and model
access. Set `BASE_URL` when the server is not at `http://127.0.0.1:8000`, and
set `SMOKE_TIMEOUT_SECONDS` from 1 to 120 when the default 30-second bound does
not fit the deployment. For a local container:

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
AWS request.

| # | Story beat | Run | Expected result |
|---|---|---|---|
| 16 | Observe the agent loop instead of treating one invocation as a black box. | `cargo run --example observe_lifecycle` | The SDK hook recorder lists model, tool, message, and invocation events in order. |
| 17 | Read token, cycle, and context measurements from the completed turn. | `cargo run --example emit_metrics` | The recorded usage is emitted from `AgentResult::metrics()`. |
| 18 | Retry a transient model throttle without retrying forever. | `cargo run --example handle_failures` | The bounded SDK retry strategy succeeds on its second scripted attempt. |
| 19 | Stop a consequential tool call until a human approves it. | `cargo run --example require_approval` | The agent returns a real interrupt and deterministically denies the pending tool by default. |
| 20 | Enforce the caller's role before a tool executes. | `cargo run --example authorize_tools` | A viewer can read an order but cannot create a support case. |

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

| # | Story beat | Run | Expected result |
|---|---|---|---|
| 21 | Discover tools from an MCP server rather than compiling every integration into the application. | `cargo run --features mcp --example connect_mcp` | The real `McpClient` discovers an allowlisted tool from the in-process server and the agent calls it as `support_shipping_policy`. |
| 22 | Remember a durable customer preference across conversations. | `cargo run --example long_term_memory` | `FileMemoryStore` writes and searches a markdown memory entry. |
| 23 | Keep long conversations within a model's useful context window. | `cargo run --example manage_context` | The agent runs with the SDK's automatic context-management strategy and reports context measurements. |
| 24 | Continue a turn when the preferred model is unavailable. | `cargo run --example route_models` | `ModelRouter` observes one primary failure and completes on the backup. |
| 25 | Require a combined quality, latency, and estimated-cost budget. | `cargo run --example optimize_tradeoffs` | Mock SDK usage is reported separately from deterministic benchmark fixtures, then only profiles meeting every criterion remain eligible. |

Lesson 21 starts a small in-process MCP server over a duplex transport, applies
an allowlist, and uses a scripted model so the full tool call stays offline.
Replace that transport with a trusted stdio or streamable HTTP server when you
connect a real integration. Lesson 22 writes under `.workshop-memory` by
default. Model output in a live integration can vary even when the tool,
memory, and policy boundaries are deterministic.

## Follow the completed request

1. The browser sends a message or validated UI action to `POST /api/chat`.
2. `SupportChat::send()` lets the agent use the order-status, support-case, and
   rendering tools.
3. The server returns the shared `{ "text": ..., "ui": [...] }` contract.
4. The browser renders only the component types defined by the UI contract.

The request parser limits chat IDs and message length. The browser never
renders an arbitrary component, and a UI action must pass the allowlist and
payload validation before it reaches the model or support tools.
The browser chat ID selects a `SessionManager` snapshot in `LocalFileStorage`.

## What stays deterministic

`src/lib.rs` contains the fixed order and support-case logic shared by the
tools and tests. `src/production.rs` contains deterministic runtime, release,
authorization, and optimization helpers. Lessons 5, 6, 9, and 12-25 run
without an AWS model call after Cargo has fetched dependencies. Lesson 14 needs
a running workshop server, and lesson 21 needs an MCP server when you want to
discover real tools. Lessons 1-4, 7, 8, and 10 call your configured model, so
their wording and tool choices can vary. The typed boundaries still validate
each result before the application uses it.

## What to try next

- Change the known order in `src/lib.rs` and update the deterministic tests.
- Add another typed tool, such as a shipping-policy lookup.
- Add a component to `UiComponent` and a matching renderer in `web/app.js`.
- Inspect `model.requests()` in a test to verify the tool definitions and
  conversation sent to the model.
- Export lesson 17 through the OpenTelemetry feature used by your platform.
- Replace lesson 20's two-role table with your identity provider and policy
  engine.
- Add a second MCP server with a narrow tool filter and separate credentials.

## Project structure

```text
01-agent-application/
├── examples/
│   ├── first_agent.rs
│   ├── add_a_tool.rs
│   ├── structured_output.rs
│   ├── stream_responses.rs
│   ├── test_your_agent.rs
│   ├── define_ui_contract.rs
│   ├── render_agent_ui.rs
│   ├── serve_chat_api.rs
│   ├── handle_ui_actions.rs
│   ├── persist_conversations.rs
│   ├── configure_runtime.rs
│   ├── health_and_readiness.rs
│   ├── smoke_test.rs
│   ├── release_safety.rs
│   ├── observe_lifecycle.rs
│   ├── emit_metrics.rs
│   ├── handle_failures.rs
│   ├── require_approval.rs
│   ├── authorize_tools.rs
│   ├── connect_mcp.rs
│   ├── long_term_memory.rs
│   ├── manage_context.rs
│   ├── route_models.rs
│   └── optimize_tradeoffs.rs
├── src/
│   ├── lib.rs
│   ├── application.rs
│   └── production.rs
├── tests/workshop.rs
├── Dockerfile
├── .dockerignore
└── web/
    ├── index.html
    ├── app.js
    └── styles.css
```

## Cost and cleanup

Lessons 1-4, 7, 8, and 10 make Amazon Bedrock inference calls and may incur
usage charges. A real MCP server substituted in lesson 21 may have its own
costs and data-handling policy. The workshop creates no AWS infrastructure.
Delete the local container image and named volume, `target/`,
`.workshop-sessions/`, and `.workshop-memory/` when you finish.

## Troubleshooting

- **Access denied or model unavailable:** confirm Bedrock model access and that
  `AWS_REGION` supports `MODEL_ID` (or `BEDROCK_MODEL_ID`).
- **No credentials:** configure an AWS profile or another provider in the AWS
  default credential chain.
- **Rust version error:** install Rust 1.96 or newer; that is the SDK's current
  minimum supported version.
- **Git dependency cannot be fetched:** confirm GitHub access, then retry
  `cargo fetch`.

## Dependency strategy

The Rust SDK pull request has not published `strands` and `strands-macros` to
crates.io. Pinning a full Git commit keeps this workshop reproducible and makes
SDK updates explicit in review. Once the crates are published, replace the Git
dependency with the released `strands` version and commit the regenerated
`Cargo.lock`.
