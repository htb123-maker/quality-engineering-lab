"""Persist one bounded read-only monitoring run and its evidence package."""

from __future__ import annotations

import re
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from qa_core.agent_monitoring.diagnosis import aggregate_findings, diagnose_event
from qa_core.agent_monitoring.evidence import collect_evidence
from qa_core.agent_monitoring.models import (
    AgentRun,
    DiagnosisOutcome,
    ModelConfig,
    MonitorEvent,
    Severity,
    SuspectedLayer,
)

_RUN_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,159}$")


def run_monitoring(
    event: MonitorEvent,
    *,
    project_root: Path,
    runs_root: Path | None = None,
    run_id: str | None = None,
    now: datetime | None = None,
) -> AgentRun:
    """Collect evidence, diagnose the event, and write an immutable run directory."""

    started = time.perf_counter()
    root = project_root.resolve()
    output_root = (runs_root or root / "ai" / "runs").resolve()
    actual_run_id = run_id or _default_run_id(event, now)
    if not _RUN_ID_PATTERN.fullmatch(actual_run_id):
        raise ValueError("run_id must contain only letters, digits, dots, underscores, or hyphens")

    run_directory = output_root / actual_run_id
    if run_directory.exists():
        raise FileExistsError(f"monitoring run already exists: {run_directory}")
    run_directory.mkdir(parents=True)
    (run_directory / "event.json").write_text(
        event.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )

    evidence = collect_evidence(
        project_root=root,
        run_directory=run_directory,
        paths=event.evidence_paths,
    )
    outcome, findings = diagnose_event(event, evidence.references, evidence.excerpts)
    severity, layer, confidence = aggregate_findings(findings)
    actions = tuple(
        action
        for finding in findings
        for action in finding.proposed_actions
    )
    latency_ms = (time.perf_counter() - started) * 1_000.0
    report_relative_path = (run_directory / "report.md").relative_to(output_root).as_posix()
    run = AgentRun(
        run_id=actual_run_id,
        source_event_id=event.event_id,
        agent=event.agent,
        trigger=event.trigger,
        outcome=outcome,
        analyzer_config=ModelConfig(
            provider="deterministic",
            name="qa-core-read-only-monitor",
            version="1",
        ),
        evidence_paths=evidence.packaged_paths,
        evidence_references=evidence.references,
        findings=findings,
        severity=severity,
        suspected_layer=layer,
        confidence=confidence,
        proposed_actions=actions,
        latency_ms=latency_ms,
        diagnosed_at=now or datetime.now(UTC),
        report_path=report_relative_path,
    )
    _write_run(run_directory, run)
    return run


def render_run_report(run: AgentRun) -> str:
    """Render a concise human-review report without copying raw evidence."""

    lines = [
        f"# Agent Monitoring Run `{run.run_id}`",
        "",
        f"- Outcome: `{run.outcome.value}`",
        f"- Agent: `{run.agent.value}`",
        f"- Source event: `{run.source_event_id}`",
        f"- Severity: `{run.severity.value}`",
        f"- Suspected layer: `{run.suspected_layer.value}`",
        f"- Confidence: `{run.confidence:.2f}`",
        f"- Human approval required: `{str(run.requires_human_approval).lower()}`",
        f"- Token usage: `{run.token_usage}`",
        f"- Cost: `{run.cost:.4f}`",
        f"- Latency: `{run.latency_ms:.2f} ms`",
        "",
        "## Evidence",
        "",
    ]
    if run.evidence_references:
        for reference in run.evidence_references:
            location = reference.packaged_path or reference.source_path
            lines.append(
                f"- `{location}`: `{reference.state.value}`"
                + (f" ({reference.detail})" if reference.detail else "")
            )
    else:
        lines.append("- No evidence paths were supplied.")

    lines.extend(["", "## Findings", ""])
    if run.findings:
        for finding in run.findings:
            lines.extend(
                [
                    f"### `{finding.finding_id}`",
                    "",
                    f"- Source status: `{finding.source_status.value}`",
                    f"- Severity: `{finding.severity.value}`",
                    f"- Suspected layer: `{finding.suspected_layer.value}`",
                    f"- Confidence: `{finding.confidence:.2f}`",
                    f"- Summary: {finding.summary}",
                    "",
                    "Proposed actions:",
                ]
            )
            lines.extend(f"- {action}" for action in finding.proposed_actions)
            lines.append("")
    else:
        lines.append("- No anomaly finding was produced.")

    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "This run is read-only. It does not modify tests, thresholds, defects, pull requests, "
            "or production systems. A finding is a review candidate, not a confirmed root cause.",
            "",
        ]
    )
    return "\n".join(lines)


def _write_run(run_directory: Path, run: AgentRun) -> None:
    (run_directory / "run.json").write_text(
        run.model_dump_json(indent=2) + "\n",
        encoding="utf-8",
    )
    (run_directory / "report.md").write_text(render_run_report(run), encoding="utf-8")


def failed_run(
    *,
    event: MonitorEvent,
    runs_root: Path,
    run_id: str,
    error_type: str,
    started: float,
) -> AgentRun:
    """Persist a safe failure manifest when the analyzer itself fails."""

    run_directory = runs_root / run_id
    run_directory.mkdir(parents=True, exist_ok=True)
    run = AgentRun(
        run_id=run_id,
        source_event_id=event.event_id,
        agent=event.agent,
        trigger=event.trigger,
        outcome=DiagnosisOutcome.FAILED,
        analyzer_config=ModelConfig(
            provider="deterministic",
            name="qa-core-read-only-monitor",
            version="1",
        ),
        severity=Severity.UNKNOWN,
        suspected_layer=SuspectedLayer.UNKNOWN,
        confidence=0.0,
        proposed_actions=(f"Review the monitor runtime failure: {error_type}.",),
        latency_ms=(time.perf_counter() - started) * 1_000.0,
        report_path=f"{run_id}/report.md",
    )
    _write_run(run_directory, run)
    return run


def _default_run_id(event: MonitorEvent, now: datetime | None) -> str:
    timestamp = now or datetime.now(UTC)
    suffix = uuid.uuid4().hex[:8]
    return f"{event.event_id}-{timestamp:%Y%m%dT%H%M%SZ}-{suffix}"
