"""Custom tools used by the Build a Support Agent, End to End workshop."""

from strands import tool

from workshop_support import create_support_case as create_case
from workshop_support import lookup_order


@tool
def get_order_status(order_id: str) -> dict[str, str]:
    """Look up the current status and recommended next action for an order.

    Args:
        order_id: Customer-facing order id, for example ``ORD-123``.
    """

    return lookup_order(order_id)


@tool
def create_support_case(order_id: str, reason: str) -> dict[str, str]:
    """Escalate a known order to a human support queue.

    Args:
        order_id: Customer-facing order id, for example ``ORD-123``.
        reason: Short explanation of why the customer needs human support.
    """

    return create_case(order_id, reason)
