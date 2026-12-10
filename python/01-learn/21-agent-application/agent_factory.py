"""Build the workshop agent through Strands Harness or its lower-level SDK."""

from __future__ import annotations

import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from strands import Agent


DEFAULT_MODEL_IDS = {
    "bedrock": "global.anthropic.claude-sonnet-4-6",
    "anthropic": "claude-sonnet-4-6",
    "openai": "gpt-6.2-sol",
    "openrouter": "openai/gpt-oss-120b",
    "ollama": "qwen3:8b",
}
DEFAULT_FAST_MODEL_IDS = {
    "bedrock": "global.anthropic.claude-haiku-4-5-20251001-v1:0",
    "anthropic": "claude-haiku-4-5-20251001",
    "openai": "gpt-5.6-luna",
    "openrouter": "openai/gpt-oss-20b",
    "ollama": "qwen3:4b",
}
SUPPORTED_IMPLEMENTATIONS = frozenset({"harness", "sdk"})
SUPPORTED_PROVIDERS = frozenset(DEFAULT_MODEL_IDS)


@dataclass(frozen=True)
class ModelSettings:
    """Provider settings shared by the Harness and SDK assembly paths."""

    provider: str
    model_id: str
    base_url: str | None = None
    api_key: str | None = field(default=None, repr=False)

    @property
    def harness_provider(self) -> str:
        """Return the Harness provider alias for this provider."""

        return "openai" if self.provider == "openrouter" else self.provider

    @property
    def harness_reference(self) -> str:
        """Return the ``provider/model`` value accepted by Harness."""

        return f"{self.harness_provider}/{self.model_id}"


def selected_implementation(environment: Mapping[str, str] | None = None) -> str:
    """Return and validate the requested assembly path."""

    values = os.environ if environment is None else environment
    implementation = values.get("STRANDS_IMPLEMENTATION", "harness").strip().lower()
    if implementation not in SUPPORTED_IMPLEMENTATIONS:
        supported = ", ".join(sorted(SUPPORTED_IMPLEMENTATIONS))
        raise ValueError(f"STRANDS_IMPLEMENTATION must be one of: {supported}.")
    return implementation


def load_model_settings(
    environment: Mapping[str, str] | None = None,
    *,
    model_id: str | None = None,
) -> ModelSettings:
    """Load one provider-neutral model profile from environment variables."""

    values = os.environ if environment is None else environment
    provider = values.get("MODEL_PROVIDER", "bedrock").strip().lower()
    if provider not in SUPPORTED_PROVIDERS:
        supported = ", ".join(sorted(SUPPORTED_PROVIDERS))
        raise ValueError(f"MODEL_PROVIDER must be one of: {supported}.")

    resolved_model_id = model_id or values.get("MODEL_ID") or DEFAULT_MODEL_IDS[provider]
    base_url = values.get("MODEL_BASE_URL")
    if provider == "openrouter" and base_url is None:
        base_url = "https://openrouter.ai/api/v1"

    if provider == "anthropic":
        api_key = values.get("ANTHROPIC_API_KEY")
    elif provider == "openrouter":
        api_key = values.get("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError(
                "OPENROUTER_API_KEY is required when MODEL_PROVIDER=openrouter."
            )
    elif provider == "openai":
        api_key = values.get("OPENAI_API_KEY")
    elif provider == "ollama":
        api_key = values.get("OLLAMA_API_KEY")
    else:
        api_key = None

    return ModelSettings(
        provider=provider,
        model_id=resolved_model_id,
        base_url=base_url,
        api_key=api_key,
    )


def default_model_id(
    tier: str = "quality",
    environment: Mapping[str, str] | None = None,
) -> str:
    """Return a provider-appropriate workshop default for one model tier."""

    values = os.environ if environment is None else environment
    provider = values.get("MODEL_PROVIDER", "bedrock").strip().lower()
    if provider not in SUPPORTED_PROVIDERS:
        supported = ", ".join(sorted(SUPPORTED_PROVIDERS))
        raise ValueError(f"MODEL_PROVIDER must be one of: {supported}.")
    if tier == "fast":
        return DEFAULT_FAST_MODEL_IDS[provider]
    if tier == "quality":
        return DEFAULT_MODEL_IDS[provider]
    raise ValueError("tier must be 'fast' or 'quality'.")


def build_sdk_model(
    settings: ModelSettings | None = None,
    *,
    model_id: str | None = None,
) -> Any:
    """Construct the explicit provider client used by the SDK path."""

    resolved = settings or load_model_settings(model_id=model_id)

    if resolved.provider == "bedrock":
        from strands.models import BedrockModel

        return BedrockModel(
            model_id=resolved.model_id,
            **({"endpoint_url": resolved.base_url} if resolved.base_url else {}),
        )

    if resolved.provider == "anthropic":
        from strands.models.anthropic import AnthropicModel

        client_args = {
            **({"base_url": resolved.base_url} if resolved.base_url else {}),
            **({"api_key": resolved.api_key} if resolved.api_key else {}),
        }
        return AnthropicModel(
            model_id=resolved.model_id,
            **({"client_args": client_args} if client_args else {}),
        )

    if resolved.provider == "openai":
        from strands.models.openai_responses import OpenAIResponsesModel

        client_args = {
            **({"base_url": resolved.base_url} if resolved.base_url else {}),
            **({"api_key": resolved.api_key} if resolved.api_key else {}),
        }
        return OpenAIResponsesModel(
            model_id=resolved.model_id,
            **({"client_args": client_args} if client_args else {}),
        )

    if resolved.provider == "openrouter":
        from strands.models.openai import OpenAIModel

        client_args = {
            **({"base_url": resolved.base_url} if resolved.base_url else {}),
            **({"api_key": resolved.api_key} if resolved.api_key else {}),
        }
        return OpenAIModel(
            model_id=resolved.model_id,
            **({"client_args": client_args} if client_args else {}),
        )

    if resolved.provider == "ollama":
        from strands.models.ollama import OllamaModel

        client_args = (
            {"headers": {"Authorization": f"Bearer {resolved.api_key}"}}
            if resolved.api_key
            else None
        )
        return OllamaModel(
            host=resolved.base_url or "http://127.0.0.1:11434",
            model_id=resolved.model_id,
            **({"ollama_client_args": client_args} if client_args else {}),
        )

    raise AssertionError(f"Unhandled provider: {resolved.provider}")


def _create_harness(**kwargs: Any) -> Agent:
    """Import Harness only when the default assembly path is used."""

    from strands_harness import create_harness

    return create_harness(**kwargs)


def build_agent(
    *,
    instructions: str,
    tools: Sequence[Any] | None = None,
    model: Any | None = None,
    model_id: str | None = None,
    context_manager: Any = "auto",
    environment: Mapping[str, str] | None = None,
    **agent_kwargs: Any,
) -> Agent:
    """Build the same application agent through Harness or the raw SDK.

    Harness is the workshop default. The built-in shell, file, web, delegation,
    memory, and session features are intentionally disabled here. Later lessons
    add capabilities one at a time so the trust boundary stays visible.
    """

    if model is not None and model_id is not None:
        raise ValueError("Pass model or model_id, not both.")

    implementation = selected_implementation(environment)
    settings = None if model is not None else load_model_settings(environment, model_id=model_id)
    agent_kwargs.setdefault("callback_handler", None)
    selected_tools = list(tools or [])

    # workshop-region harness-assembly:start
    if implementation == "harness":
        if model is None:
            assert settings is not None
            # Custom endpoints and native Ollama need an explicit client so
            # endpoint configuration stays independent from Harness internals.
            resolved_model = (
                build_sdk_model(settings)
                if settings.base_url is not None or settings.provider == "ollama"
                else settings.harness_reference
            )
        else:
            resolved_model = model

        return _create_harness(
            model=resolved_model,
            instructions=instructions,
            tools=selected_tools,
            builtin_tools=[],
            background_tasks=False,
            context_manager=context_manager,
            session=False,
            skills=False,
            memory=False,
            builtin_plugins=[],
            **agent_kwargs,
        )
    # workshop-region harness-assembly:end

    # workshop-region sdk-assembly:start
    resolved_model = model if model is not None else build_sdk_model(settings)
    return Agent(
        model=resolved_model,
        system_prompt=instructions,
        tools=selected_tools,
        context_manager=context_manager,
        **agent_kwargs,
    )
    # workshop-region sdk-assembly:end
