# Controlled LLM Analysis Runbook

## 1. Preconditions

- A validated deterministic `agent-monitor.json` exists.
- Select `openai`, `gemini`, `codex`, `auto`, or `none` explicitly.
- API providers require their key and `QA_LLM_MODEL`.
- OpenAI-compatible local providers require `QA_LLM_BASE_URL` and `QA_LLM_MODEL`;
  `QA_LLM_API_KEY` is optional for loopback test servers.
- Codex uses the existing local CLI login and does not require an API key.
- Keys exist only in the local git-ignored `.env` or an approved secret store.
- The operator has reviewed the evidence artifact and its commit/run ID.

Do not run this step to replace a missing JUnit, performance, or iOS preflight
artifact. Missing deterministic evidence stays `INSUFFICIENT_EVIDENCE`.

## 2. Offline Contract Check

```powershell
$python = ".\.venv\Scripts\python.exe"

& $python scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider none `
  --output artifacts\ai\week38\controlled-analysis-blocked.json
```

Expected: `status=BLOCKED`, `final_outcome` equals the fixture monitor outcome,
and `automatic_writes=0`.

To enforce provider availability:

```powershell
& $python scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider none `
  --require-provider
```

Expected exit code: `2`.

## 3. Real Provider Run

For OpenAI or Gemini, set local environment values without printing them:

```powershell
$env:OPENAI_API_KEY = "<set-by-secret-store>"
$env:GEMINI_API_KEY = "<set-by-secret-store>"
$env:QA_LLM_MODEL = "<approved-model>"
```

Then run:

```powershell
& $python scripts\run_controlled_llm_analysis.py `
  --report artifacts\ai\current\agent-monitor.json `
  --provider openai `
  --output artifacts\ai\week38\controlled-analysis.json `
  --require-provider
```

For a verified local real-model run without API credentials:

```powershell
& $python scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider codex `
  --output artifacts\ai\week38\controlled-analysis-codex.json `
  --require-provider
```

For a local OpenAI-compatible HTTP model:

```powershell
& D:\Downloads\qa-local-llm\.tools\llama.cpp\llama-server.exe `
  --model D:\Downloads\qa-local-llm\.local-models\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf `
  --host 127.0.0.1 `
  --port 18080 `
  --ctx-size 4096 `
  --threads 8 `
  --device none `
  --jinja

$env:QA_LLM_BASE_URL = "http://127.0.0.1:18080/v1"
$env:QA_LLM_MODEL = "qwen2.5-0.5b-instruct"
$env:QA_LLM_JSON_SCHEMA = "1"

& $python scripts\run_controlled_llm_analysis.py `
  --report ai\fixtures\week38-agent-monitor.json `
  --provider compatible `
  --require-provider `
  --output artifacts\ai\week39\local-qwen-control-schema.json
```

The Codex adapter uses a temporary empty directory, a read-only sandbox, stdin
prompt input, and an ephemeral session. It still inherits the authenticated
user-level Codex configuration; use an isolated API provider for stricter CI
configuration separation.

Expected:

```text
status=PASS
final_outcome=<unchanged deterministic monitor status>
automatic_writes=0
token_usage.total_tokens>0
request_id=<provider request ID>
```

### Batch evaluation

The Week 38 task set uses one monitor report per line. A report reference can
select one named report from a bundle:

```json
{
  "id": "LLM-001",
  "report": "../fixtures/week38-history-reports.json#LLM-001",
  "expected_status": "PASS",
  "expected_final_outcome": "BLOCKED",
  "expected_suspected_layer": "database",
  "expected_severity": "HIGH",
  "required_evidence": ["E001"]
}
```

First run the provider-availability gate without human review:

```powershell
& $python ai\evals\run_llm_analysis_eval.py `
  --tasks ai\golden_tasks\week38.jsonl `
  --provider codex `
  --require-provider `
  --output artifacts\ai\week38\controlled-analysis-eval-provider-probe.json
```

Without provider configuration this must exit `2`. The committed review covers
every historical task. Then run:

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

Expected with a configured provider and approved human review:

```text
status=PASS
tasks>=10
accuracy=1.0
false_pass_count=0
total_tokens>0
human_review.status=APPROVED
```

The pricing file is an explicit operator input. If its model entry is absent,
cost remains `null`; prices are never guessed.

The verified Week 38 run produced `10/10`, accuracy `1.0`, 156,574 total tokens,
P95 latency 5,929.958 ms, and an approved review gate.

The Week 39 Codex CLI run produced `11/11`, accuracy `1.0`, 173,393 total
tokens, and P95 latency 6,087.997 ms. Human review is `NOT RUN` for the new task
set, so no acceptance rate is claimed.

The Week 39 local OpenAI-compatible HTTP run produced `11/11`, accuracy `1.0`,
8,236 total tokens, and P95 latency 6,064.145 ms.

## 4. Failure Triage

| Symptom | Meaning | Action |
| --- | --- | --- |
| `status=BLOCKED`, provider-not-configured | Key or model missing | Configure both or use `codex` |
| `status=BLOCKED`, `failure_class=provider` + HTTP 401/403 | Credential, project permission, or billing issue | Fix account/project through an approved process |
| `status=BLOCKED`, HTTP 429 | Quota or rate limit | Wait or adjust quota; do not fake a result |
| `status=BLOCKED`, timeout/network | Provider unavailable | Preserve blocker; decide whether a later rerun is allowed |
| `status=FAILED`, unknown-citation | Model cited outside evidence pack | Inspect prompt/model; do not accept output |
| `status=FAILED`, schema error | JSON/schema contract violation | Keep deterministic verdict and rerun manually |

Never edit `final_outcome` to match the model and never mark a test passed because
the analysis layer passed.

## 5. Cost and Privacy

- The prompt contains bounded monitor evidence, not credentials.
- Secret-like values are redacted before the request.
- OpenAI requests set `store=false`.
- Gemini and Codex errors redact credential-like text.
- Codex uses a temporary empty directory and read-only sandbox.
- `cost_usd` remains `null` until a versioned pricing table is configured.
- Pricing schema 2 matches `provider:model`, source, retrieved date, and model
  effective date; a missing entry is incomplete, not zero-cost.
- The request has no automatic retry in this runbook.
- Provider response text is untrusted and is schema-validated before use.
- Human review must cover every task exactly once and remain within `valid_until`.
