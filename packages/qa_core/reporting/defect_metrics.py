"""Read-only defect lifecycle evidence and quality metrics."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import httpx
import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl

DefectTriageOutcome = Literal["confirmed", "duplicate", "rejected", "deferred"]


class TrackedDefect(BaseModel):
    """Repository-owned metadata used to interpret read-only tracker facts."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    number: int = Field(gt=0)
    production_escape: bool
    triage_outcome: DefectTriageOutcome
    duplicate_of: int | None = Field(default=None, gt=0)
    linked_tests: tuple[str, ...] = ()
    linked_runs: tuple[HttpUrl, ...] = ()
    linked_commits: tuple[str, ...] = ()
    approval_phrase: str = Field(min_length=1)


class DefectTrackingConfig(BaseModel):
    """One GitHub repository and the approved defect evidence baseline."""

    model_config = ConfigDict(frozen=True, str_strip_whitespace=True)

    version: Literal[1] = 1
    repository: str = Field(pattern=r"^[^/]+/[^/]+$")
    issues: tuple[TrackedDefect, ...] = Field(min_length=1)


class DefectIssueFacts(BaseModel):
    """Facts extracted from one issue and its timeline."""

    model_config = ConfigDict(frozen=True)

    number: int = Field(gt=0)
    title: str
    state: Literal["OPEN", "CLOSED"]
    url: str
    created_at: datetime
    closed_at: datetime | None
    labels: tuple[str, ...]
    reopened_events: int = Field(ge=0)
    approved_close: bool
    triage_outcome: DefectTriageOutcome
    production_escape: bool
    duplicate_of: int | None
    link_complete: bool


class DefectMetrics(BaseModel):
    """Balanced defect-flow measurements over the configured issue set."""

    model_config = ConfigDict(frozen=True)

    total_issues: int = Field(ge=0)
    closed_issues: int = Field(ge=0)
    open_issues: int = Field(ge=0)
    mttr_hours: float | None = Field(default=None, ge=0.0)
    reopen_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    duplicate_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    leakage_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    link_completeness: float | None = Field(default=None, ge=0.0, le=1.0)
    manual_approval_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    triage_precision: float | None = Field(default=None, ge=0.0, le=1.0)
    automatic_writes: Literal[0] = 0


def load_defect_tracking(path: Path) -> DefectTrackingConfig:
    """Load and validate the committed tracker configuration."""

    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    return DefectTrackingConfig.model_validate(payload)


def _timestamp(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def normalize_issue(
    payload: dict[str, Any],
    timeline: list[dict[str, Any]],
    tracked: TrackedDefect,
) -> DefectIssueFacts:
    """Extract stable, non-secret facts from GitHub issue API responses."""

    label_names = tuple(
        str(label["name"])
        for label in payload.get("labels", [])
        if isinstance(label, dict) and label.get("name")
    )
    reopened_events = sum(
        1 for event in timeline if event.get("event") == "reopened"
    )
    closed_at = _timestamp(payload.get("closed_at"))
    approval = False
    for event in timeline:
        if event.get("event") == "closed":
            break
        body = event.get("body")
        if (
            event.get("event") == "commented"
            and isinstance(body, str)
            and tracked.approval_phrase.casefold() in body.casefold()
            and event.get("created_at")
        ):
            approval = True

    link_complete = bool(
        tracked.linked_tests
        and tracked.linked_runs
        and tracked.linked_commits
    )
    return DefectIssueFacts(
        number=int(payload["number"]),
        title=str(payload["title"]),
        state=str(payload["state"]).upper(),
        url=str(payload["html_url"]),
        created_at=_required_timestamp(payload.get("created_at"), "created_at"),
        closed_at=closed_at,
        labels=label_names,
        reopened_events=reopened_events,
        approved_close=approval,
        triage_outcome=tracked.triage_outcome,
        production_escape=tracked.production_escape,
        duplicate_of=tracked.duplicate_of,
        link_complete=link_complete,
    )


def _required_timestamp(value: object, field: str) -> datetime:
    timestamp = _timestamp(value)
    if timestamp is None:
        raise ValueError(f"defect evidence is missing {field}")
    return timestamp


def calculate_metrics(facts: list[DefectIssueFacts]) -> DefectMetrics:
    """Calculate bounded metrics while preserving insufficient-data states."""

    closed = [issue for issue in facts if issue.state == "CLOSED"]
    closed_with_times = [
        issue
        for issue in closed
        if issue.closed_at is not None and issue.closed_at >= issue.created_at
    ]
    mttr = (
        round(
            sum(
                (issue.closed_at - issue.created_at).total_seconds()
                for issue in closed_with_times
                if issue.closed_at is not None
            )
            / len(closed_with_times)
            / 3600,
            3,
        )
        if closed_with_times
        else None
    )
    total = len(facts)
    return DefectMetrics(
        total_issues=total,
        closed_issues=len(closed),
        open_issues=total - len(closed),
        mttr_hours=mttr,
        reopen_rate=(
            sum(issue.reopened_events > 0 for issue in closed) / len(closed)
            if closed
            else None
        ),
        duplicate_rate=(
            sum(
                issue.duplicate_of is not None
                or issue.triage_outcome == "duplicate"
                for issue in facts
            )
            / total
            if total
            else None
        ),
        leakage_rate=(
            sum(issue.production_escape for issue in facts) / total
            if total
            else None
        ),
        link_completeness=(
            sum(issue.link_complete for issue in facts) / total if total else None
        ),
        manual_approval_rate=(
            sum(issue.approved_close for issue in closed) / len(closed)
            if closed
            else None
        ),
        triage_precision=(
            sum(issue.triage_outcome == "confirmed" for issue in facts) / total
            if total
            else None
        ),
    )


def fetch_issue_evidence(
    config: DefectTrackingConfig,
    *,
    token: str,
    evidence_dir: Path,
    client: httpx.Client | None = None,
) -> list[DefectIssueFacts]:
    """Read Issues and timelines, persisting only the source evidence files."""

    evidence_dir.mkdir(parents=True, exist_ok=True)
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    owns_client = client is None
    active_client = client or httpx.Client(
        base_url="https://api.github.com",
        headers=headers,
        timeout=20.0,
    )
    facts: list[DefectIssueFacts] = []
    try:
        for tracked in config.issues:
            issue_path = f"/repos/{config.repository}/issues/{tracked.number}"
            timeline_path = f"{issue_path}/timeline"
            issue_response = active_client.get(issue_path)
            issue_response.raise_for_status()
            timeline_response = active_client.get(timeline_path)
            timeline_response.raise_for_status()
            issue_payload = issue_response.json()
            timeline_payload = timeline_response.json()
            if not isinstance(issue_payload, dict) or not isinstance(
                timeline_payload,
                list,
            ):
                raise ValueError("GitHub defect evidence has an unexpected shape")
            _write_json(evidence_dir / f"issue-{tracked.number}.json", issue_payload)
            _write_json(
                evidence_dir / f"issue-{tracked.number}-timeline.json",
                timeline_payload,
            )
            facts.append(normalize_issue(issue_payload, timeline_payload, tracked))
    finally:
        if owns_client:
            active_client.close()
    return facts


def _write_json(path: Path, payload: object) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def build_report(
    config: DefectTrackingConfig,
    facts: list[DefectIssueFacts],
    *,
    generated_at: datetime | None = None,
) -> dict[str, Any]:
    """Build a machine-readable report without mutating the tracker."""

    expected = {issue.number for issue in config.issues}
    observed = {issue.number for issue in facts}
    missing = sorted(expected - observed)
    metrics = calculate_metrics(facts)
    status = "PASS" if not missing and metrics.mttr_hours is not None else (
        "INSUFFICIENT_EVIDENCE"
    )
    return {
        "schema_version": 1,
        "status": status,
        "repository": config.repository,
        "generated_at": (generated_at or datetime.now(UTC)).isoformat(),
        "missing_issue_numbers": missing,
        "metrics": metrics.model_dump(mode="json"),
        "issues": [issue.model_dump(mode="json") for issue in facts],
    }
