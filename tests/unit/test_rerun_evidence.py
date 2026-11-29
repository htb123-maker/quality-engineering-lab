"""pytest rerun evidence persists only intermediate rerun reports."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from qa_core.plugins.rerun_evidence import RerunEvidencePlugin
from qa_core.reporting import RerunObservation


def test_plugin_writes_only_rerun_attempts(tmp_path: Path) -> None:
    path = tmp_path / "reruns.jsonl"
    plugin = RerunEvidencePlugin(path)

    plugin.pytest_runtest_logreport(
        SimpleNamespace(
            outcome="rerun",
            nodeid="tests.example::test_flaky",
            when="call",
            rerun=1,
            longreprtext="AssertionError: temporary state",
        )
    )
    plugin.pytest_runtest_logreport(
        SimpleNamespace(
            outcome="passed",
            nodeid="tests.example::test_flaky",
            when="call",
            rerun=1,
            longreprtext="",
        )
    )

    lines = path.read_text(encoding="utf-8").splitlines()
    event = RerunObservation.model_validate_json(lines[0])
    assert len(lines) == 1
    assert event.node_id == "tests.example::test_flaky"
    assert event.rerun_index == 1
    assert "temporary state" in event.failure_signature
