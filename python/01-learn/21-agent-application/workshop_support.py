"""Deterministic support data shared by the workshop lessons and tests."""

from __future__ import annotations

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class OrderRecord:
    order_id: str
    customer: str
    status: str
    expected_delivery: str
    next_action: str


@dataclass(frozen=True)
class SupportCase:
    case_id: str
    order_id: str
    status: str
    reason: str


_ORDERS = {
    "ORD-123": OrderRecord(
        order_id="ORD-123",
        customer="Riley",
        status="in transit",
        expected_delivery="Friday",
        next_action="Wait for the carrier update; contact support if it has not arrived by Saturday.",
    )
}


def normalize_order_id(order_id: str) -> str:
    """Normalize friendly inputs such as ``ord 123`` to ``ORD-123``."""

    compact = order_id.strip().upper().replace("_", "-").replace(" ", "-")
    if compact.startswith("ORD") and not compact.startswith("ORD-"):
        compact = f"ORD-{compact[3:].lstrip('-')}"
    return compact


def lookup_order(order_id: str) -> dict[str, str]:
    """Return a JSON-friendly order record or a stable not-found result."""

    normalized = normalize_order_id(order_id)
    record = _ORDERS.get(normalized)
    if record is None:
        return {
            "order_id": normalized,
            "status": "not found",
            "next_action": "Ask the customer to confirm the order id.",
        }
    return asdict(record)


def checkpoint_summary(order_id: str) -> str:
    """Build the deterministic sentence asserted by the final lesson."""

    record = lookup_order(order_id)
    return (
        f"{record['order_id']} is {record['status']} and is expected "
        f"{record.get('expected_delivery', 'on an unknown date')}."
    )


def create_support_case(order_id: str, reason: str) -> dict[str, str]:
    """Create the workshop's deterministic escalation record."""

    record = lookup_order(order_id)
    if record["status"] == "not found":
        raise ValueError("Confirm the order id before creating a support case.")

    clean_reason = reason.strip()
    if not clean_reason:
        raise ValueError("A support case needs a reason.")

    return asdict(
        SupportCase(
            case_id="CASE-123",
            order_id=record["order_id"],
            status="open",
            reason=clean_reason,
        )
    )

