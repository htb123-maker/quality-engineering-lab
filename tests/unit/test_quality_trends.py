"""Week 31 quality trend and governance contracts."""

from datetime import date, timedelta
from pathlib import Path

import pytest
import yaml
from qa_core.reporting import (
    REQUIRED_PIPELINE_CHECKS,
    JUnitCounts,
    TrendHistory,
    append_history,
    build_trend_point,
    discover_checks,
    discover_rerun_events,
    discover_test_cases,
    load_quality_governance,
    missing_required_checks,
    parse_junit,
    render_trend_html,
    with_required_check_placeholders,
)


def test_parse_junit_aggregates_nested_suites(tmp_path: Path) -> None:
    path = tmp_path / "junit.xml"
    path.write_text(
        """
<testsuites>
  <testsuite tests="2" failures="1" errors="0" skipped="0" time="1.2"/>
  <testsuite tests="3" failures="0" errors="1" skipped="1" time="2.3"/>
</testsuites>
""",
        encoding="utf-8",
    )

    counts = parse_junit(path)

    assert counts == JUnitCounts(
        tests=5,
        failures=1,
        errors=1,
        skipped=1,
        duration_seconds=3.5,
    )


def test_discover_checks_reads_junit_and_status_json(tmp_path: Path) -> None:
    (tmp_path / "android").mkdir()
    (tmp_path / "android" / "android-junit.xml").write_text(
        '<testsuite tests="2" failures="0" errors="0" skipped="0" time="0.2"/>',
        encoding="utf-8",
    )
    (tmp_path / "ios").mkdir()
    (tmp_path / "ios" / "weak-network.json").write_text(
        '{"status":"PASS"}',
        encoding="utf-8",
    )
    (tmp_path / "performance").mkdir()
    (tmp_path / "performance" / "result.json").write_text(
        '{"slo_passed":true}',
        encoding="utf-8",
    )
    (tmp_path / "performance" / "warmup").mkdir()
    (tmp_path / "performance" / "warmup" / "result.json").write_text(
        '{"slo_passed":true}',
        encoding="utf-8",
    )

    checks = discover_checks(tmp_path)

    assert [check.outcome for check in checks] == ["PASS", "PASS", "PASS"]
    assert checks[-1].name == "json:performance/result"
    assert [check.name for check in checks].count("json:performance/result") == 1


def test_performance_slo_failure_is_failed(tmp_path: Path) -> None:
    path = tmp_path / "performance" / "result.json"
    path.parent.mkdir()
    path.write_text('{"slo_passed":false}', encoding="utf-8")

    checks = discover_checks(tmp_path)

    assert [(check.name, check.outcome) for check in checks] == [
        ("json:performance/result", "FAILED")
    ]


def test_discover_test_cases_preserves_individual_outcomes(tmp_path: Path) -> None:
    path = tmp_path / "quality-junit.xml"
    path.write_text(
        """
<testsuite tests="2" failures="1" errors="0" skipped="0" time="0.4">
  <testcase classname="tests.example" name="test_pass" time="0.1"/>
  <testcase classname="tests.example" name="test_fail" time="0.3">
    <failure message="boom"/>
  </testcase>
</testsuite>
""",
        encoding="utf-8",
    )

    cases = discover_test_cases(tmp_path)

    assert [(case.node_id, case.outcome) for case in cases] == [
        ("tests.example::test_pass", "PASS"),
        ("tests.example::test_fail", "FAILED"),
    ]


def test_discover_test_cases_merges_allure_metadata_and_reruns(
    tmp_path: Path,
) -> None:
    (tmp_path / "quality-junit.xml").write_text(
        """
<testsuite tests="1" failures="0" errors="0" skipped="0" time="0.1">
  <testcase classname="tests.example" name="test_retry" time="0.1"/>
</testsuite>
""",
        encoding="utf-8",
    )
    allure = tmp_path / "allure" / "case-result.json"
    allure.parent.mkdir()
    allure.write_text(
        """
{
  "name": "test_retry",
  "fullName": "tests.example#test_retry",
  "status": "passed",
  "historyId": "history-1",
  "start": 1000,
  "stop": 1500,
  "statusDetails": {"message": ""},
  "labels": []
}
""",
        encoding="utf-8",
    )
    reruns = tmp_path / "reruns" / "quality" / "reruns.jsonl"
    reruns.parent.mkdir(parents=True)
    reruns.write_text(
        (
            '{"node_id":"tests.example::test_retry","phase":"call",'
            '"rerun_index":1,"failure_signature":"AssertionError: retry",'
            '"run_id":"42"}\n'
        ),
        encoding="utf-8",
    )

    cases = discover_test_cases(tmp_path)
    events = discover_rerun_events(tmp_path)

    assert cases[0].node_id == "tests.example::test_retry"
    assert cases[0].source == "merged"
    assert cases[0].history_id == "history-1"
    assert cases[0].duration_seconds == 0.5
    assert len(events) == 1
    assert events[0].rerun_index == 1


def test_skipped_allure_details_are_not_failure_signatures(
    tmp_path: Path,
) -> None:
    allure = tmp_path / "skipped-result.json"
    allure.write_text(
        """
{
  "name": "test_skipped",
  "fullName": "tests.example#test_skipped",
  "status": "skipped",
  "historyId": "history-skipped",
  "statusDetails": {"message": "environment is unavailable"},
  "labels": []
}
""",
        encoding="utf-8",
    )

    cases = discover_test_cases(tmp_path)

    assert cases[0].outcome == "SKIPPED"
    assert cases[0].failure_signature is None


def test_append_history_replaces_same_run_and_is_bounded() -> None:
    first = build_trend_point(run_id="1", commit="a", checks=())
    second = build_trend_point(run_id="2", commit="b", checks=())
    replacement = build_trend_point(run_id="1", commit="c", checks=())

    history = append_history(TrendHistory(points=(first, second)), replacement)
    bounded = append_history(history, replacement, max_points=1)

    assert [point.run_id for point in history.points] == ["2", "1"]
    assert history.points[-1].commit == "c"
    assert len(bounded.points) == 1
    assert "Quality Trend" in render_trend_html(history)


def test_required_pipeline_checks_turn_missing_evidence_into_not_run() -> None:
    observed = build_trend_point(run_id="1", commit="a", checks=()).checks

    missing = missing_required_checks(observed, REQUIRED_PIPELINE_CHECKS)
    completed = with_required_check_placeholders(
        observed,
        REQUIRED_PIPELINE_CHECKS,
    )

    assert len(missing) == len(REQUIRED_PIPELINE_CHECKS)
    assert {check.outcome for check in completed} == {"NOT RUN"}
    assert {check.name for check in completed} == set(REQUIRED_PIPELINE_CHECKS)


def test_governance_rejects_expired_quarantine(tmp_path: Path) -> None:
    path = tmp_path / "governance.yaml"
    path.write_text(
        yaml.safe_dump(
            {
                "version": 1,
                "owners": {
                    "quality": "quality",
                    "api": "api",
                    "android": "android",
                    "ios": "ios",
                    "performance": "performance",
                    "infrastructure": "infra",
                },
                "quarantine": [
                    {
                        "node_id": "tests/ios/test_example.py::test_flaky",
                        "owner": "ios",
                        "reason": "provider instability",
                        "expires_on": (date.today() - timedelta(days=1)).isoformat(),
                        "evidence": "run-1",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="expired quarantine"):
        load_quality_governance(path, today=date.today())
