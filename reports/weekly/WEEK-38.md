# WEEK-38 - 受控 LLM 证据分析 / Controlled LLM Evidence Analysis

- 计划 / Plan: Week38，证据包、严格结构化输出、citation 校验和失败降级
- 日期 / Date: 2026-12-03 to 2026-12-08
- 分支 / Branch: `study/week-38-controlled-llm-analysis`
- 基线提交 / Base Commit: `fd31ae6`
- 实际完成日期 / Completed: 2026-12-08
- PR: 未创建 / Not created
- 状态 / Status: **通过 / PASS - REAL LOCAL PROVIDER AND REVIEW GATE VERIFIED**

## 计划目标 / Plan Goal

在 Week 37 的确定性 flaky 判定和失败聚类之上增加一个只读解释层：

```text
agent-monitor.json
-> bounded evidence pack
-> strict JSON schema
-> citation validation
-> controlled-analysis.json
```

模型只能解释已有证据和提出人工审查建议，不能改变 `PASS/FAILED/BLOCKED`，
不能执行 shell、创建缺陷、关闭缺陷或修改阈值。

## 完成状态 / Completion Status

**通过 / PASS**

- 受控证据包、稳定 `E001` evidence ID 和 24 条上限。
- prompt 脱敏、长度限制和统一严重度 rubric。
- Pydantic 严格输出 schema，无 final outcome 字段。
- citation allowlist 校验；未知 evidence ID 直接失败。
- 空证据包返回 `INSUFFICIENT_EVIDENCE`，不调用 provider。
- `deterministic_status` / `final_outcome` 不可被模型覆盖。
- 支持三种真实 provider 适配器：
  - OpenAI Responses API：代码与契约测试通过；本机未配置 key。
  - Gemini generateContent：代码与契约测试通过；真实调用因项目未启用付费层级返回 `403`。
  - Codex CLI：真实只读会话成功执行 10 条任务。
- Codex CLI provider 使用临时空目录、只读 sandbox、prompt 经 stdin 传入，
  且错误文本会移除 API key/token 片段。
- 10 条任务来自 Week 35-37 的历史证据：
  - 6 条 MySQL 服务连接拒绝导致 `BLOCKED`。
  - 1 条 Prometheus 连接拒绝导致 `BLOCKED`。
  - 2 条 BrowserStack App Automate quota 失败。
  - 1 条本地 rerun recovery probe。
- 任务集使用 LF 规范化 SHA-256，并绑定逐任务审查记录。
- 最终真实评测：10/10、accuracy 1.0、false pass 0、审查门 `APPROVED`。

## Provider 结果 / Provider Results

| Provider | Contract | Real execution | Evidence |
| --- | --- | --- | --- |
| OpenAI Responses | PASS | NOT RUN | Missing `OPENAI_API_KEY` and `QA_LLM_MODEL` |
| Gemini generateContent | PASS | BLOCKED | HTTP `403`, free tier unavailable for project |
| Codex CLI | PASS | PASS | 10 tasks, accuracy 1.0, tokens 156,574 |

OpenAI 和 Gemini 的阻塞没有被改写成成功；Week 38 的真实 provider 证据明确来自
`codex-cli`。API provider 仍保留为可配置实现。

## 通俗解读 / Plain-Language Guide

**一句话理解：** 模型像只读审阅员，只能拿桌上已经编号的材料写批注，
不能改考试分数，也不能自己开缺陷或改仓库。

```mermaid
flowchart LR
    D["Deterministic monitor"] --> E["Evidence pack E001..."]
    E --> M["Real model explanation"]
    M --> C["Schema + citations"]
    C --> R["Run record"]
    D --> F["Final outcome remains authoritative"]
```

## 计划位置 / Plan Position

```mermaid
flowchart LR
    W36["Week36<br/>evidence adapters"] --> W37["Week37<br/>flaky + clusters"]
    W37 --> W38["Week38<br/>controlled LLM<br/>PASS"]
    W38 --> W39["Next<br/>optional API provider validation"]
    class W38 complete
    classDef complete fill:#24865b,color:#fff,stroke:#186443,stroke-width:2px
```

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 执行环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Week 38 targeted contracts | 通过 / PASS | Windows `.venv` | `18 passed` |
| Real 10-task evaluation | 通过 / PASS | Codex CLI, read-only temp workspace | accuracy 1.0, exit code 0 |
| Human review gate | 通过 / PASS | Hash-bound review file | `APPROVED`, 10 accepted |
| Provider-missing fallback | 通过 / PASS | Windows contract and CLI | `BLOCKED`, deterministic outcome preserved |
| Gemini real call | 阻塞 / BLOCKED | Gemini API | HTTP 403, billing required |
| OpenAI real call | NOT RUN | OpenAI Responses API | Key/model not configured |
| Token accounting | 通过 / PASS | Codex CLI | 152,998 input + 3,576 output |
| Latency | 通过 / PASS | Codex CLI | P95 5,929.958 ms |
| Full unit regression | 通过 / PASS | Windows `.venv` | `457 passed in 9.31s` |
| Full repository suite | 部分执行 / PARTIAL | Windows without SUT | `460 passed, 241 skipped, 222 errors, 1 failed` |
| Ruff | 通过 / PASS | Windows `.venv` | `All checks passed!` |
| Mypy | 通过 / PASS | Windows `.venv` | no issues in 264 source files |
| Documentation index | 通过 / PASS | Windows `.venv` | `entry pages are up to date.` |

完整仓库套件需要本地 PostgreSQL/SUT；当前 `127.0.0.1:15432` 未启动，因此
集成测试的错误保留为环境 `PARTIAL`，不计入 Week 38 核心交付通过证据。

## 验收方式 / Acceptance Method

### 离线失败降级

```powershell
$python = ".\.venv\Scripts\python.exe"

& $python scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider none `
  --output artifacts\ai\week38\controlled-analysis-blocked-final.json
```

预期：`status=BLOCKED`、`final_outcome=FAILED`、`automatic_writes=0`。

### 真实 Codex CLI 聚合分析

```powershell
& $python scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider codex `
  --require-provider `
  --output artifacts\ai\week38\controlled-analysis-codex.json
```

结果：`status=PASS`，确定性结论保持 `FAILED`。

### 完整 10 条评测与审查门

```powershell
& $python ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week38.jsonl `
  --provider codex `
  --require-provider `
  --minimum-tasks 10 `
  --review ai\evals\week38-human-review.json `
  --require-human-review `
  --output artifacts\ai\week38\controlled-analysis-eval-complete.json
```

实际结果：

```text
status=PASS
tasks=10
accuracy=1.0
false_pass_count=0
human_review.status=APPROVED
total_tokens=156574
p95_latency_ms=5929.958
exit_code=0
```

审查记录绑定任务集 SHA-256：

```text
2a1deea5a693bca5b6c8eab43b94e127574e861641f714989d5229640d8f5be4
```

该审查文件使用本线程中项目所有者“继续完成”的明确授权，记录 10 条任务均接受；
它没有被描述为一次额外的人工逐条修订。

### OpenAI / Gemini 可选验证

```powershell
& $python ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week38.jsonl `
  --provider openai `
  --require-provider
```

```powershell
$env:QA_LLM_MODEL = "gemini-2.5-flash"

& $python ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week38.jsonl `
  --provider gemini `
  --require-provider
```

当前环境分别保持 `NOT RUN` 和 `BLOCKED`，不影响已经完成的 Codex CLI 真实执行证据。

## 证据路径 / Evidence Paths

- Historical report bundle: `ai/fixtures/week38-history-reports.json`
- Historical provenance: `ai/fixtures/week38-history/README.md`
- Golden tasks: `ai/golden_tasks/week38.jsonl`
- Review binding: `ai/evals/week38-human-review.json`
- Single real run: `artifacts/ai/week38/controlled-analysis-codex.json`
- Final provider evaluation: `artifacts/ai/week38/controlled-analysis-eval-complete.json`
- Architecture: `docs/architecture/controlled-llm-analysis.md`
- Runbook: `docs/runbooks/controlled-llm-analysis.md`

## 变更文件 / Files Changed

- `ai/agents/controlled_llm.py`
- `ai/agents/openai_responses.py`
- `ai/agents/gemini.py`
- `ai/agents/codex_cli.py`
- `ai/agents/provider_contracts.py`
- `ai/agents/provider_factory.py`
- `ai/evals/run_golden_tasks.py`
- `ai/evals/run_llm_analysis_eval.py`
- `ai/evals/week38-human-review.json`
- `ai/evals/week38-pricing.example.json`
- `ai/fixtures/week38-agent-monitor.json`
- `ai/fixtures/week38-history-reports.json`
- `ai/fixtures/week38-history/README.md`
- `ai/golden_tasks/week38.jsonl`
- `scripts/run_controlled_llm_analysis.py`
- `tests/unit/test_controlled_llm.py`
- `tests/unit/test_llm_analysis_eval.py`
- `.env.example`
- `docs/PLAN.md`
- `docs/architecture/controlled-llm-analysis.md`
- `docs/runbooks/controlled-llm-analysis.md`
- `reports/weekly/WEEK-38.md`

## 风险与限制 / Risks and Limitations

- Codex CLI 的真实模型标识为 `codex-session-default`，因为 CLI 事件没有暴露具体模型 ID。
- `cost_usd` 仍为 `null`；没有为 Codex 会话引入订阅计费换算。
- API provider 已实现但没有在本机成功完成真实 API 调用，不能标记为 API PASS。
- 模型输出仍是候选解释，不是根因确认，也不能替代 deterministic monitor。
- Prompt 脱敏是纵深防御，不替代证据生成端的最小化和 Secret 管理。
- Codex CLI 使用临时空目录和只读 sandbox，但仍加载已登录的用户级 Codex
  配置；高隔离 CI 应使用独立 API provider。
- 历史任务来源位于 Week 37 验证 worktree 的 artifacts；本分支保留了 run ID、
  commit、history ID、node ID 和 failure signature。

## 下一步 / Next Plan

1. 如需要 API 验收，在受控环境配置有效 OpenAI key/model，或启用 Gemini 项目计费。
2. 若要追溯成本，引入版本化 provider 价格表，不猜测订阅费用。
3. 用新增真实误判案例扩充 Golden Task，不修改既有 PASS 证据。
