# WEEK-36 - Agent 证据深度加固 / Agent Evidence Depth

- 计划 / Plan: Week36，CI runtime、Locust history、资源证据和 Agent 证据路径
- 日期 / Date: 2026-11-29
- 分支 / Branch: `study/week-36-agent-evidence-depth`
- 基线提交 / Base Commit: `482c70a`
- 状态 / Status: **实施中 / IN PROGRESS - LOCAL VERIFIED, CI NOT RUN**

## 计划目标 / Plan Goal

```text
GitHub Actions jobs/steps/failed logs
+ Locust result/history/failures/resources
-> richer ci-monitor and performance-monitor findings
-> stable evidence boundary for future LLM analysis
```

本轮不增加 Agent 数量，不引入 LLM 调用。目标先让确定性 Agent 看懂更多真实证据。

## 完成范围 / Implemented Scope

### CI Runtime

- 新增 GitHub Actions API collector。
- 读取 job/step 状态、conclusion、时间线和 suspected layer。
- 仅对失败 job 下载最多 100,000 字符日志。
- `ci-monitor` 在 `agent-monitor.json` 中包含 runtime summary 和证据路径。

### Performance Evidence

- 通过 `slo_passed` schema 定位真实 performance run。
- 读取 Locust history、failures、resources 和 SLO result。
- 输出 peak users、最大 RPS、最大 p95、failure rows 和资源中位数。
- CSV 缺失或出现 failure rows 时 fail closed。

## 本地验证 / Local Verification

| Check | Result | Evidence |
| --- | --- | --- |
| GitHub runtime collector unit tests | PASS | job/step、cause marker、failed log |
| Real GitHub Run collector | PASS | Run `46230563437`，11 jobs，0 failed |
| Performance evidence unit tests | PASS | history/resource/failure boundaries |
| Real Week25 Locust artifact | PASS | 40 samples，peak 4 users，0 failures |
| Artifact monitor focused tests | PASS | 19 passed |
| Ruff | PASS | `All checks passed!` |
| Mypy | PASS | no issues in changed evidence modules |
| Unified PR CI | NOT RUN | pending |

## 真实性能证据 / Real Performance Evidence

来自已有 Week25 isolated smoke artifact：

| Metric | Value |
| --- | ---: |
| Locust history samples | 40 |
| Peak users | 4 |
| Max RPS | 9.75 |
| Max p95 | 17 ms |
| Failure rows | 0 |
| API median CPU | 3.49% |
| PostgreSQL median CPU | 0.03% |
| Redis median CPU | 0.515% |

## 未验证项 / Unverified Items

- 当前最终 Run 全部成功，因此新 collector 没有下载真实失败日志；
  失败日志路径由 MockTransport 契约测试覆盖，统一 CI 会验证成功 Run 路径。
- 本轮仍不解析 Allure 附件和 rerun 记录。
- 本轮仍不调用 LLM，token、成本和模型延迟指标不适用。
- 硬件 P1 缺口保持不变。

## 下一步 / Next

1. 推送 Week36 并运行统一 PR CI。
2. 更新真实 Run 结果和最终状态。
3. 后续可评估 Allure/history 深挖和受控 LLM 分析层。
