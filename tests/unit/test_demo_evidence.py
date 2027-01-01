"""Contracts for the read-only GitHub Pages evidence exporter."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from scripts.export_demo_evidence import (
    EvidenceExportError,
    build_snapshot,
    count_jsonl_rows,
    load_ci_snapshot,
    load_community_app_snapshot,
    parse_collected_nodeids,
    parse_soak_metrics,
    write_snapshot,
)

PROJECT_ROOT = Path(__file__).parents[2]
SUITE_COUNTS = {
    "unit": 479,
    "api": 254,
    "integration": 52,
    "android": 60,
    "ios": 52,
    "e2e": 43,
    "smoke": 2,
}


def test_real_repository_snapshot_exposes_verified_evidence() -> None:
    snapshot = build_snapshot(
        root=PROJECT_ROOT,
        config_path=Path("configs/demo-console.yaml"),
        commit="7e57a8d",
        branch="main",
        generated_at="2026-12-14T16:00:00Z",
        suite_counts=SUITE_COUNTS,
    )

    assert snapshot.schema_version == 1
    assert snapshot.test_total == 942
    assert {suite.id: suite.collected for suite in snapshot.suites} == SUITE_COUNTS
    assert {task_set.id: task_set.count for task_set in snapshot.golden_tasks.sets} == {
        "week32-baseline": 30,
        "week38-controlled-llm": 10,
        "week39-provider-cost": 11,
    }
    assert snapshot.golden_tasks.total == 51

    soak = snapshot.performance.soak
    assert soak.duration_seconds == 600
    assert soak.requests == 13_304
    assert soak.throughput_rps == 22.15
    assert soak.p95_ms == 23
    assert soak.p99_ms == 29
    assert soak.error_rate_percent == 0.0
    assert soak.source_path == "docs/performance/load-model.md"
    assert {row.label for row in soak.metrics} >= {"Requests", "Error rate", "p95 / p99"}

    statuses = {limitation.id: limitation.status for limitation in snapshot.limitations}
    assert statuses["ios-cloud"] == "BLOCKED"
    assert statuses["android-matrix"] == "PARTIAL"
    assert statuses["production-capacity"] == "NOT RUN"
    assert snapshot.ci is None


def test_parse_collected_nodeids_handles_parametrized_and_longest_prefix() -> None:
    output = "\n".join(
        [
            "tests/unit/test_a.py::test_one",
            "tests/unit/test_a.py::test_two[case with space]",
            "tests/api/test_b.py::test_api",
            "warnings summary",
            "4 tests collected in 0.10s",
        ]
    )

    counts = parse_collected_nodeids(output, ["tests", "tests/unit", "tests/api"])

    assert counts == {
        "tests": 0,
        "tests/unit": 2,
        "tests/api": 1,
    }


def test_missing_soak_heading_is_rejected() -> None:
    with pytest.raises(EvidenceExportError, match="Soak heading not found"):
        parse_soak_metrics("# Report\n\nNo soak section.", "## 12. Week 29 Soak 与恢复边界")


def test_malformed_soak_latency_is_rejected() -> None:
    markdown = (PROJECT_ROOT / "docs" / "performance" / "load-model.md").read_text(
        encoding="utf-8"
    )
    malformed = markdown.replace("| p95 / p99 | 23 / 29 ms |", "| p95 / p99 | unknown |")

    with pytest.raises(EvidenceExportError, match="Soak metric format is invalid"):
        parse_soak_metrics(malformed, "## 12. Week 29 Soak 与恢复边界")


def test_count_jsonl_rows_ignores_blank_lines(tmp_path: Path) -> None:
    task_file = tmp_path / "tasks.jsonl"
    task_file.write_text('{"id": 1}\n\n{"id": 2}\n', encoding="utf-8")

    assert count_jsonl_rows(task_file) == 2


def test_count_jsonl_rows_rejects_empty_task_set(tmp_path: Path) -> None:
    task_file = tmp_path / "tasks.jsonl"
    task_file.write_text("\n\n", encoding="utf-8")

    with pytest.raises(EvidenceExportError, match="Golden Task set is empty"):
        count_jsonl_rows(task_file)


def test_load_ci_snapshot_parses_github_run(tmp_path: Path) -> None:
    run_file = tmp_path / "ci-run.json"
    run_file.write_text(
        json.dumps(
            {
                "databaseId": 12345,
                "status": "completed",
                "conclusion": "success",
                "headSha": "abcdef1234567",
                "url": "https://github.com/example/repo/actions/runs/12345",
                "createdAt": "2026-12-14T16:00:00Z",
                "jobs": [
                    {
                        "databaseId": 777,
                        "name": "Quality gates and governance",
                        "status": "completed",
                        "conclusion": "success",
                        "url": "https://github.com/example/repo/actions/runs/12345/job/777",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    snapshot = load_ci_snapshot(run_file)

    assert snapshot is not None
    assert snapshot.run_id == 12345
    assert snapshot.commit == "abcdef1234567"
    assert snapshot.jobs[0].name == "Quality gates and governance"
    assert snapshot.jobs[0].conclusion == "success"


def test_load_ci_snapshot_returns_none_when_snapshot_is_absent(tmp_path: Path) -> None:
    assert load_ci_snapshot(None) is None
    assert load_ci_snapshot(tmp_path / "missing.json") is None


def test_load_ci_snapshot_rejects_invalid_json(tmp_path: Path) -> None:
    run_file = tmp_path / "ci-run.json"
    run_file.write_text("{not-json", encoding="utf-8")

    with pytest.raises(EvidenceExportError, match="invalid GitHub Actions snapshot"):
        load_ci_snapshot(run_file)


def _write_community_app_artifact(root: Path, *, digest: str | None = None) -> None:
    screenshots = root / "screenshots"
    screenshots.mkdir(parents=True)
    cases = [
        {
            "id": f"CA-{index:03d}",
            "title": f"Case {index}",
            "detail": "Verified release journey.",
            "status": "PASS",
        }
        for index in range(1, 6)
    ]
    screenshot_rows = []
    for index in range(1, 6):
        name = f"0{index}-evidence.png"
        (screenshots / name).write_bytes(b"not-empty-png-evidence")
        screenshot_rows.append(
            {
                "path": f"screenshots/{name}",
                "caption": f"Evidence {index}",
                "case_id": f"CA-{index:03d}",
            }
        )
    asset_sha256 = digest or "a" * 64
    (root / "community-app-result.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "generated_at": "2027-01-01T08:00:00Z",
                "status": "PASS",
                "target": {
                    "id": "tasks-org-android",
                    "name": "Tasks.org",
                    "tagline": "Released app",
                    "repository_url": "https://github.com/tasks/tasks",
                    "release_version": "15.16.1",
                    "release_tag": "15.16.1",
                    "release_url": "https://github.com/tasks/tasks/releases/tag/15.16.1",
                    "asset_name": "tasks-fdroid-15.16.1.apk",
                    "asset_url": "https://example.test/tasks.apk",
                    "asset_sha256": "a" * 64,
                    "license": "GPL-3.0",
                    "platform": "Android",
                    "package": "org.tasks",
                    "scope": "Offline business journey.",
                },
                "execution": {
                    "workflow": "GitHub Actions",
                    "run_id": "12345",
                    "commit": "abcdef1",
                    "required": True,
                },
                "device": {
                    "model": "Pixel 6",
                    "android_version": "15",
                    "sdk": "35",
                    "display": "1080x2400",
                    "udid": "emulator-5554",
                    "installed_version": "15.16.1",
                    "asset_sha256": asset_sha256,
                },
                "cases": cases,
                "screenshots": screenshot_rows,
                "boundaries": ["Published open-source release only."],
            }
        ),
        encoding="utf-8",
    )


def test_load_community_app_snapshot_copies_verified_screenshots(
    tmp_path: Path,
) -> None:
    source = tmp_path / "source"
    public = tmp_path / "public"
    _write_community_app_artifact(source)

    snapshot = load_community_app_snapshot(source, public_dir=public)

    assert snapshot is not None
    assert snapshot.status == "PASS"
    assert snapshot.target.release_version == "15.16.1"
    assert len(snapshot.cases) == 5
    assert len(snapshot.screenshots) == 5
    assert snapshot.screenshots[0].url == (
        "data/community-app/screenshots/01-evidence.png"
    )
    assert (public / "screenshots" / "01-evidence.png").is_file()


def test_load_community_app_snapshot_rejects_digest_mismatch(tmp_path: Path) -> None:
    source = tmp_path / "source"
    _write_community_app_artifact(source, digest="b" * 64)

    with pytest.raises(EvidenceExportError, match="APK digest does not match"):
        load_community_app_snapshot(source, public_dir=tmp_path / "public")


def test_load_community_app_snapshot_fails_when_required_result_is_missing(
    tmp_path: Path,
) -> None:
    with pytest.raises(EvidenceExportError, match="result is missing"):
        load_community_app_snapshot(tmp_path, public_dir=tmp_path / "public")


def test_build_snapshot_fails_when_configured_evidence_is_missing(tmp_path: Path) -> None:
    (tmp_path / "configs").mkdir()
    (tmp_path / "tests" / "unit").mkdir(parents=True)
    (tmp_path / "ai" / "golden_tasks").mkdir(parents=True)
    (tmp_path / "docs" / "performance").mkdir(parents=True)
    (tmp_path / "ai" / "golden_tasks" / "task.jsonl").write_text(
        '{"id": 1}\n',
        encoding="utf-8",
    )
    (tmp_path / "docs" / "performance" / "load-model.md").write_text(
        "# Model\n\n"
        "## 12. Week 29 Soak 与恢复边界\n\n"
        "完成一次 600 秒 Soak：\n\n"
        "| Metric | Result |\n"
        "| --- | ---: |\n"
        "| Requests | 10 |\n"
        "| Throughput | 1.5 req/s |\n"
        "| p95 / p99 | 5 / 9 ms |\n"
        "| Error rate | 0% |\n",
        encoding="utf-8",
    )
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "WEEK-39.md").write_text("# Report\n", encoding="utf-8")
    (tmp_path / "configs" / "demo-console.yaml").write_text(
        """
schema_version: 1
project:
  name: Demo
  summary: Demo
  repository_url: https://github.com/example/demo
links: []
suites:
  - id: unit
    label: Unit
    path: tests/unit
    description: Unit tests
    evidence: reports/WEEK-39.md
golden_task_sets:
  - id: sample
    label: Sample
    path: ai/golden_tasks/task.jsonl
    description: Sample
    evidence: reports/WEEK-39.md
performance:
  source: docs/performance/load-model.md
  soak_heading: "## 12. Week 29 Soak 与恢复边界"
  stages: []
  reports: []
limitations: []
""".strip(),
        encoding="utf-8",
    )

    snapshot = build_snapshot(
        root=tmp_path,
        config_path=Path("configs/demo-console.yaml"),
        commit="abcdef1",
        branch="main",
        generated_at="2026-12-14T16:00:00Z",
        suite_counts={"unit": 1},
    )
    assert snapshot.test_total == 1

    (tmp_path / "docs" / "performance" / "load-model.md").unlink()
    with pytest.raises(EvidenceExportError, match="missing file"):
        build_snapshot(
            root=tmp_path,
            config_path=Path("configs/demo-console.yaml"),
            commit="abcdef1",
            branch="main",
            suite_counts={"unit": 1},
        )


def test_write_snapshot_preserves_chinese_and_creates_parent(tmp_path: Path) -> None:
    snapshot = build_snapshot(
        root=PROJECT_ROOT,
        config_path=Path("configs/demo-console.yaml"),
        commit="7e57a8d",
        branch="main",
        generated_at="2026-12-14T16:00:00Z",
        suite_counts=SUITE_COUNTS,
    )
    output = tmp_path / "nested" / "evidence.json"

    write_snapshot(snapshot, output)

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["schema_version"] == 1
    assert payload["project"]["name"] == "Quality Engineering Lab"
    assert payload["limitations"][0]["status"] == "BLOCKED"


def test_pages_workflow_builds_verified_evidence_before_deploy() -> None:
    workflow_path = PROJECT_ROOT / ".github" / "workflows" / "demo-console-pages.yml"
    text = workflow_path.read_text(encoding="utf-8")

    yaml.safe_load(text)

    assert "workflows:" in text
    assert "- Quality Pipeline" in text
    assert "uv run --no-sync python scripts/export_demo_evidence.py" in text
    assert "--community-app-dir artifacts/demo/community-app" in text
    assert "npm --prefix apps/demo-console test -- --run" in text
    assert "npm --prefix apps/demo-console run build" in text
    assert "actions/upload-pages-artifact@v3" in text
    assert "actions/deploy-pages@v4" in text
