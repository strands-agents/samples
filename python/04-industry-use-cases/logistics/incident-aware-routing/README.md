# Incident-Aware Routing Before the Strands Agent Loop

A shipment delay triggers a burst of near-identical "where is my shipment?" questions. This sample compares sending every request through the Strands agent loop with an application-level route that answers eligible incident lookups before Strands is called, so the burst stops consuming the model quota that unrelated requests need.

## Overview

### Sample Details

| Information            | Details                                                              |
|------------------------|----------------------------------------------------------------------|
| **Agent Architecture** | Single-agent, with an application router in front of it              |
| **Native Tools**       | None                                                                 |
| **Custom Tools**       | `lookup_shipment_status`, `propose_incident_route`                   |
| **MCP Servers**        | None                                                                 |
| **Use Case Vertical**  | Logistics                                                            |
| **Complexity**         | Intermediate                                                         |
| **Model Provider**     | Scripted offline provider implementing the Strands `Model` interface |
| **SDK Used**           | Strands Agents SDK (`strands-agents==1.69.0`)                        |

### The problem

Every request that enters the agent loop costs provider calls: here, two for a status lookup (a tool-use turn, then the answer). Provider quota is shared. When an incident makes hundreds of customers ask the same kind of question, those calls crowd out unrelated requests, which then get throttled through no fault of their own.

The incident lookups do not need a model. Once the application knows "shipments in incident X are affected, and status questions about them can be answered from the status store", it can answer them directly. This sample builds that route safely and measures what it does to unrelated traffic.

It is not a response cache, a transcript recorder or a new SDK feature. The only thing cached is a routing decision.

### Flow

```
                         request (trusted caller + parsed fields, untrusted text)
                                              |
                              +---------------v----------------+
                              | 1. authorization gate          |--- not allowed --> DENIED
                              |    (both variants)             |    (fixed text, no data read)
                              +---------------+----------------+
                                              |
                              +---------------v----------------+
       routed variant only -> | 2. live route for this         |
                              |    shipment's incident?        |
                              +-------+----------------+-------+
                                  yes |                | no / cannot verify
                    +-----------------v------+   +-----v--------------------------+
                    | read CURRENT status    |   | 3. Strands Agent               |
                    | from the store,        |   |    provider call  (quota)      |
                    | templated answer       |   |    -> lookup_shipment_status   |
                    | 0 provider calls       |   |    -> propose_incident_route * |
                    +------------------------+   |    -> final answer             |
                                                 +-----+--------------------------+
                                                       | proposal (data only)
                                                 +-----v--------------------------+
                                                 | application validates, then    |
                                                 | activates a bounded route      |
                                                 +--------------------------------+
   * offered to the model only in the routed variant
```

### Key Features

- **Routes are proposed by the model and activated only by application code.** The first eligible request goes through Strands and produces a proposal as plain data. `validate_proposal` checks the action type, that the incident is confirmed and active, the current shipment-to-incident mapping, and tenant scope. Tenant and expiry come from trusted inputs; the model's TTL can only shorten the application's bound. The registry is never pre-seeded.
- **A route grants nothing.** Every request passes the same access check, and the lookup tool enforces it again, because the model may ask for a different shipment than the one the application parsed. Caller identity is bound to the tool by the application and never travels through model-generated arguments.
- **Only the routing decision is cached, and it is invalidated when its source data changes.** A route depends on the incident's state and on which shipments are mapped to it. The store publishes a change event on every write to either, and the registry drops the affected routes immediately. Each route also records the incident version it was validated against, so a missed notification still cannot leave a stale route in use. Shipment status and ETA are never cached: every answer reads the store.
- **Real Strands, no cloud.** Both variants run a real `strands.Agent` with a real tool call. The model is a small scripted provider written against the documented [custom model provider](https://strandsagents.com/docs/user-guide/sdk/model-providers/custom_model_provider/) interface.
- **A deterministic benchmark.** One shared simulated quota, a simulated clock, seeded traffic, counts only.

## Prerequisites

- Python **3.10+**
- [uv](https://docs.astral.sh/uv/getting-started/installation/) for dependency management

No AWS account, credentials, API keys or model access are needed. After the one-time dependency install, everything runs offline.

## Setup

```bash
cd python/04-industry-use-cases/logistics/incident-aware-routing
uv sync
```

## Usage

**Run both variants on the same seeded traffic, with and without the burst:**
```bash
uv run python -m incident_routing.benchmark
```

**Machine-readable output:**
```bash
uv run python -m incident_routing.benchmark --json
```

**Change the experiment:**
```bash
uv run python -m incident_routing.benchmark --mode burst --seed 11 --quota 60 --burst-rate 50
```

| Option         | Default | Meaning                                                  |
|----------------|---------|----------------------------------------------------------|
| `--mode`       | `both`  | `burst`, `no-burst` or `both`                            |
| `--seed`       | `7`     | Seed for arrival times and shipment choice               |
| `--quota`      | `40`    | Provider calls admitted per 60-second window, shared     |
| `--windows`    | `10`    | Number of 60-second windows simulated                    |
| `--burst-rate` | `30`    | Extra incident lookups per window during the burst       |

**Run the tests, lint and type checks:**
```bash
uv run pytest
uv run ruff check .
uv run mypy
```

## Workload

Each 60-second window contains, at seeded random arrival times:

| Traffic class      | Per window                         | Provider calls when it reaches Strands |
|--------------------|------------------------------------|----------------------------------------|
| `unrelated_status` | 8 lookups for shipments with no incident | 2                                 |
| `unrelated_other`  | 4 returns-policy questions         | 1                                      |
| `unauthorized`     | 1 caller asking about someone else's shipment | 0 (stopped at the gate)     |
| `incident_status`  | 1, plus 30 during burst windows 3 to 6 | 2 (3 when it also proposes a route) |

Background traffic needs about 22 calls per window against a quota of 40, so it fits with room to spare until the burst arrives. Halfway through the burst the authoritative ETA for the incident shipments changes, so correctness is checked against data that moves.

## Example output

This is the unedited output of `uv run python -m incident_routing.benchmark` at the default settings:

```
== mode: burst ==
seed=7  windows=10 x 60s  shared quota=40 provider calls/window
workload: unrelated_status=80, unrelated_other=40, incident_status=130, unauthorized=10

variant   traffic class           reqs    correct     denied  quota_rej other_fail   calls_ok  calls_thr  fast_path     routes
baseline  incident_status          130         69          0         61          0        140         61          0          0
baseline  unrelated_status          80         60          0         20          0        120         20          0          0
baseline  unrelated_other           40         32          0          8          0         32          8          0          0
baseline  unauthorized              10          0         10          0          0          0          0          0          0
baseline  TOTAL                    260        161         10         89          0        292         89          0          0

routed    incident_status          130        130          0          0          0          6          0        128          2
routed    unrelated_status          80         80          0          0          0        160          0          0          0
routed    unrelated_other           40         40          0          0          0         40          0          0          0
routed    unauthorized              10          0         10          0          0          0          0          0          0
routed    TOTAL                    260        250         10          0          0        206          0        128          2

unrelated rejection rate, baseline: 23.33%
unrelated rejection rate, routed  : 0.00%

== mode: no-burst ==
seed=7  windows=10 x 60s  shared quota=40 provider calls/window
workload: unrelated_status=80, unrelated_other=40, incident_status=10, unauthorized=10

variant   traffic class           reqs    correct     denied  quota_rej other_fail   calls_ok  calls_thr  fast_path     routes
baseline  incident_status           10         10          0          0          0         20          0          0          0
baseline  unrelated_status          80         80          0          0          0        160          0          0          0
baseline  unrelated_other           40         40          0          0          0         40          0          0          0
baseline  unauthorized              10          0         10          0          0          0          0          0          0
baseline  TOTAL                    140        130         10          0          0        220          0          0          0

routed    incident_status           10         10          0          0          0          6          0          8          2
routed    unrelated_status          80         80          0          0          0        160          0          0          0
routed    unrelated_other           40         40          0          0          0         40          0          0          0
routed    unauthorized              10          0         10          0          0          0          0          0          0
routed    TOTAL                    140        130         10          0          0        206          0          8          2

unrelated rejection rate, baseline: 0.00%
unrelated rejection rate, routed  : 0.00%
```

How to read it:

- **Unrelated rejection rate** is unrelated requests rejected due to quota divided by all unrelated requests attempted (`unrelated_status` plus `unrelated_other`). In the burst run the baseline rejects 28 of 120; the routed variant rejects none.
- **Without the burst, routing changes nothing for unrelated traffic.** Both variants reject zero. Routing is a response to contention, not a general speed-up.
- **Route creation is not free.** The routed variant spends 6 provider calls on two route activations (three calls each). The route's 300-second lifetime expires once during the 600-second run, so it is created and then refreshed.
- `denied` counts authorization denials and is separate from `quota_rej`. `correct` compares each answer with the store's status and ETA at the time of the request.

## Key assumptions

- **Fixtures carry parsed fields.** Each request has an intent and an exact shipment reference, or none when the reference is missing or ambiguous. This sample does not include an intent classifier.
- **Fixed-window quota.** One counter per run admits up to `--quota` provider calls per 60-second window and throttles the rest. Every attempted call is charged exactly once at the provider boundary.
- **All turns of a request are charged to its arrival window.** A real request spreads its calls over time. This approximation keeps the simulation deterministic.
- **No retries.** The agent is created with `ModelRetryStrategy(max_attempts=1)` in both variants, so a throttled call rejects the request and is counted once.
- **Requests are handled one at a time in arrival order.** There is no concurrency and nothing sleeps.
- **A fresh `Agent` per request.** No conversation state carries over, so an answer never depends on earlier request text.
- **Source outages.** If a live route applies but the status read fails, the fast path returns an explicit "unavailable". If the route cannot be verified at all, the request takes the normal workflow, whose tool reports the outage. Neither path returns old data.

## What a real deployment would need

- A real model provider and its actual throttling behaviour (token-based limits, retries with backoff, concurrency) in place of the fixed-window call counter.
- Intent and shipment-reference extraction for free-text requests, with its own error handling. A wrong parse must fail towards the agent loop or a clarification, never towards the fast path.
- A shared, durable route registry if more than one process serves traffic, with change events delivered from the system of record (for example a stream or CDC feed). The version check is what keeps a delayed or lost event from leaving a stale route in use.
- Incident confirmation by an operational source of truth, with human approval if the business requires it.
- Authentication, tenant isolation and audit logging for route activation, use and invalidation.
- Monitoring of fast-path hit rate, rejected proposals and invalidations, plus an operator switch to disable routing.

## Project Structure

| Component        | File(s)                          | Description                                                        |
|------------------|----------------------------------|--------------------------------------------------------------------|
| Entry point      | `incident_routing/desk.py`       | Authorization gate, fast path, Strands fallback                    |
| Routes           | `incident_routing/routes.py`     | Proposal validation, route registry, invalidation                  |
| Store            | `incident_routing/store.py`      | Authoritative status store, change events, access rule             |
| Tools            | `incident_routing/tools.py`      | Strands tools bound to the trusted caller                          |
| Model provider   | `incident_routing/provider.py`   | Scripted offline `Model` implementation, charges the quota         |
| Quota and clock  | `incident_routing/quota.py`      | Shared fixed-window quota and simulated clock                      |
| Workload         | `incident_routing/workload.py`   | Seeded traffic generator                                           |
| Benchmark        | `incident_routing/benchmark.py`  | Runs both variants and prints the comparison                       |
| Fixtures         | `incident_routing/fixtures.py`   | Synthetic shipments, incidents and callers                         |
| Tests            | `tests/`                         | Route lifecycle, authorization, invalidation, quota and comparison |

## Disclaimer

This sample is provided for educational and demonstration purposes only. It is not intended for production use without further development, testing, and hardening.
