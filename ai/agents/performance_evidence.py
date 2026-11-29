"""Summarize Locust, failure, and container-resource performance evidence."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from qa_core.performance import summarize_resource_csvs


def summarize_performance_evidence(artifacts_root: Path) -> dict[str, Any]:
    """Read one measured performance run and preserve its evidence boundaries."""

    run_dir = find_performance_run(artifacts_root)
    if run_dir is None:
        return {
            "status": "INSUFFICIENT_EVIDENCE",
            "reason": "no result.json containing slo_passed was found",
            "evidence_paths": [],
        }

    result_path = run_dir / "result.json"
    history_path = run_dir / "locust_stats_history.csv"
    resources_path = run_dir / "resources.csv"
    failures_path = run_dir / "locust_failures.csv"
    missing = [
        path.name
        for path in (history_path, resources_path, failures_path)
        if not path.is_file()
    ]
    if missing:
        return {
            "status": "INSUFFICIENT_EVIDENCE",
            "reason": f"performance run is missing: {', '.join(missing)}",
            "evidence_paths": [str(result_path)],
            "run_directory": str(run_dir),
        }

    result: dict[str, Any] = json.loads(result_path.read_text(encoding="utf-8"))
    history = _history_summary(history_path)
    resources = summarize_resource_csvs((resources_path,))
    failure_rows = _failure_rows(failures_path)
    resource_candidates = sorted(
        service
        for service, values in resources.items()
        if values.get("cpu_percent", 0.0) >= 80.0
    )
    status = (
        "PASS"
        if bool(result.get("slo_passed"))
        and history["samples"] > 0
        and failure_rows == 0
        else "FAILED"
    )
    return {
        "status": status,
        "reason": (
            "SLO, plan, Locust history, failures, and resources are present"
            if status == "PASS"
            else "performance evidence contains a failed SLO or failure rows"
        ),
        "run_directory": str(run_dir),
        "result": result,
        "locust": history,
        "failure_rows": failure_rows,
        "resources": resources,
        "high_cpu_services": resource_candidates,
        "evidence_paths": [
            str(result_path),
            str(history_path),
            str(resources_path),
            str(failures_path),
        ],
    }


def find_performance_run(artifacts_root: Path) -> Path | None:
    """Find a result file by its schema rather than a generic file name."""

    candidates = sorted(
        artifacts_root.rglob("result.json"),
        key=lambda path: (len(path.parts), str(path)),
    )
    for path in candidates:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError):
            continue
        if isinstance(payload, dict) and "slo_passed" in payload:
            return path.parent
    return None


def _history_summary(path: Path) -> dict[str, float | int]:
    with path.open(newline="", encoding="utf-8") as file_handle:
        rows = list(csv.DictReader(file_handle))
    numeric_rows = [row for row in rows if row.get("User Count", "").strip()]
    return {
        "samples": len(numeric_rows),
        "peak_users": max((float(row.get("User Count", 0)) for row in numeric_rows), default=0),
        "max_requests_per_second": max(
            (float(row.get("Requests/s", 0)) for row in numeric_rows),
            default=0.0,
        ),
        "max_p95_ms": max(
            (
                float(row["95%"])
                for row in numeric_rows
                if row.get("95%", "").replace(".", "", 1).isdigit()
            ),
            default=0.0,
        ),
        "total_failures": int(
            max((float(row.get("Total Failure Count", 0)) for row in numeric_rows), default=0)
        ),
    }


def _failure_rows(path: Path) -> int:
    with path.open(newline="", encoding="utf-8") as file_handle:
        return sum(1 for row in csv.DictReader(file_handle) if row)
