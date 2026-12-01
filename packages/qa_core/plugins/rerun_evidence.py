"""Persist bounded pytest-rerunfailures events as machine-readable evidence."""

from __future__ import annotations

import importlib
import json
import os
from pathlib import Path
from typing import Any

import pytest

from qa_core.reporting import RerunObservation

_PLUGIN_NAME = "qa-rerun-evidence"


def pytest_addoption(parser: pytest.Parser) -> None:
    """Expose the rerun evidence file as an explicit pytest option."""

    group = parser.getgroup("quality-engineering-lab")
    default = Path("artifacts") / "reruns" / _job_name() / "reruns.jsonl"
    group.addoption(
        "--rerun-evidence-path",
        action="store",
        default=str(default),
        help="Append-only JSONL path for pytest-rerunfailures evidence.",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register one writer per pytest process."""

    raw_path = str(config.getoption("--rerun-evidence-path")).strip()
    if not raw_path:
        return
    plugin = RerunEvidencePlugin(Path(raw_path))
    config.pluginmanager.register(plugin, _PLUGIN_NAME)


class RerunEvidencePlugin:
    """Write only intermediate ``rerun`` reports, never successful attempts."""

    def __init__(self, path: Path) -> None:
        self._path = path

    def pytest_runtest_logreport(self, report: Any) -> None:
        if report.outcome != "rerun":
            return
        signature = " ".join(report.longreprtext.split())
        if not signature:
            signature = "pytest marked the attempt as rerun without longrepr"
        observation = RerunObservation(
            node_id=report.nodeid,
            phase=report.when,
            rerun_index=max(1, int(getattr(report, "rerun", 1) or 1)),
            failure_signature=signature[:500],
            run_id=_run_id(),
            worker_id=os.getenv("PYTEST_XDIST_WORKER"),
        )
        _append_json_line(self._path, observation.model_dump(mode="json"))


def _append_json_line(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(payload, ensure_ascii=True, sort_keys=True)
    with _locked(path):
        descriptor = os.open(path, os.O_APPEND | os.O_CREAT | os.O_WRONLY, 0o600)
        try:
            os.write(descriptor, f"{line}\n".encode())
        finally:
            os.close(descriptor)


class _locked:
    def __init__(self, path: Path) -> None:
        self._lock_path = path.with_suffix(f"{path.suffix}.lock")
        self._file: Any = None

    def __enter__(self) -> None:
        self._file = self._lock_path.open("a+b")
        if os.name == "nt":
            api = importlib.import_module("msvcrt")
            self._file.seek(0)
            api.locking(self._file.fileno(), api.LK_LOCK, 1)
        else:
            api = importlib.import_module("fcntl")
            api.flock(self._file.fileno(), api.LOCK_EX)

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: object,
    ) -> None:
        if self._file is None:
            return
        if os.name == "nt":
            api = importlib.import_module("msvcrt")
            self._file.seek(0)
            api.locking(self._file.fileno(), api.LK_UNLCK, 1)
        else:
            api = importlib.import_module("fcntl")
            api.flock(self._file.fileno(), api.LOCK_UN)
        self._file.close()


def _job_name() -> str:
    raw = os.getenv("GITHUB_JOB") or "local"
    safe = "".join(character for character in raw if character.isalnum() or character in "-_")
    return safe or "local"


def _run_id() -> str:
    return (
        os.getenv("PYTEST_XDIST_TESTRUNUID")
        or os.getenv("GITHUB_RUN_ID")
        or "local"
    )
