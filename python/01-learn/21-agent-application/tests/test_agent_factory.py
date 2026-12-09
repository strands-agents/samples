"""Offline tests for Harness-first workshop assembly and provider settings."""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch


WORKSHOP_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WORKSHOP_ROOT))

from agent_factory import (  # noqa: E402
    build_agent,
    build_sdk_model,
    load_model_settings,
    selected_implementation,
)


class AgentFactoryTests(unittest.TestCase):
    def test_defaults_to_harness_and_bedrock(self) -> None:
        settings = load_model_settings({})
        self.assertEqual(selected_implementation({}), "harness")
        self.assertEqual(settings.provider, "bedrock")
        self.assertEqual(
            settings.harness_reference,
            "bedrock/global.anthropic.claude-sonnet-4-6",
        )

    def test_openrouter_uses_the_openai_compatible_endpoint(self) -> None:
        settings = load_model_settings(
            {
                "MODEL_PROVIDER": "openrouter",
                "MODEL_ID": "anthropic/claude-sonnet-4.6",
                "OPENROUTER_API_KEY": "secret",
            }
        )
        self.assertEqual(settings.harness_provider, "openai")
        self.assertEqual(settings.base_url, "https://openrouter.ai/api/v1")
        self.assertEqual(
            settings.harness_reference,
            "openai/anthropic/claude-sonnet-4.6",
        )
        self.assertNotIn("secret", repr(settings))

    def test_openrouter_never_uses_an_openai_credential(self) -> None:
        with self.assertRaisesRegex(ValueError, "OPENROUTER_API_KEY"):
            load_model_settings(
                {
                    "MODEL_PROVIDER": "openrouter",
                    "OPENAI_API_KEY": "wrong-secret",
                }
            )

    def test_uses_native_openai_responses_and_openrouter_chat_clients(self) -> None:
        openai_model = build_sdk_model(
            load_model_settings(
                {
                    "MODEL_PROVIDER": "openai",
                    "OPENAI_API_KEY": "test",
                }
            )
        )
        openrouter_model = build_sdk_model(
            load_model_settings(
                {
                    "MODEL_PROVIDER": "openrouter",
                    "OPENROUTER_API_KEY": "test",
                }
            )
        )

        self.assertEqual(type(openai_model).__name__, "OpenAIResponsesModel")
        self.assertEqual(type(openrouter_model).__name__, "OpenAIModel")

    def test_rejects_unknown_implementation_and_provider(self) -> None:
        with self.assertRaisesRegex(ValueError, "STRANDS_IMPLEMENTATION"):
            selected_implementation({"STRANDS_IMPLEMENTATION": "magic"})
        with self.assertRaisesRegex(ValueError, "MODEL_PROVIDER"):
            load_model_settings({"MODEL_PROVIDER": "magic"})

    def test_harness_path_disables_powerful_defaults(self) -> None:
        sentinel = object()
        with patch("agent_factory._create_harness", return_value=sentinel) as create:
            result = build_agent(
                instructions="Use trusted data.",
                tools=["order-tool"],
                environment={
                    "STRANDS_IMPLEMENTATION": "harness",
                    "MODEL_PROVIDER": "bedrock",
                },
            )

        self.assertIs(result, sentinel)
        create.assert_called_once()
        kwargs = create.call_args.kwargs
        self.assertEqual(kwargs["builtin_tools"], [])
        self.assertEqual(kwargs["tools"], ["order-tool"])
        self.assertFalse(kwargs["session"])
        self.assertFalse(kwargs["memory"])
        self.assertFalse(kwargs["skills"])
        self.assertEqual(kwargs["context_manager"], "auto")
        self.assertNotIn("caching", kwargs)

    def test_sdk_path_uses_explicit_model_construction(self) -> None:
        sentinel_agent = object()
        sentinel_model = object()
        with (
            patch("agent_factory.build_sdk_model", return_value=sentinel_model),
            patch("agent_factory.Agent", return_value=sentinel_agent) as agent,
        ):
            result = build_agent(
                instructions="Use trusted data.",
                environment={
                    "STRANDS_IMPLEMENTATION": "sdk",
                    "MODEL_PROVIDER": "ollama",
                },
            )

        self.assertIs(result, sentinel_agent)
        self.assertIs(agent.call_args.kwargs["model"], sentinel_model)
        self.assertEqual(agent.call_args.kwargs["system_prompt"], "Use trusted data.")
        self.assertEqual(agent.call_args.kwargs["context_manager"], "auto")


if __name__ == "__main__":
    unittest.main()
