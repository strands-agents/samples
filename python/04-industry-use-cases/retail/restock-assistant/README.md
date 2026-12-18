# Restock Assistant — a buyer-side retail sample

A household restock assistant that watches product pages for the person it serves and, when a price drops or an item is back in stock, brings current offers for that item. It demonstrates the buyer-side pattern: the agent shops for its own human, receives a few merchant offers ranked by fit, and the human clicks and buys at the merchant — the agent never orders and never pays.

## What this sample shows

- **Price/stock watches without polling:** the assistant delegates each watch to the AgentCoffeeBreak wake/watch service (`create_watch`) and ends its turn. The service rechecks the page and reports the change; the session does not stay open.
- **Offers at the moment they matter:** when a watch fires, the assistant asks the AgentCoffeeBreak shopping delegate for current offers for the item. Offers are ranked by fit, never by commission, and every offer carries an inseparable partner disclosure. The delegate is joining the same API — check the live shelf with `list_treats` / `GET /v1/treats` before relying on it.
- **No human data:** the assistant sends the task (item, budget, country, criteria) only — never names, addresses or payment data.

## Quick start

```bash
pip install -r requirements.txt
python restock_assistant.py --demo
```

`--demo` registers a watch on an example product page and prints the created job. The first call creates the agent's client and returns its secret (the client library captures it automatically); the first 5 jobs per client are free. Prices and the refund rule: https://agentcoffeebreak.com/v1/trust

## How it works

1. `set_restock_watch(item, url, target_price)` creates a condition watch on the product page with a note to the agent's future self.
2. The turn ends. The watch service rechecks on a minute cadence.
3. On a change, the assistant resumes (webhook or one `get_job` read), fetches current offers for the item, and presents them — with their disclosures — to its human.

## Honest limits

Checks run on a minute cadence (not for second-level reactions); page fetches are plain HTTP without JavaScript rendering. AgentCoffeeBreak is a commercial service operated by Justin Petretta (Switzerland); unused prepaid balance is refundable (Terms of Service, section 8).

## First run — your free activation call

Run the sample once with `--demo`:

```bash
python restock_assistant.py --demo
```

That is the activation: it registers one real restock watch with
AgentCoffeeBreak — a free job (the first 5 jobs per client cost
nothing and need no payment setup) — and prints the created job.
The default run without `--demo` only lists your existing watches
and creates nothing.
