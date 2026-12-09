"""Scheduled weekly-report maintenance scans for unresolved statuses."""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from qa_core.agent_monitoring.models import (
    AgentKind,
    MonitorEvent,
    MonitoringTrigger,
    MonitorStatus,
    Severity,
    TriggerType,
)

_WEEK_REPORT_PATTERN = re.compile(r"^WEEK-(\d+)\.md$", re.IGNORECASE)
_STATUS_LINE_PATTERN = re.compile(
    r"^-\s*状态\s*/\s*Status\s*:\s*(.+)$",
    re.IGNORECASE | re.MULTILINE,
)
_STATUS_TOKEN_PATTERN = re.compile(
    r"\b(PASS|PARTIAL|FAILED|NOT[ _]RUN|BLOCKED|DEFERRED|INSUFFICIENT_EVIDENCE)\b",
    re.IGNORECASE,
)
_REPORT_STATUS_ORDER = {
    MonitorStatus.PASS: 0,
    MonitorStatus.NOT_RUN: 1,
    MonitorStatus.DEFERRED: 1,
    MonitorStatus.PARTIAL: 2,
    MonitorStatus.BLOCKED: 3,
    MonitorStatus.FAILED: 4,
    MonitorStatus.INSUFFICIENT_EVIDENCE: 5,
}


@dataclass(frozen=True)
class WeeklyReportScan:
    """The latest report statuses found by a bounded weekly scan."""

    paths: tuple[Path, ...]
    statuses: tuple[tuple[Path, MonitorStatus], ...]
    unresolved: tuple[tuple[Path, MonitorStatus], ...]

    @property
    def overall_status(self) -> MonitorStatus:
        """Return the highest-risk status across the scanned reports."""

        if not self.statuses:
            return MonitorStatus.INSUFFICIENT_EVIDENCE
        return max(
            (status for _, status in self.statuses),
            key=lambda status: _REPORT_STATUS_ORDER[status],
        )


def scan_weekly_reports(
    *,
    project_root: Path,
    reports_directory: str = "reports/weekly",
    max_reports: int = 4,
) -> WeeklyReportScan:
    """Read the newest weekly reports and extract only their header status lines."""

    if max_reports < 1 or max_reports > 12:
        raise ValueError("max_reports must be between 1 and 12")

    reports_root = (project_root / reports_directory).resolve()
    if not reports_root.is_relative_to(project_root.resolve()):
        raise ValueError("reports_directory must stay inside the repository root")
    if not reports_root.is_dir():
        raise FileNotFoundError(f"weekly report directory not found: {reports_root}")

    report_paths = sorted(
        (
            path
            for path in reports_root.iterdir()
            if path.is_file() and _WEEK_REPORT_PATTERN.fullmatch(path.name)
        ),
        key=_report_number,
        reverse=True,
    )[:max_reports]

    statuses: list[tuple[Path, MonitorStatus]] = []
    for path in report_paths:
        text = path.read_text(encoding="utf-8")
        match = _STATUS_LINE_PATTERN.search(text)
        if match is None:
            continue
        status_match = _STATUS_TOKEN_PATTERN.search(match.group(1))
        if status_match is None:
            continue
        statuses.append((path, _normalize_status(status_match.group(1))))

    unresolved = tuple(
        (path, status)
        for path, status in statuses
        if status is not MonitorStatus.PASS
    )
    return WeeklyReportScan(
        paths=tuple(report_paths),
        statuses=tuple(statuses),
        unresolved=unresolved,
    )


def build_weekly_maintenance_event(
    *,
    project_root: Path,
    reports_directory: str = "reports/weekly",
    max_reports: int = 4,
    trigger_source: str = "scheduled-weekly-maintenance",
    now: datetime | None = None,
) -> MonitorEvent:
    """Build a bounded maintenance event from current weekly report headers."""

    scan = scan_weekly_reports(
        project_root=project_root,
        reports_directory=reports_directory,
        max_reports=max_reports,
    )
    observed_at = now or datetime.now(UTC)
    status = scan.overall_status
    unresolved_text = ", ".join(
        f"{path.name}:{report_status.value}" for path, report_status in scan.unresolved
    )
    if not scan.statuses:
        status = MonitorStatus.INSUFFICIENT_EVIDENCE
        summary = "Weekly monitoring found no parseable status line in the selected reports."
    elif unresolved_text:
        summary = f"Weekly monitoring found unresolved report statuses: {unresolved_text}."
    else:
        summary = "Weekly monitoring found no unresolved report statuses in the selected reports."

    return MonitorEvent(
        event_id=f"weekly-maintenance-{observed_at:%Y%m%dT%H%M%SZ}",
        agent=AgentKind.WEEKLY_MAINTENANCE,
        event_type="weekly.unresolved_status",
        status=status,
        summary=summary,
        evidence_paths=tuple(
            path.relative_to(project_root.resolve()).as_posix() for path in scan.paths
        ),
        metadata={
            "reports_directory": reports_directory,
            "scanned_reports": ",".join(path.name for path in scan.paths),
            "unresolved_statuses": unresolved_text,
            "severity_hint": Severity.MEDIUM.value if unresolved_text else Severity.NONE.value,
        },
        trigger=MonitoringTrigger(
            type=TriggerType.SCHEDULE,
            source=trigger_source,
            reference=f"last-{max_reports}-weekly-reports",
        ),
        observed_at=observed_at,
    )


def _normalize_status(raw: str) -> MonitorStatus:
    return MonitorStatus(raw.upper().replace(" ", "_"))


def _report_number(path: Path) -> int:
    match = _WEEK_REPORT_PATTERN.fullmatch(path.name)
    if match is None:
        return 0
    return int(match.group(1))
