"""Select one explicitly configured real LLM provider."""

from __future__ import annotations

from collections.abc import Mapping

from ai.agents.codex_cli import CodexCliProvider, CodexCliProviderConfig
from ai.agents.controlled_llm import AnalysisProvider
from ai.agents.gemini import GeminiProvider, GeminiProviderConfig
from ai.agents.openai_compatible import (
    OpenAICompatibleProvider,
    OpenAICompatibleProviderConfig,
)
from ai.agents.openai_responses import ResponsesProvider, ResponsesProviderConfig
from ai.agents.provider_contracts import ProviderConfigurationError


def create_analysis_provider(
    choice: str = "auto",
    *,
    environment: Mapping[str, str] | None = None,
) -> AnalysisProvider | None:
    """Create the selected provider without silently reusing another credential."""

    if choice == "none":
        return None
    if choice not in {"auto", "openai", "gemini", "compatible", "codex"}:
        raise ValueError(f"unsupported provider choice: {choice}")

    if choice == "codex":
        return CodexCliProvider(CodexCliProviderConfig.from_env(environment))

    errors: list[str] = []
    if choice in {"auto", "openai"}:
        try:
            openai_config = ResponsesProviderConfig.from_env(environment)
        except ProviderConfigurationError as exc:
            errors.append(str(exc))
            openai_config = None
        if openai_config is not None:
            return ResponsesProvider(openai_config)

    if choice in {"auto", "gemini"}:
        try:
            gemini_config = GeminiProviderConfig.from_env(environment)
        except ProviderConfigurationError as exc:
            errors.append(str(exc))
            gemini_config = None
        if gemini_config is not None:
            return GeminiProvider(gemini_config)

    if choice in {"auto", "compatible"}:
        try:
            compatible_config = OpenAICompatibleProviderConfig.from_env(environment)
        except ProviderConfigurationError as exc:
            errors.append(str(exc))
            compatible_config = None
        if compatible_config is not None:
            return OpenAICompatibleProvider(compatible_config)

    if errors and choice != "auto":
        raise ProviderConfigurationError("; ".join(errors))
    return None
