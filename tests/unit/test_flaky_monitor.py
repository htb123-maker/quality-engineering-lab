"""Cross-run flaky monitoring keeps insufficient evidence distinct from pass."""

from __future__ import annotations

from qa_core.reporting import (
    JUnitTestCaseResult,
    RerunObservation,
    TestCaseOutcome,
    TrendHistory,
    build_trend_point,
)

from ai.agents.flaky_monitor import build_flaky_finding


def _case(
    node_id: str,
    outcome: TestCaseOutcome,
    *,
    history_id: str | None = None,
    signature: str | None = None,
) -> JUnitTestCaseResult:
    return JUnitTestCaseResult(
        node_id=node_id,
        outcome=outcome,
        duration_seconds=0.1,
        source="allure" if history_id else "junit",
        history_id=history_id,
        failure_signature=signature,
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


def test_current_rerun_event_is_flaky_without_prior_history() -> None:
    finding = build_flaky_finding(
        (
            _case(
                "tests.example::test_retry",
                "PASS",
                history_id="history-retry",
                signature="AssertionError: retry",
            ),
        ),
        TrendHistory(),
        current_reruns=(
            RerunObservation(
                node_id="tests.example::test_retry",
                phase="call",
                rerun_index=1,
                failure_signature="AssertionError: retry",
                run_id="42",
            ),
        ),
    )

    assert finding["outcome"] == "FAILED"
    assert finding["details"]["candidates"] == ["tests.example::test_retry"]
    assert finding["details"]["candidate_details"][0]["rerun_attempts"] == 1
    assert finding["details"]["failure_clusters"][0]["node_ids"] == [
        "tests.example::test_retry"
    ]


def test_failure_signature_clusters_multiple_tests() -> None:
    previous = build_trend_point(
        run_id="1",
        commit="a",
        checks=(),
        test_cases=(
            _case(
                "tests.example::test_a",
                "FAILED",
                history_id="history-a",
                signature="ConnectionError: upstream reset",
            ),
            _case(
                "tests.example::test_b",
                "FAILED",
                history_id="history-b",
                signature="ConnectionError: upstream reset",
            ),
        ),
    )
    finding = build_flaky_finding(
        (),
        TrendHistory(points=(previous,)),
    )

    cluster = finding["details"]["failure_clusters"][0]
    assert cluster["node_ids"] == [
        "tests.example::test_a",
        "tests.example::test_b",
    ]
    assert cluster["cluster_id"].startswith("CLS-")


def test_skipped_signature_does_not_create_failure_cluster() -> None:
    previous = build_trend_point(
        run_id="1",
        commit="a",
        checks=(),
        test_cases=(
            _case(
                "tests.example::test_skipped",
                "SKIPPED",
                history_id="history-skipped",
                signature="environment unavailable",
            ),
        ),
    )

    finding = build_flaky_finding(
        (),
        TrendHistory(points=(previous,)),
    )

    assert finding["details"]["failure_clusters"] == []
