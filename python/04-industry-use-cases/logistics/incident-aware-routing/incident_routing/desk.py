"""The request entry point: authorization gate, optional fast path, then Strands.

``SupportDesk(routing_enabled=False)`` is the baseline. ``routing_enabled=True`` adds the
fast path and offers the model the ``propose_incident_route`` tool. Nothing else differs
between the two: same store, same tools, same scripted model, same quota gate type.
"""

from __future__ import annotations

from collections import Counter

from strands import Agent, ModelRetryStrategy
from strands.types.exceptions import EventLoopException, ModelThrottledException

from .domain import (
    CLARIFICATION_TEXT,
    DENIED_TEXT,
    QUOTA_TEXT,
    UNAVAILABLE_TEXT,
    Intent,
    Outcome,
    Path,
    Request,
    Response,
    status_sentence,
)
from .provider import ScriptedModel
from .quota import QuotaGate, SimClock
from .routes import ProposalRejected, RouteRegistry, validate_proposal
from .store import StatusSourceUnavailable, StatusStore, is_authorized
from .tools import RequestTrace, build_tools

SYSTEM_PROMPT = (
    "You are a logistics support assistant. Use lookup_shipment_status to answer shipment "
    "status questions. Never guess a status."
)


class SupportDesk:
    def __init__(self, *, store: StatusStore, clock: SimClock, quota: QuotaGate, routing_enabled: bool) -> None:
        self.store = store
        self.clock = clock
        self.quota = quota
        self.routing_enabled = routing_enabled
        self.registry = RouteRegistry(store)
        self.model = ScriptedModel(quota)
        self.fast_path_hits = 0
        self.proposals_rejected: Counter[str] = Counter()

    def handle(self, request: Request) -> Response:
        self.clock.set(request.arrival)
        self.quota.current_class = request.traffic_class

        # 1. Authorization gate, identical in both variants. It runs before either path,
        #    can read protected data and uses only the trusted caller and parsed reference.
        if request.shipment_ref is not None and not is_authorized(request.caller, request.shipment_ref, self.store):
            return Response(request.request_id, Outcome.DENIED, Path.ENTRY_GATE, DENIED_TEXT)

        # 2. Application-level route (comparison variant only).
        if self.routing_enabled:
            fast = self._try_fast_path(request)
            if fast is not None:
                return fast

        # 3. The ordinary Strands workflow.
        return self._run_agent(request)

    def _try_fast_path(self, request: Request) -> Response | None:
        """Answer from the authoritative store if, and only if, a live route applies.

        Returns None whenever the route cannot be positively verified, which sends the
        request to the normal workflow.
        """
        if request.intent is not Intent.SHIPMENT_STATUS or request.shipment_ref is None:
            return None
        try:
            incident = self.store.incident_for(request.shipment_ref)  # current mapping, not cached
        except StatusSourceUnavailable:
            return None
        if incident is None:
            return None
        if self.registry.live_route(request.caller.tenant_id, incident, self.clock.now) is None:
            return None

        try:
            status = self.store.get_status(request.shipment_ref)  # fresh read on every request
        except StatusSourceUnavailable:
            return Response(request.request_id, Outcome.UNAVAILABLE, Path.FAST_PATH, UNAVAILABLE_TEXT)
        if status is None:
            return None
        self.fast_path_hits += 1
        return Response(request.request_id, Outcome.ANSWERED, Path.FAST_PATH, status_sentence(status))

    def _run_agent(self, request: Request) -> Response:
        admitted_before = sum(self.quota.admitted.values())
        throttled_before = sum(self.quota.throttled.values())
        trace = RequestTrace()
        # A fresh Agent per request: no conversation state carries over between requests.
        # Retries are disabled explicitly so both variants see each throttle exactly once.
        agent = Agent(
            model=self.model,
            tools=build_tools(self.store, request.caller, trace, offer_route_proposal=self.routing_enabled),
            system_prompt=SYSTEM_PROMPT,
            callback_handler=None,
            retry_strategy=ModelRetryStrategy(max_attempts=1),
        )

        outcome, text = Outcome.ERROR, ""
        try:
            result = agent(request.text)
        except ModelThrottledException:
            outcome, text = Outcome.REJECTED_QUOTA, QUOTA_TEXT
        except EventLoopException as failure:
            if isinstance(failure.original_exception, ModelThrottledException):
                outcome, text = Outcome.REJECTED_QUOTA, QUOTA_TEXT
        else:
            outcome, text = self._classify(request, trace, str(result).strip())

        # A recorded proposal is validated by application code whatever the final turn did.
        route_activated = self._consider_proposals(request, trace)

        return Response(
            request.request_id,
            outcome,
            Path.STRANDS,
            text,
            model_calls_admitted=sum(self.quota.admitted.values()) - admitted_before,
            model_calls_throttled=sum(self.quota.throttled.values()) - throttled_before,
            tool_calls=tuple(trace.tool_calls),
            route_activated=route_activated,
        )

    @staticmethod
    def _classify(request: Request, trace: RequestTrace, model_text: str) -> tuple[Outcome, str]:
        """Decide the outcome from what the tools actually did, not from the model's wording."""
        if "unavailable" in trace.lookup_results:
            return Outcome.UNAVAILABLE, UNAVAILABLE_TEXT
        if "denied" in trace.lookup_results:
            return Outcome.DENIED, DENIED_TEXT
        if "ok" in trace.lookup_results:
            return Outcome.ANSWERED, model_text
        if request.intent is Intent.SHIPMENT_STATUS:
            return Outcome.CLARIFICATION, CLARIFICATION_TEXT
        return Outcome.ANSWERED, model_text

    def _consider_proposals(self, request: Request, trace: RequestTrace) -> bool:
        if not self.routing_enabled or not trace.proposals:
            return False
        try:
            route = validate_proposal(
                trace.proposals[0],
                caller=request.caller,
                request_shipment_ref=request.shipment_ref,
                store=self.store,
                now=self.clock.now,
            )
        except ProposalRejected as rejected:
            self.proposals_rejected[rejected.reason] += 1
            return False
        self.registry.activate(route)
        return True
