# WEEK-39 - API Provider 验证与成本证据 / API Provider Validation and Cost Evidence

- 计划 / Plan: Week39，真实 API 可访问性、版本化成本和真实 Provider 失败任务
- 日期 / Date: 2026-12-09
- 分支 / Branch: `study/week-39-api-validation-cost-depth`
- 基线提交 / Base Commit: `c3f939b`
- 状态 / Status: **通过 / PASS - LOCAL OPENAI-COMPATIBLE PROVIDER VERIFIED; CLOUD BILLING BLOCKED**

## 计划目标 / Plan Goal

Week 38 已完成受控 LLM 分析层和 Codex CLI 真实运行。Week 39 继续处理 Week 38
“下一步”中最可执行的三项：

```text
API Provider 最小真实调用
-> provider/contract 失败分类
-> provider:model 版本化价格
-> 新增真实 403 Golden Task
-> Codex CLI 回归评测
```

不修改 deterministic outcome，不自动重试 API 调用，不猜测模型价格。

## 完成状态 / Completion Status

| 优先级 / Priority | 任务 / Task | 结果 / Result | 证据 / Evidence |
| --- | --- | --- | --- |
| P1 | Gemini 最小真实调用 | BLOCKED | 项目未启用 paid tier，HTTP 403 |
| P1 | OpenAI 最小真实调用 | NOT RUN | 无 `OPENAI_API_KEY` / `QA_LLM_MODEL` |
| P1 | 本地 OpenAI-compatible HTTP 调用 | PASS | llama.cpp + Qwen 0.5B，真实 HTTP 200 |
| P1 | Provider 阻断分类 | PASS | 403/429/网络 -> BLOCKED；schema/citation -> FAILED |
| P1 | 版本化成本表 | PASS | pricing schema 2 + provider:model 精确匹配 |
| P1 | 缺价格不猜测 | PASS | `INCOMPLETE`、`null`、`unpriced_models` |
| P2 | 新增真实失败任务 | PASS | Gemini 403 -> `LLM-011` |
| P2 | Codex / 本地 HTTP Provider 评测 | PASS | 均为 11/11、accuracy 1.0 |
| P2 | 人工逐条审查 | NOT RUN | 新任务集没有新增批准记录 |

Week 39 核心门为 `PASS`。本地 OpenAI-compatible HTTP Provider 使用真实模型完成
11 条任务，解决了外部 API billing 导致的执行阻塞。Gemini 和 OpenAI 的云 Provider
仍分别保持 `BLOCKED` / `NOT RUN`，没有被改写为成功。

## Gemini 真实结果 / Real Gemini Result

Codex CLI 执行：

```powershell
$env:QA_LLM_MODEL = "gemini-2.5-flash"

& .\.venv\Scripts\python.exe scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider gemini `
  --require-provider `
  --output artifacts\ai\week39\gemini-minimal-classified.json
```

实际结果：

```text
status=BLOCKED
failure_class=provider
final_outcome=FAILED
exit_code=2
HTTP 403: Gemini API free tier is not available for this project
```

响应正文明确要求启用 billing。未读取或输出 API key。没有自动重试或绕过项目权限。

第一次调用时，403 被旧实现映射为 `FAILED`。Week 39 将其修正为外部 Provider
`BLOCKED`，deterministic `FAILED` 保持不变。这是本轮发现并修复的真实误判。

## 本地 Provider 替代路径 / Local Provider Fallback

llama.cpp 的 CPU 版本和 Qwen2.5 0.5B Instruct GGUF 都保存在 D 盘：

```text
D:\Downloads\qa-local-llm\.tools\llama.cpp
D:\Downloads\qa-local-llm\.local-models\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf
```

服务启动：

```powershell
& D:\Downloads\qa-local-llm\.tools\llama.cpp\llama-server.exe `
  --model D:\Downloads\qa-local-llm\.local-models\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf `
  --host 127.0.0.1 `
  --port 18080 `
  --ctx-size 4096 `
  --threads 8 `
  --device none `
  --jinja
```

受控分析：

```powershell
$env:QA_LLM_BASE_URL = "http://127.0.0.1:18080/v1"
$env:QA_LLM_MODEL = "qwen2.5-0.5b-instruct"
$env:QA_LLM_JSON_SCHEMA = "1"

& .\.venv\Scripts\python.exe scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider compatible `
  --require-provider `
  --output artifacts\ai\week39\local-qwen-control-schema.json
```

单条结果：`PASS`、679 Tokens、证据 `E001/E002`，deterministic `FAILED` 不变。
HTTP Provider 的严格 JSON Schema 同时限制 `evidence_ids` 只能引用当前证据包，
并注入确定的 `recommended_severity`，避免小模型复制输入 JSON 或把 agent id
当 citation。

## 成本表 / Pricing

新增 pricing schema 2：

```text
provider
model key = provider:model
currency = USD
source
retrieved_at
effective_date
input_usd_per_million
output_usd_per_million
```

缺少 model 价格时输出：

```text
cost_status=INCOMPLETE
total_cost_usd=null
unpriced_models=["provider:model"]
```

没有提供真实批准价格表，因此本轮 Codex CLI 的 `cost_usd` 仍为 `null`。零价格
不能被当成“免费”，订阅制 Codex CLI 也不能猜成 API Token 价格。

## 11 条真实评测 / 11-Task Evaluation

执行：

```powershell
& .\.venv\Scripts\python.exe ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week39.jsonl `
  --provider codex `
  --require-provider `
  --minimum-tasks 11 `
  --output artifacts\ai\week39\controlled-analysis-eval-codex.json

$env:QA_LLM_BASE_URL = "http://127.0.0.1:18080/v1"
$env:QA_LLM_MODEL = "qwen2.5-0.5b-instruct"
$env:QA_LLM_JSON_SCHEMA = "1"

& .\.venv\Scripts\python.exe ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week39.jsonl `
  --provider compatible `
  --require-provider `
  --minimum-tasks 11 `
  --output artifacts\ai\week39\controlled-analysis-eval-local-qwen-v2.json
```

实际结果：

```text
status=PASS
tasks=11
accuracy=1.0
false_pass_count=0
total_tokens=173393
p95_latency_ms=6087.997
cost_usd=null
human_review=NOT RUN
```

本地 HTTP 执行：

```powershell
& .\.venv\Scripts\python.exe ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week39.jsonl `
  --provider compatible `
  --require-provider `
  --minimum-tasks 11 `
  --output artifacts\ai\week39\controlled-analysis-eval-local-qwen-v2.json
```

实际结果：

```text
status=PASS
tasks=11
accuracy=1.0
false_pass_count=0
total_tokens=8236
p95_latency_ms=6064.145
cost_usd=null
human_review=NOT RUN
```

两种真实 Provider 都达到 11/11；本地 HTTP 结果证明 Week 39 不需要付费云账号也能
完成 Provider 接口验收。Codex CLI 结果保留为独立对照证据。

任务来源：

- 6 条 MySQL 连接拒绝 `BLOCKED`。
- 1 条 Prometheus 连接拒绝 `BLOCKED`。
- 2 条 BrowserStack quota `FAILED`。
- 1 条 rerun recovery probe `PASS`。
- 1 条 Week 39 Gemini billing `BLOCKED`。

## 通俗解读 / Plain-Language Guide

API Provider 像外部翻译服务。材料已经编号、结论已经由本地规则决定；翻译服务
如果因为账号欠费不开门，流程应记录“外部服务被阻断”，不能写成“翻译内容错误”。

```mermaid
flowchart LR
    M["Deterministic monitor"] --> E["Bounded evidence"]
    E --> P["API provider"]
    P -->|401/403/429/network| B["BLOCKED<br/>provider"]
    P -->|bad schema/citation| F["FAILED<br/>contract"]
    P -->|valid cited JSON| A["PASS analysis"]
    M --> O["final_outcome never changes"]
```

**一句话理解：** 模型服务不开门是外部阻塞，模型乱写才是契约失败。

## 计划位置 / Plan Position

```mermaid
flowchart LR
    W37["Week37<br/>flaky evidence<br/>PASS"] --> W38["Week38<br/>controlled LLM<br/>PASS"]
    W38 --> W39["Week39<br/>API/cost depth<br/>PASS"]
    W39 --> W40["Next<br/>more real cases or cloud access"]
    class W39 complete
    classDef complete fill:#24865b,color:#fff,stroke:#186443,stroke-width:2px
```

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Week 39 focused tests | PASS | Windows `.venv` | `24 passed in 0.14s` |
| Full unit regression | PASS | Windows `.venv` | `463 passed in 9.42s` |
| Ruff | PASS | Windows | `All checks passed!` |
| Full Mypy | PASS | Windows | no issues in 265 source files |
| Gemini real call | BLOCKED | Gemini API | HTTP 403, billing required |
| Codex CLI 11 tasks | PASS | Codex CLI read-only | accuracy 1.0 |
| Local HTTP 11 tasks | PASS | llama.cpp + Qwen 0.5B | accuracy 1.0, 8,236 tokens |
| Cost schema v2 | PASS | Unit contracts | provider/model/source tests |
| Human review | NOT RUN | Reviewer | no new task-bound approval |

## 验收方式 / Acceptance Method

```powershell
$env:QA_LLM_MODEL = "gemini-2.5-flash"

& .\.venv\Scripts\python.exe scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider gemini `
  --require-provider `
  --output artifacts\ai\week39\gemini-minimal-classified.json

& .\.venv\Scripts\python.exe ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week39.jsonl `
  --provider codex `
  --require-provider `
  --minimum-tasks 11 `
  --output artifacts\ai\week39\controlled-analysis-eval-codex.json

& .\.venv\Scripts\python.exe -m pytest `
  tests\unit\test_controlled_llm.py `
  tests\unit\test_llm_analysis_eval.py -q
```

## 证据路径 / Evidence Paths

- Gemini 真实阻塞：`artifacts/ai/week39/gemini-minimal-classified.json`
- Codex 11-task 评测：`artifacts/ai/week39/controlled-analysis-eval-codex.json`
- Local 11-task 评测：`artifacts/ai/week39/controlled-analysis-eval-local-qwen-v2.json`
- Week 39 task set：`ai/golden_tasks/week39.jsonl`
- Provider-access fixture：`ai/fixtures/week39-provider-access-reports.json`
- Pricing example：`ai/evals/pricing/week39.example.json`
- Pricing rules：`ai/evals/pricing/README.md`

## 变更文件 / Files Changed

- `ai/agents/provider_contracts.py`
- `ai/agents/openai_responses.py`
- `ai/agents/gemini.py`
- `ai/agents/openai_compatible.py`
- `ai/agents/controlled_llm.py`
- `ai/agents/provider_factory.py`
- `ai/evals/run_llm_analysis_eval.py`
- `ai/evals/pricing/`
- `ai/fixtures/week39-provider-access-reports.json`
- `ai/golden_tasks/week39.jsonl`
- `tests/unit/test_controlled_llm.py`
- `tests/unit/test_llm_analysis_eval.py`
- `docs/architecture/controlled-llm-analysis.md`
- `docs/runbooks/controlled-llm-analysis.md`
- `docs/PLAN.md`
- `scripts/run_controlled_llm_analysis.py`
- `.env.example`
- `.gitignore`
- `reports/weekly/WEEK-39.md`
- `reports/README.md`

## 未验证项 / Unverified Items

- Gemini API 真实成功调用，需要项目启用 billing。
- OpenAI Responses API 真实调用，需要 key 和 approved model。
- 真实运行价格表，需要 operator 提供可追溯价格源。
- 新 task set 的逐条人工审查和采纳率。
- 429 真实 quota 响应；本轮只有契约测试。

## 下一步 / Next Plan

1. 在有明确批准和预算的环境启用 Gemini paid tier，复用相同最小调用。
2. 配置 OpenAI key/model，运行同一 11-task 任务集。
3. 提供版本化真实价格表后计算 API Token 成本。
4. 对新 task set 进行逐条人工审查，计算修改率和采纳率。
