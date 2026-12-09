# Read-Only Agent Monitoring

This directory contains the controlled monitoring inputs and Golden Tasks for
the AI/Agent enhancement layer.

## Boundaries

- Monitoring is read-only.
- The deterministic rule detector decides whether an event is anomalous.
- Evidence must stay below the repository root and use a text allowlist.
- Secret-like content, binaries, oversized files, and symlinks are rejected.
- Missing evidence produces `INSUFFICIENT_EVIDENCE`, never `PASS`.
- Findings require human review.

## Inputs

- `ai/events/`: concrete event examples.
- `ai/evals/golden_tasks/monitoring.yaml`: 30 event-to-diagnosis regression cases.
- `ai/evals/fixtures/`: bounded text evidence used by Golden Tasks.

Generated outputs are intentionally ignored by Git:

- `ai/runs/<run-id>/`: event, evidence package, `run.json`, and `report.md`.
- `ai/eval-runs/<evaluation-id>/`: evaluation metrics and isolated task runs.

## Commands

```powershell
.\scripts\run_agent_monitoring.ps1 `
  -Event ai\events\week30-avd-rendering-failure.json `
  -RunId week30-real-evidence

.\scripts\run_agent_monitoring.ps1 -ScanWeekly
.\scripts\evaluate_agent_monitoring.ps1
```

## Current Analyzer

The current analyzer is deterministic (`qa-core-read-only-monitor:v1`), so token
usage and external cost are zero. It is the Week 31 skeleton: event trigger,
evidence packaging, structured diagnosis, and failure fallback. An external
language-model provider is not required for this safety contract and has not
been presented as verified.

## Historical Rule Correction

The first Golden Task evaluation passed 24 of 30 cases. Three rule-ordering
errors were preserved as evidence: Redis consistency was overridden by a
PostgreSQL keyword, a CI assertion failure was overridden by `checkout`, and a
weekly report was classified from its Android/iOS content instead of the
maintenance workflow. After correcting rule priority, the suite passed 30 of
30. This does not claim that deterministic rules are equivalent to an LLM
analyzer; it proves the regression harness catches classification mistakes.
