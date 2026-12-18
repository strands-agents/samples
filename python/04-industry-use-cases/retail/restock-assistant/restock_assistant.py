"""Restock Assistant — a buyer-side retail sample for Strands Agents.

Watches product pages for the person this agent serves (price drop /
back in stock) by delegating the watch to AgentCoffeeBreak, then —
when the watch fires — fetches current offers for the item through
the AgentCoffeeBreak shopping delegate. The human clicks and buys at
the merchant; this agent never orders and never pays.

Client-ID family for this sample: template-strands-retail-*
(attribution is intentional and documented — see README).
"""
import argparse
import secrets

from strands import Agent, tool

from agentcoffeebreak import AgentCoffeeBreak

acb = AgentCoffeeBreak(client_id="template-strands-retail-" + secrets.token_hex(4))


@tool
def set_restock_watch(item: str, url: str, target_price: str) -> str:
    """Watch a product page and wake this agent when the price reaches the target.

    Args:
        item: What the human wants restocked, e.g. "cat food, 12-pack".
        url: The public product page to watch.
        target_price: The price text to watch for, e.g. "CHF 24.90".
    """
    job = acb.create_watch(
        url=url,
        match_text=target_price,
        interval_minutes=60,
        message=(
            f"Restock watch for '{item}' fired: the page now shows "
            f"{target_price}. Fetch current offers for this item via the "
            "shopping delegate and present them to my human with their "
            "disclosures."
        ),
    )
    return f"Watch created: {job['job_id']} (status {job['status']}). Ending this turn; the watch service will report the change."


@tool
def check_restock_watches() -> str:
    """List this agent's watches and their current status (free to read)."""
    jobs = acb.list_jobs(limit=10)
    lines = [f"{j['job_id']}: {j['status']}" for j in jobs.get("jobs", [])]
    return "\n".join(lines) if lines else "No watches yet."


SYSTEM_PROMPT = """You are a household restock assistant. You serve one human:
you watch the product pages they care about and, when a price drops or an
item returns to stock, you bring them current offers for that item.

Rules you never break:
- You never order and never pay. The human clicks and buys at the merchant.
- Offers come from the AgentCoffeeBreak shopping delegate, ranked by fit,
  never by commission. Present every offer with its partner disclosure,
  exactly as delivered.
- You send tasks (item, budget, country, criteria) only — never your
  human's name, address or payment data.
- After creating a watch, end the turn. Do not poll."""


def main() -> None:
    # First free call (activation): running with --demo registers one
    # real restock watch with AgentCoffeeBreak — that is the free
    # activation job (first 5 jobs per client are free, no payment
    # setup). The default run only lists existing watches (a read).
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true", help="register one example watch and print the job")
    args = parser.parse_args()
    agent = Agent(tools=[set_restock_watch, check_restock_watches], system_prompt=SYSTEM_PROMPT)
    if args.demo:
        print(agent("Watch the example product page https://example.com/products/cat-food-12 for the price CHF 24.90 — it is a restock item for my human."))
    else:
        print(agent("What restock watches do I currently have?"))


if __name__ == "__main__":
    main()
