"""Verify the Android fixture API journey through Toxiproxy faults."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import httpx

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PACKAGES_DIR = PROJECT_ROOT / "packages"
if str(PACKAGES_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGES_DIR))

from qa_core.performance import (  # noqa: E402
    NetworkUiState,
    parse_network_ui_state,
    parse_ui_bounds,
)
from qa_core.resilience.toxiproxy import (  # noqa: E402
    ToxiproxyClient,
    latency_toxic,
)

DEFAULT_PACKAGE = "com.example.qaweek15"
DEFAULT_ACTIVITY = ".MainActivity"
DEFAULT_DEVICE_PROXY_PORT = 18100
DEFAULT_LATENCY_MS = 5_000


def resolve_adb() -> str:
    """Resolve ADB from ``ANDROID_HOME`` or ``PATH``."""

    android_home = os.environ.get("ANDROID_HOME")
    if android_home:
        candidate = Path(android_home) / "platform-tools" / "adb.exe"
        if candidate.is_file():
            return str(candidate)
    executable = shutil.which("adb")
    if executable is None:
        raise FileNotFoundError("adb was not found in ANDROID_HOME or PATH")
    return executable


class AdbClient:
    """Explicit ADB wrapper for one device."""

    def __init__(self, adb: str, serial: str) -> None:
        self.adb = adb
        self.serial = serial

    def run(
        self,
        *arguments: str,
        timeout_seconds: float = 60,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [self.adb, "-s", self.serial, *arguments],
            capture_output=True,
            check=False,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout_seconds,
        )

    def shell(self, *arguments: str, timeout_seconds: float = 60) -> str:
        result = self.run(
            "shell",
            *arguments,
            timeout_seconds=timeout_seconds,
        )
        output = "\n".join(
            part.strip() for part in (result.stdout, result.stderr) if part.strip()
        )
        if result.returncode != 0:
            raise RuntimeError(
                f"adb shell {' '.join(arguments)} failed with "
                f"exit code {result.returncode}: {output}"
            )
        return output


@dataclass(frozen=True)
class StageResult:
    """One UI request stage and its observed state."""

    name: str
    expected_state: str
    observed: NetworkUiState
    elapsed_ms: int
    passed: bool

    def as_payload(self) -> dict[str, Any]:
        duration_match = re.search(r"(\d+) ms", self.observed.text)
        return {
            "name": self.name,
            "expected_state": self.expected_state,
            "observed_state": self.observed.state,
            "text": self.observed.text,
            "reported_duration_ms": (
                int(duration_match.group(1)) if duration_match is not None else None
            ),
            "ui_poll_elapsed_ms": self.elapsed_ms,
            "passed": self.passed,
        }


def dump_ui(adb: AdbClient) -> str:
    """Return the current visible UI hierarchy."""

    remote_path = "/sdcard/qa-weak-network-window.xml"
    adb.shell("uiautomator", "dump", remote_path, timeout_seconds=30)
    xml_text = adb.shell("cat", remote_path, timeout_seconds=20)
    adb.shell("rm", remote_path)
    return xml_text


def wait_for_state(
    adb: AdbClient,
    *,
    expected_state: str,
    timeout_seconds: float,
) -> tuple[NetworkUiState, int]:
    """Wait for the fixture to publish one machine-readable network state."""

    started_at = time.monotonic()
    last_observed: NetworkUiState | None = None
    while time.monotonic() - started_at < timeout_seconds:
        try:
            last_observed = parse_network_ui_state(dump_ui(adb))
        except (RuntimeError, ValueError):
            last_observed = None
        else:
            if last_observed.state == expected_state:
                return last_observed, round(
                    (time.monotonic() - started_at) * 1_000
                )
        time.sleep(0.2)

    actual = last_observed.state if last_observed is not None else "<missing>"
    raise TimeoutError(
        f"network state did not become {expected_state!r}; last observed={actual!r}"
    )


def tap_network_action(adb: AdbClient) -> None:
    """Tap the visible network-call button."""

    bounds = parse_ui_bounds(dump_ui(adb), "fixture-network-call")
    adb.shell(
        "input",
        "tap",
        str(bounds.center_x),
        str(bounds.center_y),
    )


def run_stage(
    adb: AdbClient,
    *,
    name: str,
    expected_state: str,
    timeout_seconds: float,
    before_tap: Callable[[], None] | None = None,
) -> StageResult:
    """Execute one request and retain the last state if it misses the target."""

    if before_tap is not None:
        before_tap()
    started_at = time.monotonic()
    tap_network_action(adb)
    try:
        observed, wait_ms = wait_for_state(
            adb,
            expected_state=expected_state,
            timeout_seconds=timeout_seconds,
        )
    except TimeoutError:
        try:
            observed = parse_network_ui_state(dump_ui(adb))
        except (RuntimeError, ValueError):
            observed = NetworkUiState(
                state="missing",
                text="",
                bounds=parse_ui_bounds(
                    '<hierarchy><node content-desc="fixture-network-call" '
                    'bounds="[0,0][1,1]" /></hierarchy>',
                    "fixture-network-call",
                ),
            )
        return StageResult(
            name=name,
            expected_state=expected_state,
            observed=observed,
            elapsed_ms=round((time.monotonic() - started_at) * 1_000),
            passed=False,
        )
    return StageResult(
        name=name,
        expected_state=expected_state,
        observed=observed,
        elapsed_ms=wait_ms,
        passed=True,
    )


def wait_for_control_api(
    control_url: str,
    *,
    timeout_seconds: float,
) -> None:
    """Wait until the Toxiproxy control endpoint is ready."""

    deadline = time.monotonic() + timeout_seconds
    last_error = ""
    while time.monotonic() < deadline:
        try:
            response = httpx.get(f"{control_url.rstrip('/')}/proxies", timeout=2)
            response.raise_for_status()
            return
        except httpx.HTTPError as exc:
            last_error = str(exc)
            time.sleep(0.5)
    raise RuntimeError(f"Toxiproxy control API was not ready: {last_error}")


def wait_for_proxy_health(
    url: str,
    *,
    timeout_seconds: float,
) -> httpx.Response:
    """Wait for a newly-created proxy listener to accept one complete request."""

    deadline = time.monotonic() + timeout_seconds
    last_error = ""
    while time.monotonic() < deadline:
        try:
            response = httpx.get(url, timeout=3)
            response.raise_for_status()
            return response
        except httpx.HTTPError as exc:
            last_error = str(exc)
            time.sleep(0.3)
    raise RuntimeError(f"Toxiproxy health proxy was not ready: {last_error}")


def collect_device(adb: AdbClient) -> dict[str, str]:
    """Collect stable device identity fields."""

    return {
        "serial": adb.serial,
        "manufacturer": adb.shell("getprop", "ro.product.manufacturer").strip(),
        "model": adb.shell("getprop", "ro.product.model").strip(),
        "android_release": adb.shell(
            "getprop",
            "ro.build.version.release",
        ).strip(),
        "android_sdk": adb.shell("getprop", "ro.build.version.sdk").strip(),
        "build_fingerprint": adb.shell(
            "getprop",
            "ro.build.fingerprint",
        ).strip(),
    }


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    """Parse collector options."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serial", required=True)
    parser.add_argument("--package", default=DEFAULT_PACKAGE)
    parser.add_argument("--activity", default=DEFAULT_ACTIVITY)
    parser.add_argument(
        "--control-url",
        default="http://127.0.0.1:18474",
    )
    parser.add_argument("--proxy-name", default="android-weak-network")
    parser.add_argument(
        "--proxy-listen",
        default=f"0.0.0.0:{DEFAULT_DEVICE_PROXY_PORT}",
    )
    parser.add_argument("--proxy-upstream", default="api:8000")
    parser.add_argument("--latency-ms", type=int, default=DEFAULT_LATENCY_MS)
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(
            "artifacts/performance/week30/android/weak-network.json"
        ),
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    """Run baseline, latency fault, and recovery through the Android UI."""

    args = parse_args(argv)
    if args.latency_ms < 1:
        raise ValueError("latency-ms must be positive")

    adb = AdbClient(resolve_adb(), args.serial)
    state = adb.run("get-state", timeout_seconds=10).stdout.strip()
    if state != "device":
        raise RuntimeError(
            f"Android device {args.serial} is not ready; expected 'device', got {state!r}"
        )

    wait_for_control_api(args.control_url, timeout_seconds=30)
    device = collect_device(adb)
    component = f"{args.package}/{args.activity}"
    result: dict[str, Any] = {
        "schema_version": 1,
        "collected_at_utc": datetime.now(UTC).isoformat(),
        "status": "FAILED",
        "platform": "android",
        "device": device,
        "app": {
            "package": args.package,
            "activity": args.activity,
            "device_endpoint": f"http://127.0.0.1:{DEFAULT_DEVICE_PROXY_PORT}",
        },
        "fault_injection": {
            "provider": "toxiproxy",
            "control_url": args.control_url,
            "proxy_name": args.proxy_name,
            "latency_ms": args.latency_ms,
        },
        "stages": [],
        "checks": [],
        "limitations": [
            "The AVD exercises emulator networking through adb reverse, not a real radio.",
            (
                "The timeout is intentionally triggered by downstream latency; "
                "this is not packet loss."
            ),
            (
                "The fixture health request is a deterministic dependency check, "
                "not a full business journey."
            ),
        ],
    }

    toxic_name = "weak-network-latency"
    proxy = None
    try:
        adb.run("reverse", "--remove", f"tcp:{DEFAULT_DEVICE_PROXY_PORT}")
        reverse = adb.run(
            "reverse",
            f"tcp:{DEFAULT_DEVICE_PROXY_PORT}",
            f"tcp:{DEFAULT_DEVICE_PROXY_PORT}",
        )
        if reverse.returncode != 0:
            raise RuntimeError(reverse.stderr.strip() or reverse.stdout.strip())

        with ToxiproxyClient(args.control_url) as toxiproxy:
            proxy = toxiproxy.ensure_proxy(
                name=args.proxy_name,
                listen=args.proxy_listen,
                upstream=args.proxy_upstream,
            )
            toxiproxy.remove_toxic(args.proxy_name, toxic_name)
            toxiproxy.set_proxy_enabled(args.proxy_name, enabled=True)
            host_probe = wait_for_proxy_health(
                f"http://127.0.0.1:{DEFAULT_DEVICE_PROXY_PORT}/health/live",
                timeout_seconds=15,
            )
            result["host_proxy_probe"] = {
                "status_code": host_probe.status_code,
                "body": host_probe.json(),
            }

            adb.shell("input", "keyevent", "224")
            adb.shell("wm", "dismiss-keyguard")
            adb.shell("am", "force-stop", args.package)
            adb.shell("am", "start", "-W", "-n", component, timeout_seconds=90)

            baseline = run_stage(
                adb,
                name="baseline",
                expected_state="ok",
                timeout_seconds=10,
            )
            result["stages"].append(baseline.as_payload())

            def apply_latency() -> None:
                toxiproxy.add_toxic(
                    args.proxy_name,
                    latency_toxic(
                        latency_ms=args.latency_ms,
                        name=toxic_name,
                    ),
                )

            degraded = run_stage(
                adb,
                name="latency_degraded",
                expected_state="timeout",
                timeout_seconds=10,
                before_tap=apply_latency,
            )
            result["stages"].append(degraded.as_payload())

            def clear_latency() -> None:
                toxiproxy.remove_toxic(args.proxy_name, toxic_name)

            recovered = run_stage(
                adb,
                name="recovered",
                expected_state="ok",
                timeout_seconds=10,
                before_tap=clear_latency,
            )
            result["stages"].append(recovered.as_payload())
            toxiproxy.remove_toxic(args.proxy_name, toxic_name)

        checks = [
            {
                "name": "host_proxy_health",
                "passed": result["host_proxy_probe"]["status_code"] == 200,
                "actual": result["host_proxy_probe"]["status_code"],
                "threshold": 200,
            },
            {
                "name": "baseline_ok",
                "passed": (
                    baseline.passed
                    and baseline.as_payload()["reported_duration_ms"] is not None
                    and baseline.as_payload()["reported_duration_ms"] <= 1_500
                ),
                "actual": baseline.as_payload(),
                "threshold": "state=ok and reported_duration_ms <= 1500",
            },
            {
                "name": "latency_timeout_observed",
                "passed": (
                    degraded.passed
                    and degraded.as_payload()["reported_duration_ms"] is not None
                    and degraded.as_payload()["reported_duration_ms"] >= 1_000
                ),
                "actual": degraded.as_payload(),
                "threshold": "state=timeout and reported_duration_ms >= 1000",
            },
            {
                "name": "recovery_ok",
                "passed": (
                    recovered.passed
                    and recovered.as_payload()["reported_duration_ms"] is not None
                    and recovered.as_payload()["reported_duration_ms"] <= 1_500
                ),
                "actual": recovered.as_payload(),
                "threshold": "state=ok and reported_duration_ms <= 1500",
            },
        ]
        result["proxy"] = proxy.model_dump(mode="json")
        result["checks"] = checks
        result["status"] = (
            "PASS" if all(check["passed"] for check in checks) else "FAILED"
        )
    finally:
        try:
            with ToxiproxyClient(args.control_url) as toxiproxy:
                toxiproxy.remove_toxic(args.proxy_name, toxic_name)
        except (httpx.HTTPError, OSError, ValueError):
            pass
        adb.run("reverse", "--remove", f"tcp:{DEFAULT_DEVICE_PROXY_PORT}")
        adb.shell("am", "force-stop", args.package)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(
        json.dumps(
            {"status": result["status"], "output": str(args.output)},
            indent=2,
        )
    )
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
