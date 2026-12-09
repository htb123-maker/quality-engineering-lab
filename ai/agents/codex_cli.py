"""Local Codex CLI adapter for a read-only real-model analysis."""

from __future__ import annotations

import json
import os
import re
import subprocess
import tempfile
import time
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ai.agents.controlled_llm import (
    AnalysisPayload,
    AnalysisRequest,
    ProviderResult,
    TokenUsage,
)
from ai.agents.provider_contracts import ProviderRequestError


@dataclass(frozen=True, slots=True)
class CodexCliProviderConfig:
    """Runtime configuration for the local authenticated Codex CLI."""

    executable: str = "codex"
    model: str | None = None
    timeout_seconds: float = 180.0

    @classmethod
    def from_env(
        cls,
        environment: Mapping[str, str] | None = None,
    ) -> CodexCliProviderConfig:
        values = os.environ if environment is None else environment
        model = values.get("CODEX_CLI_MODEL", "").strip() or None
        return cls(
            executable=values.get("CODEX_CLI_BINARY", "codex").strip() or "codex",
            model=model,
            timeout_seconds=float(values.get("QA_LLM_TIMEOUT_SECONDS", "180")),
        )


class CodexCliProvider:
    """Run one ephemeral, read-only Codex session and validate its JSON output."""

    provider_name = "codex-cli"

    def __init__(self, config: CodexCliProviderConfig) -> None:
        self.config = config
        self.model_name = config.model or "codex-session-default"

    def analyze(self, request: AnalysisRequest) -> ProviderResult:
        started = time.perf_counter()
        with tempfile.TemporaryDirectory(prefix="qa-codex-llm-") as temporary:
            workdir = Path(temporary)
            schema_path = workdir / "analysis-schema.json"
            output_path = workdir / "analysis.json"
            schema_path.write_text(
                json.dumps(AnalysisPayload.model_json_schema(), sort_keys=True),
                encoding="utf-8",
            )
            command = _command(self.config, workdir, schema_path, output_path)
            try:
                completed = subprocess.run(
                    command,
                    input=request.prompt,
                    text=True,
                    capture_output=True,
                    timeout=self.config.timeout_seconds,
                    check=False,
                    cwd=workdir,
                )
            except (OSError, subprocess.TimeoutExpired) as exc:
                raise ProviderRequestError(f"Codex CLI request failed: {exc}") from exc
            if completed.returncode != 0:
                detail = _redacted_detail(completed.stderr)
                raise ProviderRequestError(
                    f"Codex CLI exited with {completed.returncode}: {detail}"
                )
            try:
                output_text = output_path.read_text(encoding="utf-8")
                analysis_payload = json.loads(output_text)
            except (OSError, json.JSONDecodeError) as exc:
                raise ProviderRequestError(
                    "Codex CLI returned no valid JSON analysis"
                ) from exc
            if not isinstance(analysis_payload, dict):
                raise ProviderRequestError("Codex CLI analysis must be a JSON object")
            request_id, usage = _events(completed.stdout)
            return ProviderResult(
                provider=self.provider_name,
                model=self.model_name,
                payload=analysis_payload,
                token_usage=usage,
                latency_ms=(time.perf_counter() - started) * 1000,
                request_id=request_id,
            )

    def close(self) -> None:
        pass


def _command(
    config: CodexCliProviderConfig,
    workdir: Path,
    schema_path: Path,
    output_path: Path,
) -> list[str]:
    command = [
        config.executable,
        "exec",
        "--ephemeral",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "--json",
        "--color",
        "never",
        "-C",
        str(workdir),
        "--output-schema",
        str(schema_path),
        "--output-last-message",
        str(output_path),
    ]
    if config.model:
        command.extend(["--model", config.model])
    command.append("-")
    return command


def _events(stdout: str) -> tuple[str | None, TokenUsage]:
    request_id: str | None = None
    input_tokens = 0
    output_tokens = 0
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        if event.get("type") == "thread.started":
            value = event.get("thread_id")
            if isinstance(value, str) and value:
                request_id = value
        if event.get("type") == "turn.completed":
            usage = event.get("usage")
            if isinstance(usage, dict):
                input_tokens += _non_negative_int(usage.get("input_tokens"))
                output_tokens += _non_negative_int(usage.get("output_tokens"))
    return request_id, TokenUsage(
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=input_tokens + output_tokens,
    )


def _non_negative_int(value: Any) -> int:
    return value if isinstance(value, int) and value >= 0 else 0


def _redacted_detail(stderr: str) -> str:
    redacted = re.sub(r"(?i)(bearer\s+)[^\s]+", r"\1[REDACTED]", stderr)
    redacted = re.sub(r"\bsk-[A-Za-z0-9_*.-]+", "[REDACTED]", redacted)
    redacted = re.sub(
        r"(?i)\b(api[_ -]?key|token|authorization)\b(\s*[:=]\s*)\S+",
        r"\1\2[REDACTED]",
        redacted,
    )
    return redacted.strip()[-600:] or "no stderr"
