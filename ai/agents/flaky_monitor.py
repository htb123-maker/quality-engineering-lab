"""Read-only flaky-test detection across persisted JUnit test-case outcomes."""

from __future__ import annotations

import hashlib
from collections import defaultdict
from typing import Any

from qa_core.reporting import JUnitTestCaseResult, RerunObservation, TrendHistory


def build_flaky_finding(
    current_cases: tuple[JUnitTestCaseResult, ...],
    history: TrendHistory,
    *,
    current_reruns: tuple[RerunObservation, ...] = (),
    threshold: float = 0.02,
) -> dict[str, Any]:
    """Compare pass/fail observations and propose bounded quarantine review."""

    observations: dict[str, list[str]] = defaultdict(list)
    metadata: dict[str, dict[str, str | None]] = {}
    evidence: list[str] = []
    rerun_events = list(current_reruns)
    if current_reruns:
        evidence.append(f"{len(current_reruns)} current rerun evidence event(s)")
    for point in history.points:
        evidence.append(f"history run {point.run_id}")
        for case in point.test_cases:
            if case.outcome in {"PASS", "FAILED"}:
                observations[case.node_id].append(case.outcome)
                metadata[case.node_id] = _case_metadata(case)
        rerun_events.extend(point.rerun_events)
    for case in current_cases:
        if case.outcome in {"PASS", "FAILED"}:
            observations[case.node_id].append(case.outcome)
            metadata[case.node_id] = _case_metadata(case)

    comparable = {
        node_id: outcomes
        for node_id, outcomes in observations.items()
        if "PASS" in outcomes and "FAILED" in outcomes
    }
    rerun_by_node: dict[str, list[RerunObservation]] = defaultdict(list)
    for event in rerun_events:
        rerun_by_node[event.node_id].append(event)
    for node_id in rerun_by_node:
        comparable.setdefault(node_id, observations.get(node_id, []))
    observed_count = sum(
        "PASS" in outcomes or "FAILED" in outcomes
        for outcomes in observations.values()
    )
    observed_count = max(observed_count, len(rerun_by_node))
    clusters = _failure_clusters(
        current_cases,
        history,
        current_reruns=current_reruns,
    )
    if (not history.points and not rerun_events) or observed_count == 0:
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
                "rerun_events": len(rerun_events),
                "failure_clusters": clusters,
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
            f"Found {len(candidates)} flaky candidates across "
            f"{observed_count} observed tests."
        ),
        "details": {
            "comparable_candidates": len(candidates),
            "candidates": candidates,
            "candidate_details": [
                {
                    "node_id": node_id,
                    "outcomes": observations.get(node_id, []),
                    "history_id": metadata.get(node_id, {}).get("history_id"),
                    "sources": _candidate_sources(
                        node_id,
                        metadata,
                        rerun_by_node,
                    ),
                    "rerun_attempts": len(rerun_by_node.get(node_id, [])),
                }
                for node_id in candidates
            ],
            "observed_tests": observed_count,
            "flaky_rate": round(flaky_rate, 6),
            "threshold": threshold,
            "rerun_events": len(rerun_events),
            "failure_clusters": clusters,
        },
    }


def _case_metadata(case: JUnitTestCaseResult) -> dict[str, str | None]:
    return {
        "history_id": case.history_id,
        "source": case.source,
        "failure_signature": case.failure_signature,
    }


def _candidate_sources(
    node_id: str,
    metadata: dict[str, dict[str, str | None]],
    rerun_by_node: dict[str, list[RerunObservation]],
) -> list[str]:
    sources: set[str] = set()
    source = metadata.get(node_id, {}).get("source")
    if source:
        sources.add(source)
    if node_id in rerun_by_node:
        sources.add("rerun")
    return sorted(sources or {"unknown"})


def _failure_clusters(
    current_cases: tuple[JUnitTestCaseResult, ...],
    history: TrendHistory,
    *,
    current_reruns: tuple[RerunObservation, ...],
) -> list[dict[str, Any]]:
    signatures: dict[str, set[str]] = defaultdict(set)
    for case in current_cases:
        if case.outcome == "FAILED" and case.failure_signature:
            signatures[case.failure_signature].add(case.node_id)
    for point in history.points:
        for case in point.test_cases:
            if case.outcome == "FAILED" and case.failure_signature:
                signatures[case.failure_signature].add(case.node_id)
    for event in (*current_reruns, *(e for p in history.points for e in p.rerun_events)):
        signatures[event.failure_signature].add(event.node_id)
    clusters = []
    for signature, node_ids in signatures.items():
        digest = hashlib.sha256(signature.encode("utf-8")).hexdigest()[:12].upper()
        clusters.append(
            {
                "cluster_id": f"CLS-{digest}",
                "signature": signature,
                "node_ids": sorted(node_ids),
            }
        )
    return sorted(clusters, key=lambda cluster: (-len(cluster["node_ids"]), cluster["cluster_id"]))
