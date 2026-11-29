# Agent Evidence Adapters

## Purpose

Week 36 increases evidence depth without adding autonomous write access. The
target is to let deterministic monitors explain what failed and which system
layer was involved before any future LLM analysis is introduced.

```mermaid
flowchart TB
    API["GitHub Actions API"] --> GH["jobs.json + failed-job logs"]
    LOCUST["Locust result/history/failures"] --> PERF["performance evidence"]
    RES["resources.csv"] --> PERF
    GH --> MON["artifact monitor"]
    PERF --> MON
    JUNIT["JUnit + quality history"] --> MON
    IOS["ios-environment.json"] --> MON
    MON --> OUT["agent-monitor.json"]
```

## CI Runtime Evidence

`ai.agents.github_actions_evidence` reads the current run through the GitHub API:

- job status and conclusion;
- step names and conclusions;
- suspected layer by job name;
- failed/cancelled/timed-out job logs, bounded to 100,000 characters.

Successful job logs are deliberately not downloaded. The normalized
`jobs.json` and failed logs are CI artifacts. The collector runs before the
monitor and is itself a required signal.

## Performance Evidence

`ai.agents.performance_evidence` selects `result.json` by schema, not by a
generic file name. It then reads:

- `locust_stats_history.csv`;
- `locust_failures.csv`;
- `resources.csv`;
- SLO threshold results.

The monitor reports peak users, maximum request rate, maximum p95, total
failures, per-service CPU/memory/I/O medians, and services above 80% CPU.
Missing history or resource evidence remains `INSUFFICIENT_EVIDENCE`.

## Safety

- API and artifact access are read-only.
- No GitHub issue, pull request, threshold, or repository write is performed.
- No successful-job log is collected.
- `automatic_writes` remains `0`.
- Human approval remains required for proposed follow-up actions.
