# Week 38 Historical Evidence

The reports in `../week38-history-reports.json` are curated from observed
Week 35-37 artifacts. They are evaluation inputs, not new test results.

| Tasks | Original evidence | Classification |
| --- | --- | --- |
| `LLM-001`..`LLM-006` | GitHub run `46274988811`, MySQL tests skipped because the service refused connections | `BLOCKED` / database |
| `LLM-007` | GitHub run `46274988811`, Prometheus scrape test skipped because the service refused connections | `BLOCKED` / observability |
| `LLM-008`..`LLM-009` | GitHub run `46274988811`, BrowserStack App Automate quota expired | `FAILED` / cloud-provider |
| `LLM-010` | Local Week 37 rerun probe recovered after one failed attempt | `PASS` / test-stability |

Source artifact paths:

```text
artifacts/week37/ci-trends/quality-history/history.json
artifacts/week37/reruns/reruns.jsonl
```

These source files existed in the Week 37 verification worktree. The report
bundle preserves the run ID, commit, history ID or rerun marker, node ID, and
failure signature for each selected case.
