"""Plain data types shared by the store, the router, the agent path and the benchmark.

Everything here is synthetic. The split that matters is between *trusted* fields the
application sets (``Caller``, ``Request.request_id``, ``Request.arrival``, the parsed
``intent`` and ``shipment_ref``) and the one *untrusted* field, ``Request.text``, which
is the only thing the model ever sees.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Intent(str, Enum):
    """Parsed intent carried by each fixture request.

    v1 uses fixtures with the intent already parsed. This sample does not include, and
    does not claim to include, a general intent classifier.
    """

    SHIPMENT_STATUS = "shipment_status"
    RETURNS_POLICY = "returns_policy"
    OTHER = "other"


class IncidentState(str, Enum):
    # reported but not confirmed; never routable
    SUSPECTED = "suspected"
    # confirmed and still active; the only routable state
    CONFIRMED = "confirmed"
    RESOLVED = "resolved"


class Outcome(str, Enum):
    ANSWERED = "answered"
    # the request did not name exactly one shipment
    CLARIFICATION = "clarification"
    # authorization denial; not a quota rejection
    DENIED = "denied"
    # the authoritative status source could not be read
    UNAVAILABLE = "unavailable"
    # a provider call was throttled
    REJECTED_QUOTA = "rejected_quota"
    ERROR = "error"


class Path(str, Enum):
    # stopped by the authorization gate before either path
    ENTRY_GATE = "entry_gate"
    # answered by the application route, no model call
    FAST_PATH = "fast_path"
    # went through the Strands agent loop
    STRANDS = "strands"


class Role(str, Enum):
    CUSTOMER = "customer"
    SUPPORT_AGENT = "support_agent"


@dataclass(frozen=True)
class Caller:
    """Trusted caller identity, as established by the application's own auth layer.

    It never appears in model input and is never accepted from model output.
    """

    caller_id: str
    tenant_id: str
    customer_id: str | None
    role: Role = Role.CUSTOMER


@dataclass(frozen=True)
class Request:
    request_id: str
    # simulated seconds since the start of the run
    arrival: float
    caller: Caller
    intent: Intent
    # exact reference, or None when missing or ambiguous
    shipment_ref: str | None
    # untrusted natural-language input; the only field the model sees
    text: str
    # benchmark label only; never read by routing
    traffic_class: str = "unlabelled"


@dataclass(frozen=True)
class ShipmentStatus:
    """A point-in-time read of the authoritative status. Never cached by this sample."""

    shipment_ref: str
    status: str
    eta: str
    incident_id: str | None


@dataclass(frozen=True)
class Response:
    request_id: str
    outcome: Outcome
    path: Path
    text: str
    model_calls_admitted: int = 0
    model_calls_throttled: int = 0
    tool_calls: tuple[str, ...] = ()
    route_activated: bool = False


# Fixed customer-facing messages. Denials and unavailable results are constant strings,
# so they cannot carry any protected field.
DENIED_TEXT = "We could not find a shipment with that reference on your account."
UNAVAILABLE_TEXT = "Shipment status is temporarily unavailable. Please try again shortly."
QUOTA_TEXT = "We are handling a high volume of requests. Please try again shortly."
CLARIFICATION_TEXT = "Which shipment do you mean? Please send one shipment reference."


def status_sentence(status: ShipmentStatus) -> str:
    """Template used by the fast path. Built from a fresh read, never from a cache."""
    return f"Shipment {status.shipment_ref} is {status.status}. Estimated delivery: {status.eta}."
