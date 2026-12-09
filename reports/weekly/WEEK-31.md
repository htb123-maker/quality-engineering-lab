# WEEK-31 - 只读 Agent 监控 / Read-Only Agent Monitoring

- 计划 / Plan: Week 31 AI/Agent 融合、定时维护与 CI 诊断
- 计划日期范围 / Planned Date Range: 2026-12-10 to 2026-12-16
- 实际开启日期 / Opened: 2026-12-09，按用户要求提前实现监控功能
- 当前工作区 / Current Worktree: `D:\Codex projects\Appium 2 study`
- 当前分支 / Current Branch: `study/week-20-ios-device-matrix`
- 基线提交 / Base Commit: `a1c0306`，其上有大量未提交的 Week 21 到 Week 30 实现
- 状态 / Status: **部分完成 / PARTIAL - READ-ONLY MONITORING SLICE PASS; GITHUB SCHEDULE AND EXTERNAL MODEL NOT RUN**
- iOS 依赖 / iOS Dependency: 无，本计划只读取已有状态和证据

## 前置核对 / Previous Week Audit

Week 30 报告当前为 `PARTIAL`，Android 真机核心检查通过，但两个 AOSP ATD
的 `rendered_frames=0` 必须保持 `FAILED`，不能解释成 0% jank。iOS 移动性能
仍为 `DEFERRED`。

本计划没有提升 Week 30 的状态，也没有把 Agent 的候选层写成根因。

## 计划目标 / Plan Goal

本次提前补齐只读 Agent 监控的最小完整链路：

```text
定时任务 / CI 事件
-> 确定性事件与原始状态
-> 安全证据收集
-> 只读规则分析
-> 结构化 finding
-> 人工复核
```

验收边界是 Week 31 的“事件触发、证据包和只读 Agent 骨架”。完整 CI
流水线、真实 GitHub 定时运行和外部语言模型 Provider 不属于本次已执行证据。

## 完成状态 / Completion Status

| 优先级 / Priority | 缺失项 / Gap | 本次处理 / Work | 状态 / Status | 证据 / Evidence |
| --- | --- | --- | --- | --- |
| P0 | 没有事件和输出契约 | 新增强类型 `MonitorEvent`、`Finding`、`AgentRun` | PASS | `qa_core.agent_monitoring.models` |
| P0 | 证据可能越界或泄漏 Secret | 仓库内路径、文本白名单、2 MB 上限、Secret 样式拒绝 | PASS | `tests/unit/test_agent_monitoring.py` |
| P0 | 证据缺失可能被误写成通过 | 固定输出 `INSUFFICIENT_EVIDENCE` | PASS | missing/secret/outside-path tests |
| P0 | 没有一个失败事件生成结构化诊断 | 用 Week 30 真实 Android 工件执行 | PASS | `ai/runs/week30-real-evidence-final/run.json` |
| P1 | 没有定时维护扫描入口 | 扫描最近周报头部状态并保留原始状态 | PASS | `weekly-maintenance-real-final` |
| P1 | 没有 GitHub 定时 Workflow | 新增每日 cron 和手动触发配置 | PARTIAL | Workflow 文件存在，远端运行 `NOT RUN` |
| P2 | 没有 Golden Tasks | 新增 30 条五类监控评测任务 | PASS | `ai/evals/golden_tasks/monitoring.yaml` |
| P2 | 没有准确率、证据率、成本和延迟 | 新增隔离评测器和 `evaluation.json` | PASS | 30/30，P95 7.86 ms |
| P2 | 没有真实 LLM Token/幻觉率 | 当前只实现确定性分析器 | NOT RUN | 外部 Provider 未接入 |
| P2 | 没有人工采纳率 | 不伪造人工复核 | NOT RUN | `human_modification_rate=null`、`accepted_rate=null` |

Agent 监控核心骨架在可用环境中为 `PASS`。Week 31 整体仍为 `PARTIAL`，因为
GitHub 定时运行和外部模型 Provider 没有真实执行证据。

## 真实失败事件 / Real Failure Event

输入事件：

```text
ai/events/week30-avd-rendering-failure.json
```

该事件引用两个真实 API 35 AOSP ATD 工件和 `reports/weekly/WEEK-30.md`。
实际运行：

```powershell
.\scripts\run_agent_monitoring.ps1 `
  -Event ai\events\week30-avd-rendering-failure.json `
  -RunId week30-real-evidence-final `
  -TriggerSource week31-acceptance
```

实际结果：

```text
Outcome: DIAGNOSED
Source status: FAILED
Severity: high
Suspected layer: device-lab
Confidence: 0.95
Evidence files: 3
Token usage: 0
Cost: 0
```

打包后的证据：

```text
ai/runs/week30-real-evidence-final/evidence/001-mobile-performance-avd-api35-v2.json
ai/runs/week30-real-evidence-final/evidence/002-mobile-performance-avd-api35-secondary.json
ai/runs/week30-real-evidence-final/evidence/003-WEEK-30.md
```

诊断建议是确认 ATD 的帧采集能力，并在兼容的非 ATD 镜像或设备上复采。它没有
宣布 Android 渲染通过，也没有把零帧当成 0% jank。

## 定时维护扫描 / Scheduled Maintenance Scan

本地按 `schedule` 语义扫描最近四份周报：

```powershell
.\scripts\run_agent_monitoring.ps1 `
  -ScanWeekly `
  -RunId weekly-maintenance-real-final `
  -TriggerSource local-schedule-acceptance
```

实际结果：

```text
Outcome: DIAGNOSED
Current report status: PARTIAL
Evidence statuses: PARTIAL, PASS
Severity: medium
Suspected layer: test
Evidence files: 4
Confidence: 0.95
```

扫描读取 `WEEK-30` 到 `WEEK-27` 的报告头部，没有把正文中的历史 `FAILED`
关键字提升为当前状态。

`.github/workflows/agent-monitoring.yml` 已配置每日 cron、`workflow_dispatch`、
只读权限、周报扫描、Golden Tasks 和工件上传。该 Workflow 尚未在 GitHub
远端真实运行，因此远端定时触发状态为 `NOT RUN`。

## Golden Tasks / Golden Tasks

`ai/evals/golden_tasks/monitoring.yaml` 包含 30 条任务：

| Agent | 任务数 / Tasks | 覆盖 / Coverage |
| --- | ---: | --- |
| 性能监控 | 6 | API SLO、PostgreSQL、Redis、一致性 |
| Flaky 监控 | 6 | 重跑不一致、断言、部分和延期状态 |
| CI 监控 | 6 | 工件缺失、超时、Checkout、Runner、未运行 |
| iOS 环境监控 | 6 | Xcode、WDA、Simulator、签名、WebView、通知 |
| 每周维护监控 | 6 | PARTIAL、FAILED、BLOCKED、DEFERRED、PASS、证据不足 |

实际评测：

```powershell
.\scripts\evaluate_agent_monitoring.ps1
```

| Metric | Result |
| --- | ---: |
| Passed / Total | 30 / 30 |
| Accuracy | 1.00 |
| Evidence reference rate | 1.00 |
| False-positive rate | 0.00 |
| False-negative rate | 0.00 |
| Mean latency | 4.25 ms |
| P95 latency | 7.86 ms |
| Token usage | 0 |
| External cost | 0 |
| Human modification rate | `null` |
| Accepted rate | `null` |

这些指标描述确定性规则分析器，不代表外部 LLM 的幻觉率、Token 成本或人工
采纳率。

## 误判与修正 / Misjudgments and Corrections

本次保留了两次真实误判，没有通过改低预期来掩盖：

1. 第一次 Golden Task 评测为 `24/30`。Redis 一致性被 PostgreSQL 关键词抢先
   归类，CI 断言失败被 `checkout` 关键词覆盖，每周维护扫描被报告中的
   Android/iOS 内容带偏。修正规则优先级后为 `30/30`。
2. 第一次真实 Week 30 事件被错误归到 `ios-environment`，因为证据周报同时
   包含 iOS 文本。修正为事件自身摘要和类型优先，证据全文只在事件事实不足时
   补充；第二次归到 `device-lab`。
3. 第一次定时扫描把周报正文中的历史 `FAILED` 提升为当前状态。修正为只读取
   显式 `status` 字段或报告头部状态行；第二次保留 `PARTIAL`。

错误运行保留在本地忽略目录 `ai/runs/week30-real-evidence/`，用于复盘规则
优先级，不作为正确结果。

## 术语解释 / Glossary

| 名词 / Term | 简单解释 / Plain Meaning | 作用 / Purpose | 在本项目中的位置 |
| --- | --- | --- | --- |
| Monitor Event | 一个带原始状态和证据路径的监控输入 | 限定 Agent 读取范围 | `MonitorEvent` |
| Evidence Package | 从源工件复制出的受控证据副本 | 支持复核和哈希追踪 | `ai/runs/<run-id>/evidence/` |
| Finding | 带严重性、候选层、置信度和动作的诊断 | 进入人工复核 | `Finding` |
| Golden Task | 有明确正确输出的回归输入 | 评测规则准确率 | `ai/evals/` |
| `INSUFFICIENT_EVIDENCE` | 没有安全、可打包证据时的结论 | 防止猜测为通过 | run outcome |
| Deterministic Analyzer | 不调用外部模型的固定规则分析器 | 当前零 Token、零成本骨架 | `qa-core-read-only-monitor:v1` |

## 通俗解读 / Plain-Language Guide

监控系统像楼里的烟雾报警器，先由确定性的传感器报警；Agent 像拿到报警记录、
楼层图和巡检日志的只读分析员，指出“最值得先检查哪一层”。分析员不能关掉
报警器，也不能在没有日志时说“没事”。

```mermaid
flowchart LR
    S["Sensor / CI / Weekly scan"] --> E["MonitorEvent"]
    E --> C["Safe evidence collector"]
    C --> R["Read-only rules"]
    R --> F["Finding + evidence"]
    F --> H["Human review"]
    C --> I["INSUFFICIENT_EVIDENCE"]
```

**一句话理解：** 确定性规则负责报警，Agent 负责带证据解释，人工负责决定是否
采取动作。

## 计划位置 / Plan Position

```mermaid
flowchart LR
    W30["Week 30<br/>Mobile Performance<br/>PARTIAL"] --> W31["Week 31<br/>Agent Monitoring Slice<br/>PARTIAL"]
    W31 --> W32["Week 32<br/>Full CI + Comprehensive Acceptance<br/>NEXT"]
    class W31 partial
    classDef partial fill:#b7791f,color:#fff,stroke:#8a5a14,stroke-width:2px
```

本次为 Week 32 的完整 CI、真实模型评测和人工采纳反馈提供可执行骨架。

## 验收方式 / Acceptance Method

```powershell
.\scripts\run_agent_monitoring.ps1 `
  -Event ai\events\week30-avd-rendering-failure.json `
  -RunId week30-real-evidence-final

.\scripts\run_agent_monitoring.ps1 `
  -ScanWeekly `
  -RunId weekly-maintenance-real-final

.\scripts\evaluate_agent_monitoring.ps1
uv run pytest tests\unit -q
uv run ruff check .
uv run mypy packages tests performance
uv run python scripts/build_doc_index.py
uv run python scripts/build_doc_index.py --check
```

通过标准：

```text
Real failure event: DIAGNOSED with evidence
Weekly scan: PARTIAL preserved
Golden Tasks: >= 90% accuracy
Unit tests: PASS
Ruff: PASS
Mypy: PASS
Documentation index: up to date
```

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 执行环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Focused monitoring tests | PASS | Windows / project venv | `11 passed in 0.22s` |
| Full unit regression | PASS | Windows / project venv | `356 passed in 8.77s` |
| Ruff | PASS | Windows | `All checks passed!` |
| Full Mypy | PASS | Windows | `Success: no issues found in 185 source files` |
| Real Week 30 event | PASS | Windows | `week30-real-evidence-final` |
| Local scheduled scan | PASS | Windows | `weekly-maintenance-real-final` |
| Golden Tasks | PASS | Windows | 30/30, evidence rate 1.0 |
| GitHub scheduled Workflow | NOT RUN | GitHub Actions | Workflow exists but not pushed/executed |
| External LLM provider | NOT RUN | External model | deterministic analyzer only |
| Human acceptance review | NOT RUN | Human reviewer | accepted rate remains null |

## 变更文件 / Files Changed

- `packages/qa_core/agent_monitoring/`
- `scripts/run_agent_monitoring.py`
- `scripts/run_agent_monitoring.ps1`
- `scripts/evaluate_agent_monitoring.py`
- `scripts/evaluate_agent_monitoring.ps1`
- `tests/unit/test_agent_monitoring.py`
- `ai/README.md`
- `ai/events/week30-avd-rendering-failure.json`
- `ai/evals/golden_tasks/monitoring.yaml`
- `ai/evals/fixtures/`
- `.github/workflows/agent-monitoring.yml`
- `.gitignore`
- `docs/architecture/agent-monitoring.md`
- `docs/runbooks/agent-monitoring-triage.md`
- `README.md`
- `reports/weekly/WEEK-31.md`
- `docs/README.md`
- `reports/README.md`

## 证据路径 / Evidence

- 真实失败事件：`ai/runs/week30-real-evidence-final/run.json`
- 真实失败报告：`ai/runs/week30-real-evidence-final/report.md`
- 定时扫描：`ai/runs/weekly-maintenance-real-final/run.json`
- Golden Task 配置：`ai/evals/golden_tasks/monitoring.yaml`
- 生成评测：`ai/eval-runs/`（Git 忽略）
- 运行目录：`ai/runs/`（Git 忽略）

## 未验证项 / Unverified Items

- GitHub Actions 每日 cron 尚未在远端运行。
- 未接入真实语言模型 Provider，因此没有外部模型 Token、成本、幻觉率和 P95
  模型延迟。
- 没有人工采纳或人工修改记录，不能计算采纳率和人工修改率。
- 未对真实 CI Job 日志、Allure 历史和 Prometheus 时间序列做在线 Agent 分析。
- 当前规则覆盖 30 条 Golden Tasks，不代表能解释所有未知失败。

## 风险与限制 / Risks and Limitations

- 当前工作树有大量未提交改动，报告描述本地文件状态，不是提交事实。
- 确定性规则可能被关键词顺序影响；本次已经记录三类误判和回归防护，但未知
  组合仍可能误分类。
- 证据拒绝 Secret 样式内容，不能替代源系统脱敏。
- 本地生成的 `ai/runs/` 和 `ai/eval-runs/` 被 Git 忽略，需从运行或 CI 工件
  获取。

## 下一步 / Next Plan

1. 推送 Workflow 并取得一次真实 GitHub 定时运行工件。
2. 接一个受控只读模型 Provider，保持同一事件和输出 Schema，不扩大工具权限。
3. 用真实 CI 失败、Flaky 历史和 Prometheus SLO 证据扩充 Golden Tasks。
4. 建立人工复核记录，计算采纳率、人工修改率和节省时间。
5. 完成 Week 31 其余 Android/iOS/性能 CI 流水线后再评估 Week 31 整体完成门。
