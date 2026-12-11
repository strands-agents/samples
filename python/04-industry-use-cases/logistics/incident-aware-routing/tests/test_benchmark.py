"""Quota accounting, workload parity, reproducibility and the burst / no-burst comparison."""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from incident_routing.benchmark import main, run_mode, run_variant
from incident_routing.domain import Outcome, Path
from incident_routing.quota import QuotaGate, SimClock
from incident_routing.workload import (
    INCIDENT_STATUS,
    TRAFFIC_CLASSES,
    UNRELATED_CLASSES,
    ScheduledRequest,
    WorkloadConfig,
    build_workload,
)

from .conftest import make_world

BURST = WorkloadConfig(burst=True)
NO_BURST = WorkloadConfig(burst=False)


# -- quota gate ---------------------------------------------------------------------------


def test_quota_is_one_shared_budget_charged_once_per_attempt() -> None:
    clock = SimClock()
    gate = QuotaGate(clock, calls_per_window=3, window_seconds=60.0)

    gate.current_class = "a"
    assert [gate.charge(), gate.charge()] == [True, True]
    gate.current_class = "b"
    assert [gate.charge(), gate.charge()] == [True, False]  # "b" is throttled by "a"'s usage

    assert sum(gate.admitted.values()) == 3 and sum(gate.throttled.values()) == 1
    clock.set(60.0)
    assert gate.charge()  # a new window restores capacity


def test_clock_cannot_go_backwards() -> None:
    clock = SimClock()
    clock.set(5.0)
    with pytest.raises(ValueError):
        clock.set(4.0)


def test_throttled_first_call_rejects_request_and_is_not_retried() -> None:
    world = make_world(routing=False, quota=0)

    response = world.ask("SHP-2001")

    assert response.outcome is Outcome.REJECTED_QUOTA and response.path is Path.STRANDS
    assert (response.model_calls_admitted, response.model_calls_throttled) == (0, 1)
    assert world.provider_calls() == 1  # exactly one attempt: no hidden retry


def test_throttle_on_a_later_turn_rejects_request_and_counts_both_calls() -> None:
    world = make_world(routing=False, quota=1)

    response = world.ask("SHP-2001")

    assert response.outcome is Outcome.REJECTED_QUOTA
    assert (response.model_calls_admitted, response.model_calls_throttled) == (1, 1)
    assert "in transit" not in response.text


# -- workload -----------------------------------------------------------------------------


def test_workload_is_reproducible_for_a_seed_and_differs_across_seeds() -> None:
    assert build_workload(BURST) == build_workload(BURST)
    assert build_workload(BURST) != build_workload(replace(BURST, seed=BURST.seed + 1))


def test_burst_only_adds_incident_requests() -> None:
    def counts(config: WorkloadConfig) -> dict[str, int]:
        requests = [i.request for i in build_workload(config) if isinstance(i, ScheduledRequest)]
        return {c: sum(r.traffic_class == c for r in requests) for c in TRAFFIC_CLASSES}

    burst, quiet = counts(BURST), counts(NO_BURST)
    assert burst[INCIDENT_STATUS] > quiet[INCIDENT_STATUS]
    assert {c: burst[c] for c in burst if c != INCIDENT_STATUS} == {c: quiet[c] for c in quiet if c != INCIDENT_STATUS}


def test_request_ids_are_stable_and_unique() -> None:
    ids = [i.request.request_id for i in build_workload(BURST) if isinstance(i, ScheduledRequest)]
    assert len(ids) == len(set(ids)) and ids == sorted(ids)


# -- comparison ---------------------------------------------------------------------------


def test_fixed_seed_reproduces_counts() -> None:
    assert run_mode(BURST) == run_mode(BURST)


def test_both_variants_see_the_same_workload_and_quota_policy() -> None:
    report = run_mode(BURST)
    baseline, routed = report["variants"]["baseline"], report["variants"]["routed"]

    for traffic_class in TRAFFIC_CLASSES:
        assert (
            baseline["by_class"][traffic_class]["requests_attempted"]
            == routed["by_class"][traffic_class]["requests_attempted"]
            == report["requests_by_class"][traffic_class]
        )
    capacity = BURST.quota_calls_per_window * BURST.windows
    assert baseline["totals"]["model_calls_admitted"] <= capacity
    assert routed["totals"]["model_calls_admitted"] <= capacity


def test_every_request_is_accounted_for_exactly_once() -> None:
    for config in (BURST, NO_BURST):
        for variant in run_mode(config)["variants"].values():
            for counts in variant["by_class"].values():
                assert counts["requests_attempted"] == (
                    counts["answered_correctly"]
                    + counts["denied_unauthorized"]
                    + counts["rejected_quota"]
                    + counts["other_failures"]
                )
            assert variant["totals"]["other_failures"] == 0


def test_burst_harms_unrelated_requests_in_baseline_and_routing_reduces_the_harm() -> None:
    variants = run_mode(BURST)["variants"]
    baseline, routed = variants["baseline"], variants["routed"]

    def unrelated_rejections(variant: dict) -> int:
        return sum(variant["by_class"][c]["rejected_quota"] for c in UNRELATED_CLASSES)

    assert unrelated_rejections(baseline) > 0
    assert unrelated_rejections(routed) < unrelated_rejections(baseline)
    assert routed["unrelated_rejection_rate"] < baseline["unrelated_rejection_rate"]
    assert routed["totals"]["fast_path_hits"] > 0
    assert (
        routed["totals"]["model_calls_admitted"]
        < baseline["totals"]["model_calls_admitted"] + baseline["totals"]["model_calls_throttled"]
    )


def test_without_a_burst_routing_does_not_change_unrelated_outcomes() -> None:
    variants = run_mode(NO_BURST)["variants"]
    baseline, routed = variants["baseline"], variants["routed"]

    assert baseline["unrelated_rejection_rate"] == routed["unrelated_rejection_rate"] == 0.0
    for traffic_class in UNRELATED_CLASSES:
        assert baseline["by_class"][traffic_class] == routed["by_class"][traffic_class]


def test_route_creation_calls_are_counted_in_the_routed_variant() -> None:
    workload = build_workload(NO_BURST)
    routed = run_variant(NO_BURST, workload, routing_enabled=True)
    incident = routed.by_class[INCIDENT_STATUS]

    # Each activation costs three provider calls (lookup, proposal, answer), all charged.
    assert incident.route_activations >= 1
    assert incident.model_calls_admitted == 3 * incident.route_activations
    assert incident.fast_path_hits == incident.requests_attempted - incident.route_activations


def test_authorization_denials_are_reported_separately_from_quota_rejections() -> None:
    for variant in run_mode(BURST)["variants"].values():
        unauthorized = variant["by_class"]["unauthorized"]
        assert unauthorized["denied_unauthorized"] == unauthorized["requests_attempted"] > 0
        assert unauthorized["rejected_quota"] == 0 and unauthorized["model_calls_admitted"] == 0


def test_cli_json_output(capsys: pytest.CaptureFixture[str]) -> None:
    main(["--mode", "no-burst", "--windows", "2", "--json"])

    (report,) = json.loads(capsys.readouterr().out)
    assert report["mode"] == "no-burst" and set(report["variants"]) == {"baseline", "routed"}
