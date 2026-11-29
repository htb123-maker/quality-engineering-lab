"""Read-only weekly maintenance scan for reports, trends, and open risks."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from qa_core.reporting import load_history

WEEK_FILE = re.compile(r"^WEEK-(\d+)\.md$")
STATUS_LINE = re.compile(
    r"^-\s+(?:状态|完成状态)\s*/\s*(?:Status|Completion Status):\s*(.+)$",
    re.MULTILINE,
)
UNRESOLVED_TOKENS = (
    "PARTIAL",
    "FAILED",
    "BLOCKED",
    "NOT RUN",
    "DEFERRED",
    "PLANNED ONLY",
    "尚未完成",
)


def parse_weekly_reports(root: Path) -> tuple[list[dict[str, Any]], list[int]]:
    """Parse weekly status while preserving unresolved evidence verbatim."""

    reports: list[dict[str, Any]] = []
    observed_weeks: set[int] = set()
    for path in sorted(root.glob("WEEK-*.md")):
        match = WEEK_FILE.match(path.name)
        if match is None:
            continue
        week = int(match.group(1))
        observed_weeks.add(week)
        text = path.read_text(encoding="utf-8")
        status_match = STATUS_LINE.search(text)
        status = status_match.group(1).strip() if status_match else "STATUS MISSING"
        unresolved = any(token in status.upper() for token in UNRESOLVED_TOKENS)
        reports.append(
            {
                "week": week,
                "path": str(path),
                "status": status,
                "unresolved": unresolved,
            }
        )
    latest = max(observed_weeks, default=0)
    missing = [week for week in range(1, latest + 1) if week not in observed_weeks]
    return reports, missing


def build_weekly_report(
    reports_root: Path,
    *,
    history_path: Path | None = None,
) -> dict[str, Any]:
    """Build one deterministic maintenance report without changing documents."""

    reports, missing = parse_weekly_reports(reports_root)
    unresolved = [report for report in reports if report["unresolved"]]
    findings: list[dict[str, Any]] = []
    if missing:
        findings.append(
            {
                "code": "missing-weekly-reports",
                "severity": "medium",
                "evidence": ", ".join(f"WEEK-{week:02d}" for week in missing),
                "proposed_action": (
                    "Add historical weekly evidence or explicitly document the "
                    "coverage boundary."
                ),
                "requires_human_approval": True,
            }
        )
    for report in unresolved:
        findings.append(
            {
                "code": "unresolved-weekly-status",
                "severity": "medium",
                "evidence": report["path"],
                "status": report["status"],
                "proposed_action": (
                    "Keep the unresolved status and assign an evidence-backed next action."
                ),
                "requires_human_approval": True,
            }
        )

    if history_path is not None and history_path.is_file():
        history = load_history(history_path)
        if history.points:
            latest = history.points[-1]
            if latest.overall != "PASS":
                findings.append(
                    {
                        "code": "quality-trend-not-pass",
                        "severity": "high",
                        "evidence": (
                            f"run {latest.run_id}, commit {latest.commit}, "
                            f"overall {latest.overall}"
                        ),
                        "proposed_action": "Inspect the failed required checks before release.",
                        "requires_human_approval": True,
                    }
                )

    outcome = "PARTIAL" if findings else "PASS"
    return {
        "schema_version": 1,
        "outcome": outcome,
        "reports_scanned": len(reports),
        "missing_week_numbers": missing,
        "unresolved_week_numbers": [
            report["week"] for report in unresolved
        ],
        "findings": findings,
        "automatic_writes": 0,
        "requires_human_approval": bool(findings),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reports-root",
        type=Path,
        default=Path("reports/weekly"),
    )
    parser.add_argument("--history", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = build_weekly_report(
        args.reports_root,
        history_path=args.history,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"weekly-maintenance outcome={report['outcome']} "
        f"reports={report['reports_scanned']} findings={len(report['findings'])}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
