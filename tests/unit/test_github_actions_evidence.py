"""GitHub Actions runtime evidence keeps failed steps and log markers."""

from __future__ import annotations

from pathlib import Path

import httpx

from ai.agents.github_actions_evidence import (
    collect_actions_evidence,
    summarize_jobs,
)


def test_summary_marks_failed_job_and_step() -> None:
    payload = {
        "workflow_run_id": "42",
        "workflow_name": "Quality Pipeline",
        "head_sha": "abc",
        "jobs": [
            {
                "id": 1,
                "name": "Android Linux emulator smoke",
                "status": "completed",
                "conclusion": "failure",
                "steps": [
                    {"number": 1, "name": "Set up", "status": "completed", "conclusion": "success"},
                    {
                        "number": 2,
                        "name": "Boot Android",
                        "status": "completed",
                        "conclusion": "failure",
                    },
                ],
            }
        ],
    }

    summary = summarize_jobs(
        payload,
        logs={1: "ERROR: emulator timeout\nProcess completed with exit code 1"},
    )

    assert summary["status"] == "FAILED"
    assert summary["failed_jobs"][0]["suspected_layer"] == "android"
    assert summary["failed_jobs"][0]["failed_steps"] == ["Boot Android"]
    assert "error:" in summary["failed_jobs"][0]["cause_markers"]
    assert summary["automatic_writes"] == 0


def test_summary_is_pass_without_terminal_failures() -> None:
    payload = {
        "jobs": [
            {
                "id": 1,
                "name": "Quality gates and governance",
                "status": "completed",
                "conclusion": "success",
                "steps": [],
            },
            {
                "id": 2,
                "name": "Quality trend and evidence index",
                "status": "in_progress",
                "conclusion": None,
                "steps": [],
            },
        ]
    }

    summary = summarize_jobs(payload)

    assert summary["status"] == "PASS"
    assert summary["failed_jobs"] == []


def test_collector_fetches_failed_job_log(tmp_path: Path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/actions/runs/42"):
            return httpx.Response(
                200,
                json={"name": "Quality Pipeline", "head_sha": "abc"},
            )
        if request.url.path.endswith("/actions/runs/42/jobs"):
            return httpx.Response(
                200,
                json={
                    "jobs": [
                        {
                            "id": 9,
                            "name": "MySQL compatibility and dialect tests",
                            "status": "completed",
                            "conclusion": "failure",
                            "steps": [],
                        }
                    ]
                },
            )
        if request.url.path.endswith("/actions/jobs/9/logs"):
            return httpx.Response(200, text="ERROR: MySQL refused connection")
        return httpx.Response(404)

    client = httpx.Client(
        base_url="https://api.github.test",
        transport=httpx.MockTransport(handler),
    )
    summary = collect_actions_evidence(
        repository="owner/repo",
        run_id="42",
        token="secret-token",
        output_dir=tmp_path,
        client=client,
    )
    client.close()

    assert summary["status"] == "FAILED"
    assert summary["failed_jobs"][0]["suspected_layer"] == "database"
    assert (tmp_path / "jobs.json").is_file()
    assert "MySQL refused connection" in (tmp_path / "logs" / "9.log").read_text(
        encoding="utf-8"
    )
