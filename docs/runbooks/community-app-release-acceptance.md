# Community App Release Acceptance Runbook

## Target

Fixed target metadata lives in `configs/community-app-tasks.yaml`.

```text
App: Tasks.org
Repository: tasks/tasks
Release: 15.16.1
Asset: tasks-fdroid-15.16.1.apk
Package: org.tasks
License: GPL-3.0
```

The GitHub Release asset digest is recorded in the repository config. A digest
mismatch must fail before the APK is installed.

## Local Run

Prepare an API 35 emulator and Appium with UiAutomator2, then download the APK
to the ignored `artifacts/community-app/` directory.

```powershell
gh release download 15.16.1 `
  -R tasks/tasks `
  -p tasks-fdroid-15.16.1.apk `
  -D artifacts\community-app

$env:QA_REQUIRE_COMMUNITY_APP = "1"
$env:QA_ANDROID_UDID = "emulator-5554"
$env:QA_ANDROID_DEVICE_NAME = "Pixel_API_35_AOSP_ATD"
$env:QA_COMMUNITY_APP_APK = "D:\path\to\tasks-fdroid-15.16.1.apk"

uv run pytest tests\community_app -q `
  --alluredir=artifacts\allure-community-app `
  --junitxml=artifacts\community-app\junit.xml
```

Expected generated evidence:

```text
artifacts/community-app/community-app-result.json
artifacts/community-app/junit.xml
artifacts/community-app/screenshots/*.png
artifacts/allure-community-app/
```

## CI and Pages

The `Community app release acceptance (Tasks.org)` job downloads and verifies
the fixed release, boots a `google_apis` API 35 emulator and runs the suite.
The artifact is `week31-community-app`.

`Demo Console Pages` downloads that artifact and refuses to publish a PASS
community section when the result, installed version, APK digest, cases or
screenshots are missing. Generated screenshots appear under the
`真实 App 验收` view and are not committed to Git.

## Failure Triage

- APK digest mismatch: stop; do not install or update the configured digest
  without checking the upstream release asset digest.
- Onboarding or English labels differ: inspect the pinned release and update
  locators without changing the asserted business behavior.
- Screenshot is blank: verify the CI uses a rendering emulator image such as
  `google_apis`; AOSP ATD headless screenshots can be black.
- No result artifact: treat the release acceptance as `FAILED`, not `PASS`.
