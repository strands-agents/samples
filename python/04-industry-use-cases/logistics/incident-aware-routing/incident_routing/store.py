"""The authoritative incident and shipment-status store, plus the access check.

Two properties of this store carry the sample:

* It is the only source of shipment status. Nothing downstream keeps a copy.
* It publishes a change event for every write. The route registry subscribes and drops
  any cached route whose inputs changed (see ``routes.RouteRegistry``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace

from .domain import Caller, IncidentState, Role, ShipmentStatus


class StatusSourceUnavailable(Exception):
    """The authoritative source could not be read. Callers must not substitute old data."""


@dataclass(frozen=True)
class Shipment:
    shipment_ref: str
    tenant_id: str
    customer_id: str
    status: str
    eta: str
    incident_id: str | None = None


@dataclass(frozen=True)
class Incident:
    incident_id: str
    tenant_id: str
    state: IncidentState
    summary: str
    # Bumped on every change to data a route decision depends on: the incident's state
    # and which shipments are mapped to it. Routes remember the version they were
    # validated against.
    version: int = 1


@dataclass(frozen=True)
class IncidentChanged:
    """An input to route decisions changed: incident state or shipment mapping."""

    incident_id: str
    reason: str


@dataclass(frozen=True)
class ShipmentStatusChanged:
    """A shipment's status or ETA changed. Not an input to route decisions."""

    shipment_ref: str


ChangeEvent = IncidentChanged | ShipmentStatusChanged
Listener = Callable[[ChangeEvent], None]


class StatusStore:
    """In-memory stand-in for the system of record."""

    def __init__(self, shipments: list[Shipment], incidents: list[Incident]) -> None:
        self._shipments = {s.shipment_ref: s for s in shipments}
        self._incidents = {i.incident_id: i for i in incidents}
        self._listeners: list[Listener] = []
        self._mapping_outage = False
        self._status_outage = False
        self.status_reads = 0

    # change notifications

    def subscribe(self, listener: Listener) -> None:
        self._listeners.append(listener)

    def _publish(self, event: ChangeEvent) -> None:
        for listener in self._listeners:
            listener(event)

    # failure injection

    def set_outage(self, *, mapping: bool = False, status: bool = False) -> None:
        self._mapping_outage = mapping
        self._status_outage = status

    # access metadata

    def owner_of(self, shipment_ref: str) -> tuple[str, str] | None:
        """Return ``(tenant_id, customer_id)`` for the access check, or None if unknown.

        This models a separate ownership index. It exposes no status data and stays
        readable during a status-source outage, so denials never depend on that source.
        """
        shipment = self._shipments.get(shipment_ref)
        return (shipment.tenant_id, shipment.customer_id) if shipment else None

    # authoritative reads

    def incident_for(self, shipment_ref: str) -> Incident | None:
        """Current shipment-to-incident mapping. Read on every routing decision."""
        if self._mapping_outage:
            raise StatusSourceUnavailable("incident mapping")
        shipment = self._shipments.get(shipment_ref)
        if shipment is None or shipment.incident_id is None:
            return None
        return self._incidents.get(shipment.incident_id)

    def get_incident(self, incident_id: str) -> Incident | None:
        if self._mapping_outage:
            raise StatusSourceUnavailable("incident")
        return self._incidents.get(incident_id)

    def get_status(self, shipment_ref: str) -> ShipmentStatus | None:
        """Current status. Callers must have passed ``is_authorized`` first."""
        if self._status_outage:
            raise StatusSourceUnavailable("shipment status")
        self.status_reads += 1
        shipment = self._shipments.get(shipment_ref)
        if shipment is None:
            return None
        return ShipmentStatus(shipment.shipment_ref, shipment.status, shipment.eta, shipment.incident_id)

    def truth(self, shipment_ref: str) -> ShipmentStatus:
        """Ground-truth oracle for tests and the benchmark. Not used to serve requests,
        not subject to outages and not counted as a status read."""
        shipment = self._shipments[shipment_ref]
        return ShipmentStatus(shipment.shipment_ref, shipment.status, shipment.eta, shipment.incident_id)

    # writes (each publishes a change event)

    def update_shipment_status(self, shipment_ref: str, *, status: str, eta: str) -> None:
        self._shipments[shipment_ref] = replace(self._shipments[shipment_ref], status=status, eta=eta)
        self._publish(ShipmentStatusChanged(shipment_ref))

    def set_incident_state(self, incident_id: str, state: IncidentState) -> None:
        incident = self._incidents[incident_id]
        self._incidents[incident_id] = replace(incident, state=state, version=incident.version + 1)
        self._publish(IncidentChanged(incident_id, f"state:{state.value}"))

    def remap_shipment(self, shipment_ref: str, incident_id: str | None) -> None:
        """Attach a shipment to an incident, move it, or detach it (``incident_id=None``)."""
        shipment = self._shipments[shipment_ref]
        previous = shipment.incident_id
        self._shipments[shipment_ref] = replace(shipment, incident_id=incident_id)
        for affected in {previous, incident_id} - {None}:
            assert affected is not None
            incident = self._incidents[affected]
            self._incidents[affected] = replace(incident, version=incident.version + 1)
            self._publish(IncidentChanged(affected, f"mapping:{shipment_ref}"))


def is_authorized(caller: Caller, shipment_ref: str, store: StatusStore) -> bool:
    """The single access rule, used by the entry gate, the fast path and the lookup tool.

    A caller may read a shipment in their own tenant if they are the owning customer or
    a support agent of that tenant. Unknown shipments are simply not authorized, so a
    denial does not reveal whether a reference exists.
    """
    owner = store.owner_of(shipment_ref)
    if owner is None:
        return False
    tenant_id, customer_id = owner
    if caller.tenant_id != tenant_id:
        return False
    return caller.role is Role.SUPPORT_AGENT or caller.customer_id == customer_id
