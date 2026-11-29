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
    """Discover individual JUnit cases without inferring from console text."""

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
    return tuple(cases.values())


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
) -> TrendPoint:
    return TrendPoint(
        run_id=run_id,
        commit=commit,
        generated_at=datetime.now(UTC),
        checks=tuple(checks),
        test_cases=tuple(test_cases),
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
