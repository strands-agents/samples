"""Synthetic shipments, incidents and callers. No real customer data."""

from __future__ import annotations

from .domain import Caller, IncidentState, Role
from .store import Incident, Shipment, StatusStore

ACME, GLOBEX = "acme", "globex"

# acme, confirmed and active: the burst incident
INCIDENT_CONFIRMED = "INC-100"
# globex, reported but not confirmed
INCIDENT_SUSPECTED = "INC-200"
# acme, already resolved
INCIDENT_RESOLVED = "INC-300"

# 12 shipments in INC-100
INCIDENT_SHIPMENTS = [f"SHP-{n}" for n in range(1001, 1013)]
# 20 acme shipments, no incident
UNRELATED_SHIPMENTS = [f"SHP-{n}" for n in range(2001, 2021)]
SUSPECTED_SHIPMENTS = ["SHP-3001", "SHP-3002"]
RESOLVED_SHIPMENT = "SHP-4001"
GLOBEX_SHIPMENTS = [f"SHP-{n}" for n in range(5001, 5006)]


def _customer_id(shipment_ref: str) -> str:
    return f"CUST-{shipment_ref.removeprefix('SHP-')}"


def build_store() -> StatusStore:
    """A freshly seeded authoritative store. The route registry is never pre-seeded."""
    shipments = [
        Shipment(ref, ACME, _customer_id(ref), "delayed at Rotterdam port", "2026-03-14", INCIDENT_CONFIRMED)
        for ref in INCIDENT_SHIPMENTS
    ]
    shipments += [
        Shipment(ref, ACME, _customer_id(ref), "in transit", f"2026-03-{10 + i % 5:02d}")
        for i, ref in enumerate(UNRELATED_SHIPMENTS)
    ]
    shipments += [
        Shipment(ref, GLOBEX, _customer_id(ref), "held for customs review", "2026-03-18", INCIDENT_SUSPECTED)
        for ref in SUSPECTED_SHIPMENTS
    ]
    shipments.append(
        Shipment(
            RESOLVED_SHIPMENT,
            ACME,
            _customer_id(RESOLVED_SHIPMENT),
            "out for delivery",
            "2026-03-09",
            INCIDENT_RESOLVED,
        )
    )
    shipments += [Shipment(ref, GLOBEX, _customer_id(ref), "in transit", "2026-03-12") for ref in GLOBEX_SHIPMENTS]

    incidents = [
        Incident(INCIDENT_CONFIRMED, ACME, IncidentState.CONFIRMED, "Port closure at Rotterdam"),
        Incident(INCIDENT_SUSPECTED, GLOBEX, IncidentState.SUSPECTED, "Possible customs backlog"),
        Incident(INCIDENT_RESOLVED, ACME, IncidentState.RESOLVED, "Carrier strike (ended)"),
    ]
    return StatusStore(shipments, incidents)


def owner_of(shipment_ref: str, tenant_id: str = ACME) -> Caller:
    """The customer who owns ``shipment_ref``."""
    customer_id = _customer_id(shipment_ref)
    return Caller(caller_id=f"user-{customer_id}", tenant_id=tenant_id, customer_id=customer_id)


def support_agent(tenant_id: str) -> Caller:
    return Caller(caller_id=f"agent-{tenant_id}", tenant_id=tenant_id, customer_id=None, role=Role.SUPPORT_AGENT)
