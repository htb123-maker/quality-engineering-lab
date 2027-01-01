"""Aggregate quality artifacts into a compact historical trend record."""

from __future__ import annotations

import json
import xml.etree.ElementTree as ElementTree
from collections.abc import Iterable
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

TrendOutcome = Literal[
    "PASS",
    "PARTIAL",
    "FAILED",
    "NOT RUN",
    "BLOCKED",
    "DEFERRED",
]
TestCaseOutcome = Literal["PASS", "FAILED", "SKIPPED"]
TestCaseSource = Literal["junit", "allure", "merged"]

REQUIRED_PIPELINE_CHECKS: tuple[str, ...] = (
    "junit:quality-junit",
    "junit:sut-junit",
    "junit:api-junit",
    "junit:android-junit",
    "junit:android-business-junit",
    "json:defect-metrics/defect-metrics",
    "junit:mysql-junit",
    "junit:ios-simulator-junit",
    "json:performance/result",
    "json:collected/agent-eval",
    "json:collected/agent-monitor",
    "json:collected/community-app-result",
)


class JUnitCounts(BaseModel):
    """One JUnit suite's aggregate counts."""

    model_config = ConfigDict(frozen=True)

    tests: int = Field(ge=0)
    failures: int = Field(ge=0)
    errors: int = Field(ge=0)
    skipped: int = Field(ge=0)
    duration_seconds: float = Field(ge=0.0)


class JUnitTestCaseResult(BaseModel):
    """One individual JUnit test case used for cross-run flaky detection."""

    model_config = ConfigDict(frozen=True)

    node_id: str = Field(min_length=1)
    outcome: TestCaseOutcome
    duration_seconds: float = Field(ge=0.0)
    source: TestCaseSource = "junit"
    history_id: str | None = None
    failure_signature: str | None = None


class RerunObservation(BaseModel):
    """One pytest-rerunfailures attempt preserved as evidence."""

    model_config = ConfigDict(frozen=True)

    node_id: str = Field(min_length=1)
    phase: str = Field(min_length=1)
    rerun_index: int = Field(ge=1)
    failure_signature: str = Field(min_length=1)
    run_id: str = "local"
    worker_id: str | None = None


class TrendCheck(BaseModel):
    """One deterministic quality signal for a CI run."""

    model_config = ConfigDict(frozen=True)

    name: str = Field(min_length=1)
    outcome: TrendOutcome
    evidence: str = Field(min_length=1)
    counts: JUnitCounts | None = None


class TrendPoint(BaseModel):
    """All quality signals collected for one commit and CI run."""

    model_config = ConfigDict(frozen=True)

    run_id: str = Field(min_length=1)
    commit: str = Field(min_length=1)
    generated_at: datetime
    checks: tuple[TrendCheck, ...]
    test_cases: tuple[JUnitTestCaseResult, ...] = ()
    rerun_events: tuple[RerunObservation, ...] = ()

    @property
    def overall(self) -> TrendOutcome:
        outcomes = {check.outcome for check in self.checks}
        if "FAILED" in outcomes:
            return "FAILED"
        if outcomes.intersection({"NOT RUN", "BLOCKED"}):
            return "BLOCKED"
        if "PARTIAL" in outcomes or "DEFERRED" in outcomes:
            return "PARTIAL"
        return "PASS" if outcomes else "NOT RUN"


class TrendHistory(BaseModel):
    """Persisted trend points ordered oldest to newest."""

    model_config = ConfigDict(frozen=True)

    schema_version: Literal[1] = 1
    points: tuple[TrendPoint, ...] = ()


def parse_junit(path: Path) -> JUnitCounts:
    """Parse a single ``testsuite`` or nested ``testsuites`` document."""

    root = ElementTree.parse(path).getroot()
    if root.tag == "testsuite":
        suites = [root]
    else:
        suites = list(root.findall(".//testsuite"))
    if not suites:
        raise ValueError(f"JUnit document contains no testsuite: {path}")

    def total(attribute: str) -> int:
        return sum(int(suite.attrib.get(attribute, "0")) for suite in suites)

    return JUnitCounts(
        tests=total("tests"),
        failures=total("failures"),
        errors=total("errors"),
        skipped=total("skipped"),
        duration_seconds=round(
            sum(float(suite.attrib.get("time", "0")) for suite in suites),
            3,
        ),
    )


def _json_outcome(path: Path) -> TrendOutcome | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None
    if not isinstance(payload, dict):
        return None
    status = payload.get("status")
    if isinstance(status, str):
        normalized = status.upper()
        for candidate in (
            "PASS",
            "PARTIAL",
            "FAILED",
            "NOT RUN",
            "BLOCKED",
            "DEFERRED",
        ):
            if normalized == candidate:
                return candidate
    if payload.get("passed") is True:
        return "PASS"
    if payload.get("passed") is False:
        return "FAILED"
    if isinstance(payload.get("all_passed"), bool):
        return "PASS" if payload["all_passed"] else "FAILED"
    if isinstance(payload.get("slo_passed"), bool):
        return "PASS" if payload["slo_passed"] else "FAILED"
    return None


def _json_check_name(path: Path) -> str:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        payload = None
    if isinstance(payload, dict) and isinstance(payload.get("slo_passed"), bool):
        return "json:performance/result"
    return f"json:{path.parent.name}/{path.stem}"


def discover_checks(artifacts_root: Path) -> tuple[TrendCheck, ...]:
    """Discover JUnit and status JSON evidence without trusting log text."""

    checks: list[TrendCheck] = []
    for path in sorted(artifacts_root.rglob("*.xml")):
        if "junit" not in path.name.casefold():
            continue
        try:
            counts = parse_junit(path)
        except (OSError, ValueError, ElementTree.ParseError):
            continue
        outcome: TrendOutcome = (
            "FAILED" if counts.failures or counts.errors else "PASS"
        )
        checks.append(
            TrendCheck(
                name=f"junit:{path.stem}",
                outcome=outcome,
                evidence=str(path),
                counts=counts,
            )
        )

    for path in sorted(artifacts_root.rglob("*.json")):
        json_outcome = _json_outcome(path)
        if json_outcome is None:
            continue
        checks.append(
            TrendCheck(
                name=_json_check_name(path),
                outcome=json_outcome,
                evidence=str(path),
            )
        )
    unique: list[TrendCheck] = []
    names: set[str] = set()
    for check in checks:
        if check.name in names:
            continue
        names.add(check.name)
        unique.append(check)
    return tuple(unique)


def discover_test_cases(artifacts_root: Path) -> tuple[JUnitTestCaseResult, ...]:
    """Merge JUnit and Allure observations by canonical test node id."""

    cases: dict[str, JUnitTestCaseResult] = {}
    for path in sorted(artifacts_root.rglob("*.xml")):
        if "junit" not in path.name.casefold():
            continue
        try:
            root = ElementTree.parse(path).getroot()
        except (OSError, ElementTree.ParseError):
            continue
        for testcase in root.findall(".//testcase"):
            classname = testcase.attrib.get("classname", "").strip()
            name = testcase.attrib.get("name", "").strip()
            if not name:
                continue
            node_id = f"{classname}::{name}" if classname else name
            if testcase.find("failure") is not None or testcase.find("error") is not None:
                outcome: TestCaseOutcome = "FAILED"
            elif testcase.find("skipped") is not None:
                outcome = "SKIPPED"
            else:
                outcome = "PASS"
            cases[node_id] = JUnitTestCaseResult(
                node_id=node_id,
                outcome=outcome,
                duration_seconds=float(testcase.attrib.get("time", "0")),
            )
    for case in discover_allure_test_cases(artifacts_root):
        existing = cases.get(case.node_id)
        if existing is None:
            cases[case.node_id] = case
            continue
        merged_outcome: TestCaseOutcome = (
            "FAILED"
            if "FAILED" in {existing.outcome, case.outcome}
            else existing.outcome
        )
        cases[case.node_id] = existing.model_copy(
            update={
                "outcome": merged_outcome,
                "source": "merged",
                "duration_seconds": (
                    case.duration_seconds
                    if case.duration_seconds > 0
                    else existing.duration_seconds
                ),
                "history_id": case.history_id,
                "failure_signature": case.failure_signature,
            }
        )
    return tuple(cases.values())


def discover_allure_test_cases(
    artifacts_root: Path,
) -> tuple[JUnitTestCaseResult, ...]:
    """Read Allure result JSON without requiring the Allure CLI."""

    cases: dict[str, JUnitTestCaseResult] = {}
    for path in sorted(artifacts_root.rglob("*-result.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        full_name = str(payload.get("fullName") or "").strip()
        name = str(payload.get("name") or "").strip()
        node_id = (full_name or name).replace("#", "::")
        if not node_id:
            continue
        status = str(payload.get("status") or "").lower()
        if status == "passed":
            outcome: TestCaseOutcome = "PASS"
        elif status in {"failed", "broken"}:
            outcome = "FAILED"
        elif status in {"skipped", "unknown"}:
            outcome = "SKIPPED"
        else:
            continue
        details = payload.get("statusDetails")
        signature = None
        if outcome == "FAILED" and isinstance(details, dict):
            raw_signature = details.get("message") or details.get("trace")
            if isinstance(raw_signature, str) and raw_signature.strip():
                signature = " ".join(raw_signature.split())[:500]
        start = payload.get("start")
        stop = payload.get("stop")
        duration = (
            max(0.0, (float(stop) - float(start)) / 1000)
            if isinstance(start, (int, float)) and isinstance(stop, (int, float))
            else 0.0
        )
        cases[node_id] = JUnitTestCaseResult(
            node_id=node_id,
            outcome=outcome,
            duration_seconds=duration,
            source="allure",
            history_id=(
                str(payload["historyId"])
                if payload.get("historyId") is not None
                else None
            ),
            failure_signature=signature,
        )
    return tuple(cases.values())


def discover_rerun_events(artifacts_root: Path) -> tuple[RerunObservation, ...]:
    """Read append-only pytest rerun evidence emitted by the local plugin."""

    events: list[RerunObservation] = []
    for path in sorted(artifacts_root.rglob("reruns.jsonl")):
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError):
            continue
        for line in lines:
            if not line.strip():
                continue
            try:
                events.append(RerunObservation.model_validate_json(line))
            except ValueError:
                continue
    return tuple(events)


def missing_required_checks(
    checks: Iterable[TrendCheck],
    required: Iterable[str] = REQUIRED_PIPELINE_CHECKS,
) -> tuple[str, ...]:
    """Return required evidence names absent from one trend point."""

    observed = {check.name for check in checks}
    return tuple(name for name in required if name not in observed)


def with_required_check_placeholders(
    checks: Iterable[TrendCheck],
    required: Iterable[str] = REQUIRED_PIPELINE_CHECKS,
) -> tuple[TrendCheck, ...]:
    """Add explicit NOT RUN checks so missing artifacts cannot disappear."""

    collected = list(checks)
    for name in missing_required_checks(collected, required):
        collected.append(
            TrendCheck(
                name=name,
                outcome="NOT RUN",
                evidence=f"required artifact missing: {name}",
            )
        )
    return tuple(collected)


def build_trend_point(
    *,
    run_id: str,
    commit: str,
    checks: Iterable[TrendCheck],
    test_cases: Iterable[JUnitTestCaseResult] = (),
    rerun_events: Iterable[RerunObservation] = (),
) -> TrendPoint:
    return TrendPoint(
        run_id=run_id,
        commit=commit,
        generated_at=datetime.now(UTC),
        checks=tuple(checks),
        test_cases=tuple(test_cases),
        rerun_events=tuple(rerun_events),
    )


def append_history(
    history: TrendHistory,
    point: TrendPoint,
    *,
    max_points: int = 100,
) -> TrendHistory:
    """Replace an existing run id and retain a bounded history."""

    retained = [item for item in history.points if item.run_id != point.run_id]
    retained.append(point)
    return TrendHistory(points=tuple(retained[-max_points:]))


def load_history(path: Path) -> TrendHistory:
    if not path.is_file():
        return TrendHistory()
    payload = json.loads(path.read_text(encoding="utf-8"))
    return TrendHistory.model_validate(payload)


def render_trend_html(history: TrendHistory) -> str:
    rows = "\n".join(
        (
            "<tr>"
            f"<td>{point.generated_at.isoformat()}</td>"
            f"<td><code>{point.commit[:12]}</code></td>"
            f"<td>{point.overall}</td>"
            f"<td>{len(point.checks)}</td>"
            "</tr>"
        )
        for point in reversed(history.points)
    )
    return (
        "<!doctype html><html><head><meta charset='utf-8'>"
        "<title>Quality Engineering Lab Trends</title>"
        "<style>body{font-family:system-ui;margin:32px}"
        "table{border-collapse:collapse;width:100%}"
        "td,th{border:1px solid #ccc;padding:8px;text-align:left}</style>"
        "</head><body><h1>Quality Trend</h1>"
        "<table><thead><tr><th>Generated</th><th>Commit</th>"
        "<th>Overall</th><th>Checks</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></body></html>"
    )
