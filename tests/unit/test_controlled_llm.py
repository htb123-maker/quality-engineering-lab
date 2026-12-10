"""Week 38 controlled LLM evidence-analysis contracts."""

import json
import subprocess
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import httpx
import pytest

from ai.agents.codex_cli import CodexCliProvider, CodexCliProviderConfig
from ai.agents.controlled_llm import (
    AnalysisRequest,
    MonitorReport,
    ProviderResult,
    TokenUsage,
    build_analysis_prompt,
    build_evidence_items,
    run_controlled_analysis,
)
from ai.agents.gemini import GeminiProvider, GeminiProviderConfig
from ai.agents.openai_compatible import (
    OpenAICompatibleProvider,
    OpenAICompatibleProviderConfig,
)
from ai.agents.openai_responses import (
    ResponsesProvider,
    ResponsesProviderConfig,
)
from ai.agents.provider_contracts import (
    ProviderConfigurationError,
    ProviderRequestError,
)
from ai.agents.provider_factory import create_analysis_provider

PROJECT_ROOT = Path(__file__).parents[2]
FIXTURE = PROJECT_ROOT / "ai" / "fixtures" / "week38-agent-monitor.json"


def _report() -> MonitorReport:
    return MonitorReport.model_validate_json(FIXTURE.read_text(encoding="utf-8"))


def _analysis_payload(evidence_id: str = "E001") -> dict[str, Any]:
    return {
        "summary": "The deterministic performance failure is supported by the SLO evidence.",
        "suspected_layer": "performance",
        "severity": "HIGH",
        "confidence": 0.92,
        "evidence_ids": [evidence_id],
        "proposed_actions": ["Review the failed SLO result before retrying."],
        "requires_human_approval": True,
    }


class StaticProvider:
    provider_name = "static-test"
    model_name = "test-model"

    def __init__(self, payload: Mapping[str, Any]) -> None:
        self.payload = payload

    def analyze(self, request: AnalysisRequest) -> ProviderResult:
        return ProviderResult(
            provider=self.provider_name,
            model=self.model_name,
            payload=self.payload,
            token_usage=TokenUsage(
                input_tokens=100,
                output_tokens=50,
                total_tokens=150,
            ),
            latency_ms=12.5,
            request_id="req-test",
        )

    def close(self) -> None:
        pass


def test_missing_provider_blocks_without_replacing_deterministic_outcome() -> None:
    record = run_controlled_analysis(_report(), None)

    assert record["status"] == "BLOCKED"
    assert record["deterministic_status"] == "FAILED"
    assert record["final_outcome"] == "FAILED"
    assert record["analysis"] is None
    assert record["automatic_writes"] == 0
    assert record["requires_human_approval"] is True


def test_empty_evidence_fails_closed_without_calling_provider() -> None:
    payload = _report().model_dump(mode="json")
    payload["agents"][0]["evidence_paths"] = []
    report = MonitorReport.model_validate(payload)
    provider = StaticProvider(_analysis_payload())

    record = run_controlled_analysis(report, provider)

    assert record["status"] == "INSUFFICIENT_EVIDENCE"
    assert record["final_outcome"] == "FAILED"
    assert record["analysis"] is None
    assert record["automatic_writes"] == 0


def test_valid_provider_result_is_cited_and_preserves_deterministic_outcome() -> None:
    provider = StaticProvider(_analysis_payload())

    record = run_controlled_analysis(_report(), provider)

    assert record["status"] == "PASS"
    assert record["final_outcome"] == "FAILED"
    assert record["analysis"]["evidence_ids"] == ["E001"]
    assert record["analysis"]["requires_human_approval"] is True
    assert record["token_usage"]["total_tokens"] == 150
    assert record["request_id"] == "req-test"


def test_unknown_evidence_citation_fails_closed() -> None:
    provider = StaticProvider(_analysis_payload("E999"))

    record = run_controlled_analysis(_report(), provider)

    assert record["status"] == "FAILED"
    assert record["final_outcome"] == "FAILED"
    assert "outside the allowed pack" in record["reason"]
    assert record["automatic_writes"] == 0


def test_prompt_redacts_secret_like_values_and_stays_bounded() -> None:
    payload = _report().model_dump(mode="json")
    payload["agents"][0]["reason"] = "token=super-secret " + "x" * 5000
    report = MonitorReport.model_validate(payload)
    evidence = build_evidence_items(report, max_items=1)

    prompt = build_analysis_prompt(report, evidence)

    assert "super-secret" not in prompt
    assert "[REDACTED]" in prompt
    assert "Severity rubric" in prompt
    assert len(evidence) == 1


def test_responses_provider_enforces_structured_output_and_records_usage() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["authorization"] = request.headers["Authorization"]
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            headers={"x-request-id": "req-http"},
            json={
                "id": "resp-http",
                "model": "gpt-test",
                "output": [
                    {
                        "type": "message",
                        "content": [
                            {
                                "type": "output_text",
                                "text": json.dumps(_analysis_payload()),
                            }
                        ],
                    }
                ],
                "usage": {
                    "input_tokens": 200,
                    "output_tokens": 80,
                    "total_tokens": 280,
                },
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = ResponsesProvider(
        ResponsesProviderConfig(
            api_key="test-key-not-real",
            model="gpt-test",
            base_url="https://api.example.test/v1",
        ),
        client=client,
    )

    record = run_controlled_analysis(_report(), provider)
    client.close()

    assert record["status"] == "PASS"
    assert record["token_usage"]["total_tokens"] == 280
    assert record["request_id"] == "req-http"
    assert "test-key-not-real" not in json.dumps(record)
    assert captured["url"] == "https://api.example.test/v1/responses"
    assert captured["authorization"] == "Bearer test-key-not-real"
    assert captured["body"]["text"]["format"]["type"] == "json_schema"
    assert captured["body"]["text"]["format"]["strict"] is True
    assert captured["body"]["store"] is False


def test_responses_provider_rejects_missing_output_text() -> None:
    client = httpx.Client(
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(200, json={"output": []})
        )
    )
    provider = ResponsesProvider(
        ResponsesProviderConfig(api_key="test", model="gpt-test"),
        client=client,
    )

    with pytest.raises(ProviderRequestError, match="output_text"):
        provider.analyze(
            AnalysisRequest(
                run_id="run",
                commit="commit",
                deterministic_status="FAILED",
                prompt="{}",
                prompt_sha256="hash",
                evidence_items=(),
            )
        )
    client.close()


def test_provider_configuration_requires_key_and_model_together() -> None:
    assert ResponsesProviderConfig.from_env({}) is None
    with pytest.raises(ProviderConfigurationError, match="configured together"):
        ResponsesProviderConfig.from_env({"OPENAI_API_KEY": "test"})


def test_gemini_provider_uses_json_schema_and_records_usage() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["api_key"] = request.headers["x-goog-api-key"]
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            headers={"x-request-id": "gemini-http"},
            json={
                "responseId": "gemini-response",
                "modelVersion": "gemini-test",
                "candidates": [
                    {
                        "content": {
                            "parts": [{"text": json.dumps(_analysis_payload())}]
                        }
                    }
                ],
                "usageMetadata": {
                    "promptTokenCount": 300,
                    "candidatesTokenCount": 70,
                    "totalTokenCount": 370,
                },
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = GeminiProvider(
        GeminiProviderConfig(
            api_key="gemini-test-key-not-real",
            model="gemini-test",
            base_url="https://gemini.example.test/v1beta",
        ),
        client=client,
    )

    record = run_controlled_analysis(_report(), provider)
    client.close()

    assert record["status"] == "PASS"
    assert record["token_usage"]["total_tokens"] == 370
    assert record["request_id"] == "gemini-http"
    assert "gemini-test-key-not-real" not in json.dumps(record)
    assert captured["url"] == (
        "https://gemini.example.test/v1beta/models/gemini-test:generateContent"
    )
    assert captured["api_key"] == "gemini-test-key-not-real"
    generation = captured["body"]["generationConfig"]
    assert generation["responseMimeType"] == "application/json"
    assert generation["responseJsonSchema"]["additionalProperties"] is False
    assert captured["body"]["contents"][0]["role"] == "user"


def test_gemini_provider_classifies_access_failure_as_blocked() -> None:
    client = httpx.Client(
        transport=httpx.MockTransport(
            lambda _request: httpx.Response(
                403,
                json={"error": {"message": "project billing is required"}},
            )
        )
    )
    provider = GeminiProvider(
        GeminiProviderConfig(
            api_key="gemini-test-key-not-real",
            model="gemini-test",
            base_url="https://gemini.example.test/v1beta",
        ),
        client=client,
    )

    record = run_controlled_analysis(_report(), provider)
    client.close()

    assert record["status"] == "BLOCKED"
    assert record["final_outcome"] == "FAILED"
    assert record["failure_class"] == "provider"
    assert "HTTP 403" in record["reason"]
    assert "gemini-test-key-not-real" not in json.dumps(record)


def test_gemini_provider_configuration_requires_key_and_model_together() -> None:
    assert GeminiProviderConfig.from_env({}) is None
    with pytest.raises(ProviderConfigurationError, match="configured together"):
        GeminiProviderConfig.from_env({"GEMINI_API_KEY": "test"})


def test_provider_factory_prefers_openai_then_gemini() -> None:
    openai = create_analysis_provider(
        "auto",
        environment={
            "OPENAI_API_KEY": "openai-test",
            "QA_LLM_MODEL": "gpt-test",
            "GEMINI_API_KEY": "gemini-test",
        },
    )
    gemini = create_analysis_provider(
        "auto",
        environment={
            "GEMINI_API_KEY": "gemini-test",
            "QA_LLM_MODEL": "gemini-test",
        },
    )

    assert openai is not None
    assert openai.provider_name == "openai-responses"
    assert gemini is not None
    assert gemini.provider_name == "gemini-generate-content"
    openai.close()
    gemini.close()


def test_openai_compatible_provider_records_json_usage_and_request_id() -> None:
    captured: dict[str, Any] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content)
        return httpx.Response(
            200,
            headers={"x-request-id": "local-http"},
            json={
                "id": "chatcmpl-local",
                "model": "local-test-model",
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(_analysis_payload())
                        }
                    }
                ],
                "usage": {
                    "prompt_tokens": 120,
                    "completion_tokens": 40,
                    "total_tokens": 160,
                },
            },
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    provider = OpenAICompatibleProvider(
        OpenAICompatibleProviderConfig(
            base_url="http://local.example/v1",
            model="local-test-model",
        ),
        client=client,
    )

    record = run_controlled_analysis(_report(), provider)
    client.close()

    assert record["status"] == "PASS"
    assert record["provider"] == "openai-compatible"
    assert record["request_id"] == "local-http"
    assert record["token_usage"]["total_tokens"] == 160
    assert captured["url"] == "http://local.example/v1/chat/completions"
    assert captured["body"]["response_format"]["type"] == "json_schema"
    assert captured["body"]["response_format"]["json_schema"]["strict"] is True
    schema = captured["body"]["response_format"]["json_schema"]["schema"]
    assert schema["properties"]["evidence_ids"]["items"]["enum"] == ["E001", "E002"]
    assert "recommended_severity" in captured["body"]["messages"][1]["content"]
    assert captured["body"]["temperature"] == 0


def test_provider_factory_selects_explicit_openai_compatible_provider() -> None:
    provider = create_analysis_provider(
        "compatible",
        environment={
            "QA_LLM_BASE_URL": "http://127.0.0.1:18080/v1",
            "QA_LLM_MODEL": "qwen-local",
        },
    )

    assert provider is not None
    assert provider.provider_name == "openai-compatible"
    provider.close()


def test_codex_cli_provider_uses_isolated_read_only_session(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: dict[str, Any] = {}

    def fake_run(
        command: list[str],
        *,
        input: str,
        text: bool,
        capture_output: bool,
        timeout: float,
        check: bool,
        cwd: Path,
    ) -> subprocess.CompletedProcess[str]:
        output_path = Path(command[command.index("--output-last-message") + 1])
        output_path.write_text(json.dumps(_analysis_payload()), encoding="utf-8")
        captured["command"] = command
        captured["input"] = input
        captured["cwd"] = cwd
        captured["timeout"] = timeout
        assert text is True
        assert capture_output is True
        assert check is False
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=(
                '{"type":"thread.started","thread_id":"codex-thread"}\n'
                '{"type":"turn.completed","usage":{"input_tokens":500,'
                '"output_tokens":90}}\n'
            ),
            stderr="",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    provider = CodexCliProvider(
        CodexCliProviderConfig(
            executable="codex-test",
            model="local-test-model",
            timeout_seconds=45,
        )
    )

    record = run_controlled_analysis(_report(), provider)

    assert record["status"] == "PASS"
    assert record["provider"] == "codex-cli"
    assert record["model"] == "local-test-model"
    assert record["request_id"] == "codex-thread"
    assert record["token_usage"]["total_tokens"] == 590
    command = captured["command"]
    assert command[:2] == ["codex-test", "exec"]
    assert ["--sandbox", "read-only"] == command[
        command.index("--sandbox") : command.index("--sandbox") + 2
    ]
    assert "--ephemeral" in command
    assert captured["input"].startswith("{")
    assert captured["input"] not in " ".join(command)
    assert captured["cwd"].name.startswith("qa-codex-llm-")
    assert captured["timeout"] == 45


def test_codex_cli_provider_redacts_credentials_from_stderr(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run(
        command: list[str],
        **_kwargs: Any,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(
            command,
            1,
            stdout="",
            stderr="auth failed: sk-test-secret and token=another-secret",
        )

    monkeypatch.setattr(subprocess, "run", fake_run)
    provider = CodexCliProvider(CodexCliProviderConfig(executable="codex-test"))

    with pytest.raises(ProviderRequestError) as error:
        provider.analyze(
            AnalysisRequest(
                run_id="run",
                commit="commit",
                deterministic_status="FAILED",
                prompt="{}",
                prompt_sha256="hash",
                evidence_items=(),
            )
        )

    message = str(error.value)
    assert "sk-test-secret" not in message
    assert "another-secret" not in message
    assert "[REDACTED]" in message
