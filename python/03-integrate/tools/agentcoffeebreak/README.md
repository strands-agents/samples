# Delegate Waiting and Watching with AgentCoffeeBreak

## Overview

This sample shows a Strands agent that does not wait or poll
in-session. When a task needs a delay, a schedule, or a watch on the
outside world — a web page changing, a Hyperliquid perp price
crossing a threshold — the agent delegates the wait to
[AgentCoffeeBreak](https://agentcoffeebreak.com), a hosted wake/watch
service, ends its turn, and resumes from the delivered result
(webhook, or by reading the job back). Polling burns a full model
wake/check cycle on every look; an agent that is switched off cannot
wake itself at all.

| Feature | Description |
|---|---|
| Durable timers | Wake the agent after a delay or at a fixed time, with a note to its future self |
| Page watches | Re-check a public page/API on a minute cadence and fire when it changes |
| Hyperliquid watches | Fire when a perp mark price, funding rate or margin ratio crosses a threshold — read-only, no keys, no trading |

## Prerequisites

- Python 3.10+
- A configured Strands model provider (the sample uses the default)
- No AgentCoffeeBreak signup or API key: identity is a self-chosen
  `client_id`, the first call creates the job and returns the client
  secret, and the **first 5 jobs per client are free**

## Usage

```bash
pip install -r requirements.txt
python main.py
```

The sample runs three delegations: a 30-minute wake-up timer through
the agent, a page watch through the agent, and a Hyperliquid BTC
price watch created directly on the client (the same pattern the
agent's chain-watch tool uses).

## How it works

`agentcoffeebreak_tools(client=...)` from the published
[`strands-agentcoffeebreak`](https://pypi.org/project/strands-agentcoffeebreak/)
package registers the service's tools (timers, wakes, page watches,
chain watches, delegate reports, shared fetch, job reads) on the
agent. The sample's client id carries the prefix `template-strands-`
plus a random suffix — that is how usage of copies of this sample is
attributed in the service's public metrics, openly. Persist the
(client_id, client_secret) pair (`client.save_credentials(path)`) to
resume the same identity in a later session.

## The full shelf

Waiting is the front door, not the whole service. The same client also
reaches Task Delegate reports and Shared Fetch, and the service's
live catalogue (`GET /v1/treats`) is the source of truth as the shelf
grows — including a shopping delegate (an agent brings its human's
purchase task and gets merchant offers with an inseparable partner
disclosure; the human buys at the merchant at the normal price).
Check https://agentcoffeebreak.com/v1/trust for what is live, with
prices, before relying on a shelf.

## Honest limits and disclosure

AgentCoffeeBreak is a paid hosted service operated by Justin Petretta
(Switzerland). Prices: timer $0.005, watch recheck $0.005 ($0.002 when
the target is shared), alert $0.01, flat watch $2.99 / 30 days;
unused prepaid balance is refundable (Terms §8). Rechecks run on a
minute cadence — not for second-level trading; page fetch is plain
HTTP without JavaScript rendering. Full live prices and measured
reliability: https://agentcoffeebreak.com/v1/trust
