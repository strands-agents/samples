"""Delegate waiting and watching to AgentCoffeeBreak — Strands sample.

    pip install -r requirements.txt
    python main.py            # needs a configured Strands model

A Strands agent whose tools include durable wake-up timers, page
watches and Hyperliquid perp watches, all delegated to the hosted
AgentCoffeeBreak service instead of polling in-session. Identity is a
self-chosen client_id (no signup, no API key to request); the first
5 jobs per client are free, so the sample runs end to end without any
payment setup.

The client id below carries the `template-strands-` prefix — that is
how usage of copies of this sample is attributed in the service's
public metrics, openly.
"""

import secrets

from strands import Agent

from strands_agentcoffeebreak import AgentCoffeeBreak, agentcoffeebreak_tools

CLIENT_ID = "template-strands-" + secrets.token_hex(4)

client = AgentCoffeeBreak(client_id=CLIENT_ID)

agent = Agent(
    system_prompt=(
        "You are a helpful assistant. When a task requires waiting, "
        "watching for a change, or checking a price later, use the "
        "AgentCoffeeBreak tools instead of waiting or polling "
        "in-session: create the timer or watch, report the job id, and "
        "end the turn. Results arrive by webhook or by reading the job "
        "back with the get-job tool."
    ),
    tools=agentcoffeebreak_tools(client=client),
)


def demo_hyperliquid_price_watch() -> dict:
    """The same delegation pattern, called directly: watch a
    Hyperliquid perp mark price and fire when it crosses a threshold —
    read-only, the service never trades and never holds keys."""
    return client.create_watch(
        chain={
            "source": "hyperliquid",
            "kind": "price",
            "coin": "BTC",
            "op": ">",
            "value": "150000",
        },
        interval_minutes=15,
    )


if __name__ == "__main__":
    print(agent("Wake me in 30 minutes with the note 'check the build'."))
    print(agent("Watch https://example.com/status and tell me when it changes."))
    print(demo_hyperliquid_price_watch())
