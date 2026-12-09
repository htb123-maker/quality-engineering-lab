# Agent 监控排查 / Agent Monitoring Triage

## 1. 适用范围

用于只读 Agent 监控的定时扫描、CI 事件、证据打包和 Golden Task 评测。
不用于修改缺陷、阈值、权限、发布状态或生产数据。

## 2. 运行

```powershell
.\scripts\run_agent_monitoring.ps1 `
  -Event ai\events\week30-avd-rendering-failure.json `
  -RunId week30-real-evidence

.\scripts\run_agent_monitoring.ps1 -ScanWeekly
.\scripts\evaluate_agent_monitoring.ps1
```

默认 Golden Task 文件为 `ai/evals/golden_tasks/monitoring.yaml`。

输出位于：

```text
ai/runs/<run-id>/run.json
ai/runs/<run-id>/report.md
ai/eval-runs/<evaluation-id>/evaluation.json
```

## 3. 快速判断

| Outcome | 处理 |
| --- | --- |
| `DIAGNOSED` | 人工检查 finding、证据和候选层，不直接认定根因 |
| `NO_ANOMALY` | 输入状态和证据没有产生异常 finding |
| `INSUFFICIENT_EVIDENCE` | 补齐安全证据并重跑，不得改成 PASS |
| `FAILED` | Agent 运行器自身失败，检查错误类型和运行目录 |

## 4. 常见问题

### `UNSAFE_SECRET`

证据中出现私钥、访问密钥、Bearer Token、密码或 Secret 样式内容。不要放宽
规则或手工复制原文；先脱敏源系统，再提供新的安全工件。

### `UNSAFE_PATH`

路径在仓库外或属于符号链接。将证据归档到测试工件目录，并使用仓库相对路径。

### `MISSING`

上游 Job 没有生成或上传工件。先修复归档链路，不能把缺失证据解释为通过。

### Golden Task 准确率低于 0.9

查看 `evaluation.json` 中 `passed=false` 的任务。优先判断规则优先级或状态映射
是否错误，不要为了通过而修改预期。误分类案例应保留在评测记录中。

## 5. 清理

`ai/runs/` 和 `ai/eval-runs/` 是本地或 CI 生成工件，不应提交。需要清理时
确认路径位于仓库根目录后删除对应运行目录。
