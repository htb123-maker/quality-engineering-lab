# 只读 Agent 监控架构 / Read-Only Agent Monitoring Architecture

## 1. 定位

Agent 监控不是新的告警传感器。CI、pytest、Locust、Prometheus 和设备预检
先产生事实并判断阈值，Agent 只读取一个受控事件和有限证据，输出可人工复核的
结构化诊断。

```mermaid
flowchart LR
    T["Schedule / CI event"] --> E["MonitorEvent"]
    E --> C["Evidence collector"]
    C --> R["Deterministic rule detector"]
    R --> F["Structured finding"]
    F --> H["Human review"]
    C --> X["INSUFFICIENT_EVIDENCE<br/>when safe evidence is absent"]
```

## 2. 输入契约

每个 `MonitorEvent` 至少包含：

- `event_id`、`agent`、`event_type` 和触发来源。
- 原始 `status`，例如 `FAILED`、`PARTIAL`、`BLOCKED`、`DEFERRED`。
- 有长度上限的摘要和元数据。
- 最多 50 个仓库内证据路径。

`PASS`、`PARTIAL`、`FAILED`、`NOT RUN`、`BLOCKED`、`DEFERRED` 和
`INSUFFICIENT_EVIDENCE` 保持为不同状态，不能互相改写。

## 3. 证据边界

证据收集器只接受仓库内、UTF-8 文本、2 MB 以下且扩展名在白名单中的文件。
以下内容拒绝打包：

- 仓库外路径和符号链接。
- 二进制、超限文件和不在白名单中的类型。
- 私钥、常见访问密钥、Bearer Token、密码或 Secret 样式内容。

被拒绝的证据会保留 `UNSAFE_PATH`、`UNSAFE_SECRET`、`MISSING` 等状态；
没有可接受证据时，结果为 `INSUFFICIENT_EVIDENCE`。

## 4. 输出契约

每次运行写入 `ai/runs/<run-id>/`：

```text
event.json
evidence/<bounded-copies>
run.json
report.md
```

`run.json` 使用 `schema_version=1`，并保留计划要求的字段：
`run_id`、`trigger`、`model_config`、`evidence_paths`、`findings`、
`severity`、`suspected_layer`、`confidence`、`proposed_actions`、
`requires_human_approval`、`token_usage`、`cost`、`latency_ms`、
`human_modified` 和 `accepted`。

当前 `model_config` 是确定性分析器 `qa-core-read-only-monitor:v1`。因此
Token 和外部成本为 0。输出中的层和置信度是候选结论，不是根因证明。

## 5. Golden Tasks

`ai/evals/golden_tasks/monitoring.yaml` 包含 30 个任务，覆盖：

- 性能 SLO、PostgreSQL 和 Redis。
- Flaky 重跑不一致。
- CI 失败、工件缺失和环境阻塞。
- iOS 预检、WDA、Simulator 和未执行项。
- 每周维护状态和证据不足。

评测比较 `outcome`、`severity` 和 `suspected_layer`，并单独记录证据引用率、
误报率、漏报率、Token、成本、平均延迟和 P95 延迟。人工采纳率和人工修改率
在没有真实复核记录时保持 `null`。
