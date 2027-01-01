"""Export a verified static evidence snapshot for the GitHub Pages demo console.

The exporter reads committed evidence and source metadata. It never calls live
services, never writes to the target systems, and never invents pass results.
Generated JSON is a deployment artifact and is intentionally not committed.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
from urllib.parse import quote

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = Path("configs/demo-console.yaml")
DEFAULT_OUTPUT = Path("apps/demo-console/public/data/evidence.json")
EvidenceStatus = Literal[
    "PASS",
    "FAILED",
    "PARTIAL",
    "BLOCKED",
    "NOT RUN",
    "IN PROGRESS",
]
LinkKind = Literal["file", "directory", "actions"]


class EvidenceExportError(RuntimeError):
    """Raised when the repository no longer contains expected evidence."""


class ProjectConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    summary: str
    repository_url: str


class LinkConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    path: str
    kind: LinkKind


class SuiteConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    path: str
    description: str
    evidence: str


class GoldenTaskSetConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    path: str
    description: str
    evidence: str


class PerformanceStageConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    label: str
    profile: str


class PerformanceReportConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str
    path: str


class PerformanceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: str
    soak_heading: str
    stages: list[PerformanceStageConfig]
    reports: list[PerformanceReportConfig]


class LimitationConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    status: EvidenceStatus
    title: str
    detail: str
    source: str


class DemoConsoleConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1]
    project: ProjectConfig
    links: list[LinkConfig]
    suites: list[SuiteConfig]
    golden_task_sets: list[GoldenTaskSetConfig]
    performance: PerformanceConfig
    limitations: list[LimitationConfig]


class ProjectSnapshot(BaseModel):
    name: str
    summary: str
    repository_url: str
    commit: str
    branch: str
    repository_url_at_commit: str
    links: list[dict[str, str]]


class SuiteSnapshot(BaseModel):
    id: str
    label: str
    path: str
    collected: int
    description: str
    source_url: str
    evidence_path: str
    evidence_url: str


class GoldenTaskSetSnapshot(BaseModel):
    id: str
    label: str
    count: int
    path: str
    description: str
    source_url: str
    evidence_path: str
    evidence_url: str


class GoldenTasksSnapshot(BaseModel):
    total: int
    sets: list[GoldenTaskSetSnapshot]


class SoakMetricRow(BaseModel):
    label: str
    value: str


class SoakSnapshot(BaseModel):
    duration_seconds: int
    requests: int
    throughput_rps: float
    p95_ms: int
    p99_ms: int
    error_rate_percent: float
    metrics: list[SoakMetricRow]
    source_path: str
    source_url: str


class PerformanceStageSnapshot(BaseModel):
    id: str
    label: str
    profile_path: str
    profile_url: str


class PerformanceReportSnapshot(BaseModel):
    label: str
    path: str
    url: str


class PerformanceSnapshot(BaseModel):
    soak: SoakSnapshot
    stages: list[PerformanceStageSnapshot]
    reports: list[PerformanceReportSnapshot]


class CiJobSnapshot(BaseModel):
    id: int | None
    name: str
    status: str
    conclusion: str | None
    url: str | None


class CiSnapshot(BaseModel):
    provider: Literal["github_actions"] = "github_actions"
    run_id: int
    status: str
    conclusion: str | None
    commit: str
    url: str
    created_at: str
    jobs: list[CiJobSnapshot]


class CommunityAppTargetSnapshot(BaseModel):
    id: str
    name: str
    tagline: str
    repository_url: str
    release_version: str
    release_tag: str
    release_url: str
    asset_name: str
    asset_url: str
    asset_sha256: str
    license: str
    platform: str
    package: str
    scope: str


class CommunityAppExecutionSnapshot(BaseModel):
    workflow: str
    run_id: str | None
    commit: str | None
    required: bool


class CommunityAppCaseSnapshot(BaseModel):
    id: str
    title: str
    detail: str
    status: Literal["PASS", "FAILED", "NOT RUN"]


class CommunityAppScreenshotArtifact(BaseModel):
    path: str
    caption: str
    case_id: str


class CommunityAppScreenshotSnapshot(CommunityAppScreenshotArtifact):
    url: str


class CommunityAppArtifact(BaseModel):
    schema_version: Literal[1]
    generated_at: str
    status: EvidenceStatus
    target: CommunityAppTargetSnapshot
    execution: CommunityAppExecutionSnapshot
    device: dict[str, str | None]
    cases: list[CommunityAppCaseSnapshot]
    screenshots: list[CommunityAppScreenshotArtifact]
    boundaries: list[str]


class CommunityAppSnapshot(BaseModel):
    status: EvidenceStatus
    generated_at: str
    target: CommunityAppTargetSnapshot
    execution: CommunityAppExecutionSnapshot
    device: dict[str, str | None]
    cases: list[CommunityAppCaseSnapshot]
    screenshots: list[CommunityAppScreenshotSnapshot]
    boundaries: list[str]


class LimitationSnapshot(BaseModel):
    id: str
    status: EvidenceStatus
    title: str
    detail: str
    source_path: str
    source_url: str


class EvidenceSnapshot(BaseModel):
    schema_version: Literal[1] = 1
    generated_at: str
    project: ProjectSnapshot
    test_total: int
    suites: list[SuiteSnapshot]
    golden_tasks: GoldenTasksSnapshot
    performance: PerformanceSnapshot
    ci: CiSnapshot | None
    community_app: CommunityAppSnapshot | None = None
    limitations: list[LimitationSnapshot]


@dataclass(frozen=True)
class SoakValues:
    duration_seconds: int
    requests: int
    throughput_rps: float
    p95_ms: int
    p99_ms: int
    error_rate_percent: float
    rows: list[SoakMetricRow]


def _resolve_repo_path(root: Path, relative_path: str) -> Path:
    root_resolved = root.resolve()
    candidate = (root_resolved / relative_path).resolve()
    if candidate != root_resolved and root_resolved not in candidate.parents:
        raise EvidenceExportError(f"path escapes repository root: {relative_path}")
    return candidate


def _require_repo_path(
    root: Path,
    relative_path: str,
    *,
    directory: bool = False,
) -> Path:
    candidate = _resolve_repo_path(root, relative_path)
    exists = candidate.is_dir() if directory else candidate.exists()
    if not exists:
        expected = "directory" if directory else "file"
        raise EvidenceExportError(f"missing {expected}: {relative_path}")
    return candidate


def _reference_for_url(commit: str) -> str:
    return commit if re.fullmatch(r"[0-9a-f]{7,40}", commit) else "main"


def repository_url(
    repository_url: str,
    commit: str,
    relative_path: str,
    *,
    directory: bool = False,
) -> str:
    base = repository_url.rstrip("/")
    ref = _reference_for_url(commit)
    verb = "tree" if directory else "blob"
    encoded_path = quote(relative_path.replace("\\", "/"), safe="/")
    return f"{base}/{verb}/{ref}/{encoded_path}"


def load_config(path: Path) -> DemoConsoleConfig:
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return DemoConsoleConfig.model_validate(raw)
    except (OSError, yaml.YAMLError, ValidationError) as exc:
        raise EvidenceExportError(f"invalid demo console config: {path}: {exc}") from exc


def parse_collected_nodeids(output: str, suite_paths: Sequence[str]) -> dict[str, int]:
    normalized_paths = sorted(
        {path.replace("\\", "/").rstrip("/") for path in suite_paths},
        key=len,
        reverse=True,
    )
    counts = {path: 0 for path in normalized_paths}
    for raw_line in output.splitlines():
        line = raw_line.strip().replace("\\", "/")
        for suite_path in normalized_paths:
            if line.startswith(f"{suite_path}/") and "::" in line:
                counts[suite_path] += 1
                break
    return counts


def collect_test_inventory(root: Path, suites: Sequence[SuiteConfig]) -> dict[str, int]:
    suite_paths = [suite.path for suite in suites]
    if not suite_paths:
        return {}
    command = [
        sys.executable,
        "-m",
        "pytest",
        *suite_paths,
        "--collect-only",
        "-q",
        "--color=no",
    ]
    try:
        completed = subprocess.run(
            command,
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
            timeout=180,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise EvidenceExportError(f"pytest collection failed to start: {exc}") from exc
    if completed.returncode not in {0, 5}:
        tail = (completed.stderr or completed.stdout)[-1200:]
        raise EvidenceExportError(
            f"pytest collection exited with {completed.returncode}: {tail}"
        )
    parsed = parse_collected_nodeids(completed.stdout, suite_paths)
    counts = {suite.id: parsed[suite.path.replace("\\", "/").rstrip("/")] for suite in suites}
    if sum(counts.values()) == 0:
        raise EvidenceExportError("pytest collection returned zero test cases")
    return counts


def count_jsonl_rows(path: Path) -> int:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise EvidenceExportError(f"cannot read Golden Tasks: {path}: {exc}") from exc
    count = sum(1 for line in lines if line.strip())
    if count == 0:
        raise EvidenceExportError(f"Golden Task set is empty: {path}")
    return count


def _markdown_table(section: str) -> list[tuple[str, str]]:
    rows: list[tuple[str, str]] = []
    for line in section.splitlines():
        match = re.match(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*$", line.strip())
        if not match:
            continue
        label, value = match.groups()
        if label.lower() in {"metric", "指标"} or set(label) <= {"-", ":", " "}:
            continue
        rows.append((label, value))
    return rows


def parse_soak_metrics(markdown: str, heading: str) -> SoakValues:
    lines = markdown.splitlines()
    heading_index = next(
        (index for index, line in enumerate(lines) if line.strip() == heading),
        None,
    )
    if heading_index is None:
        raise EvidenceExportError(f"Soak heading not found: {heading}")

    section_lines: list[str] = []
    for line in lines[heading_index + 1 :]:
        if line.startswith("## "):
            break
        section_lines.append(line)
    section = "\n".join(section_lines)

    duration_match = re.search(r"(\d+)\s*秒\s*Soak", section)
    if not duration_match:
        raise EvidenceExportError("Soak duration is missing from the performance report")
    rows = _markdown_table(section)
    by_label = {label: value for label, value in rows}

    try:
        requests = int(by_label["Requests"].replace(",", ""))
        throughput_match = re.search(r"(\d+(?:\.\d+)?)", by_label["Throughput"])
        latency_match = re.match(
            r"^\s*(\d+)\s*/\s*(\d+)\s*ms\s*$",
            by_label["p95 / p99"],
        )
        error_match = re.search(r"(\d+(?:\.\d+)?)\s*%", by_label["Error rate"])
    except (KeyError, ValueError) as exc:
        raise EvidenceExportError("Soak table is missing a required metric") from exc

    if throughput_match is None or latency_match is None or error_match is None:
        raise EvidenceExportError("Soak metric format is invalid")
    return SoakValues(
        duration_seconds=int(duration_match.group(1)),
        requests=requests,
        throughput_rps=float(throughput_match.group(1)),
        p95_ms=int(latency_match.group(1)),
        p99_ms=int(latency_match.group(2)),
        error_rate_percent=float(error_match.group(1)),
        rows=[SoakMetricRow(label=label, value=value) for label, value in rows],
    )


def load_ci_snapshot(path: Path | None) -> CiSnapshot | None:
    if path is None or not path.exists() or path.stat().st_size == 0:
        return None
    try:
        payload: Any = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(payload, dict):
            raise ValueError("top-level value must be an object")
        raw_jobs = payload.get("jobs", [])
        if not isinstance(raw_jobs, list):
            raise ValueError("jobs must be a list")
        jobs = [
            CiJobSnapshot(
                id=job.get("databaseId") if isinstance(job.get("databaseId"), int) else None,
                name=str(job["name"]),
                status=str(job["status"]).lower(),
                conclusion=(
                    str(job["conclusion"]).lower() if job.get("conclusion") else None
                ),
                url=str(job["url"]) if job.get("url") else None,
            )
            for job in raw_jobs
        ]
        return CiSnapshot(
            run_id=int(payload["databaseId"]),
            status=str(payload["status"]).lower(),
            conclusion=(
                str(payload["conclusion"]).lower() if payload.get("conclusion") else None
            ),
            commit=str(payload["headSha"]),
            url=str(payload["url"]),
            created_at=str(payload["createdAt"]),
            jobs=jobs,
        )
    except (OSError, KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise EvidenceExportError(f"invalid GitHub Actions snapshot: {path}: {exc}") from exc


def load_community_app_snapshot(
    source_dir: Path | None,
    *,
    public_dir: Path,
) -> CommunityAppSnapshot | None:
    if source_dir is None:
        return None
    result_path = source_dir / "community-app-result.json"
    if not result_path.is_file():
        raise EvidenceExportError(
            f"community app acceptance result is missing: {result_path}"
        )
    try:
        artifact = CommunityAppArtifact.model_validate_json(
            result_path.read_text(encoding="utf-8")
        )
    except (OSError, ValidationError, json.JSONDecodeError) as exc:
        raise EvidenceExportError(
            f"invalid community app acceptance result: {result_path}: {exc}"
        ) from exc

    installed_version = artifact.device.get("installed_version")
    installed_digest = artifact.device.get("asset_sha256")
    if installed_version != artifact.target.release_version:
        raise EvidenceExportError(
            "community app installed version does not match the fixed release"
        )
    if installed_digest != artifact.target.asset_sha256:
        raise EvidenceExportError(
            "community app installed APK digest does not match the fixed release"
        )
    if artifact.status == "PASS":
        if len(artifact.cases) < 5 or len(artifact.screenshots) < 5:
            raise EvidenceExportError(
                "PASS community app evidence requires at least five cases and screenshots"
            )
        if any(case.status != "PASS" for case in artifact.cases):
            raise EvidenceExportError(
                "PASS community app evidence cannot contain non-PASS cases"
            )

    public_screenshots = public_dir / "screenshots"
    public_screenshots.mkdir(parents=True, exist_ok=True)
    screenshots: list[CommunityAppScreenshotSnapshot] = []
    for screenshot in artifact.screenshots:
        relative = Path(screenshot.path)
        if relative.is_absolute() or ".." in relative.parts:
            raise EvidenceExportError(
                f"community app screenshot path escapes artifact: {screenshot.path}"
            )
        source = (source_dir / relative).resolve()
        source_root = source_dir.resolve()
        if source_root not in source.parents or not source.is_file():
            raise EvidenceExportError(
                f"community app screenshot is missing: {screenshot.path}"
            )
        if source.stat().st_size == 0:
            raise EvidenceExportError(
                f"community app screenshot is empty: {screenshot.path}"
            )
        destination = public_screenshots / relative.name
        shutil.copy2(source, destination)
        screenshots.append(
            CommunityAppScreenshotSnapshot(
                **screenshot.model_dump(),
                url=f"data/community-app/screenshots/{relative.name}",
            )
        )

    return CommunityAppSnapshot(
        status=artifact.status,
        generated_at=artifact.generated_at,
        target=artifact.target,
        execution=artifact.execution,
        device=artifact.device,
        cases=artifact.cases,
        screenshots=screenshots,
        boundaries=artifact.boundaries,
    )


def _generated_at(value: str | None) -> str:
    if value:
        return value
    return datetime.now(UTC).isoformat(timespec="seconds").replace("+00:00", "Z")


def _resolve_git_value(root: Path, *args: str, fallback: str) -> str:
    try:
        completed = subprocess.run(
            ["git", *args],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return fallback
    value = completed.stdout.strip()
    return value if completed.returncode == 0 and value else fallback


def build_snapshot(
    *,
    root: Path,
    config_path: Path,
    commit: str,
    branch: str,
    generated_at: str | None = None,
    ci_run_json: Path | None = None,
    community_app_dir: Path | None = None,
    community_app_public_dir: Path | None = None,
    suite_counts: Mapping[str, int] | None = None,
) -> EvidenceSnapshot:
    config = load_config(_require_repo_path(root, str(config_path)))
    repository = config.project.repository_url

    for link in config.links:
        _require_repo_path(root, link.path, directory=link.kind == "directory")
    link_snapshots = [
        {
            "label": link.label,
            "path": link.path,
            "url": (
                f"{repository.rstrip('/')}/actions"
                if link.kind == "actions"
                else repository_url(
                    repository,
                    commit,
                    link.path,
                    directory=link.kind == "directory",
                )
            ),
        }
        for link in config.links
    ]

    for suite in config.suites:
        _require_repo_path(root, suite.path, directory=True)
        _require_repo_path(root, suite.evidence)
    counts = dict(suite_counts) if suite_counts is not None else collect_test_inventory(
        root, config.suites
    )
    expected_ids = {suite.id for suite in config.suites}
    if set(counts) != expected_ids:
        raise EvidenceExportError("suite counts do not match configured suite ids")
    if any(not isinstance(value, int) or value < 0 for value in counts.values()):
        raise EvidenceExportError("suite counts must be non-negative integers")
    suites = [
        SuiteSnapshot(
            id=suite.id,
            label=suite.label,
            path=suite.path,
            collected=counts[suite.id],
            description=suite.description,
            source_url=repository_url(repository, commit, suite.path, directory=True),
            evidence_path=suite.evidence,
            evidence_url=repository_url(repository, commit, suite.evidence),
        )
        for suite in config.suites
    ]

    golden_sets: list[GoldenTaskSetSnapshot] = []
    for task_set in config.golden_task_sets:
        task_file = _require_repo_path(root, task_set.path)
        _require_repo_path(root, task_set.evidence)
        golden_sets.append(
            GoldenTaskSetSnapshot(
                id=task_set.id,
                label=task_set.label,
                count=count_jsonl_rows(task_file),
                path=task_set.path,
                description=task_set.description,
                source_url=repository_url(repository, commit, task_set.path),
                evidence_path=task_set.evidence,
                evidence_url=repository_url(repository, commit, task_set.evidence),
            )
        )

    performance = config.performance
    load_model_path = _require_repo_path(root, performance.source)
    soak = parse_soak_metrics(
        load_model_path.read_text(encoding="utf-8"),
        performance.soak_heading,
    )

    stages: list[PerformanceStageSnapshot] = []
    for stage in performance.stages:
        _require_repo_path(root, stage.profile)
        stages.append(
            PerformanceStageSnapshot(
                id=stage.id,
                label=stage.label,
                profile_path=stage.profile,
                profile_url=repository_url(repository, commit, stage.profile),
            )
        )
    reports: list[PerformanceReportSnapshot] = []
    for report in performance.reports:
        _require_repo_path(root, report.path)
        reports.append(
            PerformanceReportSnapshot(
                label=report.label,
                path=report.path,
                url=repository_url(repository, commit, report.path),
            )
        )

    limitations: list[LimitationSnapshot] = []
    for limitation in config.limitations:
        _require_repo_path(root, limitation.source)
        limitations.append(
            LimitationSnapshot(
                id=limitation.id,
                status=limitation.status,
                title=limitation.title,
                detail=limitation.detail,
                source_path=limitation.source,
                source_url=repository_url(repository, commit, limitation.source),
            )
        )

    community_app = load_community_app_snapshot(
        community_app_dir,
        public_dir=community_app_public_dir
        or root / "apps" / "demo-console" / "public" / "data" / "community-app",
    )

    return EvidenceSnapshot(
        generated_at=_generated_at(generated_at),
        project=ProjectSnapshot(
            name=config.project.name,
            summary=config.project.summary,
            repository_url=repository.rstrip("/"),
            commit=commit,
            branch=branch,
            repository_url_at_commit=(
                f"{repository.rstrip('/')}/tree/{_reference_for_url(commit)}"
            ),
            links=link_snapshots,
        ),
        test_total=sum(suite.collected for suite in suites),
        suites=suites,
        golden_tasks=GoldenTasksSnapshot(
            total=sum(task_set.count for task_set in golden_sets),
            sets=golden_sets,
        ),
        performance=PerformanceSnapshot(
            soak=SoakSnapshot(
                duration_seconds=soak.duration_seconds,
                requests=soak.requests,
                throughput_rps=soak.throughput_rps,
                p95_ms=soak.p95_ms,
                p99_ms=soak.p99_ms,
                error_rate_percent=soak.error_rate_percent,
                metrics=soak.rows,
                source_path=performance.source,
                source_url=repository_url(repository, commit, performance.source),
            ),
            stages=stages,
            reports=reports,
        ),
        ci=load_ci_snapshot(ci_run_json),
        community_app=community_app,
        limitations=limitations,
    )


def write_snapshot(snapshot: EvidenceSnapshot, output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(snapshot.model_dump(mode="json"), ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
        newline="\n",
    )


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--ci-run-json", type=Path)
    parser.add_argument("--community-app-dir", type=Path)
    parser.add_argument("--commit")
    parser.add_argument("--branch")
    parser.add_argument("--generated-at")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(argv)
    root = args.root.resolve()
    config_path = args.config if args.config.is_absolute() else args.config
    output = args.output if args.output.is_absolute() else root / args.output
    commit = (
        args.commit
        or os.environ.get("GITHUB_SHA")
        or _resolve_git_value(root, "rev-parse", "HEAD", fallback="local")
    )
    branch = (
        args.branch
        or os.environ.get("GITHUB_REF_NAME")
        or _resolve_git_value(
            root,
            "rev-parse",
            "--abbrev-ref",
            "HEAD",
            fallback="local",
        )
    )
    ci_run_json = args.ci_run_json
    if ci_run_json is not None and not ci_run_json.is_absolute():
        ci_run_json = (root / ci_run_json).resolve()
    community_app_dir = args.community_app_dir
    if community_app_dir is not None and not community_app_dir.is_absolute():
        community_app_dir = (root / community_app_dir).resolve()
    try:
        snapshot = build_snapshot(
            root=root,
            config_path=config_path,
            commit=commit,
            branch=branch,
            generated_at=args.generated_at,
            ci_run_json=ci_run_json,
            community_app_dir=community_app_dir,
            community_app_public_dir=output.parent / "community-app",
        )
        write_snapshot(snapshot, output)
    except EvidenceExportError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(
        f"wrote {output} | suites={len(snapshot.suites)} | "
        f"collected={snapshot.test_total} | golden_tasks={snapshot.golden_tasks.total}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
