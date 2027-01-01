# Community App Release Acceptance

## Purpose

The lab contains deterministic fixture apps and a local SUT. Those prove the
automation framework, but they do not show how the framework behaves against a
published third-party mobile release.

The first community target is Tasks.org for Android. It is a real open-source
task manager distributed through Google Play and F-Droid, with stable offline
business flows and a GPL-3.0 license.

## Evidence Chain

```mermaid
flowchart LR
    R["GitHub Release APK<br/>tasks/tasks 15.16.1"] --> V["SHA-256 verification"]
    V --> E["API 35 Android emulator"]
    E --> T["Appium business journey"]
    T --> J["JUnit + Allure + screenshots"]
    J --> S["community-app-result.json"]
    S --> P["Pages read-only console"]
```

The downloaded APK is a runtime input and is never committed. The configured
digest is checked before installation. The result file records the installed
version, APK digest, device metadata, business checkpoints, boundaries and
screenshots.

## Business Scope

The acceptance journey covers:

1. Offline first launch without an account or sync provider.
2. Task creation with a due date, priority, tag and two subtasks.
3. Tag and keyword search over the created task.
4. Subtask completion and parent progress recalculation.
5. Process termination and restart to verify local persistence.
6. Parent-task completion and movement into Completed history.

The target is a published community app, not an owned production product. The
suite performs functional black-box checks only. It does not run production
load, account sync or third-party destructive actions.

## Publishing

`week31-quality-pipeline.yml` runs the acceptance on a `google_apis` API 35
emulator and uploads `week31-community-app`. The Pages workflow downloads that
artifact from the successful Quality Pipeline run, validates it, copies the
screenshots into the generated site and never commits generated images to Git.
