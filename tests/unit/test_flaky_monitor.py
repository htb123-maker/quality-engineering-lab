"""Cross-run flaky monitoring keeps insufficient evidence distinct from pass."""

from __future__ import annotations

from qa_core.reporting import (
    JUnitTestCaseResult,
    TestCaseOutcome,
    TrendHistory,
    build_trend_point,
)

from ai.agents.flaky_monitor import build_flaky_finding


def _case(node_id: str, outcome: TestCaseOutcome) -> JUnitTestCaseResult:
    return JUnitTestCaseResult(
        node_id=node_id,
        outcome=outcome,
        duration_seconds=0.1,
    )


def test_first_observation_is_insufficient_evidence() -> None:
    finding = build_flaky_finding(
        (_case("tests.example::test_a", "PASS"),),
        TrendHistory(),
    )

    assert finding["outcome"] == "INSUFFICIENT_EVIDENCE"
    assert finding["requires_human_approval"] is True


def test_cross_run_pass_and_fail_becomes_flaky_candidate() -> None:
    previous = build_trend_point(
        run_id="1",
        commit="a",
        checks=(),
        test_cases=(_case("tests.example::test_a", "PASS"),),
    )
    finding = build_flaky_finding(
        (_case("tests.example::test_a", "FAILED"),),
        TrendHistory(points=(previous,)),
    )

    assert finding["outcome"] == "FAILED"
    assert finding["details"]["candidates"] == ["tests.example::test_a"]
    assert finding["details"]["flaky_rate"] == 1.0


def test_stable_observations_pass_without_quarantine_action() -> None:
    previous = build_trend_point(
        run_id="1",
        commit="a",
        checks=(),
        test_cases=(_case("tests.example::test_a", "PASS"),),
    )
    finding = build_flaky_finding(
        (_case("tests.example::test_a", "PASS"),),
        TrendHistory(points=(previous,)),
    )

    assert finding["outcome"] == "PASS"
    assert finding["proposed_actions"] == []
    assert finding["details"]["flaky_rate"] == 0.0
