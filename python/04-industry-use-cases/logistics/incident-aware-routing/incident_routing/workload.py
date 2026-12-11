"""Seeded synthetic traffic. The same list is replayed against both variants."""

from __future__ import annotations

import random
from dataclasses import dataclass

from .domain import Intent, Outcome, Request
from .fixtures import INCIDENT_SHIPMENTS, UNRELATED_SHIPMENTS, owner_of

INCIDENT_STATUS = "incident_status"
UNRELATED_STATUS = "unrelated_status"
UNRELATED_OTHER = "unrelated_other"
UNAUTHORIZED = "unauthorized"
TRAFFIC_CLASSES = (INCIDENT_STATUS, UNRELATED_STATUS, UNRELATED_OTHER, UNAUTHORIZED)
UNRELATED_CLASSES = (UNRELATED_STATUS, UNRELATED_OTHER)


@dataclass(frozen=True)
class WorkloadConfig:
    seed: int = 7
    windows: int = 10
    window_seconds: float = 60.0
    quota_calls_per_window: int = 40
    # Background traffic, every window.
    unrelated_status_per_window: int = 8  # status lookups for shipments with no incident
    unrelated_other_per_window: int = 4  # returns-policy questions, no tool call
    unauthorized_per_window: int = 1  # a caller asking about someone else's shipment
    incident_trickle_per_window: int = 1  # incident lookups outside the burst
    # The burst: extra incident lookups per window, for burst_windows windows.
    burst: bool = True
    burst_start_window: int = 3
    burst_windows: int = 4
    incident_burst_per_window: int = 30
    # One authoritative ETA change for the incident shipments, mid-burst, so correctness
    # is checked against data that moves. Set to None to disable.
    eta_update_window: int | None = 5
    eta_update_value: str = "2026-03-16"


@dataclass(frozen=True)
class ScheduledRequest:
    request: Request
    expected: Outcome  # fixture ground truth for the outcome


@dataclass(frozen=True)
class ScheduledEtaUpdate:
    at: float
    shipment_refs: tuple[str, ...]
    eta: str


WorkloadItem = ScheduledRequest | ScheduledEtaUpdate


def _arrival(rng: random.Random, window_start: float, window_seconds: float) -> float:
    return round(window_start + rng.random() * window_seconds, 3)


def build_workload(config: WorkloadConfig) -> list[WorkloadItem]:
    rng = random.Random(config.seed)
    drafts: list[tuple[float, str, str | None, str | None]] = []  # (arrival, class, ref, asker_ref)

    for window in range(config.windows):
        start = window * config.window_seconds

        def arrival(start: float = start) -> float:
            return _arrival(rng, start, config.window_seconds)

        incident_count = config.incident_trickle_per_window
        in_burst = config.burst_start_window <= window < config.burst_start_window + config.burst_windows
        if config.burst and in_burst:
            incident_count += config.incident_burst_per_window
        for _ in range(incident_count):
            drafts.append((arrival(), INCIDENT_STATUS, rng.choice(INCIDENT_SHIPMENTS), None))
        for _ in range(config.unrelated_status_per_window):
            drafts.append((arrival(), UNRELATED_STATUS, rng.choice(UNRELATED_SHIPMENTS), None))
        for _ in range(config.unrelated_other_per_window):
            drafts.append((arrival(), UNRELATED_OTHER, None, rng.choice(UNRELATED_SHIPMENTS)))
        for _ in range(config.unauthorized_per_window):
            # An unrelated customer asks about an incident shipment they do not own.
            drafts.append((arrival(), UNAUTHORIZED, rng.choice(INCIDENT_SHIPMENTS), rng.choice(UNRELATED_SHIPMENTS)))

    drafts.sort(key=lambda d: d[0])
    items: list[WorkloadItem] = []
    for index, (at, traffic_class, ref, asker_ref) in enumerate(drafts):
        request_id = f"req-{index:05d}"
        if traffic_class == UNRELATED_OTHER:
            assert asker_ref is not None
            request = Request(
                request_id,
                at,
                owner_of(asker_ref),
                Intent.RETURNS_POLICY,
                None,
                "What is your returns policy?",
                traffic_class,
            )
            expected = Outcome.ANSWERED
        else:
            assert ref is not None
            caller = owner_of(asker_ref) if asker_ref else owner_of(ref)
            text = f"Where is my shipment {ref}?"
            request = Request(request_id, at, caller, Intent.SHIPMENT_STATUS, ref, text, traffic_class)
            expected = Outcome.DENIED if traffic_class == UNAUTHORIZED else Outcome.ANSWERED
        items.append(ScheduledRequest(request, expected))

    if config.eta_update_window is not None and config.eta_update_window < config.windows:
        at = config.eta_update_window * config.window_seconds
        items.append(ScheduledEtaUpdate(at, tuple(INCIDENT_SHIPMENTS), config.eta_update_value))
        # Stable sort: an update scheduled at time t applies before requests arriving at t.
        items.sort(
            key=lambda item: (
                item.at if isinstance(item, ScheduledEtaUpdate) else item.request.arrival,
                0 if isinstance(item, ScheduledEtaUpdate) else 1,
            )
        )
    return items
