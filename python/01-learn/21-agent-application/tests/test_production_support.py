"""Offline tests for deployment, authorization, and model-policy helpers."""

import sys
import unittest
from pathlib import Path

WORKSHOP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSHOP_ROOT))

from production_support import (
    CandidateEvaluation,
    EvaluationCriteria,
    ModelProfile,
    RuntimeConfig,
    ServiceHealth,
    SmokeResult,
    api_key_allowed,
    authorize_tool,
    estimate_cost,
    evaluate_candidate,
    meets_criteria,
    release_decision,
    score_support_quality,
    select_best_evaluation,
)


class RuntimeConfigTests(unittest.TestCase):
    def test_loads_runtime_values_and_redacts_the_secret(self) -> None:
        config = RuntimeConfig.from_environment(
            {
                "HOST": "0.0.0.0",
                "PORT": "8080",
                "MODEL_ID": "example.model",
                "SESSION_DIR": "/tmp/workshop-sessions",
                "PERSIST_SESSIONS": "1",
                "SUPPORT_API_KEY": "do-not-print-this-key",
            }
        )

        self.assertEqual(config.host, "0.0.0.0")
        self.assertEqual(config.port, 8080)
        self.assertEqual(config.implementation, "harness")
        self.assertEqual(config.model_provider, "bedrock")
        self.assertEqual(config.session_dir, Path("/tmp/workshop-sessions"))
        self.assertTrue(config.persist_sessions)
        self.assertEqual(config.safe_summary()["support_api_key"], "configured")
        self.assertNotIn("do-not-print-this-key", repr(config.safe_summary()))

    def test_rejects_an_out_of_range_port(self) -> None:
        with self.assertRaisesRegex(ValueError, "between 1 and 65535"):
            RuntimeConfig.from_environment({"PORT": "70000"})

    def test_uses_the_selected_provider_default_model(self) -> None:
        config = RuntimeConfig.from_environment({"MODEL_PROVIDER": "ollama"})
        self.assertEqual(config.model_id, "qwen3:8b")

    def test_reuses_agent_factory_validation(self) -> None:
        with self.assertRaisesRegex(ValueError, "STRANDS_IMPLEMENTATION"):
            RuntimeConfig.from_environment({"STRANDS_IMPLEMENTATION": "magic"})
        with self.assertRaisesRegex(ValueError, "MODEL_PROVIDER"):
            RuntimeConfig.from_environment({"MODEL_PROVIDER": "magic"})

    def test_rejects_empty_or_weak_api_keys(self) -> None:
        for api_key in ("", "   ", "too-short"):
            with self.subTest(api_key=api_key):
                with self.assertRaisesRegex(ValueError, "at least 16 characters"):
                    RuntimeConfig.from_environment({"SUPPORT_API_KEY": api_key})


class ServiceHealthTests(unittest.TestCase):
    def test_readiness_tracks_dependency_and_shutdown_state(self) -> None:
        health = ServiceHealth()
        self.assertEqual(health.liveness(), (200, {"status": "ok"}))
        self.assertEqual(health.readiness(), (200, {"status": "ready"}))

        health.dependencies_ready = False
        self.assertEqual(health.readiness(), (503, {"status": "not_ready"}))

        health.dependencies_ready = True
        health.shutting_down = True
        self.assertEqual(health.liveness(), (200, {"status": "stopping"}))
        self.assertEqual(health.readiness(), (503, {"status": "not_ready"}))


class ReleaseSafetyTests(unittest.TestCase):
    def test_promotes_only_when_every_check_passes(self) -> None:
        passing = [
            SmokeResult("liveness", True, "ok"),
            SmokeResult("readiness", True, "ok"),
        ]
        failing = [*passing, SmokeResult("chat", False, "500")]

        self.assertEqual(release_decision(passing), "promote")
        self.assertEqual(release_decision(failing), "rollback")
        self.assertEqual(release_decision([]), "rollback")


class AuthorizationTests(unittest.TestCase):
    def test_optional_api_key_is_checked_without_logging_it(self) -> None:
        api_key = "a-secure-test-key"
        self.assertTrue(api_key_allowed(None, None))
        self.assertFalse(api_key_allowed("", "Bearer "))
        self.assertFalse(api_key_allowed("too-short", "Bearer too-short"))
        self.assertFalse(api_key_allowed(api_key, None))
        self.assertFalse(api_key_allowed(api_key, "Bearer wrong"))
        self.assertTrue(api_key_allowed(api_key, f"Bearer {api_key}"))

    def test_role_policy_is_fail_closed(self) -> None:
        self.assertTrue(authorize_tool("viewer", "get_order_status"))
        self.assertFalse(authorize_tool("viewer", "create_support_case"))
        self.assertTrue(authorize_tool("support", "create_support_case"))
        self.assertFalse(authorize_tool("unknown", "get_order_status"))


class ModelPolicyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profiles = {
            "fast": ModelProfile("fast", "fast.model", 1.0, 5.0),
            "quality": ModelProfile("quality", "quality.model", 3.0, 15.0),
        }

    def test_estimates_cost_from_measured_usage(self) -> None:
        self.assertAlmostEqual(
            estimate_cost(
                self.profiles["fast"],
                input_tokens=1_000,
                output_tokens=500,
            ),
            0.0035,
        )

    def test_scores_only_the_required_grounded_fields(self) -> None:
        expected = {
            "order_id": "ORD-123",
            "status": "in transit",
            "next_action": "Wait through Friday.",
        }
        answer = {
            "customer": "Riley",
            "order_id": "ord-123",
            "status": "IN TRANSIT",
            "next_action": "Open a support case.",
        }

        self.assertAlmostEqual(score_support_quality(answer, expected), 2 / 3)

    def test_selects_the_least_expensive_candidate_that_meets_every_gate(self) -> None:
        criteria = EvaluationCriteria(
            min_quality_score=0.9,
            max_latency_ms=2_500,
            max_cost_usd=0.012,
        )
        fast = CandidateEvaluation("fast", 2 / 3, 700, 0.0035)
        quality = CandidateEvaluation("quality", 1.0, 1_800, 0.0105)
        expensive = CandidateEvaluation("expensive", 1.0, 1_200, 0.02)

        self.assertFalse(meets_criteria(fast, criteria))
        self.assertTrue(meets_criteria(quality, criteria))
        self.assertFalse(meets_criteria(expensive, criteria))
        self.assertEqual(
            select_best_evaluation([fast, quality, expensive], criteria),
            quality,
        )

    def test_builds_an_evaluation_from_quality_latency_and_usage(self) -> None:
        expected = {
            "order_id": "ORD-123",
            "status": "in transit",
            "next_action": "Wait through Friday.",
        }
        evaluation = evaluate_candidate(
            self.profiles["fast"],
            answer=expected,
            expected=expected,
            latency_ms=800,
            input_tokens=1_000,
            output_tokens=500,
        )

        self.assertEqual(evaluation.quality_score, 1.0)
        self.assertEqual(evaluation.latency_ms, 800)
        self.assertAlmostEqual(evaluation.estimated_cost_usd, 0.0035)

    def test_rejects_a_candidate_set_when_no_option_meets_the_gates(self) -> None:
        criteria = EvaluationCriteria(0.9, 500, 0.001)
        with self.assertRaisesRegex(ValueError, "No model candidate"):
            select_best_evaluation(
                [CandidateEvaluation("fast", 1.0, 700, 0.0035)],
                criteria,
            )


if __name__ == "__main__":
    unittest.main()
