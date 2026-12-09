"""Unit contracts for read-only agent monitoring and evidence handling."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pytest
import yaml
from pydantic import ValidationError
from qa_core.agent_monitoring import (
    AgentKind,
    DiagnosisOutcome,
    EvidenceState,
    MonitorEvent,
    MonitoringTrigger,
    MonitorStatus,
    Severity,
    SuspectedLayer,
    TriggerType,
    build_weekly_maintenance_event,
    evaluate_golden_tasks,
    load_golden_tasks,
    run_monitoring,
)

FIXED_NOW = datetime(2026, 12, 9, 12, 0, tzinfo=UTC)


def _event(
    *,
    event_id: str = "week30-avd-rendering-failure",
    agent: AgentKind = AgentKind.PERFORMANCE,
    event_type: str = "android.gfxinfo.zero_frames",
    status: MonitorStatus = MonitorStatus.FAILED,
    summary: str = "ATD rendering returned rendered_frames=0 with no usable jank sample.",
    evidence_paths: tuple[str, ...] = (),
) -> MonitorEvent:
    return MonitorEvent(
        event_id=event_id,
        agent=agent,
        event_type=event_type,
        status=status,
        summary=summary,
        evidence_paths=evidence_paths,
        metadata={"platform": "android", "device_class": "emulator"},
        trigger=MonitoringTrigger(
            type=TriggerType.CI_EVENT,
            source="unit-test",
            reference="run-123",
        ),
        observed_at=FIXED_NOW,
    )


@pytest.mark.unit
def test_failed_event_is_packaged_and_preserves_source_status(tmp_path: Path) -> None:
    evidence = tmp_path / "artifacts" / "mobile-performance.json"
    evidence.parent.mkdir(parents=True)
    evidence.write_text(
        json.dumps(
            {
                "status": "FAILED",
                "ios": {"status": "DEFERRED", "reason": "simulator unavailable"},
                "checks": [
                    {"name": "rendered_frames", "actual": 0, "passed": False},
                    {"name": "janky_frames", "actual": 0, "passed": True},
                ],
            }
        ),
        encoding="utf-8",
    )
    event = _event(evidence_paths=("artifacts/mobile-performance.json",))

    run = run_monitoring(
        event,
        project_root=tmp_path,
        runs_root=tmp_path / "ai" / "runs",
        run_id="run-failed",
        now=FIXED_NOW,
    )

    assert run.outcome is DiagnosisOutcome.DIAGNOSED
    assert run.severity is Severity.HIGH
    assert run.suspected_layer is SuspectedLayer.DEVICE_LAB
    assert run.findings[0].source_status is MonitorStatus.FAILED
    assert run.findings[0].evidence_paths == ("evidence/001-mobile-performance.json",)
    assert run.evidence_references[0].state is EvidenceState.PACKAGED
    assert run.evidence_references[0].sha256 is not None

    payload = json.loads((tmp_path / "ai" / "runs" / "run-failed" / "run.json").read_text())
    assert payload["model_config"]["provider"] == "deterministic"
    assert "analyzer_config" not in payload
    assert payload["findings"][0]["source_status"] == "FAILED"


@pytest.mark.unit
def test_missing_evidence_produces_insufficient_evidence_not_pass(tmp_path: Path) -> None:
    run = run_monitoring(
        _event(evidence_paths=("artifacts/missing.json",)),
        project_root=tmp_path,
        runs_root=tmp_path / "runs",
        run_id="run-missing",
        now=FIXED_NOW,
    )

    assert run.outcome is DiagnosisOutcome.INSUFFICIENT_EVIDENCE
    assert run.severity is Severity.UNKNOWN
    assert run.suspected_layer is SuspectedLayer.UNKNOWN
    assert run.findings[0].source_status is MonitorStatus.FAILED
    assert run.confidence == 0.0
    assert run.requires_human_approval is True


@pytest.mark.unit
def test_secret_like_evidence_is_rejected_without_packaging(tmp_path: Path) -> None:
    evidence = tmp_path / "failure.log"
    evidence.write_text("password: super-secret-value\nstatus=FAILED\n", encoding="utf-8")

    run = run_monitoring(
        _event(evidence_paths=("failure.log",)),
        project_root=tmp_path,
        runs_root=tmp_path / "runs",
        run_id="run-secret",
        now=FIXED_NOW,
    )

    assert run.outcome is DiagnosisOutcome.INSUFFICIENT_EVIDENCE
    assert run.evidence_references[0].state is EvidenceState.UNSAFE_SECRET
    assert not (tmp_path / "runs" / "run-secret" / "evidence").exists()
    assert run.evidence_paths == ()


@pytest.mark.unit
def test_secret_like_event_metadata_is_rejected_before_persistence() -> None:
    with pytest.raises(ValidationError, match="sensitive key name"):
        MonitorEvent(
            event_id="secret-event",
            agent=AgentKind.CI,
            event_type="ci.failure",
            status=MonitorStatus.FAILED,
            summary="Failure details are available.",
            metadata={"password": "super-secret-value"},
            trigger=MonitoringTrigger(
                type=TriggerType.CI_EVENT,
                source="unit-test",
            ),
        )


@pytest.mark.unit
def test_evidence_outside_project_root_is_rejected(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    outside = tmp_path / "outside.json"
    outside.write_text('{"status": "FAILED"}', encoding="utf-8")

    run = run_monitoring(
        _event(evidence_paths=(str(outside),)),
        project_root=project_root,
        runs_root=project_root / "runs",
        run_id="run-outside",
        now=FIXED_NOW,
    )

    assert run.outcome is DiagnosisOutcome.INSUFFICIENT_EVIDENCE
    assert run.evidence_references[0].state is EvidenceState.UNSAFE_PATH


@pytest.mark.unit
def test_pass_event_without_finding_keeps_no_anomaly(tmp_path: Path) -> None:
    evidence = tmp_path / "pass.json"
    evidence.write_text('{"status": "PASS", "p95_ms": 120}', encoding="utf-8")

    run = run_monitoring(
        _event(
            status=MonitorStatus.PASS,
            summary="Performance SLO passed.",
            evidence_paths=("pass.json",),
        ),
        project_root=tmp_path,
        runs_root=tmp_path / "runs",
        run_id="run-pass",
        now=FIXED_NOW,
    )

    assert run.outcome is DiagnosisOutcome.NO_ANOMALY
    assert run.findings == ()
    assert run.severity is Severity.NONE


@pytest.mark.unit
def test_failed_evidence_overrides_an_incorrect_pass_event(tmp_path: Path) -> None:
    evidence = tmp_path / "failed.json"
    evidence.write_text(
        '{"status": "FAILED", "rendered_frames": 0, "failed_check": "rendered_frames"}',
        encoding="utf-8",
    )

    run = run_monitoring(
        _event(
            status=MonitorStatus.PASS,
            summary="Event wrapper reported pass.",
            evidence_paths=("failed.json",),
        ),
        project_root=tmp_path,
        runs_root=tmp_path / "runs",
        run_id="run-wrapper-mismatch",
        now=FIXED_NOW,
    )

    assert run.outcome is DiagnosisOutcome.DIAGNOSED
    assert run.findings[0].source_status is MonitorStatus.FAILED
    assert run.findings[0].evidence_statuses == (MonitorStatus.FAILED,)


@pytest.mark.unit
def test_weekly_maintenance_scan_preserves_latest_partial_status(
    tmp_path: Path,
) -> None:
    reports = tmp_path / "reports" / "weekly"
    reports.mkdir(parents=True)
    (reports / "TEMPLATE.md").write_text("- 状态 / Status: **PASS**", encoding="utf-8")
    (reports / "WEEK-29.md").write_text(
        "# WEEK-29\n\n- 状态 / Status: **通过 / PASS**\n",
        encoding="utf-8",
    )
    (reports / "WEEK-30.md").write_text(
        "# WEEK-30\n\n- 状态 / Status: **部分完成 / PARTIAL - Android PASS**\n"
        "\n## 未完成\n\n- iOS: DEFERRED\n",
        encoding="utf-8",
    )

    event = build_weekly_maintenance_event(
        project_root=tmp_path,
        max_reports=4,
        now=FIXED_NOW,
    )

    assert event.status is MonitorStatus.PARTIAL
    assert "WEEK-30.md:PARTIAL" in str(event.metadata["unresolved_statuses"])
    assert event.evidence_paths == (
        "reports/weekly/WEEK-30.md",
        "reports/weekly/WEEK-29.md",
    )


@pytest.mark.unit
def test_weekly_run_does_not_promote_historical_body_failure_to_current_status(
    tmp_path: Path,
) -> None:
    reports = tmp_path / "reports" / "weekly"
    reports.mkdir(parents=True)
    (reports / "WEEK-30.md").write_text(
        "# WEEK-30\n\n"
        "- 状态 / Status: **部分完成 / PARTIAL - Android PASS**\n\n"
        "## Historical failures\n\n"
        "- One AVD rendering check was FAILED in an earlier attempt.\n",
        encoding="utf-8",
    )
    event = build_weekly_maintenance_event(
        project_root=tmp_path,
        max_reports=1,
        now=FIXED_NOW,
    )

    run = run_monitoring(
        event,
        project_root=tmp_path,
        runs_root=tmp_path / "runs",
        run_id="weekly-partial",
        now=FIXED_NOW,
    )

    assert run.findings[0].source_status is MonitorStatus.PARTIAL
    assert run.severity is Severity.MEDIUM


@pytest.mark.unit
def test_golden_task_suite_has_full_coverage_and_no_false_classification(
    project_root: Path,
    tmp_path: Path,
) -> None:
    task_set = load_golden_tasks(
        project_root / "ai" / "evals" / "golden_tasks" / "monitoring.yaml"
    )
    report = evaluate_golden_tasks(
        task_set=task_set,
        project_root=project_root,
        output_root=tmp_path / "eval-runs",
        now=FIXED_NOW,
    )

    assert report.task_count == 30
    assert report.passed_count == 30
    assert report.accuracy == 1.0
    assert report.evidence_reference_rate == 1.0
    assert report.false_positive_rate == 0.0
    assert report.false_negative_rate == 0.0
    assert report.token_usage == 0
    assert report.cost == 0.0
    assert report.human_modification_rate is None
    assert report.accepted_rate is None


@pytest.mark.unit
def test_agent_monitoring_workflow_is_scheduled_and_read_only(
    project_root: Path,
) -> None:
    payload = yaml.safe_load(
        (
            project_root
            / ".github"
            / "workflows"
            / "agent-monitoring.yml"
        ).read_text(encoding="utf-8")
    )

    assert "schedule" in payload[True]
    assert "workflow_dispatch" in payload[True]
    assert payload["permissions"] == {"contents": "read"}
    steps = payload["jobs"]["readonly-monitoring"]["steps"]
    assert any("--scan-weekly" in str(step.get("run", "")) for step in steps)
    assert any("evaluate_agent_monitoring.py" in str(step.get("run", "")) for step in steps)
