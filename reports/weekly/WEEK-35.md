# WEEK-35 - MySQL、缺陷统计与 Agent Runtime 收口 / Quality Closure

- 计划 / Plan: Week35，MySQL 兼容、缺陷闭环统计、剩余 Agent runtime bridge、周报和 PR 收口
- 日期 / Date: 2026-11-29
- 分支 / Branch: `study/week-35-quality-closure`
- 基线提交 / Base Commit: `fecf2cc`
- 状态 / Status: **实施中 / IN PROGRESS - LOCAL VERIFIED, CI NOT RUN**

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

## 本地验证 / Local Verification

| Check | Result | Evidence |
| --- | --- | --- |
| Ruff | PASS | `All checks passed!` |
| Mypy | PASS | `Success: no issues found in 249 source files` |
| Full unit regression | PASS | `423 passed in 8.92s` |
| Compose config | PASS | `docker compose --profile mysql config --quiet` |
| Defect metrics | PASS | real Issue `#16`; MTTR `14.803h` |
| Defect automatic writes | PASS | `0` |
| Weekly maintenance runtime | PARTIAL | 31 reports scanned; 9 findings preserved |
| MySQL real service | PASS | MySQL 8.4 InnoDB ready; `6 passed in 1.00s` |
| Unified CI | NOT RUN | Code not pushed yet |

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

- MySQL 本地真实服务已执行；统一 CI 仍需在干净 Runner 上复验。
- Flaky 第一次运行只建立 history，第二次才能形成稳定比较。
- Weekly maintenance 当前是 advisory，不是阻塞门禁。
- 现有 P1 硬件缺口保持不变：
  - 跨主机 Locust；
  - Android 设备池；
  - 前一主版本 iOS Simulator；
  - 非充电 Android 电量；
  - 本地 Apple 签名和完整真机矩阵。

## 下一步 / Next

1. 推送并运行统一 Quality Pipeline。
2. 运行 weekly maintenance job。
3. 更新本文真实 Run 证据和最终状态。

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
