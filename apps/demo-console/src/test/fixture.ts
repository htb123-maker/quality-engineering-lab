import type { EvidenceSnapshot } from "../types";

export const sampleEvidence: EvidenceSnapshot = {
  schema_version: 1,
  generated_at: "2026-12-14T16:00:00Z",
  project: {
    name: "Quality Engineering Lab",
    summary: "共享测试核心与多执行面的全栈质量工程平台。",
    repository_url: "https://github.com/htb123-maker/quality-engineering-lab",
    commit: "7e57a8d20ff120870e9f60ce63e9be4f19a5d977",
    branch: "main",
    repository_url_at_commit:
      "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d",
    links: [
      {
        label: "项目 README",
        path: "README.md",
        url: "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/README.md",
      },
    ],
  },
  test_total: 942,
  suites: [
    {
      id: "unit",
      label: "单元测试",
      path: "tests/unit",
      collected: 479,
      description: "快速确定性测试。",
      source_url: "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d/tests/unit",
      evidence_path: "reports/weekly/WEEK-39.md",
      evidence_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-39.md",
    },
    {
      id: "api",
      label: "API 测试",
      path: "tests/api",
      collected: 254,
      description: "认证与业务 API 测试。",
      source_url: "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d/tests/api",
      evidence_path: "reports/weekly/WEEK-39.md",
      evidence_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-39.md",
    },
    {
      id: "integration",
      label: "集成测试",
      path: "tests/integration",
      collected: 52,
      description: "数据库与缓存集成测试。",
      source_url:
        "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d/tests/integration",
      evidence_path: "reports/weekly/WEEK-29.md",
      evidence_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-29.md",
    },
    {
      id: "android",
      label: "Android",
      path: "tests/android",
      collected: 60,
      description: "Appium Android 场景。",
      source_url:
        "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d/tests/android",
      evidence_path: "reports/weekly/WEEK-16.md",
      evidence_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-16.md",
    },
    {
      id: "ios",
      label: "iOS",
      path: "tests/ios",
      collected: 52,
      description: "Appium iOS 场景。",
      source_url: "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d/tests/ios",
      evidence_path: "reports/weekly/WEEK-21.md",
      evidence_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-21.md",
    },
    {
      id: "e2e",
      label: "跨层 E2E",
      path: "tests/e2e",
      collected: 43,
      description: "API 与 UI 跨层验证。",
      source_url: "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d/tests/e2e",
      evidence_path: "reports/weekly/WEEK-23.md",
      evidence_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-23.md",
    },
    {
      id: "smoke",
      label: "Smoke",
      path: "tests/smoke",
      collected: 2,
      description: "最小环境检查。",
      source_url:
        "https://github.com/htb123-maker/quality-engineering-lab/tree/7e57a8d/tests/smoke",
      evidence_path: "reports/weekly/WEEK-39.md",
      evidence_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-39.md",
    },
  ],
  golden_tasks: {
    total: 51,
    sets: [
      {
        id: "week32-baseline",
        label: "Week 32 确定性分诊基线",
        count: 30,
        path: "ai/golden_tasks/week32.jsonl",
        description: "确定性证据分诊任务。",
        source_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/ai/golden_tasks/week32.jsonl",
        evidence_path: "reports/weekly/WEEK-32.md",
        evidence_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-32.md",
      },
      {
        id: "week38-controlled-llm",
        label: "Week 38 受控 LLM 分析",
        count: 10,
        path: "ai/golden_tasks/week38.jsonl",
        description: "受控模型解释与引用任务。",
        source_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/ai/golden_tasks/week38.jsonl",
        evidence_path: "reports/weekly/WEEK-38.md",
        evidence_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-38.md",
      },
      {
        id: "week39-provider-cost",
        label: "Week 39 Provider 与成本",
        count: 11,
        path: "ai/golden_tasks/week39.jsonl",
        description: "Provider 与成本证据任务。",
        source_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/ai/golden_tasks/week39.jsonl",
        evidence_path: "reports/weekly/WEEK-39.md",
        evidence_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-39.md",
      },
    ],
  },
  performance: {
    soak: {
      duration_seconds: 600,
      requests: 13304,
      throughput_rps: 22.15,
      p95_ms: 23,
      p99_ms: 29,
      error_rate_percent: 0,
      metrics: [
        { label: "Requests", value: "13,304" },
        { label: "Throughput", value: "22.15 req/s" },
        { label: "p95 / p99", value: "23 / 29 ms" },
        { label: "Error rate", value: "0%" },
      ],
      source_path: "docs/performance/load-model.md",
      source_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/docs/performance/load-model.md",
    },
    stages: [
      {
        id: "baseline",
        label: "Baseline",
        profile_path: "configs/performance-baseline.yaml",
        profile_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/configs/performance-baseline.yaml",
      },
      {
        id: "soak",
        label: "Soak",
        profile_path: "configs/performance-soak.yaml",
        profile_url:
          "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/configs/performance-soak.yaml",
      },
    ],
    reports: [
      {
        label: "Week 29 Soak 与故障恢复",
        path: "reports/weekly/WEEK-29.md",
        url: "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-29.md",
      },
    ],
  },
  ci: {
    provider: "github_actions",
    run_id: 49315112278,
    status: "completed",
    conclusion: "success",
    commit: "7e57a8d20ff120870e9f60ce63e9be4f19a5d977",
    url: "https://github.com/htb123-maker/quality-engineering-lab/actions/runs/49315112278",
    created_at: "2026-12-14T14:56:34Z",
    jobs: [
      {
        id: 1,
        name: "Quality gates and governance",
        status: "completed",
        conclusion: "success",
        url: null,
      },
      {
        id: 2,
        name: "Performance smoke and trend input",
        status: "completed",
        conclusion: "success",
        url: null,
      },
    ],
  },
  community_app: {
    status: "PASS",
    generated_at: "2027-01-01T08:20:00Z",
    target: {
      id: "tasks-org-android",
      name: "Tasks.org",
      tagline: "Open-source task and list manager distributed through Google Play and F-Droid.",
      repository_url: "https://github.com/tasks/tasks",
      release_version: "15.16.1",
      release_tag: "15.16.1",
      release_url: "https://github.com/tasks/tasks/releases/tag/15.16.1",
      asset_name: "tasks-fdroid-15.16.1.apk",
      asset_url:
        "https://github.com/tasks/tasks/releases/download/15.16.1/tasks-fdroid-15.16.1.apk",
      asset_sha256: "9d31779ca6d430c1ef690b4650d1ba3a8b27d4675e81c320a7b74dd214d9f52f",
      license: "GPL-3.0",
      platform: "Android",
      package: "org.tasks",
      scope: "Offline business journey against the published APK.",
    },
    execution: {
      workflow: "GitHub Actions",
      run_id: "12345",
      commit: "7e57a8d20ff120870e9f60ce63e9be4f19a5d977",
      required: true,
    },
    device: {
      model: "Pixel 6",
      android_version: "15",
      sdk: "35",
      display: "1080x2400",
      udid: "emulator-5554",
      installed_version: "15.16.1",
      asset_sha256:
        "9d31779ca6d430c1ef690b4650d1ba3a8b27d4675e81c320a7b74dd214d9f52f",
    },
    cases: [
      {
        id: "CA-001",
        title: "离线首次启动",
        detail: "无需账号即可进入真实任务工作区。",
        status: "PASS",
      },
      {
        id: "CA-003",
        title: "复杂任务创建",
        detail: "创建包含到期日、优先级、标签和子任务的任务。",
        status: "PASS",
      },
      {
        id: "CA-004",
        title: "标签与搜索",
        detail: "搜索命中任务、标签和子任务。",
        status: "PASS",
      },
      {
        id: "CA-005",
        title: "子任务状态流转",
        detail: "完成子任务后父任务进度更新。",
        status: "PASS",
      },
      {
        id: "CA-006",
        title: "进程重启持久化",
        detail: "重启进程后任务仍保留。",
        status: "PASS",
      },
    ],
    screenshots: [
      {
        path: "screenshots/04-created-business-task.png",
        url: "data/community-app/screenshots/04-created-business-task.png",
        caption: "保存后的真实业务任务与两条子任务。",
        case_id: "CA-003",
      },
    ],
    boundaries: [
      "Published open-source release only; no production load or sync testing.",
    ],
  },
  limitations: [
    {
      id: "ios-cloud",
      status: "BLOCKED",
      title: "BrowserStack 云真机",
      detail: "试用额度到期，云任务保留 BLOCKED 证据。",
      source_path: "reports/weekly/WEEK-39.md",
      source_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/reports/weekly/WEEK-39.md",
    },
    {
      id: "production-capacity",
      status: "NOT RUN",
      title: "生产容量结论",
      detail: "数据来自隔离测试环境，不进行生产压测。",
      source_path: "docs/performance/load-model.md",
      source_url:
        "https://github.com/htb123-maker/quality-engineering-lab/blob/7e57a8d/docs/performance/load-model.md",
    },
  ],
};
