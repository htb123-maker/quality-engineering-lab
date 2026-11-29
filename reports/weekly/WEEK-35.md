# WEEK-35 - MySQL、缺陷统计与 Agent Runtime 收口 / Quality Closure

- 计划 / Plan: Week35，MySQL 兼容、缺陷闭环统计、剩余 Agent runtime bridge、周报和 PR 收口
- 日期 / Date: 2026-11-29
- 分支 / Branch: `study/week-35-quality-closure`
- 基线提交 / Base Commit: `fecf2cc`
- 验证提交 / Verified Commit: `38c59b2`
- PR: [#18](https://github.com/htb123-maker/quality-engineering-lab/pull/18)
- 状态 / Status: **通过 / PASS - LOCAL AND CI VERIFIED**

## 目标 / Goal

```text
MySQL 8.4 compatibility
+ read-only defect lifecycle metrics
+ flaky / iOS environment / weekly maintenance runtime agents
+ weekly report and stacked PR
-> quality closure evidence
```

硬件导致的跨主机、设备池、旧 iOS runtime 和电量采集缺口继续保留
`BLOCKED` / `DEFERRED`，不作为本轮伪造通过的条件。

## 完成范围 / Implemented Scope

### MySQL 兼容

- 新增 opt-in `mysql` Compose profile、独立 volume 和 MySQL 8.4 init schema。
- 新增 `MysqlCompatibilityClient`，使用 PyMySQL，不引入 ORM。
- 覆盖事务回滚、唯一约束、Upsert、JSON、索引和 Repeatable Read isolation。
- 统一 Pipeline 新增 required `mysql` job 和 `mysql-junit.xml`。

### 缺陷闭环统计

- 新增 `configs/defect-tracking.yaml`。
- 通过 GitHub API 只读获取 Issue 和时间线。
- 新增 MTTR、重开率、重复率、泄漏率、链接完整率、人工审批率和 triage
  precision。
- 缺失证据保持 `null` / `INSUFFICIENT_EVIDENCE`。

### Agent Runtime

- `flaky-monitor` 读取单测试 JUnit 结果和 quality history。
- `ios-environment-monitor` 读取真实 `ios-environment.json`。
- `weekly-maintenance` 在统一 Pipeline 的 scheduled/manual job 中扫描周报和趋势。
- Flaky 首次没有跨 Run 样本时返回 `INSUFFICIENT_EVIDENCE`。

## 验证 / Verification

| Check | Result | Evidence |
| --- | --- | --- |
| Ruff | PASS | `All checks passed!` |
| Mypy | PASS | `Success: no issues found in 249 source files` |
| Full unit regression | PASS | `423 passed in 8.92s` |
| Compose config | PASS | `docker compose --profile mysql config --quiet` |
| Defect metrics | PASS | real Issue `#16`; MTTR `14.803h` |
| Defect automatic writes | PASS | `0` |
| Weekly maintenance job | PASS | Run `46228744272`; 32 reports scanned; 10 findings preserved |
| MySQL real service | PASS | MySQL 8.4 InnoDB ready; `6 passed in 1.00s` |
| MySQL CI job | PASS | Run `46229179338`; `6 passed` |
| Defect metrics CI job | PASS | Run `46229179338`; `automatic_writes=0` |
| iOS environment monitor | PASS | `ios-environment.json` consumed by runtime monitor |
| Flaky baseline | INSUFFICIENT_EVIDENCE | Run `46226387403`; first history point only |
| Flaky cross-run monitor | PASS | Run `46229179338`; 765 observed tests, 0 candidates |
| Unified PR CI | PASS | Run `46229179338`; all required jobs and Trend PASS |

## 缺陷指标 / Defect Metrics

真实 Issue `#16`：

| Metric | Value |
| --- | ---: |
| Total / closed issues | 1 / 1 |
| MTTR hours | 14.803 |
| Reopen rate | 0.0 |
| Duplicate rate | 0.0 |
| Leakage rate | 0.0 |
| Link completeness | 1.0 |
| Manual approval rate | 1.0 |
| Triage precision | 1.0 |
| Automatic writes | 0 |

这些数值描述一个真实样本，不宣称已经形成稳定组织趋势。

## Agent 优先级 / Runtime Priority

| Priority | Agent | Runtime path |
| --- | --- | --- |
| P1 | `flaky-monitor` | quality history + individual JUnit cases |
| P1 | `ios-environment-monitor` | macOS Simulator preflight JSON |
| P2 | `weekly-maintenance` | unified pipeline scheduled/manual job |

## 未验证与限制 / Unverified and Limits

- Flaky 第一次运行只建立 history；本次已用第二次 Run 完成稳定比较。
- Weekly maintenance 当前是 advisory，不是阻塞门禁。
- 缺陷统计目前只有 Issue `#16` 一个真实样本，趋势意义有限。
- 现有 P1 硬件缺口保持不变：
  - 跨主机 Locust；
  - Android 设备池；
  - 前一主版本 iOS Simulator；
  - 非充电 Android 电量；
  - 本地 Apple 签名和完整真机矩阵。

## 下一步 / Next

1. 人工评审并决定 stacked PR 的合并顺序。
2. 在硬件条件变化后重试 P1 设备、跨主机和旧 runtime 项。
3. 增加更多真实缺陷样本后再判断 MTTR、重开率和泄漏率趋势。

## PR 收尾 / Pull Request Stack

| Scope | PR |
| --- | --- |
| Week 23 | [#19](https://github.com/htb123-maker/quality-engineering-lab/pull/19) |
| Week 24 | [#20](https://github.com/htb123-maker/quality-engineering-lab/pull/20) |
| Weeks 25-30 | [#21](https://github.com/htb123-maker/quality-engineering-lab/pull/21) |
| Week 31 | [#22](https://github.com/htb123-maker/quality-engineering-lab/pull/22) |
| Week 32 | [#23](https://github.com/htb123-maker/quality-engineering-lab/pull/23) |
| Week 33 | [#24](https://github.com/htb123-maker/quality-engineering-lab/pull/24) |
| Week 34 | [#17](https://github.com/htb123-maker/quality-engineering-lab/pull/17) |
| Week 35 | [#18](https://github.com/htb123-maker/quality-engineering-lab/pull/18) |

推荐人工合并顺序从较早 PR 到 Week35。旧 PR #15 已标注由 #21 取代，但没有
自动关闭。所有 PR 均未合并或批准发布。

## 历史周报回填 / Historical Weekly Backfill

2026-11-29 根据 `DAY-01` 到 `DAY-07` 按计划主题回填了：

- `WEEK-01.md`：工程基线与测试骨架；
- `WEEK-02.md`：本地 SUT、PostgreSQL 与 Redis；
- `WEEK-03.md`：Android/iOS Session、三类 Smoke 与 CI 骨架。

回填没有改变日报中的历史结果、端口或限制。Weekly maintenance agent 复核为
`reports=35`、`missing_week_numbers=[]`；仍保留 Week 17–30 的既有
`PARTIAL/BLOCKED/DEFERRED` 状态。
