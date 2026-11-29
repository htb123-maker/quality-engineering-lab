"""Defect lifecycle metric calculations from read-only tracker facts."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from qa_core.reporting.defect_metrics import (
    DefectTrackingConfig,
    TrackedDefect,
    build_report,
    calculate_metrics,
    normalize_issue,
)


def _config() -> DefectTrackingConfig:
    return DefectTrackingConfig(
        repository="owner/repo",
        issues=(
            TrackedDefect(
                number=16,
                production_escape=False,
                triage_outcome="confirmed",
                linked_tests=("tests/api/test_example.py::test_example",),
                linked_runs=(
                    "https://github.com/owner/repo/actions/runs/44864154116",
                ),
                linked_commits=("4ba27ee",),
                approval_phrase="explicitly approved closing",
            ),
        ),
    )


def _issue_payload() -> dict[str, object]:
    return {
        "number": 16,
        "title": "JSON error contract",
        "state": "closed",
        "html_url": "https://github.com/owner/repo/issues/16",
        "created_at": "2026-11-20T13:32:50Z",
        "closed_at": "2026-11-21T04:21:00Z",
        "labels": [{"name": "bug"}],
    }


def _timeline() -> list[dict[str, object]]:
    return [
        {
            "event": "commented",
            "created_at": "2026-11-21T04:20:54Z",
            "body": "The owner explicitly approved closing this issue.",
        },
        {
            "event": "closed",
            "created_at": "2026-11-21T04:21:00Z",
        },
    ]


def test_real_issue_shape_produces_link_mttr_and_approval_metrics() -> None:
    tracked = _config().issues[0]
    issue = normalize_issue(_issue_payload(), _timeline(), tracked)

    metrics = calculate_metrics([issue])

    assert metrics.total_issues == 1
    assert metrics.closed_issues == 1
    assert metrics.mttr_hours == pytest.approx(14.8028, abs=0.001)
    assert metrics.reopen_rate == 0.0
    assert metrics.duplicate_rate == 0.0
    assert metrics.leakage_rate == 0.0
    assert metrics.link_completeness == 1.0
    assert metrics.manual_approval_rate == 1.0
    assert metrics.triage_precision == 1.0


def test_reopened_duplicate_and_missing_link_are_preserved() -> None:
    config = _config()
    tracked = config.issues[0]
    issue = normalize_issue(_issue_payload(), _timeline(), tracked)
    reopened = issue.model_copy(
        update={
            "reopened_events": 1,
            "triage_outcome": "duplicate",
            "duplicate_of": 7,
            "link_complete": False,
            "production_escape": True,
        }
    )

    metrics = calculate_metrics([reopened])

    assert metrics.reopen_rate == 1.0
    assert metrics.duplicate_rate == 1.0
    assert metrics.leakage_rate == 1.0
    assert metrics.link_completeness == 0.0


def test_missing_configured_issue_keeps_report_incomplete() -> None:
    report = build_report(
        _config(),
        [],
        generated_at=datetime(2026, 11, 29, tzinfo=UTC),
    )

    assert report["status"] == "INSUFFICIENT_EVIDENCE"
    assert report["missing_issue_numbers"] == [16]
    assert report["metrics"]["automatic_writes"] == 0
