"""Golden-task evaluation for deterministic read-only monitoring workflows."""

from __future__ import annotations

import math
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field

from qa_core.agent_monitoring.models import (
    AgentRun,
    DiagnosisOutcome,
    MonitorEvent,
    Severity,
    SuspectedLayer,
)
from qa_core.agent_monitoring.runner import run_monitoring


class GoldenTask(BaseModel):
    """One expected event-to-diagnosis contract."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    task_id: str = Field(pattern=r"^[A-Za-z0-9][A-Za-z0-9._-]{0,119}$")
    event: MonitorEvent
    expected_outcome: DiagnosisOutcome
    expected_severity: Severity
    expected_suspected_layer: SuspectedLayer


class GoldenTaskSet(BaseModel):
    """Versioned collection of monitoring regression cases."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: int = Field(ge=1)
    tasks: tuple[GoldenTask, ...] = Field(min_length=1)


class EvaluationCaseResult(BaseModel):
    """Actual versus expected result for one Golden Task."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    task_id: str
    passed: bool
    actual_outcome: DiagnosisOutcome
    actual_severity: Severity
    actual_suspected_layer: SuspectedLayer
    expected_outcome: DiagnosisOutcome
    expected_severity: Severity
    expected_suspected_layer: SuspectedLayer
    finding_count: int = Field(ge=0)
    evidence_reference_count: int = Field(ge=0)
    run_id: str


class EvaluationReport(BaseModel):
    """Aggregate quality and cost metrics for one Golden Task run."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: int = 1
    evaluation_id: str
    generated_at: datetime
    model_config_name: str
    task_count: int = Field(ge=1)
    passed_count: int = Field(ge=0)
    accuracy: float = Field(ge=0.0, le=1.0)
    evidence_reference_rate: float = Field(ge=0.0, le=1.0)
    false_positive_rate: float = Field(ge=0.0, le=1.0)
    false_negative_rate: float = Field(ge=0.0, le=1.0)
    token_usage: int = Field(ge=0)
    cost: float = Field(ge=0.0)
    mean_latency_ms: float = Field(ge=0.0)
    p95_latency_ms: float = Field(ge=0.0)
    human_modification_rate: float | None = None
    accepted_rate: float | None = None
    results: tuple[EvaluationCaseResult, ...]


def load_golden_tasks(path: Path) -> GoldenTaskSet:
    """Load and validate one YAML Golden Task set."""

    if not path.is_file():
        raise FileNotFoundError(f"Golden Task file not found: {path}")
    payload: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
    return GoldenTaskSet.model_validate(payload)


def evaluate_golden_tasks(
    *,
    task_set: GoldenTaskSet,
    project_root: Path,
    output_root: Path,
    now: datetime | None = None,
) -> EvaluationReport:
    """Run every Golden Task in an isolated output directory."""

    generated_at = now or datetime.now(UTC)
    evaluation_id = f"eval-{generated_at:%Y%m%dT%H%M%SZ}"
    evaluation_root = output_root / evaluation_id
    evaluation_root.mkdir(parents=True, exist_ok=False)

    runs: list[tuple[GoldenTask, AgentRun]] = []
    for task in task_set.tasks:
        run = run_monitoring(
            task.event,
            project_root=project_root,
            runs_root=evaluation_root / "runs",
            run_id=f"eval-{task.task_id}",
            now=generated_at,
        )
        runs.append((task, run))

    results = tuple(_evaluate_case(task, run) for task, run in runs)
    passed_count = sum(result.passed for result in results)
    task_count = len(results)
    diagnosed_expected = [
        result
        for result, (task, _) in zip(results, runs, strict=True)
        if task.expected_outcome is DiagnosisOutcome.DIAGNOSED
    ]
    no_anomaly_expected = [
        result
        for result, (task, _) in zip(results, runs, strict=True)
        if task.expected_outcome is DiagnosisOutcome.NO_ANOMALY
    ]
    tokens = sum(run.token_usage for _, run in runs)
    cost = sum(run.cost for _, run in runs)
    latencies = [run.latency_ms for _, run in runs]
    report = EvaluationReport(
        evaluation_id=evaluation_id,
        generated_at=generated_at,
        model_config_name="deterministic:qa-core-read-only-monitor:v1",
        task_count=task_count,
        passed_count=passed_count,
        accuracy=passed_count / task_count,
        evidence_reference_rate=(
            sum(result.evidence_reference_count > 0 for result in diagnosed_expected)
            / len(diagnosed_expected)
            if diagnosed_expected
            else 1.0
        ),
        false_positive_rate=(
            sum(
                result.actual_outcome is DiagnosisOutcome.DIAGNOSED
                for result in no_anomaly_expected
            )
            / len(no_anomaly_expected)
            if no_anomaly_expected
            else 0.0
        ),
        false_negative_rate=(
            sum(
                result.actual_outcome is not DiagnosisOutcome.DIAGNOSED
                for result in diagnosed_expected
            )
            / len(diagnosed_expected)
            if diagnosed_expected
            else 0.0
        ),
        token_usage=tokens,
        cost=cost,
        mean_latency_ms=sum(latencies) / len(latencies),
        p95_latency_ms=_percentile(latencies, 0.95),
        results=results,
    )
    (evaluation_root / "evaluation.json").write_text(
        report.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )
    return report


def _evaluate_case(task: GoldenTask, run: AgentRun) -> EvaluationCaseResult:
    actual = (
        run.outcome,
        run.severity,
        run.suspected_layer,
    )
    expected = (
        task.expected_outcome,
        task.expected_severity,
        task.expected_suspected_layer,
    )
    return EvaluationCaseResult(
        task_id=task.task_id,
        passed=actual == expected,
        actual_outcome=run.outcome,
        actual_severity=run.severity,
        actual_suspected_layer=run.suspected_layer,
        expected_outcome=task.expected_outcome,
        expected_severity=task.expected_severity,
        expected_suspected_layer=task.expected_suspected_layer,
        finding_count=len(run.findings),
        evidence_reference_count=sum(
            len(finding.evidence_paths) for finding in run.findings
        ),
        run_id=run.run_id,
    )


def _percentile(values: list[float], quantile: float) -> float:
    ordered = sorted(values)
    index = max(0, math.ceil(len(ordered) * quantile) - 1)
    return ordered[index]
