# Defect Closure Metrics

## Evidence Flow

```mermaid
flowchart LR
    C["configs/defect-tracking.yaml"] --> F["Read-only GitHub API"]
    F --> E["Issue + timeline snapshots"]
    E --> M["Defect metrics"]
    M --> T["Quality Trend"]
    M --> H["Human review"]
```

The tracker remains the source of issue state. The repository owns only the
interpretation metadata needed for metrics, such as whether an issue escaped to
production and which test/run/commit links should be present.

## Metrics

| Metric | Formula |
| --- | --- |
| MTTR | Mean `closed_at - created_at` for closed issues |
| Reopen rate | Closed issues with at least one reopen event / closed issues |
| Duplicate rate | Issues marked or classified as duplicate / all issues |
| Leakage rate | Issues marked as production escapes / all issues |
| Link completeness | Issues with test, run, and commit links / all issues |
| Manual approval rate | Closed issues with an approval comment before closure / closed issues |
| Triage precision | Confirmed issues / all configured issues |

Every metric preserves `null` when the denominator or source evidence is absent.
This prevents empty evidence from becoming a perfect score.

## Safety Boundary

- API access is read-only.
- The collector stores issue and timeline JSON as CI artifacts.
- No credential is written to the report.
- No issue is created, edited, assigned, reopened, or closed.
- `automatic_writes` must remain `0`.

## Current Baseline

Issue `#16` provides the first real lifecycle sample: created on 2026-11-20,
closed after explicit human approval on 2026-11-21, with test, run, and commit
links. One issue is enough to establish the metric pipeline, not enough to claim
a stable organizational trend.
