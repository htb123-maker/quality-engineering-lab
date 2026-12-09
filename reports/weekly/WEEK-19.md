# WEEK-19 - iOS 权限、系统交互、深链接、文件、WebView 与业务测试 / iOS Permissions, System UI, Deep Links, Files, WebView, and Business Tests

- 计划 / Plan: Week 19，iOS 系统交互与业务测试
- 日期范围 / Date Range: 2026-10-27 to 2026-11-02
- 分支 / Branch: codex/ios-week19-cloud-acceptance-20261101
- 基线提交 / Base Commit: e87a94e（Week 19 cloud fixture baseline）
- 计划提交 / Plan Commit: 322eece
- 远端分支 / Remote Branch: `origin/codex/ios-week19-cloud-acceptance-20261101`
- Pull Request: 尚未创建 / Not created
- 状态 / Status: **核心通过，WebView context 平台受限 / PARTIAL PASS - WEBVIEW XFAIL**

## 计划目标 / Plan Goal

Week 19 对应课表中的“权限、系统弹窗、通知、深链接、文件和 WebView”，
目标是在 Week 18 iOS 框架骨架上建立系统交互与业务测试能力：

1. 建立可重复安装和启动的最小 iOS 测试夹具。
2. 覆盖权限允许、拒绝、状态恢复和失败证据。
3. 覆盖系统弹窗、通知授权和通知结果验证。
4. 覆盖深链接、前后台恢复和 App 重新激活。
5. 覆盖受控文件读写边界。
6. 覆盖 WKWebView context 切换、页面操作和 Native context 恢复。
7. 形成至少一条跨多个系统能力的稳定业务流程。
8. 记录 macOS Simulator 与真机的能力差异和排障方法。

English summary: extend the iOS framework with a controlled fixture, permission
and system-dialog handling, notifications, deep links, file boundaries, WebView
context switching, foreground recovery, and a small business journey.

Week 19 已建立项目自己的 iOS fixture，并完成源码构建、IPA 打包、BrowserStack
上传和真实云设备系统交互验收。

## 环境门更新 / Environment Gate Update

macOS 运行门和 Week 18 框架已在 2026-10-31 通过。Week 19 使用 GitHub
`macos-15` 构建真机 App，再上传 BrowserStack 真实 iPhone，运行验收通过。

## 完成状态 / Completion Status

**部分通过 / PARTIAL PASS（2026-11-01 设备云复验）**

- `apps/ios-fixture` 提供 camera、microphone、notification、deep link、file、
  background 和 local WKWebView。
- macOS Runner 成功执行 `xcodebuild` device build。
- fixture 打包为 `QaIosFixture.ipa` 并自动上传 BrowserStack。
- 验收拆成 10 条独立 pytest 用例，运行在 iPhone 15 / iOS 17。
- BrowserStack capability 显式固定 Appium 2.19.0 和 XCUITest 9.9.6。
- 最终结果为 `9 passed, 1 xfailed in 342.23s (0:05:42)`。
- 权限允许和拒绝均为真实系统 prompt。
- `mobile: resetPermission` 在真实设备上完成 camera/microphone 跨运行重置。
- 外部冷启动深链接通过 `mobile: deepLink` 真实打开并验证。
- 通知授权、本地通知调度、文件、前后台恢复均有实际断言。
- BrowserStack 等待 70 秒后仍只暴露 `['NATIVE_APP']`，WebView context
  用严格 `xfail` 记录；native page source fallback 不写成 context 通过。
- 通知中心展示和通知点击后的系统 UI 跳转仍未执行。

因此 Week 19 的基础链路可以复用，但不能标记为完整 `PASS`。Week 20 可以
开始建设独立的设备矩阵基础设施，最终收口时仍必须携带或补齐这些缺口。

Final GitHub Run:

https://github.com/htb123-maker/quality-engineering-lab/actions/runs/41275681929

### 2026-11-01 完成状态复核 / Completion Audit

| 检查 / Check | 结果 / Result | 说明 / Note |
| --- | --- | --- |
| GitHub cloud run | PASS | Run `41275681929` 成功；构建、上传和 10 条会话均完成 |
| 测试规模 | 9 passed / 1 xfailed | 10 条独立用例；WebView 为已知平台限制 |
| 权限重置与状态恢复 | PASS | camera/microphone reset、grant、deny、relaunch |
| 外部冷启动深链接 | PASS | Appium 2.19 `mobile: deepLink` |
| 通知授权与本地调度 | PASS | 系统 prompt 与 fixture 状态均有断言 |
| 通知中心与通知点击 | NOT RUN | 需要 SpringBoard 系统 UI 自动化 |
| WebView context | XFAIL | 70 秒后只有 `['NATIVE_APP']` |
| Windows Ruff | PASS | `All checks passed!` |
| Windows Mypy | PASS | 160 source files（验收分支） |
| Windows unit tests | PASS | `297 passed in 8.15s`（验收分支） |
| iOS collection | PASS | 10 tests collected |

## 前置门 / Prerequisite Gate

Week 19 正式实现前必须满足：

1. Week 18 的 iOS capability profile 可用。
2. iOS accessibility id、predicate string 和 class chain 定位器可用。
3. iOS 显式等待、键盘和基础手势原语可用。
4. 至少一个共享 `Screen`/`Component`/`Flow` 示例可在 macOS 上运行。
5. Week 18 的静态检查和 Windows 单元测试通过。

当前核对结果：

- Week 17 的 macOS、WDA 和 session 运行验收已于 2026-10-31 通过。
- Week 18 的 iOS framework cloud smoke 已通过。
- Week 19 的 fixture 构建、上传和 10 条云端用例已执行。
- 冷启动深链接和权限跨运行重置已经闭合。
- WebView context 与通知中心系统 UI 仍未闭合。

Week 18 的 capability、locator、wait、keyboard、gesture 和 Screen/Flow
骨架已通过真实云 smoke，Week 19 的单设备前置门已经满足。下一步应补齐
Week 19 验收缺口，同时可以开始 Week 20 的设备矩阵设计、静态实现和单元测试。

## 当前基线 / Current Baseline

- `packages/qa_core/driver/ios.py` 可构建基础 XCUITest options。
- `tests/ios/test_session.py` 可创建和退出最小 iOS session。
- Android 已有权限、系统交互、Hybrid、文件和恢复实现，可以作为设计参考，
  但不能直接复用平台语义。
- `apps/ios-fixture` 已存在并在真实云设备运行。
- 当前本机没有 macOS、Xcode、WDA 或 iOS Simulator。
- GitHub 上的 macOS Simulator 和云真机 workflow 已取得 Week 17 到 Week 19
  运行证据。

## 术语解释 / Glossary

| 名词 / Term | 简单解释 / Plain Meaning | 作用 / Purpose | 在本项目中的位置 / Position |
| --- | --- | --- | --- |
| iOS Fixture | 专为测试构建、可控制状态的最小 App | 稳定触发权限、通知、深链接和 WebView | `apps/ios-fixture` |
| Permission Alert | iOS 请求相机、照片、通知等权限时的系统弹窗 | 验证允许、拒绝和后续状态 | SpringBoard / 测试 App |
| SpringBoard | iOS 主屏幕和系统 UI 进程 | 承载部分系统弹窗和通知界面 | iOS 系统层 |
| Notification | App 或系统展示的通知 | 验证授权、展示和跳转 | Notification Center |
| Deep Link | 通过 URL 打开 App 指定页面 | 验证冷启动、热启动和错误参数 | `simctl openurl` / Appium |
| App Container | iOS App 的沙盒文件目录 | 验证文件写入和读取边界 | Simulator/真机文件系统 |
| WKWebView | iOS 的 WebView 组件 | 验证 Native 与 Web context 切换 | Hybrid 测试 |
| Context | Appium 当前操作的 Native 或 WebView 上下文 | 避免在错误上下文查找元素 | `driver.contexts` |
| Foreground Recovery | App 从后台返回后恢复预期页面 | 区分页面恢复与 session 失效 | Appium lifecycle |

## 通俗解读 / Plain-Language Guide

Week 18 像给 iOS 准备房间地图和开关；Week 19 要测试门禁、公告栏、暗门、
文件柜和内置浏览器。每个能力都要先能稳定触发，再判断产品行为，否则失败时
无法区分是 App 问题、系统弹窗问题，还是测试环境问题。

```mermaid
flowchart LR
    A["pytest 业务用例"] --> B["iOS Screen / Flow"]
    B --> C["系统交互封装"]
    C --> D["Permission / Notification"]
    C --> E["Deep Link / Lifecycle"]
    C --> F["File / WebView"]
    D --> G["XCUITest + WDA"]
    E --> G
    F --> G
    G --> H["Simulator / iPhone"]
    H --> I["截图 / 层级 / 日志 / Allure"]
```

**一句话理解：** Week 19 不是单纯多点几个按钮，而是给系统边界装上可控开关，
让每次失败都能说明是谁没有打开门。

## 计划在整体路线中的位置 / Plan Position

```mermaid
flowchart LR
    W18["Week 18<br/>iOS 框架骨架"] --> W19["Week 19<br/>系统交互与业务测试"]
    W19 --> W20["Week 20<br/>真机、设备云与并行"]
    W20 --> W21["Week 21<br/>iOS 阶段验收"]
    W17["Week 17<br/>环境与 WDA"] -. "macOS PASS" .-> W21
    W18 -. "必须先补齐" .-> W19
    class W19 current
    classDef current fill:#2d7ff9,color:#fff,stroke:#1b4f9c,stroke-width:2px
```

Week 19 依赖 Week 18 的 locator、等待、键盘、手势和 Screen/Flow。
Week 20 再把当前单 Simulator 能力扩展到真机、设备云、多 Simulator、WDA
端口和 DerivedData 隔离。Week 21 负责 50 条 iOS 测试和阶段验收。

## 实施范围 / Implementation Scope

### 1. 最小 iOS 测试夹具

新增 `apps/ios-fixture`，使用 Apple 原生工程，不引入第三方依赖：

- Bundle ID 默认 `com.example.qaweek19`。
- 首页提供稳定的 accessibility id 和可预测初始状态。
- 提供权限请求、重置说明和结果状态。
- 提供本地通知授权、发送和结果状态。
- 注册 `qaweek19://` URL scheme，支持成功和错误参数。
- 提供文件写入、读取和状态验证页面。
- 提供受控 WKWebView 页面，不使用外部公网服务。
- 提供前后台状态计数和恢复标记。
- UI 文案和测试定位器分离，避免多语言变化直接破坏定位。

夹具不是产品 App 的替代品。它先证明 iOS 系统交互可稳定测试，再用同一框架
迁移到真实业务旅程。

### 2. 权限与系统弹窗

- 新增 iOS permission/system-dialog 封装。
- 区分“系统权限状态”“弹窗已出现”“弹窗操作结果”三层事实。
- Simulator 优先通过 `simctl privacy` 建立可重复前置状态。
- 真机不假设可以自动重置权限；无法自动化时明确标记人工步骤。
- 对允许、拒绝和后续受限行为分别断言。
- 失败证据包含截图、页面层级、当前 App、Alert 文本和系统版本。

### 3. 通知

- 测试本地通知授权流程，不依赖外部推送服务或生产凭据。
- 验证允许、拒绝和未决定状态。
- 验证通知发送后 App 内状态，并在系统 UI 允许时验证通知中心展示。
- 通知点击跳转和冷启动场景单独记录，不与普通深链接测试混写。
- 系统 UI 定位不稳定时保留截图和层级，并将其标记为环境或系统边界。

### 4. 深链接与生命周期

- 深链接由 iOS 平台适配器统一构造，不在业务测试中直接拼 Appium 命令。
- Simulator 使用 `xcrun simctl openurl` 作为独立触发路径。
- 覆盖冷启动、App 已在前台、App 在后台和非法参数。
- 使用显式等待验证目标页面和状态迁移。
- 前后台恢复验证 App 标识、页面根元素和业务状态，不只检查 session 仍存在。

### 5. 文件边界

- 通过夹具 App 自身页面完成文件写入、读取和删除。
- 需要直接访问 App Container 时，先确认当前 XCUITest Driver 的实际支持方式。
- 不在测试输出中暴露用户目录、证书、私钥或个人文件。
- 每个测试清理自己创建的文件；清理失败作为独立诊断记录。
- 不把文件数据库或报告写入系统非测试目录。

### 6. WebView 与 Hybrid

- 使用夹具内置 WKWebView，避免公网内容导致不确定性。
- 等待 WebView context 出现，禁止固定 `sleep`。
- 在 Web context 中验证标题、输入和按钮。
- 操作结束后必须恢复 Native context。
- 明确 WebView context 不可用的失败分类：Driver 配置、App 调试开关、
  WDA/Simulator 状态或页面尚未加载。
- 若当前 Driver 版本不支持所需 context 行为，先记录兼容性证据，再决定是否
  调整实现，不新增无依据依赖。

### 7. 业务旅程与测试规模

Week 19 至少形成以下可执行用例：

1. 权限允许路径。
2. 权限拒绝路径。
3. 权限状态恢复。
4. 通知授权和 App 内结果。
5. 深链接热启动。
6. 深链接冷启动或非法参数。
7. 文件写入、读取和清理。
8. WebView context 进入、页面操作和 Native 恢复。
9. 后台到前台恢复。
10. 一条组合权限、深链接、文件或通知结果的业务流程。

目标为至少 10 条 iOS 测试，其中运行测试必须在 macOS 上真实执行。Windows
上的 skip 只证明跳过逻辑正确，不增加 iOS 通过数量。

### 8. 文档

- 新增 iOS 权限、通知和系统 UI 排障 runbook。
- 新增 iOS 深链接、文件和 Hybrid runbook。
- 更新 iOS 调用链，增加 SpringBoard、Notification Center、URL scheme、
  App Container 和 WKWebView context 边界。
- 记录 Simulator 与真机可自动化能力的差异。

## 不在本周范围 / Out of Scope

- 50 条 iOS 测试和完整稳定性矩阵，属于 Week 21。
- 多 Simulator、真机设备矩阵、WDA 并行和 DerivedData 隔离，属于 Week 20。
- 生产推送、生产凭据、公网依赖和真实用户文件。
- 自动修改真机权限以外的系统安全设置。
- 用 Android 命令、resource-id 或 UIAutomator 表达式冒充 iOS 实现。
- 在没有 macOS 执行证据时宣称 iOS 业务测试通过。

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 执行环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Ruff | 通过 / PASS | Windows | `All checks passed!` |
| Mypy | 通过 / PASS | Windows | 160 source files（验收分支） |
| iOS targeted tests | 通过 / PASS | Windows | 16 targeted tests |
| iOS platform unit tests | 通过 / PASS | Windows | 38 targeted tests |
| Full unit regression | 通过 / PASS | Windows | `297 passed`（验收分支） |
| iOS fixture build | 通过 / PASS | macOS Xcode 16.4 | `BUILD SUCCEEDED` |
| IPA package + upload | 通过 / PASS | macOS + BrowserStack API | workflow-local `bs://` |
| iOS system interaction tests | 通过但含限制 / PASS WITH XFAIL | BrowserStack iPhone 15 / iOS 17 | `9 passed, 1 xfailed in 342.23s` |
| Physical-device checks | PASS（云基线） | BrowserStack real iPhone | Run `41275681929` |
| iOS collection | 通过 / PASS | Windows | `10 tests collected` |

## Week 18 依赖检查 / Week 18 Dependency Checks

以下前置条件已满足。它们证明 Week 19 可以继续，但不替代本计划自己的
测试数量和 WebView 验收：

- [x] iOS capability profile 和单元测试可用。
- [x] iOS locator 支持 accessibility id、predicate 和 class chain。
- [x] iOS 显式等待、键盘和手势原语可用。
- [x] 至少一个 iOS Screen/Flow smoke 在真实云设备执行。
- [x] iOS locator/keyboard/gesture 排障 runbook 存在。

## 验收方式 / Acceptance Method

### 前置条件 / Preconditions

- Week 18 前置门已满足。
- macOS、Xcode、XCUITest Driver、WDA 和可用 Simulator 已准备。
- iOS 测试夹具可构建、安装和启动。
- Appium Server 可在 `127.0.0.1:4723` 启动。
- 测试只使用本地夹具和测试配置，不读取生产凭据。

### Windows 静态验证 / Windows Static Verification

```powershell
$env:PYTEST_DEBUG_TEMPROOT="$PWD\.tmp-pytest"
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy packages tests
.\.venv\Scripts\python.exe -m pytest tests\unit -q -p no:cacheprovider
.\.venv\Scripts\python.exe -m pytest tests\ios -q -p no:cacheprovider
```

预期结果：

- Ruff 和 Mypy 通过。
- 全部 unit tests 通过。
- Windows 上 iOS 运行测试可以显式跳过。
- skip 不产生 iOS 运行通过证据。

### macOS 夹具与运行验收 / macOS Fixture and Runtime Acceptance

夹具实现后执行：

```bash
xcodebuild \
  -project apps/ios-fixture/QaIosFixture.xcodeproj \
  -scheme QaIosFixture \
  -sdk iphonesimulator \
  -configuration Debug \
  -derivedDataPath artifacts/ios-fixture-derived \
  build

.venv/bin/python scripts/check_ios_environment.py \
  --profile simulator \
  --server-url http://127.0.0.1:4723 \
  --json \
  --output artifacts/week19-ios-environment.json

.venv/bin/python -m pytest tests/ios -q \
  --alluredir=artifacts/week19-allure-results
```

权限前置示例：

```bash
xcrun simctl privacy "$QA_IOS_UDID" reset all com.example.qaweek19
xcrun simctl privacy "$QA_IOS_UDID" revoke camera com.example.qaweek19
```

深链接示例：

```bash
xcrun simctl openurl "$QA_IOS_UDID" \
  "qaweek19://system-interactions?case=deep-link"
```

通过标准：

- 夹具成功构建、安装和启动。
- 环境 JSON 中 `passed=true`。
- 10 条 iOS 用例真实执行；WebView 平台限制以严格 `xfail` 记录。
- 权限、通知、深链接、文件、WebView 和前后台恢复均至少覆盖一次。
- Native context 在 WebView 测试后恢复。
- 失败用例具有 App、系统版本、截图、页面层级和 Appium/WDA 日志。

### 证据路径 / Evidence

- Final GitHub Run:
  https://github.com/htb123-maker/quality-engineering-lab/actions/runs/41275681929
- iOS fixture 源码: `apps/ios-fixture/`
- Build/package/upload/Allure artifacts:
  `ios-week19-fixture-diagnostics`（GitHub Actions artifact）
- Screenshot artifact: `ios-week19-screenshots`
- GitHub screenshots: `ios-week19-screenshots` artifact from Run `41275681929`
- BrowserStack upload response: `artifacts/browserstack-upload.json`
- Allure: `artifacts/allure-results/`
- 架构: `docs/architecture/ios-system-interactions.md`
- Runbooks:
  `docs/runbooks/ios-permissions-notifications-triage.md`、
  `docs/runbooks/ios-deep-links-files-webview.md`

### 未验证项 / Unverified Items

- 第 10 条 WebView context 用例为 `xfail`，因此并非 10 条全部通过。
- BrowserStack iPhone 15 / iOS 17 + Appium 2.19 在 70 秒后只返回
  `['NATIVE_APP']`；Web Inspector remote debugging 没有暴露 context。
- native page source 只证明 WKWebView 内容出现在原生层级，不证明 context 切换。
- 通知中心展示和通知点击后的系统 UI 跳转尚未执行。
- 通知权限无法像 camera/microphone 一样通过 Driver 命令跨运行重置。
- 本地 physical-device 签名、Provisioning 和设备信任未验证。
- 多设备、多 iOS 版本和并行 WDA 属于 Week 20/21。

## 变更文件 / Files Changed

- `apps/ios-fixture/`
- `packages/qa_core/platforms/ios/permissions.py`
- `.github/workflows/ios-fixture-cloud.yml`
- `tests/unit/test_ios_fixture_contract.py`
- `tests/unit/test_ios_mobile_framework.py`
- `tests/ios/test_week19_system_interactions.py`
- `docs/architecture/ios-system-interactions.md`
- `docs/architecture/mobile-driver-call-chain.md`
- `docs/runbooks/ios-permissions-notifications-triage.md`
- `docs/runbooks/ios-deep-links-files-webview.md`
- `reports/weekly/WEEK-19.md`

通知、文件、WebView 和恢复逻辑保留在 fixture App 内验证；只有系统弹窗处理
抽成共享 iOS primitive，避免为每个按钮创建无复用价值的封装。

## 环境 / Environment

- Windows + PowerShell 7
- Python 3.12，项目 `.venv`
- Appium 2.19.0
- XCUITest Driver 8.4.3
- macOS Runner: GitHub `macos-15`
- Xcode: 16.4
- Device cloud: BrowserStack App Automate
- Cloud runtime: Appium 2.19.0 / XCUITest 9.9.6
- Real device: iPhone 15 / iOS 17
- Self-hosted iOS device runner: 未使用

## 风险与限制 / Risks and Limitations

- iOS 真机权限不能像 Android 权限一样依赖统一命令行自动重置。
- SpringBoard、通知中心和系统弹窗定位会随 iOS 版本变化。
- WKWebView `isInspectable` 已启用，但 BrowserStack 真机仍未暴露 WebView
  context；平台 remote-debugging 边界仍存在。
- XCUITest Driver 对文件操作的接口和支持范围需要以实际版本文档和运行结果为准。
- 通知栏和多任务切换会增加失败噪声，必须保留页面层级和截图。
- 10 条用例已真实执行，但第 10 条 WebView context 为平台 `xfail`。
- BrowserStack 默认使用旧 Appium 1.x；不显式指定 `appiumVersion` 时
  `mobile: deepLink` 会报 unknown command。
- 没有 macOS 环境时只能完成静态实现和单元测试，不能完成 Week 19 运行验收。

## 下一步 / Next Plan

Week 20 进入 iOS 设备与并行能力：

1. 建立显式 iOS 设备矩阵，覆盖当前版本、前一主版本和可选云真机。
2. 让 pytest-xdist worker 绑定独立设备 profile。
3. 为每个并行 session 分配唯一 WDA 端口和 DerivedData 目录。
4. 验证两个 Simulator 可并行创建和退出 session，且无端口或构建目录冲突。
5. 保留云真机链路并采集设备、Xcode、WDA 和 Appium 联合诊断。
6. Week 19 剩余 WebView context 和通知中心缺口继续作为后续收口门。
