"""Deterministic, read-only diagnosis rules that preserve source status."""

from __future__ import annotations

import hashlib
import json
import re

from qa_core.agent_monitoring.models import (
    AgentKind,
    DiagnosisOutcome,
    EvidenceReference,
    EvidenceState,
    Finding,
    MonitorEvent,
    MonitorStatus,
    Severity,
    SuspectedLayer,
)

_STATUS_TOKEN_PATTERN = re.compile(
    r"\b(PASS|PARTIAL|FAILED|NOT[ _]RUN|BLOCKED|DEFERRED|INSUFFICIENT_EVIDENCE)\b",
    re.IGNORECASE,
)
_STATUS_FIELD_PATTERN = re.compile(
    r'(?i)["\']?status["\']?\s*[:=]\s*["\']?'
    r"(PASS|PARTIAL|FAILED|NOT[ _]RUN|BLOCKED|DEFERRED|INSUFFICIENT_EVIDENCE)"
)
_STATUS_HEADER_PATTERN = re.compile(
    r"(?im)^-\s*状态\s*/\s*Status\s*:\s*(.+)$"
)
_FAILED_ASSERTION_PATTERN = re.compile(r'"passed"\s*:\s*false', re.IGNORECASE)
_LAYER_RULES: tuple[tuple[SuspectedLayer, tuple[str, ...]], ...] = (
    (
        SuspectedLayer.CACHE,
        ("redis", "cache miss", "cache invalidation", "ttl", "cache consistency"),
    ),
    (
        SuspectedLayer.DATABASE,
        (
            "postgres",
            "database",
            "deadlock",
            "lock wait",
            "slow query",
            "wal",
            "connection pool",
        ),
    ),
    (
        SuspectedLayer.IOS_ENVIRONMENT,
        ("webdriveragent", "wda", "xcode", "xctrace", "simulator", "ios runner"),
    ),
    (
        SuspectedLayer.DEVICE_LAB,
        ("android", "adb", "emulator", "gfxinfo", "rendered_frames", "device offline"),
    ),
    (
        SuspectedLayer.NETWORK,
        ("dns", "proxy", "packet loss", "latency", "connection refused", "network timeout"),
    ),
    (
        SuspectedLayer.TEST,
        (
            "flaky",
            "rerun",
            "assertionerror",
            "test failed",
            "xfail",
            "weekly maintenance",
            "weekly report",
            "unresolved status",
        ),
    ),
    (
        SuspectedLayer.CI,
        (
            "artifact missing",
            "workflow",
            "github actions",
            "checkout failed",
            "runner offline",
            "job timeout",
        ),
    ),
    (
        SuspectedLayer.APPLICATION,
        ("slo", "p95", "p99", "http 5", "api", "response time", "throughput"),
    ),
)
_STATUS_SEVERITY = {
    MonitorStatus.PASS: Severity.NONE,
    MonitorStatus.PARTIAL: Severity.MEDIUM,
    MonitorStatus.FAILED: Severity.HIGH,
    MonitorStatus.NOT_RUN: Severity.LOW,
    MonitorStatus.BLOCKED: Severity.MEDIUM,
    MonitorStatus.DEFERRED: Severity.LOW,
    MonitorStatus.INSUFFICIENT_EVIDENCE: Severity.UNKNOWN,
}
_SEVERITY_ORDER = {
    Severity.NONE: 0,
    Severity.LOW: 1,
    Severity.MEDIUM: 2,
    Severity.HIGH: 3,
    Severity.CRITICAL: 4,
    Severity.UNKNOWN: 5,
}


def diagnose_event(
    event: MonitorEvent,
    evidence_references: tuple[EvidenceReference, ...],
    evidence_excerpts: tuple[str, ...],
) -> tuple[DiagnosisOutcome, tuple[Finding, ...]]:
    """Classify one event using bounded facts and accepted evidence references."""

    packaged = tuple(
        reference
        for reference in evidence_references
        if reference.state is EvidenceState.PACKAGED
    )
    evidence_paths = tuple(
        reference.packaged_path
        for reference in packaged
        if reference.packaged_path is not None
    )
    evidence_text = "\n".join(evidence_excerpts)
    evidence_statuses = _extract_evidence_statuses(
        evidence_text,
        include_status_fields=event.agent is not AgentKind.WEEKLY_MAINTENANCE,
    )
    status_for_finding = _highest_status((event.status, *evidence_statuses))

    if event.status is MonitorStatus.PASS and status_for_finding is MonitorStatus.PASS:
        return DiagnosisOutcome.NO_ANOMALY, ()

    if (
        event.status is MonitorStatus.INSUFFICIENT_EVIDENCE
        or status_for_finding is MonitorStatus.INSUFFICIENT_EVIDENCE
        or not packaged
    ):
        return (
            DiagnosisOutcome.INSUFFICIENT_EVIDENCE,
            (
                _build_finding(
                    event=event,
                    status=status_for_finding,
                    evidence_statuses=evidence_statuses,
                    evidence_paths=evidence_paths,
                    severity=Severity.UNKNOWN,
                    layer=SuspectedLayer.UNKNOWN,
                    confidence=0.0,
                    summary=(
                        "The event cannot be diagnosed because no safe, packaged evidence "
                        "was available."
                    ),
                    actions=(
                        "Collect the failed job log, test report, metric snapshot, or preflight "
                        "JSON and rerun the same monitoring event.",
                        "Keep the source status unchanged until reproducible evidence exists.",
                    ),
                ),
            ),
        )

    layer = _infer_layer(event, evidence_text)
    severity = _infer_severity(event, layer)
    confidence = _confidence_for_evidence(event, evidence_text)
    actions = _actions_for_layer(layer)
    finding = _build_finding(
        event=event,
        status=status_for_finding,
        evidence_statuses=evidence_statuses,
        evidence_paths=evidence_paths,
        severity=severity,
        layer=layer,
        confidence=confidence,
        summary=_finding_summary(event, layer),
        actions=actions,
    )
    return DiagnosisOutcome.DIAGNOSED, (finding,)


def aggregate_findings(findings: tuple[Finding, ...]) -> tuple[Severity, SuspectedLayer, float]:
    """Return the highest severity, primary layer, and confidence for a run."""

    if not findings:
        return Severity.NONE, SuspectedLayer.NONE, 0.0
    primary = max(findings, key=lambda finding: _SEVERITY_ORDER[finding.severity])
    return primary.severity, primary.suspected_layer, primary.confidence


def _extract_evidence_statuses(
    text: str,
    *,
    include_status_fields: bool = True,
) -> tuple[MonitorStatus, ...]:
    statuses: list[MonitorStatus] = []
    candidates = list(_STATUS_FIELD_PATTERN.findall(text)) if include_status_fields else []
    for header in _STATUS_HEADER_PATTERN.findall(text):
        match = _STATUS_TOKEN_PATTERN.search(header)
        if match is not None:
            candidates.append(match.group(1))
    for match in candidates:
        status = MonitorStatus(match.upper().replace(" ", "_"))
        if status not in statuses:
            statuses.append(status)
    if _FAILED_ASSERTION_PATTERN.search(text) and MonitorStatus.FAILED not in statuses:
        statuses.append(MonitorStatus.FAILED)
    return tuple(statuses)


def _highest_status(statuses: tuple[MonitorStatus, ...]) -> MonitorStatus:
    if not statuses:
        return MonitorStatus.INSUFFICIENT_EVIDENCE
    return max(statuses, key=lambda status: _SEVERITY_ORDER[_STATUS_SEVERITY[status]])


def _facts(event: MonitorEvent, evidence_text: str) -> str:
    metadata = json.dumps(event.metadata, ensure_ascii=True, sort_keys=True, default=str)
    return " ".join((event.event_type, event.summary, metadata, evidence_text)).lower()


def _infer_layer(event: MonitorEvent, evidence_text: str) -> SuspectedLayer:
    if event.agent is AgentKind.WEEKLY_MAINTENANCE:
        return SuspectedLayer.TEST
    event_facts = _facts(event, "")
    for layer, tokens in _LAYER_RULES:
        if any(token in event_facts for token in tokens):
            return layer
    evidence_facts = evidence_text.lower()
    for layer, tokens in _LAYER_RULES:
        if any(token in evidence_facts for token in tokens):
            return layer
    if event.agent is AgentKind.CI:
        return SuspectedLayer.CI
    if event.agent is AgentKind.IOS_ENVIRONMENT:
        return SuspectedLayer.IOS_ENVIRONMENT
    if event.agent in (AgentKind.FLAKY, AgentKind.WEEKLY_MAINTENANCE):
        return SuspectedLayer.TEST
    if event.agent is AgentKind.PERFORMANCE:
        return SuspectedLayer.APPLICATION
    return SuspectedLayer.UNKNOWN


def _infer_severity(event: MonitorEvent, layer: SuspectedLayer) -> Severity:
    facts = _facts(event, "")
    if any(token in facts for token in ("data loss", "security", "credential leak")):
        return Severity.CRITICAL
    severity = _STATUS_SEVERITY[event.status]
    if layer is SuspectedLayer.DATABASE and event.status is MonitorStatus.FAILED:
        return Severity.HIGH
    return severity


def _confidence_for_evidence(event: MonitorEvent, evidence_text: str) -> float:
    if event.status.value in evidence_text.upper():
        return 0.95
    return 0.85


def _finding_summary(event: MonitorEvent, layer: SuspectedLayer) -> str:
    return (
        f"{event.agent.value} monitored {event.event_type}; source status remains "
        f"{event.status.value}. The leading candidate boundary is {layer.value}, "
        "not a confirmed root cause."
    )


def _actions_for_layer(layer: SuspectedLayer) -> tuple[str, ...]:
    actions = {
        SuspectedLayer.APPLICATION: (
            "Compare request latency, error rate, Trace spans, and recent application changes "
            "in the same time window.",
            "Run the smallest reproducible request or test before proposing a code fix.",
        ),
        SuspectedLayer.DATABASE: (
            "Inspect PostgreSQL locks, connection pool state, slow-query evidence, and database "
            "resource metrics for the same Run ID.",
            "Reproduce the query or transaction against the test schema before classifying a "
            "product defect.",
        ),
        SuspectedLayer.CACHE: (
            "Check Redis health, latency, TTL behavior, key cardinality, and cache/database "
            "consistency evidence.",
            "Reproduce cache expiry or invalidation separately from application logic.",
        ),
        SuspectedLayer.NETWORK: (
            "Correlate timeout, proxy, DNS, packet-loss, and recovery evidence before changing "
            "application retry logic.",
            "Repeat the failure under a controlled network profile.",
        ),
        SuspectedLayer.DEVICE_LAB: (
            "Confirm the device or emulator serial, platform capability, collected frames, and "
            "instrumentation output.",
            "Repeat on a compatible device or non-ATD image before accepting the metric.",
        ),
        SuspectedLayer.IOS_ENVIRONMENT: (
            "Inspect the iOS preflight, Xcode, Simulator, WDA, signing, and provider evidence.",
            "Keep missing iOS execution as BLOCKED, DEFERRED, or NOT RUN rather than PASS.",
        ),
        SuspectedLayer.CI: (
            "Inspect the workflow conclusion, missing artifacts, checkout/install steps, and "
            "runner availability.",
            "Rerun only after preserving the first failed job and artifact manifest.",
        ),
        SuspectedLayer.TEST: (
            "Compare the failing test with rerun history and the stable failure fingerprint.",
            "Do not let a rerun erase the initial failure or declare the test healthy.",
        ),
        SuspectedLayer.UNKNOWN: (
            "Collect one more independent fact source before assigning an owner or defect.",
            "Keep the finding in human review and preserve the original status.",
        ),
    }
    return actions[layer]


def _build_finding(
    *,
    event: MonitorEvent,
    status: MonitorStatus,
    evidence_statuses: tuple[MonitorStatus, ...],
    evidence_paths: tuple[str, ...],
    severity: Severity,
    layer: SuspectedLayer,
    confidence: float,
    summary: str,
    actions: tuple[str, ...],
) -> Finding:
    digest = hashlib.sha256(
        json.dumps(
            {
                "agent": event.agent.value,
                "event_id": event.event_id,
                "event_type": event.event_type,
                "status": status.value,
                "evidence_statuses": [item.value for item in evidence_statuses],
                "layer": layer.value,
                "summary": " ".join(summary.split()),
            },
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("utf-8")
    ).hexdigest()
    return Finding(
        finding_id=f"FND-{digest[:16].upper()}",
        fingerprint=digest,
        source_event_id=event.event_id,
        source_event_type=event.event_type,
        source_status=status,
        evidence_statuses=evidence_statuses,
        severity=severity,
        suspected_layer=layer,
        summary=summary,
        evidence_paths=evidence_paths,
        confidence=confidence,
        proposed_actions=actions,
    )
