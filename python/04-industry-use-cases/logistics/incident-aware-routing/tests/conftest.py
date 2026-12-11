from __future__ import annotations

import logging
from dataclasses import dataclass

import pytest

from incident_routing.desk import SupportDesk
from incident_routing.domain import Caller, Intent, Request
from incident_routing.fixtures import build_store, owner_of
from incident_routing.quota import QuotaGate, SimClock
from incident_routing.store import StatusStore


@pytest.fixture(autouse=True)
def _quiet_sdk_logging() -> None:
    logging.getLogger("strands").setLevel(logging.CRITICAL)


@dataclass
class World:
    store: StatusStore
    clock: SimClock
    quota: QuotaGate
    desk: SupportDesk
    _next_id: int = 0

    def provider_calls(self) -> int:
        """Every attempted provider invocation, admitted or throttled."""
        return sum(self.quota.admitted.values()) + sum(self.quota.throttled.values())

    def ask(
        self,
        ref: str | None,
        *,
        at: float | None = None,
        caller: Caller | None = None,
        text: str | None = None,
        intent: Intent = Intent.SHIPMENT_STATUS,
    ):
        self._next_id += 1
        if caller is None:
            assert ref is not None
            caller = owner_of(ref)
        if text is None:
            text = f"Where is my shipment {ref}?"
        arrival = self.clock.now if at is None else at
        return self.desk.handle(Request(f"t-{self._next_id}", arrival, caller, intent, ref, text))


def make_world(*, routing: bool, quota: int = 1000) -> World:
    store = build_store()
    clock = SimClock()
    gate = QuotaGate(clock, quota, 60.0)
    return World(store, clock, gate, SupportDesk(store=store, clock=clock, quota=gate, routing_enabled=routing))


@pytest.fixture
def routed() -> World:
    return make_world(routing=True)


@pytest.fixture
def baseline() -> World:
    return make_world(routing=False)
