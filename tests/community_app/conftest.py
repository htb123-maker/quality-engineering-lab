"""Fixtures and structured evidence for the Tasks.org release acceptance suite."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import allure
import httpx
import pytest
import yaml
from appium.webdriver.webdriver import WebDriver
from qa_core.config.settings import Settings
from qa_core.driver.android import create_android_driver

_REPORT_KEY: pytest.StashKey[CommunityAppReport] = pytest.StashKey()


def _adb(serial: str, *args: str, check: bool = True) -> str:
    adb = shutil.which("adb")
    if adb is None:
        raise RuntimeError("community app acceptance requires adb on PATH")
    completed = subprocess.run(
        [adb, "-s", serial, *args],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    if check and completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip() or "no output"
        raise RuntimeError(f"adb {' '.join(args)} failed: {detail}")
    return completed.stdout.strip()


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@dataclass
class CommunityAppReport:
    """Mutable report populated by the real-device acceptance journey."""

    config: dict[str, Any]
    output_path: Path
    screenshot_dir: Path
    cases: list[dict[str, Any]] = field(default_factory=list)
    screenshots: list[dict[str, str]] = field(default_factory=list)
    device: dict[str, str] = field(default_factory=dict)
    installed_version: str | None = None
    asset_sha256: str | None = None

    def record_case(self, case_id: str, title: str, detail: str) -> None:
        self.cases.append(
            {
                "id": case_id,
                "title": title,
                "detail": detail,
                "status": "PASS",
            }
        )

    def capture(
        self,
        driver: WebDriver,
        filename: str,
        caption: str,
        case_id: str,
    ) -> str:
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        target = self.screenshot_dir / filename
        target.write_bytes(driver.get_screenshot_as_png())
        relative_path = f"screenshots/{filename}"
        self.screenshots.append(
            {
                "path": relative_path,
                "caption": caption,
                "case_id": case_id,
            }
        )
        allure.attach(
            target.read_bytes(),
            name=filename,
            attachment_type=allure.attachment_type.PNG,
        )
        return relative_path

    def write(self, *, exit_status: int, required: bool) -> None:
        passed = exit_status == 0 and len(self.cases) >= 5 and bool(self.screenshots)
        if passed:
            status = "PASS"
        elif exit_status == 0 and not self.cases and not required:
            status = "NOT RUN"
        else:
            status = "FAILED"
        payload: dict[str, Any] = {
            "schema_version": 1,
            "generated_at": datetime.now(UTC).isoformat(timespec="seconds").replace(
                "+00:00", "Z"
            ),
            "status": status,
            "target": {
                "id": self.config["id"],
                "name": self.config["name"],
                "tagline": self.config["tagline"],
                "repository_url": self.config["repository_url"],
                "release_version": self.config["release_version"],
                "release_tag": self.config["release_tag"],
                "release_url": self.config["release_url"],
                "asset_name": self.config["asset_name"],
                "asset_url": self.config["asset_url"],
                "asset_sha256": self.config["asset_sha256"],
                "license": self.config["license"],
                "platform": self.config["platform"],
                "package": self.config["package"],
                "scope": self.config["scope"],
            },
            "execution": {
                "workflow": "GitHub Actions" if os.getenv("GITHUB_ACTIONS") else "local",
                "run_id": os.getenv("GITHUB_RUN_ID"),
                "commit": os.getenv("GITHUB_SHA"),
                "required": required,
            },
            "device": {
                **self.device,
                "installed_version": self.installed_version,
                "asset_sha256": self.asset_sha256,
            },
            "cases": self.cases,
            "screenshots": self.screenshots,
            "boundaries": [
                "This is an authorized black-box acceptance run against a published "
                "open-source release.",
                "It is not a production load test and does not exercise account sync "
                "or external services.",
            ],
        }
        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        self.output_path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )


@pytest.fixture(scope="session")
def community_app_config(project_root: Path) -> dict[str, Any]:
    path = project_root / "configs" / "community-app-tasks.yaml"
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(payload, dict)
    return payload


@pytest.fixture(scope="session")
def community_app_report(
    request: pytest.FixtureRequest,
    project_root: Path,
    community_app_config: dict[str, Any],
) -> CommunityAppReport:
    output = Path(
        os.getenv(
            "QA_COMMUNITY_APP_REPORT",
            "artifacts/community-app/community-app-result.json",
        )
    )
    if not output.is_absolute():
        output = project_root / output
    screenshot_dir = Path(
        os.getenv(
            "QA_COMMUNITY_APP_SCREENSHOT_DIR",
            str(output.parent / "screenshots"),
        )
    )
    if not screenshot_dir.is_absolute():
        screenshot_dir = project_root / screenshot_dir
    report = CommunityAppReport(
        config=community_app_config,
        output_path=output,
        screenshot_dir=screenshot_dir,
    )
    request.session.stash[_REPORT_KEY] = report
    return report


@pytest.fixture(scope="session")
def community_app_driver(
    settings: Settings,
    community_app_config: dict[str, Any],
    community_app_report: CommunityAppReport,
) -> Iterator[WebDriver]:
    required = os.getenv("QA_REQUIRE_COMMUNITY_APP") == "1"
    serial = settings.android_udid
    try:
        appium_status = httpx.get(
            f"{str(settings.appium_server_url).rstrip('/')}/status",
            timeout=3,
        )
        appium_status.raise_for_status()
        ready = bool(appium_status.json().get("value", {}).get("ready"))
        if not ready:
            raise RuntimeError("Appium server is not ready")
    except (httpx.HTTPError, RuntimeError) as exc:
        if required:
            pytest.fail(f"community app acceptance requires Appium: {exc}")
        pytest.skip(f"community app acceptance requires Appium: {exc}")

    try:
        _adb(serial, "get-state")
    except (OSError, RuntimeError, subprocess.TimeoutExpired) as exc:
        if required:
            pytest.fail(f"community app acceptance requires {serial}: {exc}")
        pytest.skip(f"community app acceptance requires {serial}: {exc}")

    apk_raw = os.getenv("QA_COMMUNITY_APP_APK")
    package = str(community_app_config["package"])
    if apk_raw:
        apk = Path(apk_raw).resolve()
        if not apk.is_file():
            pytest.fail(f"community app APK does not exist: {apk}")
        actual_sha256 = _sha256(apk)
        expected_sha256 = str(community_app_config["asset_sha256"]).lower()
        if actual_sha256 != expected_sha256:
            pytest.fail(
                "community app APK digest mismatch: "
                f"expected {expected_sha256}, got {actual_sha256}"
            )
        community_app_report.asset_sha256 = actual_sha256
        _adb(serial, "install", "-r", str(apk))
    elif "package:" not in _adb(serial, "shell", "pm", "path", package, check=False):
        message = f"{package} is not installed and QA_COMMUNITY_APP_APK is not set"
        if required:
            pytest.fail(message)
        pytest.skip(message)

    _adb(serial, "shell", "cmd", "locale", "set-app-locales", package, "--locales", "en-US")
    _adb(serial, "shell", "pm", "clear", package)
    # Google APIs images show the Android 15 notification prompt on first launch.
    # Pre-grant it so the deterministic offline business journey starts at onboarding.
    _adb(
        serial,
        "shell",
        "pm",
        "grant",
        package,
        "android.permission.POST_NOTIFICATIONS",
        check=False,
    )
    _adb(serial, "shell", "svc", "power", "stayon", "true")
    _adb(serial, "shell", "input", "keyevent", "KEYCODE_WAKEUP")
    _adb(serial, "shell", "wm", "dismiss-keyguard")
    for setting in (
        "window_animation_scale",
        "transition_animation_scale",
        "animator_duration_scale",
    ):
        _adb(serial, "shell", "settings", "put", "global", setting, "0")

    package_dump = _adb(serial, "shell", "dumpsys", "package", package)
    version = next(
        (
            line.split("=", 1)[1].strip()
            for line in package_dump.splitlines()
            if "versionName=" in line
        ),
        None,
    )
    community_app_report.installed_version = version
    community_app_report.device = {
        "model": _adb(serial, "shell", "getprop", "ro.product.model"),
        "android_version": _adb(serial, "shell", "getprop", "ro.build.version.release"),
        "sdk": _adb(serial, "shell", "getprop", "ro.build.version.sdk"),
        "display": _adb(serial, "shell", "wm", "size").split(":", 1)[-1].strip(),
        "udid": serial,
    }

    target_settings = settings.model_copy(
        update={
            "android_app_package": package,
            "android_app_activity": str(community_app_config["launch_activity"]),
        }
    )
    driver = create_android_driver(target_settings)
    try:
        yield driver
    finally:
        driver.quit()


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    report = session.stash.get(_REPORT_KEY, None)
    if report is None:
        return
    required = os.getenv("QA_REQUIRE_COMMUNITY_APP") == "1"
    report.write(exit_status=int(exitstatus), required=required)
    if required and report.cases and exitstatus == 0:
        # A required acceptance run cannot pass without recorded checkpoints.
        if len(report.cases) < 5 or not report.screenshots:
            session.exitstatus = pytest.ExitCode.TESTS_FAILED
