# WEEK-30 - Android 移动性能 / Android Mobile Performance

- 计划 / Plan: Week 30，启动、jank、内存、CPU、电量与弱网
- 计划日期范围 / Planned Date Range: 2026-12-03 to 2026-12-09
- 实际开启日期 / Opened: 2026-11-17，Week 29 完成门核对后提前开启
- 实际完成日期 / Completed: 尚未完成 / Not complete
- 当前工作区 / Current Worktree: `D:\Codex projects\Appium 2 study`
- 当前分支 / Current Branch: `study/week-20-ios-device-matrix`
- 状态 / Status: **部分完成 / PARTIAL - ANDROID CORE PASS, WEAK NETWORK PASS, BATTERY/IOS PARTIAL OR DEFERRED**
- iOS 依赖 / iOS Dependency: 需要 macOS、真机或设备云 / Required

## 前置周核对 / Previous Week Audit

Week 29 周报、Soak 证据和恢复证据均存在。最小回归重新执行：

```powershell
uv run pytest tests/unit/test_week29_stability.py tests/unit/test_connection_budget.py -q
```

实际结果：`7 passed in 0.35s`。

本轮没有用 Week 29 的 API Soak 结果替代 Week 30 的设备性能结果。

## 计划目标 / Plan Goal

Week 30 从服务端性能推进到移动端真实设备：

```text
冷启动 / 热启动
+ gfxinfo jank
+ PSS / RSS 内存
+ 进程 CPU
+ 电池状态
+ 弱网与后台恢复
-> 移动性能报告
```

Appium 不是移动性能工具。本周使用 ADB、ActivityManager、`gfxinfo`、
`meminfo`、`/proc` 和设备电量接口采集事实。

## 完成状态 / Completion Status

### 已完成 / Completed

- 建立 Android 移动性能 JSON 契约和真实命令输出解析器。
- 建立 `am start -W`、`gfxinfo`、`meminfo`、`/proc`、电量、焦点和 UI 边界解析。
- 建立 10 次冷启动、10 次热启动、后台恢复和 40 次真实点击采集入口。
- 为 Android fixture 增加受控 API health 请求和 `ok/timeout/error` 可观测状态。
- 建立 Toxiproxy 弱网验收脚本：基线、5 秒延迟故障、故障移除后恢复。
- 在两个 API 35 AOSP ATD AVD 上完成 `ok -> timeout -> ok`，应用报告超时约
  `1.21 s`。
- 在两个 AVD 上采集启动、后台恢复、PSS/RSS、CPU 和电量上下文。
- 重建并安装当前源码的 Android fixture。
- 在 Xiaomi Redmi K50、Android 14、API 34 真机完成采集。
- 944 个真实渲染帧、jank、PSS/RSS、CPU 和电量上下文均写入 JSON。
- 所有 Android 机器检查通过：冷启动、热启动、后台恢复、帧数、jank、PSS。
- 新增 runbook、移动性能说明、单元契约测试和 Week 30 周报。

### 未完成 / Not Completed

- iOS 启动、Instruments、`xctrace` 和 MetricKit：`DEFERRED`。
- 丢包、真实无线电切换和 OEM 网络策略：`NOT RUN`；本轮只验证受控延迟超时与恢复。
- 可解释的耗电差异：`PARTIAL`，设备处于 USB 充电且电量仅 1%。
- 完整 Android 设备/OEM/版本矩阵：`PARTIAL`，已有 Xiaomi API 34 真机与两个 API 35 AVD，
  但 AOSP ATD 的 `gfxinfo` 返回 0 帧。
- 长时间启动趋势、内存增长趋势和热稳定性。

## 实测结果 / Observed Results

### 设备与 App

| Field | Result |
| --- | --- |
| Device | Xiaomi Redmi K50 / `22041211AC` |
| Build | `Redmi/rubens/rubens:14/UP1A.231005.007/OS2.0.10.0.ULNCNXM:user/release-keys` |
| Android | 14 / API 34 |
| Display | 1440 x 3200, 560 dpi |
| App | `com.example.qaweek15` `.MainActivity`, version 1.0 / code 1 |
| Fixture | 当前仓库源码重新构建并安装 |

### 启动 / Launch

| Metric | Cold launch | Warm launch |
| --- | ---: | ---: |
| Samples | 10 | 10 |
| p50 | 353 ms | 67.5 ms |
| p95 | 536.2 ms | 73.55 ms |
| Min | 326 ms | 61 ms |
| Max | 664 ms | 74 ms |

后台恢复：按 HOME 后焦点为 `com.miui.home`，重新启动 Activity 用时 73 ms，
焦点回到 `com.example.qaweek15`，后台恢复检查通过。

### 渲染 / Rendering

| Metric | Result |
| --- | ---: |
| Interaction | 40 real `fixture-counter` taps |
| Rendered frames | 944 |
| Janky frames | 14 / 1.48% |
| Legacy jank | 5 / 0.53% |
| Frame p50 / p90 / p95 / p99 | 9 / 10 / 10 / 12 ms |
| Missed VSync | 0 |
| Slow UI thread | 0 |
| Slow issue draw commands | 14 |
| Frame deadline missed | 14 |

Jank 低于项目 5% guardrail，且不是“零帧假通过”。`High input latency` 为
1366，但该平台计数字段不能直接解释成 1366 次用户卡顿；本报告只把它保留为
诊断信号，不单独据此判定业务缺陷。

### 内存与 CPU / Memory And CPU

| Metric | Result |
| --- | ---: |
| Total PSS | 120,393 KB |
| Total RSS | 285,224 KB |
| Java Heap PSS | 5,716 KB |
| Native Heap PSS | 33,108 KB |
| Graphics PSS | 19,084 KB |
| Process CPU | 71.399% per-core units |
| Normalized device CPU | 11.9% across 6 online CPUs |
| CPU window | 7.297 s during 40 taps |

这是一次资源快照和交互窗口，不是内存泄漏结论。泄漏需要多轮 GC、后台停留和
长时间采样趋势。

### 电量 / Battery

| Metric | Start | End |
| --- | ---: | ---: |
| Level | 1% | 1% |
| Status | charging | charging |
| USB powered | true | true |
| Temperature | 29.9 C | 30.2 C |

`energy_delta_interpretable=false`。设备接入 USB 且起始电量极低，短时百分比
变化不能用于比较耗电，也不能写成电量性能通过。

### 双 AVD 补充矩阵 / Two-AVD Supplemental Matrix

2026-12-07 启动两个 `Pixel_API_35_AOSP_ATD` 实例，使用同一源码 fixture 重装后执行：

| Serial | Cold p95 | Warm p95 | Resume | Frames | PSS | CPU | Weak network |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `emulator-5554` | 621.65 ms | 54.55 ms | 57 ms | 0 | 72,893 KB | 3.06% | PASS |
| `emulator-5556` | 506.15 ms | 51.65 ms | 43 ms | 0 | 72,560 KB | 1.78% | PASS |

两台 AVD 都能完成真实启动和点击，且弱网报告分别为：

- `emulator-5554`: `ok 13 ms -> timeout 1211 ms -> ok 10 ms`
- `emulator-5556`: `ok 13 ms -> timeout 1215 ms -> ok 8 ms`

但两台的 `dumpsys gfxinfo` 都没有累计渲染帧。`rendered_frames=0` 必须保持
`FAILED`，不能由此写出 `0% jank PASS`。该结果限制 AVD 的渲染结论，但不否定
启动、恢复、内存、CPU 和网络证据。

## 机器检查 / Machine Checks

| Check | Actual | Guardrail | Result |
| --- | ---: | ---: | --- |
| Cold launch p95 | 536.2 ms | <= 5000 ms | PASS |
| Warm launch p95 | 73.55 ms | <= 2000 ms | PASS |
| Background resume | 73 ms | <= 1500 ms | PASS |
| Rendered frames | 944 | >= 30 | PASS |
| Janky frames | 1.48% | <= 5% | PASS |
| Total PSS | 120,393 KB | >= 1024 KB | PASS |
| AVD weak-network baseline | HTTP 200 | `ok` | PASS |
| AVD injected latency | App timeout after 1211/1215 ms | `timeout` | PASS |
| AVD recovery | HTTP 200 | `ok` | PASS |
| AVD rendered frames | 0 | >= 30 | FAILED |

物理机 Android 核心采集状态为 `PASS`。双 AVD 的弱网路径为 `PASS`，但渲染检查
因 0 帧保持 `FAILED`。Week 30 整体仍为 `PARTIAL`：电量、完整设备矩阵和 iOS
仍需各自的真实环境证据。

## 术语解释 / Glossary

| 名词 / Term | 简单解释 / Plain Meaning | 作用 / Purpose | 在本项目中的位置 |
| --- | --- | --- | --- |
| `am start -W` | 让 ActivityManager 启动页面并返回等待时间 | 记录进程和 Activity 启动耗时 | `collect_android_mobile_performance.py` |
| Cold | App 被停止后重新创建进程和页面 | 观察完整冷启动路径 | 10 次 force-stop + launch |
| HOT | Activity 已在后台，重新带到前台 | 观察常见快速恢复 | HOME 后重新 start |
| Jank | 某一帧错过显示截止时间 | 判断视觉流畅性 | `dumpsys gfxinfo` |
| PSS | 按共享内存比例分摊后的进程内存 | 比较当前内存占用 | `dumpsys meminfo` |
| RSS | 进程实际驻留物理内存总量 | 观察整体驻留页 | `dumpsys meminfo` |
| CPU ticks | Linux 记录进程用户态和内核态时间片 | 计算一个窗口内的 CPU 使用率 | `/proc/<pid>/stat` |
| Weak Network | 高延迟、丢包、断连等不理想网络 | 验证超时、重试和恢复体验 | Toxiproxy 延迟路径 `PASS`；丢包和切换仍 `NOT RUN` |
| MetricKit / xctrace | Apple 的运行时指标和 Instruments 命令行入口 | iOS 启动、CPU、内存和卡顿采集 | 当前 `DEFERRED` |

## 通俗解读 / Plain-Language Guide

移动性能像观察一家店从开门到持续接待客人：冷启动是员工还没到店、灯还没开；
热启动是店已经营业，只是把顾客重新请回柜台；jank 是客人明明在等，柜台却没有
及时把结果递出来；PSS/RSS 是店里实际占用的空间；CPU 是员工忙碌程度。

```mermaid
flowchart LR
    A["ADB lifecycle"] --> B["Cold / warm launch"]
    A --> C["40 real taps"]
    B --> D["am start -W"]
    C --> E["gfxinfo"]
    C --> F["/proc CPU"]
    E --> G["Structured JSON"]
    F --> G
    H["meminfo"] --> G
    I["battery"] --> G
    G --> J["Checks + report"]
```

**一句话理解：** 先制造真实启动和交互，再从 Android 平台采集对应指标，最后只
对能解释的指标下结论。

## 计划位置 / Plan Position

```mermaid
flowchart LR
    W28["Week 28<br/>Capacity<br/>PASS"] --> W29["Week 29<br/>Soak / Recovery<br/>PASS"]
    W29 --> W30["Week 30<br/>Mobile Performance<br/>PARTIAL"]
    W30 --> W31["Week 31<br/>CI Pipeline"]
    class W30 partial
    classDef partial fill:#b7791f,color:#fff,stroke:#8a5a14,stroke-width:2px
```

Week 29 提供服务端长稳和恢复基线；Week 30 把同一个质量思路下沉到设备侧。
未闭合的设备证据会继续作为 Week 31 CI 和 Week 32 综合验收的输入。

## 验收方式 / Acceptance Method

### 1. 设备前置

```powershell
adb devices -l
adb -s XGZLFIHUUSQOJZFA shell getprop ro.build.version.release
adb -s XGZLFIHUUSQOJZFA shell pm path com.example.qaweek15
```

### 2. 构建并安装 fixture

```powershell
$env:PATH = "D:\Android\Sdk\platform-tools;$env:PATH"
.\apps\android-fixture\build.ps1 -Serial XGZLFIHUUSQOJZFA
```

本次旧安装签名不同，先卸载了 `com.example.qaweek15`，再用当前构建 APK 安装。

### 3. 真机采集

```powershell
.\scripts\collect_android_mobile_performance.ps1 `
  -Serial XGZLFIHUUSQOJZFA `
  -Output artifacts\performance\week30\android\mobile-performance.json
```

### 4. 契约测试

```powershell
uv run pytest tests/unit/test_week30_mobile_performance.py -q -p no:cacheprovider
```

实际结果：`11 passed in 0.29s`。

### 5. 弱网验收

```powershell
.\scripts\start_performance_sut.ps1 -FaultInjection

.\scripts\verify_android_weak_network.ps1 `
  -Serial emulator-5554 `
  -LatencyMs 5000 `
  -Output artifacts\performance\week30\android\weak-network-avd-api35-v2.json
```

实际结果：`status=PASS`，应用阶段为
`ok 13 ms -> timeout 1211 ms -> ok 10 ms`。

### 6. 合并弱网证据的移动性能采集

```powershell
.\scripts\collect_android_mobile_performance.ps1 `
  -Serial emulator-5554 `
  -WeakNetworkEvidence artifacts\performance\week30\android\weak-network-avd-api35-v2.json `
  -Output artifacts\performance\week30\android\mobile-performance-avd-api35-v2.json
```

实际结果：启动、恢复、内存和 CPU 采集成功，`weak_network.status=PASS`；
总状态为 `FAILED`，原因仅为 ATD `rendered_frames=0`。

### 预期输出

```json
{
  "status": "PASS",
  "output": "artifacts\\performance\\week30\\android\\mobile-performance.json"
}
```

`status=PASS` 只表示 Android 采集和项目 guardrail 通过，不表示 Week 30 全部完成。

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 证据 / Evidence |
| --- | --- | --- |
| Week 30 focused contracts | PASS | `13 passed in 0.23s` |
| Full unit regression | PASS | `345 passed in 7.18s` |
| Ruff | PASS | `All checks passed!` |
| Mypy on changed collectors | PASS | `Success: no issues found in 2 source files` |
| Documentation index | PASS | `entry pages are up to date` |
| Real weak-network test | PASS | Two API 35 AVDs: `ok -> timeout -> ok` |
| AVD rendering | FAILED | `dumpsys gfxinfo` returned `0 frames` on both ATDs |

## 证据路径 / Evidence

- 真机 JSON：`artifacts/performance/week30/android/mobile-performance.json`
- AVD 主实例弱网：
  `artifacts/performance/week30/android/weak-network-avd-api35-v2.json`
- AVD 主实例移动性能：
  `artifacts/performance/week30/android/mobile-performance-avd-api35-v2.json`
- AVD 第二实例弱网：
  `artifacts/performance/week30/android/weak-network-avd-api35-secondary.json`
- AVD 第二实例移动性能：
  `artifacts/performance/week30/android/mobile-performance-avd-api35-secondary.json`
- 采集器：`scripts/collect_android_mobile_performance.py`
- PowerShell 入口：`scripts/collect_android_mobile_performance.ps1`
- 弱网采集器：`scripts/verify_android_weak_network.py`
- 弱网 PowerShell 入口：`scripts/verify_android_weak_network.ps1`
- 解析和契约：`packages/qa_core/performance/mobile.py`
- 单元测试：`tests/unit/test_week30_mobile_performance.py`
- Android runbook：`docs/runbooks/android-mobile-performance.md`
- 性能说明：`docs/performance/mobile-performance.md`

## 未验证项 / Unverified Items

- 第二台 Android 真机、更多 API 版本和厂商后台策略。
- 丢包、断连、Wi-Fi/蜂窝切换和业务 API 中的缓存、重试与错误文案。
- 非充电状态下的可解释耗电差异。
- 热稳定、降频和长时间 Soak 对移动指标的影响。
- AOSP ATD 之外的 AVD GPU、jank 和渲染性能。
- iOS Simulator/真机启动、内存、CPU、卡顿和 MetricKit。
- 与后端 Trace/API 延迟按同一时间线关联。

## 已知限制 / Limitations

- 当前分支仍有 Week 21 到 Week 30 的未提交改动，周报是本地证据，不是提交事实。
- 单台 Redmi K50 的结果不能外推到所有 Android 厂商、屏幕和芯片。
- `am start -W` 不是首帧渲染时间。
- `gfxinfo` 是采集窗口统计，不等于完整用户旅程。
- 电量结论被 USB 充电状态阻断。
- AOSP ATD 的 `gfxinfo` 返回 0 帧；渲染检查必须保留失败或阻塞，不能用空样本
  推导流畅性。
- Toxiproxy 延迟验证的是客户端超时和恢复，不是丢包率、网络切换或无线电行为。

## 下一步 / Next Plan

1. 在支持 `gfxinfo` 的非 ATD AVD 或第二台真机上重新采集 jank，并保留 OEM/API 对照。
2. 扩展弱网场景到断连、丢包、真实无线电切换和业务 API，而不只 health endpoint。
3. 在受控非充电条件下重新采集电量，并固定亮度、网络和采样窗口。
4. 在 macOS Runner 上实现 iOS 启动和 `xctrace` 采集契约；无设备时继续
   `DEFERRED`。
5. 再将移动性能结果接入 Week 31 流水线和趋势报告。
