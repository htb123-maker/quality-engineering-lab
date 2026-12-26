"""Workflow contracts for the runtime Agent monitoring path."""

from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).parents[2]
PIPELINE_PATH = (
    PROJECT_ROOT / ".github" / "workflows" / "week31-quality-pipeline.yml"
)
IOS_CLOUD_PATH = PROJECT_ROOT / ".github" / "workflows" / "ios-fixture-cloud.yml"


def _workflow(path: Path) -> dict[str, Any]:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return payload


def _step(workflow: dict[str, Any], job: str, name: str) -> dict[str, Any]:
    steps = workflow["jobs"][job]["steps"]
    return next(step for step in steps if step.get("name") == name)


def test_quality_pipeline_runs_monitor_and_requires_full_evidence() -> None:
    workflow = _workflow(PIPELINE_PATH)

    ai_eval = _step(
        workflow,
        "ai-eval",
        "Run deterministic evidence triage eval",
    )
    assert "--require-human-review" in ai_eval["run"]

    monitor = _step(
        workflow,
        "trends",
        "Run CI, iOS, flaky, and performance monitoring agents",
    )
    assert "ai.agents.artifact_monitor" in monitor["run"]
    assert "--history artifacts/quality-history/history.json" in monitor["run"]
    assert "--fail-on-incomplete" in monitor["run"]

    trends = _step(workflow, "trends", "Build trends")
    assert "--require-pipeline-checks" in trends["run"]
    assert "--fail-on-incomplete" in trends["run"]

    upload = next(
        step
        for step in workflow["jobs"]["trends"]["steps"]
        if step.get("uses") == "actions/upload-artifact@v4"
    )
    assert "artifacts/collected/agent-monitor.json" in upload["with"]["path"]
    quality_upload = next(
        step
        for step in workflow["jobs"]["quality"]["steps"]
        if step.get("name") == "Upload quality evidence"
    )
    assert "artifacts/reruns/" in quality_upload["with"]["path"]


def test_quality_pipeline_collects_github_actions_runtime_evidence() -> None:
    workflow = _workflow(PIPELINE_PATH)

    collect = _step(
        workflow,
        "trends",
        "Collect GitHub Actions runtime evidence",
    )
    assert "ai.agents.github_actions_evidence" in collect["run"]
    assert '--repository "${{ github.repository }}"' in collect["run"]
    assert '--run-id "${{ github.run_id }}"' in collect["run"]
    assert "--fail-on-error" not in collect["run"]

    upload = next(
        step
        for step in workflow["jobs"]["trends"]["steps"]
        if step.get("uses") == "actions/upload-artifact@v4"
    )
    assert "artifacts/collected/github-actions/" in upload["with"]["path"]


def test_quality_pipeline_rerun_excludes_previous_trend_artifact() -> None:
    workflow = _workflow(PIPELINE_PATH)
    downloads = [
        step
        for step in workflow["jobs"]["trends"]["steps"]
        if step.get("uses") == "actions/download-artifact@v4"
    ]

    assert len(downloads) == 1
    pattern = downloads[0]["with"]["pattern"]
    expected_inputs = {
        "week31-quality",
        "week31-sut",
        "week31-android",
        "week31-mysql",
        "week31-ios-simulator",
        "week31-ios-cloud-optional",
        "week31-performance",
        "week32-ai-eval",
        "week35-defect-metrics",
    }

    assert all(fnmatch.fnmatchcase(name, pattern) for name in expected_inputs)
    assert not fnmatch.fnmatchcase("week31-trends", pattern)


def test_quality_pipeline_reuses_prebuilt_wda_derived_data() -> None:
    workflow = _workflow(PIPELINE_PATH)
    ios_job = workflow["jobs"]["ios-simulator"]

    assert ios_job["env"]["QA_IOS_USE_NEW_WDA"] == "true"

    cache = _step(workflow, "ios-simulator", "Restore prebuilt WebDriverAgent")
    assert cache["uses"] == "actions/cache@v4"
    assert "artifacts/wda-derived" in cache["with"]["path"]
    assert "appium2.19.0" in cache["with"]["key"]
    assert "xcuitest8.4.3" in cache["with"]["key"]

    prebuild = _step(workflow, "ios-simulator", "Prebuild WebDriverAgent")
    run = prebuild["run"]
    assert 'wda_derived_data="$GITHUB_WORKSPACE/artifacts/wda-derived"' in run
    assert '-derivedDataPath "$wda_derived_data"' in run
    assert (
        'printf \'QA_IOS_DERIVED_DATA_PATH=%s\\n\' "$wda_derived_data" '
        '>> "$GITHUB_ENV"'
    ) in run


def test_quality_pipeline_runs_required_mysql_compatibility_tests() -> None:
    workflow = _workflow(PIPELINE_PATH)

    job = workflow["jobs"]["mysql"]
    assert job["timeout-minutes"] == 15
    steps = {step.get("name"): step for step in job["steps"]}
    assert "Start MySQL compatibility database" in steps
    assert "Stop MySQL compatibility database" in steps

    tests = steps["Run MySQL compatibility tests"]
    assert tests["env"]["QA_REQUIRE_MYSQL"] == "1"
    assert "tests/integration/test_mysql_compatibility.py" in tests["run"]
    assert "--junitxml=artifacts/mysql-junit.xml" in tests["run"]
    assert "mysql" in workflow["jobs"]["trends"]["needs"]


def test_quality_pipeline_runs_read_only_defect_metrics() -> None:
    workflow = _workflow(PIPELINE_PATH)

    assert workflow["permissions"]["issues"] == "read"
    step = _step(workflow, "defect-metrics", "Build read-only defect metrics")
    assert "scripts/build_defect_metrics.py" in step["run"]
    assert "--fail-on-incomplete" in step["run"]
    assert "defect-metrics" in workflow["jobs"]["trends"]["needs"]


def test_performance_smoke_is_available_on_pull_requests() -> None:
    workflow = _workflow(PIPELINE_PATH)

    assert "if" not in workflow["jobs"]["performance"]
    assert "performance" in workflow["jobs"]["trends"]["needs"]


def test_quality_pipeline_records_ios_environment_evidence() -> None:
    workflow = _workflow(PIPELINE_PATH)

    step = _step(
        workflow,
        "ios-simulator",
        "Check iOS Simulator environment",
    )
    assert "scripts/check_ios_environment.py" in step["run"]
    assert "--output artifacts/ios-environment.json" in step["run"]


def test_weekly_maintenance_runs_from_schedule_or_dispatch() -> None:
    workflow = _workflow(PIPELINE_PATH)

    triggers = workflow.get("on")
    if triggers is None:
        triggers = next(
            value
            for value in workflow.values()
            if isinstance(value, dict) and "schedule" in value
        )
    assert isinstance(triggers, dict)
    assert {"cron": "0 19 * * 0"} in triggers["schedule"]

    job = workflow["jobs"]["weekly-maintenance"]
    assert "workflow_dispatch" in job["if"]
    assert "schedule" in job["if"]
    scan = _step(workflow, "weekly-maintenance", "Scan weekly evidence")
    assert "ai.agents.weekly_maintenance" in scan["run"]
    upload = next(
        step
        for step in job["steps"]
        if step.get("uses") == "actions/upload-artifact@v4"
    )
    assert "artifacts/weekly-maintenance/" in upload["with"]["path"]


def test_ios_cloud_upload_403_becomes_blocked_evidence() -> None:
    workflow = _workflow(IOS_CLOUD_PATH)

    upload = _step(
        workflow,
        "ios-fixture-cloud",
        "Upload fixture to BrowserStack",
    )
    run = upload["run"]
    assert '"$status" = "403"' in run
    assert "ios-cloud-status.json" in run
    assert '"status":"BLOCKED"' in run
    assert "CLOUD_BLOCKED=true" in run

    week19 = _step(
        workflow,
        "ios-fixture-cloud",
        "Run Week 19 acceptance cases",
    )
    assert "env.CLOUD_BLOCKED != 'true'" in week19["if"]


def test_standalone_browserstack_workflows_are_manual_only() -> None:
    workflows_dir = PROJECT_ROOT / ".github" / "workflows"
    discovered: set[str] = set()
    for path in workflows_dir.glob("*.yml"):
        text = path.read_text(encoding="utf-8")
        if "browserstack" not in text.lower() or path.name == "week31-quality-pipeline.yml":
            continue
        discovered.add(path.name)
        workflow = _workflow(path)
        triggers = workflow.get("on")
        if triggers is None:
            triggers = next(
                value
                for value in workflow.values()
                if isinstance(value, dict) and "workflow_dispatch" in value
            )
        assert isinstance(triggers, dict)
        assert set(triggers) == {"workflow_dispatch"}, path.name

    assert discovered == {
        "ios-cloud-sample-smoke.yml",
        "ios-cloud-smoke.yml",
        "ios-fixture-cloud.yml",
        "ios-week21-cloud.yml",
        "ios-week30-cloud-evidence.yml",
        "ios-week30-mobile-performance.yml",
        "ios-week30-weak-network.yml",
    }


def test_quality_pipeline_classifies_cloud_quota_as_blocked() -> None:
    workflow = _workflow(PIPELINE_PATH)

    step = _step(workflow, "ios-cloud", "Run cloud smoke and launch evidence")
    run = step["run"]

    assert "App Automate testing time has expired" in run
    assert "ios-cloud-blocked.txt" in run
    assert "BLOCKED" in run
