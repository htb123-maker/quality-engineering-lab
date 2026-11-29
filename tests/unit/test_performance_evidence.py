"""Performance monitor evidence reads Locust history and resource samples."""

from __future__ import annotations

import json
from pathlib import Path

from ai.agents.performance_evidence import summarize_performance_evidence


def _write_run(root: Path) -> Path:
    run = root / "performance" / "smoke" / "run-01"
    run.mkdir(parents=True)
    (run / "result.json").write_text(
        json.dumps({"slo_passed": True, "observed": {"p95_response_time_ms": 10}}),
        encoding="utf-8",
    )
    (run / "locust_stats_history.csv").write_text(
        (
            "Timestamp,User Count,Requests/s,95%,Total Failure Count\n"
            "1,2,10.0,20,0\n"
            "2,4,20.0,30,0\n"
        ),
        encoding="utf-8",
    )
    (run / "resources.csv").write_text(
        (
            "timestamp,run_id,profile,service,cpu_percent,memory_usage_bytes,"
            "memory_limit_bytes,network_io_bytes,block_io_bytes\n"
            "t,r,p,api,10,100,1000,10,20\n"
            "t,r,p,postgres,20,200,1000,20,30\n"
        ),
        encoding="utf-8",
    )
    (run / "locust_failures.csv").write_text(
        "Method,Name,Error,Occurrences,First Seen,Last Seen\n",
        encoding="utf-8",
    )
    return run


def test_performance_evidence_correlates_locust_and_resources(
    tmp_path: Path,
) -> None:
    _write_run(tmp_path)

    evidence = summarize_performance_evidence(tmp_path)

    assert evidence["status"] == "PASS"
    assert evidence["locust"]["samples"] == 2
    assert evidence["locust"]["peak_users"] == 4
    assert evidence["locust"]["max_p95_ms"] == 30
    assert evidence["resources"]["api"]["cpu_percent"] == 10
    assert evidence["failure_rows"] == 0


def test_missing_history_fails_closed(tmp_path: Path) -> None:
    run = _write_run(tmp_path)
    (run / "locust_stats_history.csv").unlink()

    evidence = summarize_performance_evidence(tmp_path)

    assert evidence["status"] == "INSUFFICIENT_EVIDENCE"
    assert "locust_stats_history.csv" in evidence["reason"]
