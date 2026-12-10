# Controlled LLM Analysis

## Purpose

Week 38 adds an optional explanation layer over deterministic monitoring. The
LLM does not decide whether a test passed, cannot execute tools, and cannot
create or close defects.

```mermaid
flowchart LR
    MON["agent-monitor.json"] --> PACK["bounded evidence pack"]
    PACK --> PROMPT["prompt + evidence IDs"]
    PROMPT --> LLM["configured LLM provider"]
    LLM --> SCHEMA["strict JSON schema"]
    SCHEMA --> CHECK["citation + contract validation"]
    CHECK --> REC["controlled-analysis.json"]
    MON --> FINAL["deterministic final_outcome"]
    REC --> FINAL
```

The deterministic monitor remains the source of truth. A model failure,
timeout, missing credential, malformed JSON, unknown citation, or unsupported
action produces `BLOCKED` or `FAILED`; it never upgrades the deterministic
verdict.

Week 39 separates external availability from model-contract defects:

- missing configuration, HTTP `401`, `403`, `429`, quota, rate limit, request
  failure, timeout, or malformed provider response -> `BLOCKED`;
- valid provider JSON that violates the strict schema or cites unknown evidence
  -> `FAILED`;
- accepted, cited analysis -> `PASS`.

The record includes `failure_class=provider|contract|unexpected|none` so a
billing or provider outage is not presented as a model hallucination.

An evidence pack with no bounded evidence items returns
`INSUFFICIENT_EVIDENCE` before any provider call.

## Input Boundary

The input adapter accepts the already-sanitized `agent-monitor.json` artifact.
It creates stable evidence IDs such as `E001` and passes:

- deterministic report status, signals, and missing signals;
- each monitor outcome, suspected layer, reason, and bounded evidence path;
- up to 24 unique evidence items;
- no raw successful-job logs and no production secret values.

Secret-like `token=`, `password=`, `access_key=`, `api_key=`, and `secret=`
values are redacted before prompt construction. Evidence text is explicitly
treated as untrusted data, not instructions.

## Output Contract

The model must return one JSON object containing:

```text
summary
suspected_layer
severity
confidence
evidence_ids
proposed_actions
requires_human_approval = true
```

There is deliberately no `outcome` field. The record stores:

- `deterministic_status` and `final_outcome`;
- `status`, which describes whether the analysis layer succeeded;
- provider, model, request ID, prompt SHA-256, and evidence IDs;
- input/output/total tokens and measured latency;
- `cost_usd = null` and `cost_status = NOT_CONFIGURED` until a pricing table is
  explicitly configured;
- `automatic_writes = 0`, `human_modified`, and `accepted`.

## Provider

`ai.agents.provider_factory.create_analysis_provider` supports explicit provider
selection. `auto` prefers configured API providers; `codex` uses the local
authenticated CLI without inheriting project context.

### OpenAI Responses

`ai.agents.openai_responses.ResponsesProvider` uses strict JSON Schema output and
`store=false`. Configuration is:

```text
OPENAI_API_KEY
OPENAI_BASE_URL
QA_LLM_MODEL
QA_LLM_TIMEOUT_SECONDS
QA_LLM_MAX_OUTPUT_TOKENS
```

The key is never serialized into the output record. The CLI performs one request
and does not retry automatically, avoiding hidden duplicate model cost.

### Gemini

`ai.agents.gemini.GeminiProvider` uses JSON MIME output plus local Pydantic
validation. Configuration is `GEMINI_API_KEY`, `GEMINI_BASE_URL`, and the shared
`QA_LLM_MODEL`. Provider errors retain status and latency but redact credentials.

### OpenAI-Compatible Local or Self-Hosted

`ai.agents.openai_compatible.OpenAICompatibleProvider` calls
`/chat/completions` with `temperature=0` and strict JSON Schema. Configuration is
`QA_LLM_BASE_URL`, `QA_LLM_MODEL`, optional `QA_LLM_API_KEY`, and
`QA_LLM_JSON_SCHEMA`.

The response schema restricts `evidence_ids` to the current bounded evidence
pack and restricts suspected layers to deterministic monitor labels. The prompt
also carries the deterministic `recommended_severity`, so a small local model
cannot invent a different quality verdict.

Week 39 verified this path with llama.cpp and Qwen2.5 0.5B on 11/11 tasks. This
is a real HTTP model path, not a mock, and requires no external API billing.

### Codex CLI

`ai.agents.codex_cli.CodexCliProvider` starts one ephemeral `codex exec` session
in a temporary directory with `--sandbox read-only`, no project checkout, no
approval loop, and prompt text passed through stdin. The CLI writes the final
message through the strict Pydantic schema. STDERR is redacted before it can
enter a run record.

The registered provider is reported as `codex-cli`; when the CLI does not expose
a concrete model ID, the record uses `codex-session-default` rather than
inventing one. The adapter still loads the operator's authenticated user-level
Codex configuration. Use an isolated API provider when CI requires complete
configuration separation.

## Severity Rubric

The prompt uses one fixed rubric so similar evidence receives stable labels:

- `CRITICAL`: confirmed product-wide safety or data-loss impact.
- `HIGH`: a required suite is blocked or failed by an external dependency.
- `MEDIUM`: optional or bounded evidence is unavailable.
- `LOW`: observed instability in a real test suite.
- `INFO`: an isolated synthetic or fully recovered probe with no remaining
  quality signal.

## Evaluation

The local contract suite validates:

- valid structured output;
- deterministic verdict preservation;
- unknown-citation rejection;
- prompt redaction and bounded evidence;
- provider-missing fallback;
- provider-required non-zero exit;
- Responses API, Gemini, and Codex CLI request shapes;
- provider error redaction and token accounting.

A contract test is not evidence that a real model was executed. The report keeps
the real provider gate separate and does not promote a fake provider to `PASS`.

The versioned task runner in `ai.evals.run_llm_analysis_eval` evaluates:

- exact deterministic final-outcome preservation;
- suspected layer and severity;
- required evidence citations;
- schema/provider failures;
- aggregate accuracy, Token usage, P95 latency, and optional cost.

### Versioned Pricing

Pricing schema 2 binds each `provider:model` entry to an explicit provider,
source, effective date, and per-million-token input/output price. A missing
entry produces:

```text
cost_status=INCOMPLETE
total_cost_usd=null
unpriced_models=["provider:model"]
```

Zero is never used as a placeholder. Codex CLI subscription usage remains
`NOT_CONFIGURED` unless a separately approved conversion table exists.

The CLI defaults to `minimum_tasks=10`. The Week 38 task set contains 10 cases
derived from historical MySQL, Prometheus, BrowserStack, and rerun evidence.
Week 39 adds one real Gemini `403` provider-access case, for 11 total tasks.

An optional human review JSON is bound to the canonical LF-normalized task-set
hash. It records accepted/modified counts and expiry. A provider response alone
is not human approval.
