"""Collect bounded GitHub Actions job, step, and failed-job log evidence."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import httpx

FAILURE_CONCLUSIONS = {"failure", "cancelled", "timed_out", "startup_failure"}
CAUSE_MARKERS = (
    "modulenotfounderror",
    "connection refused",
    "connection reset",
    "timed out",
    "timeout",
    "process completed with exit code",
    "no space left",
    "permission denied",
    "error:",
)


def summarize_jobs(
    payload: dict[str, Any],
    *,
    logs: dict[int, str] | None = None,
) -> dict[str, Any]:
    """Normalize GitHub job/step information and preserve failure evidence."""

    logs = logs or {}
    jobs: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for raw_job in payload.get("jobs", []):
        if not isinstance(raw_job, dict):
            continue
        job_id = int(raw_job.get("id", 0))
        name = str(raw_job.get("name", f"job-{job_id}"))
        conclusion = str(raw_job.get("conclusion") or "").lower()
        steps: list[dict[str, Any]] = []
        failed_steps: list[str] = []
        for raw_step in raw_job.get("steps", []):
            if not isinstance(raw_step, dict):
                continue
            step_name = str(raw_step.get("name", ""))
            step_conclusion = str(raw_step.get("conclusion") or "").lower()
            steps.append(
                {
                    "number": raw_step.get("number"),
                    "name": step_name,
                    "status": raw_step.get("status"),
                    "conclusion": step_conclusion or None,
                }
            )
            if step_conclusion in FAILURE_CONCLUSIONS:
                failed_steps.append(step_name)

        job_log = logs.get(job_id, "")
        markers = _cause_markers(job_log)
        job = {
            "id": job_id,
            "name": name,
            "status": raw_job.get("status"),
            "conclusion": conclusion or None,
            "started_at": raw_job.get("started_at"),
            "completed_at": raw_job.get("completed_at"),
            "suspected_layer": _suspected_layer(name),
            "failed_steps": failed_steps,
            "log_evidence": bool(job_log),
            "cause_markers": markers,
            "steps": steps,
        }
        jobs.append(job)
        if conclusion in FAILURE_CONCLUSIONS:
            failures.append(job)

    status = "FAILED" if failures else "PASS"
    if not jobs:
        status = "UNKNOWN"
    return {
        "schema_version": 1,
        "status": status,
        "workflow_run_id": payload.get("workflow_run_id"),
        "workflow_name": payload.get("workflow_name"),
        "head_sha": payload.get("head_sha"),
        "total_jobs": len(jobs),
        "failed_jobs": failures,
        "jobs": jobs,
        "automatic_writes": 0,
    }


def collect_actions_evidence(
    *,
    repository: str,
    run_id: str,
    token: str,
    output_dir: Path,
    client: httpx.Client | None = None,
) -> dict[str, Any]:
    """Fetch the current run and persist only normalized evidence files."""

    output_dir.mkdir(parents=True, exist_ok=True)
    log_dir = output_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    headers = {
        "Accept": "application/vnd.github+json",
        "Authorization": f"Bearer {token}",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    owns_client = client is None
    active_client = client or httpx.Client(
        base_url="https://api.github.com",
        headers=headers,
        timeout=30.0,
        follow_redirects=True,
        trust_env=False,
    )
    try:
        run_response = active_client.get(f"/repos/{repository}/actions/runs/{run_id}")
        run_response.raise_for_status()
        run_payload = run_response.json()
        jobs_response = active_client.get(
            f"/repos/{repository}/actions/runs/{run_id}/jobs",
            params={"per_page": 100, "filter": "latest"},
        )
        jobs_response.raise_for_status()
        jobs_payload = jobs_response.json()
        if not isinstance(run_payload, dict) or not isinstance(jobs_payload, dict):
            raise ValueError("GitHub Actions API returned an unexpected shape")
        normalized_run = {
            "workflow_run_id": run_id,
            "workflow_name": run_payload.get("name"),
            "head_sha": run_payload.get("head_sha"),
            "jobs": jobs_payload.get("jobs", []),
        }
        logs: dict[int, str] = {}
        for job in normalized_run["jobs"]:
            if not isinstance(job, dict):
                continue
            conclusion = str(job.get("conclusion") or "").lower()
            if conclusion not in FAILURE_CONCLUSIONS:
                continue
            job_id = int(job.get("id", 0))
            log_response = active_client.get(
                f"/repos/{repository}/actions/jobs/{job_id}/logs"
            )
            if log_response.status_code >= 400:
                continue
            bounded = log_response.text[:100_000]
            logs[job_id] = bounded
            (log_dir / f"{job_id}.log").write_text(bounded, encoding="utf-8")
        summary = summarize_jobs(normalized_run, logs=logs)
        summary["repository"] = repository
        summary["log_directory"] = str(log_dir)
        (output_dir / "jobs.json").write_text(
            json.dumps(summary, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        return summary
    finally:
        if owns_client:
            active_client.close()


def _cause_markers(log: str) -> list[str]:
    normalized = log.casefold()
    return [marker for marker in CAUSE_MARKERS if marker in normalized][:10]


def _suspected_layer(job_name: str) -> str:
    normalized = job_name.casefold()
    for token, layer in (
        ("mysql", "database"),
        ("postgres", "database"),
        ("compose", "api"),
        ("sut", "api"),
        ("api", "api"),
        ("android", "android"),
        ("ios", "ios"),
        ("performance", "performance"),
        ("defect", "quality"),
        ("golden", "quality"),
        ("ai ", "quality"),
        ("agent", "quality"),
        ("weekly", "quality"),
        ("quality", "quality"),
    ):
        if token in normalized:
            return layer
    return "infrastructure"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repository", default=os.getenv("GITHUB_REPOSITORY"))
    parser.add_argument("--run-id", default=os.getenv("GITHUB_RUN_ID"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--fail-on-error", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token or not args.repository or not args.run_id:
        raise SystemExit("GITHUB_TOKEN, GITHUB_REPOSITORY, and GITHUB_RUN_ID are required")
    summary = collect_actions_evidence(
        repository=args.repository,
        run_id=args.run_id,
        token=token,
        output_dir=args.output,
    )
    print(
        f"github-actions status={summary['status']} "
        f"jobs={summary['total_jobs']} failed={len(summary['failed_jobs'])}"
    )
    if args.fail_on_error and summary["status"] != "PASS":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
