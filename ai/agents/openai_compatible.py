"""OpenAI-compatible chat provider for controlled local or self-hosted models."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

import httpx

from ai.agents.controlled_llm import (
    AnalysisPayload,
    AnalysisRequest,
    ProviderResult,
    TokenUsage,
)
from ai.agents.openai_responses import SYSTEM_INSTRUCTIONS
from ai.agents.provider_contracts import (
    ProviderAccessError,
    ProviderConfigurationError,
    ProviderRequestError,
)


@dataclass(frozen=True, slots=True)
class OpenAICompatibleProviderConfig:
    """Runtime configuration for an OpenAI-compatible chat completions API."""

    base_url: str
    model: str
    api_key: str = field(default="", repr=False)
    timeout_seconds: float = 120.0
    max_output_tokens: int = 1200
    json_schema: bool = True

    @classmethod
    def from_env(
        cls,
        environment: Mapping[str, str] | None = None,
    ) -> OpenAICompatibleProviderConfig | None:
        values = os.environ if environment is None else environment
        base_url = values.get("QA_LLM_BASE_URL", "").strip()
        model = values.get("QA_LLM_MODEL", "").strip()
        if not base_url and not model:
            return None
        if not base_url or not model:
            raise ProviderConfigurationError(
                "QA_LLM_BASE_URL and QA_LLM_MODEL must be configured together"
            )
        return cls(
            base_url=base_url,
            model=model,
            api_key=values.get("QA_LLM_API_KEY", "").strip(),
            timeout_seconds=float(values.get("QA_LLM_TIMEOUT_SECONDS", "120")),
            max_output_tokens=int(values.get("QA_LLM_MAX_OUTPUT_TOKENS", "1200")),
            json_schema=values.get("QA_LLM_JSON_SCHEMA", "1").strip()
            not in {"0", "false", "no"},
        )


class OpenAICompatibleProvider:
    """Call one OpenAI-compatible chat endpoint without provider-specific tools."""

    provider_name = "openai-compatible"

    def __init__(
        self,
        config: OpenAICompatibleProviderConfig,
        *,
        client: httpx.Client | None = None,
    ) -> None:
        self.config = config
        self.model_name = config.model
        self._client = client
        self._owns_client = client is None

    def analyze(self, request: AnalysisRequest) -> ProviderResult:
        started = time.perf_counter()
        client = self._client or httpx.Client(timeout=self.config.timeout_seconds)
        headers = {"Content-Type": "application/json"}
        if self.config.api_key:
            headers["Authorization"] = f"Bearer {self.config.api_key}"
        try:
            response = client.post(
                self._endpoint,
                headers=headers,
                json=_request_payload(self.config, request),
            )
            response.raise_for_status()
            payload = response.json()
        except httpx.HTTPStatusError as exc:
            message = _provider_error_detail(exc.response)
            if exc.response.status_code in {401, 403, 429}:
                raise ProviderAccessError(message) from exc
            raise ProviderRequestError(message) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise ProviderRequestError(
                f"OpenAI-compatible request failed: {exc}"
            ) from exc
        finally:
            if self._owns_client:
                client.close()

        if not isinstance(payload, dict):
            raise ProviderRequestError(
                "OpenAI-compatible API returned a non-object payload"
            )
        output_text = _extract_output_text(payload)
        try:
            analysis_payload = json.loads(output_text)
        except json.JSONDecodeError as exc:
            raise ProviderRequestError(
                "OpenAI-compatible API returned non-JSON analysis"
            ) from exc
        if not isinstance(analysis_payload, dict):
            raise ProviderRequestError(
                "OpenAI-compatible analysis must be a JSON object"
            )
        model = payload.get("model")
        request_id = response.headers.get("x-request-id") or _string_or_none(
            payload.get("id")
        )
        return ProviderResult(
            provider=self.provider_name,
            model=model if isinstance(model, str) and model else self.config.model,
            payload=analysis_payload,
            token_usage=_usage(payload),
            latency_ms=(time.perf_counter() - started) * 1000,
            request_id=request_id,
        )

    def close(self) -> None:
        if self._client is not None and self._owns_client:
            self._client.close()

    @property
    def _endpoint(self) -> str:
        base = self.config.base_url.rstrip("/")
        return base if base.endswith("/chat/completions") else f"{base}/chat/completions"


def _request_payload(
    config: OpenAICompatibleProviderConfig,
    request: AnalysisRequest,
) -> dict[str, Any]:
    return {
        "model": config.model,
        "messages": [
            {"role": "system", "content": SYSTEM_INSTRUCTIONS},
            {"role": "user", "content": request.prompt},
        ],
        "temperature": 0,
        "max_tokens": config.max_output_tokens,
        "response_format": (
            {
                "type": "json_schema",
                "json_schema": {
                    "name": "controlled_evidence_analysis",
                    "strict": True,
                    "schema": _response_schema(request),
                },
            }
            if config.json_schema
            else {"type": "json_object"}
        ),
    }


def _response_schema(request: AnalysisRequest) -> dict[str, Any]:
    schema = AnalysisPayload.model_json_schema()
    properties = schema.get("properties")
    if isinstance(properties, dict):
        evidence_ids = properties.get("evidence_ids")
        if isinstance(evidence_ids, dict):
            items = evidence_ids.get("items")
            if isinstance(items, dict):
                items["enum"] = [item.id for item in request.evidence_items]
        suspected_layer = properties.get("suspected_layer")
        if isinstance(suspected_layer, dict):
            suspected_layer["enum"] = sorted(
                {item.suspected_layer for item in request.evidence_items}
            )
    return schema


def _extract_output_text(payload: Mapping[str, Any]) -> str:
    choices = payload.get("choices")
    if not isinstance(choices, list) or not choices:
        raise ProviderRequestError(
            "OpenAI-compatible payload has no choices"
        )
    first = choices[0]
    if not isinstance(first, dict):
        raise ProviderRequestError(
            "OpenAI-compatible first choice is not an object"
        )
    message = first.get("message")
    if not isinstance(message, dict):
        raise ProviderRequestError(
            "OpenAI-compatible choice has no message"
        )
    content = message.get("content")
    if isinstance(content, str) and content.strip():
        return content
    if isinstance(content, list):
        texts = [
            part.get("text", "")
            for part in content
            if isinstance(part, dict)
            and part.get("type") in {"text", "output_text"}
            and isinstance(part.get("text"), str)
        ]
        if texts:
            return "".join(texts)
    raise ProviderRequestError(
        "OpenAI-compatible payload has no output text"
    )


def _usage(payload: Mapping[str, Any]) -> TokenUsage:
    raw = payload.get("usage")
    if not isinstance(raw, dict):
        return TokenUsage()
    input_tokens = _non_negative_int(raw.get("prompt_tokens"))
    output_tokens = _non_negative_int(raw.get("completion_tokens"))
    total_tokens = _non_negative_int(raw.get("total_tokens")) or (
        input_tokens + output_tokens
    )
    return TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
    )


def _provider_error_detail(response: httpx.Response) -> str:
    status = response.status_code
    message = "provider access blocked"
    try:
        payload = response.json()
    except ValueError:
        payload = None
    if isinstance(payload, dict):
        error = payload.get("error")
        if isinstance(error, dict):
            candidate = error.get("message")
            if isinstance(candidate, str) and candidate.strip():
                message = " ".join(candidate.split())[:500]
    return f"OpenAI-compatible HTTP {status}: {message}"


def _non_negative_int(value: Any) -> int:
    return value if isinstance(value, int) and value >= 0 else 0


def _string_or_none(value: Any) -> str | None:
    return value if isinstance(value, str) and value else None
