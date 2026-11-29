"""Weekly maintenance agent preserves missing and unresolved evidence."""

from __future__ import annotations

from pathlib import Path

from ai.agents.weekly_maintenance import build_weekly_report, parse_weekly_reports


def _write_report(root: Path, week: int, status: str) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / f"WEEK-{week:02d}.md").write_text(
        (
            f"# WEEK-{week:02d}\n\n"
            f"- 状态 / Status: **{status}**\n"
        ),
        encoding="utf-8",
    )


def test_parser_preserves_missing_and_unresolved_weeks(tmp_path: Path) -> None:
    reports = tmp_path / "weekly"
    _write_report(reports, 1, "通过 / PASS")
    _write_report(reports, 3, "部分完成 / PARTIAL")

    parsed, missing = parse_weekly_reports(reports)

    assert [report["week"] for report in parsed] == [1, 3]
    assert parsed[1]["unresolved"] is True
    assert missing == [2]


def test_weekly_report_is_advisory_and_never_writes_documents(tmp_path: Path) -> None:
    reports = tmp_path / "weekly"
    _write_report(reports, 1, "通过 / PASS")
    _write_report(reports, 3, "部分完成 / PARTIAL")

    report = build_weekly_report(reports)

    assert report["outcome"] == "PARTIAL"
    assert "status" not in report
    assert report["automatic_writes"] == 0
    assert report["missing_week_numbers"] == [2]
    assert report["unresolved_week_numbers"] == [3]
    assert report["requires_human_approval"] is True
