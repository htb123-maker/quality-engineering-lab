"""Read-only flaky-test detection across persisted JUnit test-case outcomes."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from qa_core.reporting import JUnitTestCaseResult, TrendHistory


def build_flaky_finding(
    current_cases: tuple[JUnitTestCaseResult, ...],
    history: TrendHistory,
    *,
    threshold: float = 0.02,
) -> dict[str, Any]:
    """Compare pass/fail observations and propose bounded quarantine review."""

    observations: dict[str, list[str]] = defaultdict(list)
    evidence: list[str] = []
    for point in history.points:
        evidence.append(f"history run {point.run_id}")
        for case in point.test_cases:
            if case.outcome in {"PASS", "FAILED"}:
                observations[case.node_id].append(case.outcome)
    for case in current_cases:
        if case.outcome in {"PASS", "FAILED"}:
            observations[case.node_id].append(case.outcome)

    comparable = {
        node_id: outcomes
        for node_id, outcomes in observations.items()
        if "PASS" in outcomes and "FAILED" in outcomes
    }
    observed_count = sum(
        "PASS" in outcomes or "FAILED" in outcomes
        for outcomes in observations.values()
    )
    if not history.points or observed_count == 0:
        return {
            "id": "flaky-monitor",
            "outcome": "INSUFFICIENT_EVIDENCE",
            "suspected_layer": "quality-history",
            "confidence": 0.0,
            "evidence_paths": evidence,
            "proposed_actions": [
                "Keep the current verdicts and collect a second test-case history point.",
            ],
            "requires_human_approval": True,
            "reason": "No comparable cross-run test outcomes are available.",
            "details": {
                "comparable_candidates": 0,
                "observed_tests": observed_count,
                "flaky_rate": None,
                "threshold": threshold,
            },
        }

    flaky_rate = len(comparable) / observed_count
    candidates = sorted(comparable)
    outcome = "FAILED" if flaky_rate >= threshold else "PASS"
    actions = (
        [
            "Review the candidate evidence and reproduce on the same environment.",
            "Require a bounded expiry, owner, and evidence before quarantining.",
        ]
        if candidates
        else []
    )
    return {
        "id": "flaky-monitor",
        "outcome": outcome,
        "suspected_layer": "test-stability",
        "confidence": 0.9 if candidates else 0.8,
        "evidence_paths": evidence,
        "proposed_actions": actions,
        "requires_human_approval": bool(candidates),
        "reason": (
            f"Found {len(candidates)} pass/fail candidates across "
            f"{observed_count} observed tests."
        ),
        "details": {
            "comparable_candidates": len(candidates),
            "candidates": candidates,
            "observed_tests": observed_count,
            "flaky_rate": round(flaky_rate, 6),
            "threshold": threshold,
        },
    }
