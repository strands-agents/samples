"""Route proposals, the narrow activator, and the route registry.

A *route* is a cached routing decision: "status lookups for shipments in incident X, for
tenant T, may skip the agent loop until time E". It holds no shipment status and no
generated text, and it grants no access: authorization is checked again on every request.

The model can only *propose* a route, as data. ``validate_proposal`` is the only code
that can turn a proposal into a route, and it derives tenant scope and expiry from
trusted inputs rather than from the proposal.

Cache invalidation: a route is derived from three pieces of authoritative data, namely
the incident's state, the incident's tenant, and which shipments are mapped to it. The
store publishes an ``IncidentChanged`` event whenever any of those change and the
registry drops the affected routes immediately. As a second line of defence each route
remembers the incident version it was validated against, and ``live_route`` refuses a
route whose version no longer matches, so a missed notification cannot leave a stale
route in use. Shipment status and ETA are not inputs to a route and are never cached, so
a status update needs no invalidation: the next lookup reads the new value.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .domain import Caller, IncidentState
from .store import ChangeEvent, Incident, IncidentChanged, StatusSourceUnavailable, StatusStore, is_authorized

SUPPORTED_ACTION = "incident_status_lookup"
MAX_ROUTE_TTL_SECONDS = 900.0


@dataclass(frozen=True)
class RouteProposal:
    """Untrusted data produced by the model. Field types are deliberately ``object``."""

    action: object
    incident_id: object
    shipment_ref: object
    ttl_seconds: object


@dataclass(frozen=True)
class Route:
    tenant_id: str
    incident_id: str
    action: str
    activated_at: float
    expires_at: float
    incident_version: int


class ProposalRejected(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


def validate_proposal(
    proposal: RouteProposal,
    *,
    caller: Caller,
    request_shipment_ref: str | None,
    store: StatusStore,
    now: float,
) -> Route:
    """Turn a model proposal into a route, or raise ``ProposalRejected``.

    Trusted inputs: ``caller`` and ``request_shipment_ref`` come from the request, the
    incident and mapping come from the store, ``now`` comes from the application clock.
    The proposal contributes only an action name, an incident id and a shipment
    reference that must *match* trusted data, and a TTL that can only shorten the
    application's own bound.
    """
    if proposal.action != SUPPORTED_ACTION:
        raise ProposalRejected("unsupported_action")
    if not isinstance(proposal.incident_id, str) or not isinstance(proposal.shipment_ref, str):
        raise ProposalRejected("malformed")
    if request_shipment_ref is None or proposal.shipment_ref != request_shipment_ref:
        raise ProposalRejected("shipment_mismatch")
    if not is_authorized(caller, request_shipment_ref, store):
        raise ProposalRejected("caller_not_authorized")

    ttl = proposal.ttl_seconds
    if isinstance(ttl, bool) or not isinstance(ttl, int | float) or not ttl > 0:
        raise ProposalRejected("invalid_expiry")

    try:
        incident = store.incident_for(request_shipment_ref)
    except StatusSourceUnavailable as exc:
        raise ProposalRejected("source_unavailable") from exc
    if incident is None or incident.incident_id != proposal.incident_id:
        raise ProposalRejected("shipment_not_in_incident")
    if incident.state is not IncidentState.CONFIRMED:
        raise ProposalRejected("incident_not_confirmed_active")
    if incident.tenant_id != caller.tenant_id:
        raise ProposalRejected("tenant_scope")

    return Route(
        tenant_id=caller.tenant_id,
        incident_id=incident.incident_id,
        action=SUPPORTED_ACTION,
        activated_at=now,
        expires_at=now + min(float(ttl), MAX_ROUTE_TTL_SECONDS),
        incident_version=incident.version,
    )


class RouteRegistry:
    """Holds active routes and invalidates them when their source data changes."""

    def __init__(self, store: StatusStore) -> None:
        self._routes: dict[tuple[str, str], Route] = {}
        self._seen: set[tuple[str, str]] = set()
        self.activations = 0
        self.refreshes = 0
        self.invalidations: Counter[str] = Counter()
        store.subscribe(self._on_change)

    def activate(self, route: Route) -> None:
        key = (route.tenant_id, route.incident_id)
        self.activations += 1
        if key in self._seen:
            self.refreshes += 1
        self._seen.add(key)
        self._routes[key] = route

    def live_route(self, tenant_id: str, incident: Incident, now: float) -> Route | None:
        """Return the route for this tenant and incident only if it is still valid now."""
        key = (tenant_id, incident.incident_id)
        route = self._routes.get(key)
        if route is None:
            return None
        if now >= route.expires_at:
            self._drop(key, "expired")
            return None
        if incident.state is not IncidentState.CONFIRMED or incident.version != route.incident_version:
            self._drop(key, "source_version_mismatch")
            return None
        return route

    def active_count(self) -> int:
        return len(self._routes)

    def _on_change(self, event: ChangeEvent) -> None:
        if not isinstance(event, IncidentChanged):
            return  # status and ETA are never cached, so there is nothing to invalidate
        for key in [k for k in self._routes if k[1] == event.incident_id]:
            self._drop(key, "source_data_changed")

    def _drop(self, key: tuple[str, str], reason: str) -> None:
        del self._routes[key]
        self.invalidations[reason] += 1
