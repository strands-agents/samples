"""Run the baseline and the routed variant on identical seeded traffic and compare them.

    uv run python -m incident_routing.benchmark
    uv run python -m incident_routing.benchmark --json

All numbers are counts from a deterministic simulation. Nothing here measures latency or
cost, and local wall-clock time is never read.
"""

from __future__ import annotations

import argparse
import json
import logging
from collections import Counter
from dataclasses import asdict, dataclass, field, replace
from typing import Any

from .desk import SupportDesk
from .domain import Intent, Outcome, Path, Response
from .fixtures import build_store
from .provider import RETURNS_POLICY_ANSWER
from .quota import QuotaGate, SimClock
from .store import StatusStore
from .workload import (
    TRAFFIC_CLASSES,
    UNRELATED_CLASSES,
    ScheduledEtaUpdate,
    ScheduledRequest,
    WorkloadConfig,
    WorkloadItem,
    build_workload,
)


@dataclass
class ClassCounts:
    requests_attempted: int = 0
    answered_correctly: int = 0
    denied_unauthorized: int = 0
    rejected_quota: int = 0
    other_failures: int = 0
    model_calls_admitted: int = 0
    model_calls_throttled: int = 0
    fast_path_hits: int = 0
    route_activations: int = 0


@dataclass
class VariantResult:
    variant: str
    by_class: dict[str, ClassCounts] = field(default_factory=dict)
    route_refreshes: int = 0
    route_invalidations: dict[str, int] = field(default_factory=dict)
    proposals_rejected: dict[str, int] = field(default_factory=dict)

    def total(self, name: str, classes: tuple[str, ...] = TRAFFIC_CLASSES) -> int:
        return sum(getattr(self.by_class[c], name) for c in classes)

    @property
    def unrelated_rejection_rate(self) -> float:
        """Unrelated requests rejected due to quota / all unrelated requests attempted."""
        attempted = self.total("requests_attempted", UNRELATED_CLASSES)
        return self.total("rejected_quota", UNRELATED_CLASSES) / attempted if attempted else 0.0


def is_correct(scheduled: ScheduledRequest, response: Response, store: StatusStore) -> bool:
    """Compare a response to fixture ground truth, read from the store at request time."""
    request = scheduled.request
    if response.outcome is not scheduled.expected:
        return False
    if scheduled.expected is not Outcome.ANSWERED:
        return True
    if request.intent is Intent.SHIPMENT_STATUS:
        assert request.shipment_ref is not None
        truth = store.truth(request.shipment_ref)
        return truth.status in response.text and truth.eta in response.text
    return response.text == RETURNS_POLICY_ANSWER


def run_variant(config: WorkloadConfig, workload: list[WorkloadItem], *, routing_enabled: bool) -> VariantResult:
    """Replay ``workload`` against one variant with a fresh store, registry, quota and clock."""
    store = build_store()
    clock = SimClock()
    quota = QuotaGate(clock, config.quota_calls_per_window, config.window_seconds)
    desk = SupportDesk(store=store, clock=clock, quota=quota, routing_enabled=routing_enabled)
    result = VariantResult("routed" if routing_enabled else "baseline", {c: ClassCounts() for c in TRAFFIC_CLASSES})

    for item in workload:
        if isinstance(item, ScheduledEtaUpdate):
            clock.set(item.at)
            for ref in item.shipment_refs:
                store.update_shipment_status(ref, status=store.truth(ref).status, eta=item.eta)
            continue

        counts = result.by_class[item.request.traffic_class]
        response = desk.handle(item.request)
        counts.requests_attempted += 1
        counts.fast_path_hits += response.path is Path.FAST_PATH and response.outcome is Outcome.ANSWERED
        counts.route_activations += response.route_activated
        if response.outcome is Outcome.REJECTED_QUOTA:
            counts.rejected_quota += 1
        elif not is_correct(item, response, store):
            counts.other_failures += 1
        elif response.outcome is Outcome.DENIED:
            counts.denied_unauthorized += 1
        else:
            counts.answered_correctly += 1

    for traffic_class in TRAFFIC_CLASSES:
        result.by_class[traffic_class].model_calls_admitted = quota.admitted[traffic_class]
        result.by_class[traffic_class].model_calls_throttled = quota.throttled[traffic_class]
    result.route_refreshes = desk.registry.refreshes
    result.route_invalidations = dict(desk.registry.invalidations)
    result.proposals_rejected = dict(desk.proposals_rejected)
    return result


def run_mode(config: WorkloadConfig) -> dict[str, Any]:
    workload = build_workload(config)  # built once; both variants replay the same list
    baseline = run_variant(config, workload, routing_enabled=False)
    routed = run_variant(config, workload, routing_enabled=True)
    return {
        "mode": "burst" if config.burst else "no-burst",
        "config": asdict(config),
        "requests_by_class": dict(
            Counter(i.request.traffic_class for i in workload if isinstance(i, ScheduledRequest))
        ),
        "variants": {v.variant: _variant_dict(v) for v in (baseline, routed)},
    }


def _variant_dict(result: VariantResult) -> dict[str, Any]:
    return {
        "by_class": {name: asdict(counts) for name, counts in result.by_class.items()},
        "totals": {f.name: result.total(f.name) for f in ClassCounts.__dataclass_fields__.values()},
        "unrelated_rejection_rate": round(result.unrelated_rejection_rate, 4),
        "route_refreshes": result.route_refreshes,
        "route_invalidations": result.route_invalidations,
        "proposals_rejected": result.proposals_rejected,
    }


COLUMNS = (
    ("requests_attempted", "reqs"),
    ("answered_correctly", "correct"),
    ("denied_unauthorized", "denied"),
    ("rejected_quota", "quota_rej"),
    ("other_failures", "other_fail"),
    ("model_calls_admitted", "calls_ok"),
    ("model_calls_throttled", "calls_thr"),
    ("fast_path_hits", "fast_path"),
    ("route_activations", "routes"),
)


def format_report(report: dict[str, Any]) -> str:
    config = report["config"]
    lines = [
        f"== mode: {report['mode']} ==",
        f"seed={config['seed']}  windows={config['windows']} x {config['window_seconds']:g}s  "
        f"shared quota={config['quota_calls_per_window']} provider calls/window",
        "workload: " + ", ".join(f"{name}={count}" for name, count in report["requests_by_class"].items()),
        "",
        f"{'variant':<9} {'traffic class':<17}" + "".join(f"{label:>11}" for _, label in COLUMNS),
    ]
    for variant, data in report["variants"].items():
        for name, counts in [*data["by_class"].items(), ("TOTAL", data["totals"])]:
            lines.append(f"{variant:<9} {name:<17}" + "".join(f"{counts[key]:>11}" for key, _ in COLUMNS))
        lines.append("")
    for variant, data in report["variants"].items():
        lines.append(f"unrelated rejection rate, {variant:<8}: {data['unrelated_rejection_rate']:.2%}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> None:
    defaults = WorkloadConfig()
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--mode", choices=("both", "burst", "no-burst"), default="both")
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--quota", type=int, default=defaults.quota_calls_per_window, help="provider calls per window")
    parser.add_argument("--windows", type=int, default=defaults.windows)
    parser.add_argument(
        "--burst-rate",
        type=int,
        default=defaults.incident_burst_per_window,
        help="extra incident lookups per window during the burst",
    )
    parser.add_argument("--json", action="store_true", help="print machine-readable results instead of tables")
    args = parser.parse_args(argv)

    # The SDK logs each throttled call as an error; throttles are expected here.
    logging.getLogger("strands").setLevel(logging.CRITICAL)

    base = replace(
        defaults,
        seed=args.seed,
        quota_calls_per_window=args.quota,
        windows=args.windows,
        incident_burst_per_window=args.burst_rate,
    )
    modes = {"both": (True, False), "burst": (True,), "no-burst": (False,)}[args.mode]
    reports = [run_mode(replace(base, burst=burst)) for burst in modes]
    if args.json:
        print(json.dumps(reports, indent=2))
    else:
        print("\n\n".join(format_report(report) for report in reports))


if __name__ == "__main__":
    main()
