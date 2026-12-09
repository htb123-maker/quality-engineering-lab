"""Android weak-network evidence integration contracts."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
SCRIPT_PATH = PROJECT_ROOT / "scripts" / "verify_android_weak_network.py"


def load_collector_module() -> Any:
    spec = importlib.util.spec_from_file_location(
        "verify_android_weak_network",
        SCRIPT_PATH,
    )
    if spec is None or spec.loader is None:
        raise AssertionError("weak-network collector module could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_stage_payload_separates_app_duration_from_ui_polling() -> None:
    module = load_collector_module()
    observed = module.NetworkUiState(
        state="timeout",
        text="Network: timeout after 1211 ms",
        bounds=module.parse_ui_bounds(
            '<hierarchy><node content-desc="fixture-network-call" '
            'bounds="[0,0][10,10]" /></hierarchy>',
            "fixture-network-call",
        ),
    )

    payload = module.StageResult(
        name="latency_degraded",
        expected_state="timeout",
        observed=observed,
        elapsed_ms=2200,
        passed=True,
    ).as_payload()

    assert payload["reported_duration_ms"] == 1211
    assert payload["ui_poll_elapsed_ms"] == 2200


def test_mobile_collector_rejects_weak_network_evidence_from_other_device() -> None:
    collector_path = PROJECT_ROOT / "scripts" / "collect_android_mobile_performance.py"
    spec = importlib.util.spec_from_file_location(
        "collect_android_mobile_performance",
        collector_path,
    )
    if spec is None or spec.loader is None:
        raise AssertionError("mobile collector module could not be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    evidence_path = PROJECT_ROOT / ".tmp-pytest" / "weak-network-contract.json"
    evidence_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        evidence_path.write_text(
            json.dumps(
                {
                    "platform": "android",
                    "status": "PASS",
                    "device": {"serial": "emulator-5554"},
                }
            ),
            encoding="utf-8",
        )

        with pytest.raises(ValueError, match="belongs to device"):
            module.load_weak_network_evidence(
                evidence_path,
                serial="emulator-5556",
            )
    finally:
        evidence_path.unlink(missing_ok=True)
