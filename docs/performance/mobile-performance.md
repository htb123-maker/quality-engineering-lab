# Mobile Performance Evidence

Mobile performance uses platform telemetry and device-side commands. Appium is
the interaction layer; it is not the measurement source.

## 1. Measurement Model

```text
Source-controlled fixture
-> ADB lifecycle commands
-> real UI interaction
-> Android platform counters
-> structured JSON evidence
-> explicit PASS / PARTIAL / FAILED / DEFERRED
```

Week 30 currently implements the Android path:

| Signal | Source | What it answers |
| --- | --- | --- |
| Cold launch | `am start -W -S` | How long ActivityManager reports for a stopped-process launch |
| Warm launch | HOME, then `am start -W` | How long ActivityManager reports for a background-to-front launch |
| Jank | `dumpsys gfxinfo <package>` | How many rendered frames missed their deadline |
| Memory | `dumpsys meminfo <package>` | Current PSS and RSS footprint |
| CPU | `/proc/<pid>/stat` over a measured window | Process CPU use during real taps |
| Battery | `dumpsys battery` | Power context, not a controlled energy experiment |
| Network health | Fixture UI plus `adb reverse` and Toxiproxy | Healthy request, forced timeout, and recovery |

## 2. Interaction Rule

Never accept `0% jank` when `Total frames rendered` is zero. No rendered sample
means no jank conclusion. The collector locates `fixture-counter` in the live UI
tree and taps its center 40 times after resetting graphics statistics.

## 3. Result Recording

The canonical evidence contains:

- device manufacturer, model, Android release/API, build fingerprint, display;
- app package, Activity, version, and installed path;
- every launch sample and its p50/p95/min/max;
- background focus before and after resume;
- frame and jank counters, plus missed-vsync and slow-frame reasons;
- PSS/RSS and category memory values;
- process CPU, online CPU count, and measurement duration;
- battery start/end context and whether energy delta is interpretable;
- machine checks, limitations, weak-network status, and iOS status.

The Week 30 run is recorded in
[`reports/weekly/WEEK-30.md`](../../reports/weekly/WEEK-30.md).

## 4. Current Acceptance Boundary

The Android fixture now owns a deterministic network journey. It calls the SUT
health endpoint through device-local port `18100`; `adb reverse` maps that port
to the host Toxiproxy listener. The verifier records baseline, forced timeout,
and recovery states.

This is controlled latency on the client-facing proxy, not packet loss. AVD
evidence also does not model a real radio, handover, or OEM network policy.

Battery energy likewise needs a controlled unplugged run with a stable starting
level, fixed brightness, radio state, and a meaningful observation window. A USB
powered snapshot is retained as context but is not promoted to an energy result.

iOS startup, Instruments, `xctrace`, and MetricKit remain `DEFERRED` until a
macOS runner or physical iOS device is attached.

## 5. Reproducible Run

```powershell
.\scripts\collect_android_mobile_performance.ps1 `
  -Serial <serial> `
  -WeakNetworkEvidence artifacts\performance\week30\android\weak-network.json `
  -Output artifacts\performance\week30\android\mobile-performance.json
```

Read the generated JSON `status` and `checks`; do not infer a result from the
process exit code alone.

Run the network dependency first:

```powershell
.\scripts\start_performance_sut.ps1 -FaultInjection
.\scripts\verify_android_weak_network.ps1 `
  -Serial <serial> `
  -Output artifacts\performance\week30\android\weak-network.json
```

AOSP ATD images currently return `0 frames` from `gfxinfo`. Their launch,
recovery, memory, CPU, and network evidence remain useful, but the rendered-frame
check must stay `FAILED` or `BLOCKED` on that image.
