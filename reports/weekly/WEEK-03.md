# WEEK-03 - 双平台 Session、Smoke 与 CI 骨架 / Dual-Platform Mobile Baseline

- 计划 / Plan: Week 3，Android/iOS 最小 Appium session 与 CI 骨架
- 日期范围 / Date Range: 2026-09-27 to 2026-10-03（按主题回填）
- 分支 / Branch: `main`
- 基线提交 / Base Commit: `90ba602`
- 最终收口提交 / Final Closure Commit: `ff47a07`
- 历史回填 / Historical Backfill: 2026-11-29，依据 `DAY-03`、`DAY-04`、`DAY-06`、`DAY-07`
- Pull Request: 历史 PR #1–#6 后续建立
- 状态 / Status: **通过 / PASS - MACOS PLATFORM BOUNDARY RECORDED**

## 计划目标 / Plan Goal

完成 Android 和 iOS 的最小真实 Appium Session，建立三类 smoke、Allure 证据
和 GitHub Actions 骨架。Windows 本地 iOS 必须明确 skip，真实 iOS 由 macOS
Runner 执行。

English summary: prove both mobile platforms can create real Appium sessions,
then connect API/Android/iOS smoke and CI without converting platform skips into
false passes.

## 完成状态 / Completion Status

**通过 / PASS**

- Android AVD 和 Appium 2.19.0 session 在 Windows 真实通过。
- iOS XCUITest/WDA/Simulator session 在 GitHub `macos-15-arm64` Runner 真实通过。
- Windows 本地 iOS 明确 `1 skipped`，同一 Tests ID 在 macOS Runner 真实执行。
- 三类 smoke、Allure、Soak 和 GitHub 工作流均完成验证。

## 来源日报 / Daily Source Mapping

| 周主题 | 来源 | 使用的证据 |
| --- | --- | --- |
| Android 环境与 Session | `reports/daily/DAY-03.md` | AVD boot、Appium ready、Android 1 passed、full 5 passed |
| iOS CI Session 与调用链 | `reports/daily/DAY-04.md` | macos-15 Run `36324371670`、session 200、1 passed |
| 三类 Smoke 与质量闭环 | `reports/daily/DAY-06.md` | smoke matrix、15 passed/1 skipped、macOS Run `36829347849` |
| 当前基线 CI 与 Soak | `reports/daily/DAY-07.md` | `ff47a07` 上的 CI #37130251660/#37130251742/#37130258592 |

本报告按主题合并多个日报，不把 Windows skip 当成 iOS 通过。

## 完成范围 / Scope

- Android Driver Factory、类型化配置、AVD readiness 和真实 session smoke。
- iOS Driver Factory、XCUITest Options、Simulator 选择、预检和 WDA CI。
- 三类 smoke：API、Android、iOS。
- 统一 `run_smoke_matrix.py`、稳定 Test ID 和失败 runbook 链接。
- 10 轮 API+Android Soak、会话/端口/进程泄漏检查。
- `ff47a07` 上 Quality Gates、SUT Integration 和 iOS smoke 全链路 CI。

## 术语解释 / Glossary

| 名词 / Term | 简单解释 | 在本项目中的作用 |
| --- | --- | --- |
| Session | Appium 一次真实设备控制生命周期 | 证明 Driver/设备/App 能协同 |
| AVD | Android 虚拟设备 | Windows 上的 Android 执行环境 |
| WDA | WebDriverAgent | XCUITest 对 Appium 的桥梁 |
| Smoke matrix | 一组最小平台 smoke | 快速证明 API/Android/iOS 链路 |

## 通俗解读 / Plain-Language Guide

Week 3 像分别用两把遥控器打开 Android 和 iOS：Windows 能握住 Android 遥控器，
iOS 遥控器必须交给 macOS Runner；两边都收到真实 `POST /session 200` 才算完成。

```mermaid
flowchart LR
    P[pytest] --> F[Driver Factory]
    F --> A[Appium Server]
    A --> AU[UiAutomator2 -> AVD]
    A --> IOS[XCUITest -> WDA]
    IOS --> M[macOS Runner]
```

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 执行环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Android full regression | 通过 / PASS | Windows + AVD | `5 passed` |
| Android session | 通过 / PASS | Windows + UiAutomator2 | `1 passed` |
| Windows iOS behavior | 环境跳过 / ENV SKIP | Windows | `XCUITest requires macOS...` |
| iOS session | 通过 / PASS | macOS Runner | Run `36324371670`, `1 passed in 176.90s` |
| Smoke matrix | 通过 / PASS | Windows | API/Android pass；iOS env skip |
| Full regression | 通过 / PASS | Windows | `15 passed, 1 skipped` |
| macOS iOS final code | 通过 / PASS | macOS Runner | Run `37130258592`, `1 passed in 90.63s` |
| CI Quality Gates | 通过 / PASS | Ubuntu Runner | Run `37130251660` |
| SUT integration | 通过 / PASS | Ubuntu Runner | Run `37130251742`, `4 passed` |
| Soak + leak check | 通过 / PASS | Windows | `10/10` rounds, 20 executions, no leak |

## 验收方式 / Acceptance Method

```powershell
.\scripts\wait_for_android_ready.ps1 -Serial emulator-5554
uv run --no-sync pytest tests/android -q
uv run --no-sync pytest -q
uv run --no-sync python scripts/run_smoke_matrix.py
```

macOS Runner：

```text
POST /session 200
WebDriverAgent is ready to accept commands
DELETE /session 200
1 passed
```

## 未验证项 / Unverified Items

- Windows 本地不能运行 Xcode、Simulator 和 WDA；iOS 证据由 macOS Runner 完成。
- 本周只使用 Simulator/AVD，没有物理 iPhone、物理 Android 和设备云矩阵。
- 多设备并行、多 iOS runtime、通知中心和 WebView 深度属于后续 Week 15–21。

## 风险与限制 / Risks and Limitations

- macOS 首次 WDA 编译超过默认 60 秒；最终使用 240 秒启动预算和重试。
- Android 冷启动时 Package Manager/settings 服务可能尚未 ready，已增加显式等待。
- Soak 只覆盖 API 和 Android；iOS 真实执行依赖 macOS CI。
- GitHub 远端和 CLI 在早期日报中曾未就绪，`ff47a07` 已补齐真实 CI 证据。

## 下一步 / Next Plan

进入 Week 4：HTTP Client、超时、重试、结构化日志、认证基础和 Allure 证据。
