"""Deterministic production helpers shared by the advanced workshop lessons."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from hmac import compare_digest
from pathlib import Path

from agent_factory import load_model_settings, selected_implementation


@dataclass(frozen=True)
class RuntimeConfig:
    host: str
    port: int
    implementation: str
    model_provider: str
    model_id: str
    session_dir: Path
    persist_sessions: bool
    support_api_key: str | None

    @classmethod
    def from_environment(
        cls,
        environment: Mapping[str, str] | None = None,
    ) -> RuntimeConfig:
        values = os.environ if environment is None else environment
        port = int(values.get("PORT", "8000"))
        if not 1 <= port <= 65_535:
            raise ValueError("PORT must be between 1 and 65535.")
        implementation = selected_implementation(values)
        model_settings = load_model_settings(values)
        support_api_key = values.get("SUPPORT_API_KEY")
        if support_api_key is not None:
            support_api_key = support_api_key.strip()
            if len(support_api_key) < 16:
                raise ValueError("SUPPORT_API_KEY must contain at least 16 characters.")

        return cls(
            host=values.get("HOST", "127.0.0.1"),
            port=port,
            implementation=implementation,
            model_provider=model_settings.provider,
            model_id=model_settings.model_id,
            session_dir=Path(values.get("SESSION_DIR", ".workshop-sessions")),
            persist_sessions=values.get("PERSIST_SESSIONS", "0") == "1",
            support_api_key=support_api_key,
        )

    def safe_summary(self) -> dict[str, object]:
        return {
            "host": self.host,
            "port": self.port,
            "implementation": self.implementation,
            "model_provider": self.model_provider,
            "model_id": self.model_id,
            "session_dir": str(self.session_dir),
            "persist_sessions": self.persist_sessions,
            "support_api_key": "configured" if self.support_api_key else "not configured",
        }


@dataclass
class ServiceHealth:
    booted: bool = True
    dependencies_ready: bool = True
    shutting_down: bool = False

    def liveness(self) -> tuple[int, dict[str, str]]:
        status = "stopping" if self.shutting_down else "ok"
        return 200, {"status": status}

    def readiness(self) -> tuple[int, dict[str, str]]:
        ready = self.booted and self.dependencies_ready and not self.shutting_down
        return (
            200 if ready else 503,
            {"status": "ready" if ready else "not_ready"},
        )


@dataclass(frozen=True)
class SmokeResult:
    name: str
    passed: bool
    detail: str


def release_decision(results: list[SmokeResult]) -> str:
    """Return the release action that follows from smoke-test results."""

    return "promote" if results and all(result.passed for result in results) else "rollback"


def api_key_allowed(
    configured_key: str | None,
    authorization: str | None,
) -> bool:
    """Validate an optional bearer credential without exposing its value."""

    if configured_key is None:
        return True
    if len(configured_key.strip()) < 16:
        return False
    if authorization is None or not authorization.startswith("Bearer "):
        return False
    return compare_digest(authorization.removeprefix("Bearer "), configured_key)


ROLE_TOOLS: dict[str, frozenset[str]] = {
    "viewer": frozenset({"get_order_status"}),
    "support": frozenset({"get_order_status", "create_support_case"}),
    "admin": frozenset({"get_order_status", "create_support_case"}),
}


def authorize_tool(role: str, tool_name: str) -> bool:
    """Check the application policy before a tool reaches business logic."""

    return tool_name in ROLE_TOOLS.get(role, frozenset())


@dataclass(frozen=True)
class ModelProfile:
    name: str
    model_id: str
    input_cost_per_million: float
    output_cost_per_million: float


def estimate_cost(
    profile: ModelProfile,
    *,
    input_tokens: int,
    output_tokens: int,
) -> float:
    """Estimate request cost from measured token usage and configured rates."""

    input_cost = input_tokens / 1_000_000 * profile.input_cost_per_million
    output_cost = output_tokens / 1_000_000 * profile.output_cost_per_million
    return input_cost + output_cost


@dataclass(frozen=True)
class EvaluationCriteria:
    min_quality_score: float
    max_latency_ms: float
    max_cost_usd: float


@dataclass(frozen=True)
class CandidateEvaluation:
    profile: str
    quality_score: float
    latency_ms: float
    estimated_cost_usd: float


def score_support_quality(
    answer: Mapping[str, str],
    expected: Mapping[str, str],
) -> float:
    """Score the stable order fields that the application needs to trust."""

    required_fields = ("order_id", "status", "next_action")
    matches = sum(
        str(answer.get(field, "")).strip().casefold()
        == str(expected.get(field, "")).strip().casefold()
        for field in required_fields
    )
    return matches / len(required_fields)


def evaluate_candidate(
    profile: ModelProfile,
    *,
    answer: Mapping[str, str],
    expected: Mapping[str, str],
    latency_ms: float,
    input_tokens: int,
    output_tokens: int,
) -> CandidateEvaluation:
    """Build one comparable evaluation from a result and measured usage."""

    return CandidateEvaluation(
        profile=profile.name,
        quality_score=score_support_quality(answer, expected),
        latency_ms=latency_ms,
        estimated_cost_usd=estimate_cost(
            profile,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        ),
    )


def meets_criteria(
    evaluation: CandidateEvaluation,
    criteria: EvaluationCriteria,
) -> bool:
    """Return whether a candidate satisfies every release criterion."""

    return (
        evaluation.quality_score >= criteria.min_quality_score
        and evaluation.latency_ms <= criteria.max_latency_ms
        and evaluation.estimated_cost_usd <= criteria.max_cost_usd
    )


def select_best_evaluation(
    evaluations: Sequence[CandidateEvaluation],
    criteria: EvaluationCriteria,
) -> CandidateEvaluation:
    """Choose the least expensive qualifying candidate, then the fastest."""

    eligible = [
        evaluation
        for evaluation in evaluations
        if meets_criteria(evaluation, criteria)
    ]
    if not eligible:
        raise ValueError("No model candidate meets the evaluation criteria.")
    return min(
        eligible,
        key=lambda evaluation: (
            evaluation.estimated_cost_usd,
            evaluation.latency_ms,
            -evaluation.quality_score,
        ),
    )
