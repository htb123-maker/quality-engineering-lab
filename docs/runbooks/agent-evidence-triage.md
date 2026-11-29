# Agent Evidence Triage Runbook

## Inputs

The unified pipeline collects:

```text
github-actions/jobs.json
github-actions/logs/<failed-job>.log
performance/smoke/run-01/result.json
performance/smoke/run-01/locust_stats_history.csv
performance/smoke/run-01/locust_failures.csv
performance/smoke/run-01/resources.csv
allure-*/**/*-result.json
reruns/<job>/reruns.jsonl
```

## Triage Order

1. Read `agent-monitor.json`.
2. Identify the failed agent and its `suspected_layer`.
3. Open the first evidence path listed by that agent.
4. For `ci-monitor`, inspect failed job/step names and cause markers.
5. For `performance-monitor`, compare SLO result, failure rows, p95 history,
   and resource medians.
6. For `ios-environment-monitor`, inspect the failed preflight check.
7. For `flaky-monitor`, verify the same node ID has both PASS and FAILED.
   Also inspect intermediate rerun events and `failure_signature` clusters.
8. Preserve `INSUFFICIENT_EVIDENCE` when a required artifact is absent.

## Failure Boundaries

| Evidence | Classification |
| --- | --- |
| Missing jobs.json | CI evidence, `INSUFFICIENT_EVIDENCE` |
| Failed job log with timeout | Suspected runner/device/network layer |
| Locust history missing | Performance evidence, `INSUFFICIENT_EVIDENCE` |
| Failure CSV has rows | Performance `FAILED` |
| Resource CPU above 80% | Capacity candidate, not automatic root cause |
| Same test passes and fails | Flaky candidate; human review required |
| Intermediate rerun report exists | Within-run flaky candidate |
| Allure and JUnit disagree | Preserve FAILED and inspect both sources |
| Multiple tests share a signature | Failure cluster candidate, not confirmed root cause |

## Safety

The monitor never retries jobs, changes thresholds, creates issues, closes
issues, or edits quarantine. It emits findings and evidence paths only.
