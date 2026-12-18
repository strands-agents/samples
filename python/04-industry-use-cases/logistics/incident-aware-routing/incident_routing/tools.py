"""The Strands tools, built per request and bound to the trusted caller.

The model supplies only ``shipment_ref`` (and, for a proposal, proposal data). The caller
identity is captured by the closure from the application's request, so no identity or
permission ever travels through model-generated tool arguments.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from strands import tool

from .domain import Caller
from .routes import RouteProposal
from .store import StatusSourceUnavailable, StatusStore, is_authorized


@dataclass
class RequestTrace:
    """What the tools did during one request. The application decides outcomes from this,
    not from the model's wording."""

    tool_calls: list[str] = field(default_factory=list)
    lookup_results: list[str] = field(default_factory=list)
    proposals: list[RouteProposal] = field(default_factory=list)


def build_tools(store: StatusStore, caller: Caller, trace: RequestTrace, *, offer_route_proposal: bool) -> list[Any]:
    @tool
    def lookup_shipment_status(shipment_ref: str) -> str:
        """Look up the current status of one shipment for the signed-in caller.

        Args:
            shipment_ref: Exact shipment reference, for example SHP-1001.
        """
        trace.tool_calls.append("lookup_shipment_status")
        # Enforced here as well as at the entry gate: the model may ask for a different
        # reference than the one the application parsed.
        if not is_authorized(caller, shipment_ref, store):
            trace.lookup_results.append("denied")
            return json.dumps({"result": "not_found_or_denied"})
        try:
            status = store.get_status(shipment_ref)
        except StatusSourceUnavailable:
            trace.lookup_results.append("unavailable")
            return json.dumps({"result": "unavailable"})
        if status is None:
            trace.lookup_results.append("denied")
            return json.dumps({"result": "not_found_or_denied"})
        trace.lookup_results.append("ok")
        return json.dumps(
            {
                "result": "ok",
                "shipment_ref": status.shipment_ref,
                "status": status.status,
                "eta": status.eta,
                "incident_id": status.incident_id,
            }
        )

    @tool
    def propose_incident_route(action: str, incident_id: str, shipment_ref: str, ttl_seconds: int) -> str:
        """Propose that repeat status lookups for an incident skip the agent loop.

        This only records a proposal. The application validates it and decides whether to
        activate a route; nothing is activated by calling this tool.

        Args:
            action: The route action. Only "incident_status_lookup" is supported.
            incident_id: The incident the looked-up shipment belongs to.
            shipment_ref: The shipment reference that was just looked up.
            ttl_seconds: Suggested lifetime of the route in seconds.
        """
        trace.tool_calls.append("propose_incident_route")
        trace.proposals.append(RouteProposal(action, incident_id, shipment_ref, ttl_seconds))
        return json.dumps({"result": "recorded"})

    return [lookup_shipment_status, propose_incident_route] if offer_route_proposal else [lookup_shipment_status]
