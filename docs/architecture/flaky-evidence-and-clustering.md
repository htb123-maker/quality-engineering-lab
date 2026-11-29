# Flaky Evidence and Failure Clustering

## Evidence Model

Week 37 combines three read-only sources:

```mermaid
flowchart LR
    J["JUnit testcase"] --> M["Canonical test case"]
    A["Allure result JSON"] --> M
    R["pytest rerun JSONL"] --> F["flaky monitor"]
    M --> F
    H["bounded quality history"] --> F
    F --> C["candidate + failure cluster"]
    C --> O["agent-monitor.json"]
```

JUnit provides aggregate and individual testcase outcomes. Allure contributes
`fullName`, `historyId`, status details, and millisecond durations. The pytest
rerun plugin writes one JSONL record for each intermediate `outcome=rerun`
report.

## Candidate Rule

A test becomes a flaky candidate when either condition holds:

1. The same canonical test node has both `PASS` and `FAILED` observations across
   current or historical quality points.
2. The current or historical rerun evidence contains that node.

The first rule catches cross-run instability. The second rule catches
within-run recovery, even when no previous history is available.

## Failure Clustering

Failure signatures are whitespace-normalized and hashed with SHA-256. The first
12 hex characters form a stable `CLS-...` identifier. Cluster membership is
preserved as evidence; it does not prove one root cause.

## Boundaries

- Allure status is not proof that a product defect exists.
- A rerun is a flaky signal, not permission to quarantine automatically.
- No test is retried by the monitor.
- No threshold or quarantine entry is modified.
- Human review remains required before operational action.
