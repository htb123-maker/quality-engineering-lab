# Quality Engineering Lab

全栈质量工程与 SDET 实践平台：一个共享测试核心 `qa_core`，连接 API、数据、
Android/iOS、性能、CI 和受控 AI/Agent 证据流水线。

当前进度：**Week 39**。项目不只保留“通过”结果，也保留 `PARTIAL`、`BLOCKED`、
`NOT RUN` 和失败回归，避免把计划目标写成已经验收。

## 演示控制台

`apps/demo-console/` 是项目的只读证据控制台，通过
[Demo Console Pages](.github/workflows/demo-console-pages.yml) 自动部署到 GitHub Pages。
它读取由 `scripts/export_demo_evidence.py` 生成的 `evidence.json`，展示测试清单、
Quality Pipeline job、Week 29 Soak、Agent 能力边界，以及开源应用 Tasks.org
`15.16.1` 的真实发布包验收、业务检查点和运行截图，不在浏览器执行测试。

本地生成证据并运行控制台：

```powershell
uv run python scripts/export_demo_evidence.py `
  --output apps\demo-console\public\data\evidence.json
npm --prefix apps/demo-console ci
npm --prefix apps/demo-console test -- --run
npm --prefix apps/demo-console run build
npm --prefix apps/demo-console run dev
```

设计说明见 [docs/architecture/demo-console.md](docs/architecture/demo-console.md)。

真实发布 App 的目标、APK 校验、业务流程和截图证据见
[community-app-acceptance.md](docs/architecture/community-app-acceptance.md)。

## 证据快照

下表是 Week 39 分支的 `pytest` 收集规模和已落库证据。收集数量不等于全部用例都在
同一环境执行通过；实际执行结果和限制以对应报告、CI artifact 与 runbook 为准。

| 层次 | 收集用例 | 源码与证据 |
| --- | ---: | --- |
| 单元测试 | 479 | [tests/unit](tests/unit)、[WEEK-39](reports/weekly/WEEK-39.md) |
| API 测试 | 254（199 个测试函数 + 参数化） | [tests/api](tests/api)、[quality pipeline](.github/workflows/week31-quality-pipeline.yml) |
| 数据库/缓存集成测试 | 52 | [tests/integration](tests/integration)、[WEEK-29](reports/weekly/WEEK-29.md) |
| Android | 60 | [tests/android](tests/android)、[WEEK-16 执行证据](reports/weekly/WEEK-16.md) |
| iOS | 52 | [tests/ios](tests/ios)、[WEEK-21](reports/weekly/WEEK-21.md) |
| 跨层 E2E | 43 | [tests/e2e](tests/e2e)、[WEEK-23](reports/weekly/WEEK-23.md) |
| Smoke | 2 | [tests/smoke](tests/smoke) |
| Agent Golden Tasks | 51（30 条基线 + 10 条受控 LLM + 11 条 Provider/成本） | [ai/golden_tasks](ai/golden_tasks)、[WEEK-32](reports/weekly/WEEK-32.md)、[WEEK-39](reports/weekly/WEEK-39.md) |
| 性能 Soak | 600 秒，13,304 请求，P95 23 ms，P99 29 ms，0 失败 | [性能负载模型](docs/performance/load-model.md)、[WEEK-29](reports/weekly/WEEK-29.md) |

其中 30 条确定性 Golden Tasks 由 CI 自动执行；Week 38/39 的受控 LLM 和 Provider
评测单独记录，不能混写成一个准确率。

## 结构一览

```mermaid
flowchart TB
    T["tests<br/>unit / api / integration / android / ios / e2e"] --> C["packages/qa_core<br/>共享测试核心"]
    P["performance<br/>Locust journeys / profiles"] --> C
    AI["ai / evals / golden_tasks<br/>只读 Agent + 受控 Provider"] --> G["证据引用 / 成本 / fail-closed 门禁"]
    C --> S["apps/compose<br/>本地被测系统 SUT"]
    S --> PG[("PostgreSQL 16")]
    S --> RD[("Redis 7")]
    S --> MY[("MySQL 兼容层")]
    C --> D["Appium 2<br/>UiAutomator2 / XCUITest"]
    D --> DEV["Android / iOS Simulator / 设备云"]
    CI["GitHub Actions<br/>quality-pipeline.yml"] --> T
    CI --> P
    CI --> AI
    CI --> G
```

详细结构、技术栈表和调用链见
[docs/architecture/project-overview.md](docs/architecture/project-overview.md)。

## 核心能力

- **API 契约与数据一致性**：OpenAPI/Pydantic 契约、OAuth2/OIDC、幂等和状态机、
  RBAC/BOLA、限流、PostgreSQL 事务/隔离/锁、Redis TTL/缓存一致性和测试命名空间隔离。
- **双端移动自动化**：Appium 2 + UiAutomator2/XCUITest、Screen/Component/Flow、
  权限、WebView、深链接、设备矩阵、并行 WDA、故障恢复和云设备适配。Week 16 记录
  60 条 Android 用例在双 AVD 与真机上的执行拆分。
- **性能与可观测性**：Locust 的 baseline/load/stress/spike/soak 模型，独立 Compose
  性能环境，Prometheus/Grafana/Tempo，以及机器可判定的 SLO 和恢复证据。
- **CI 与缺陷闭环**：统一 GitHub Actions 流水线覆盖质量门、SUT、Android、MySQL、
iOS Simulator、可选设备云、性能 Smoke 和趋势聚合；缺陷创建/关闭保留人工边界。
- **可信 Agent**：确定性证据分诊基线、Golden Tasks、证据引用校验、错误通过回归、
受控 LLM Provider 适配、版本化成本和本地 OpenAI-compatible 回退路径。

## 快速验证

```powershell
uv sync
uv run ruff check .
uv run mypy packages tests performance ai
uv run pytest tests/unit -q
```

核对当前测试收集规模：

```powershell
uv run pytest `
  tests/unit tests/api tests/integration tests/android `
  tests/ios tests/smoke tests/e2e --collect-only -q
```

运行 CI 使用的 30 条确定性 Golden Tasks：

```powershell
uv run python -m ai.evals.run_golden_tasks `
  --tasks ai/golden_tasks/week32.jsonl `
  --review ai/evals/week32-human-review.json `
  --require-human-review
```

启动本地 SUT 并验证数据库、缓存和 API：

```powershell
.\scripts\start_sut.ps1
uv run python scripts/check_sut.py
uv run pytest tests/integration tests/api -q
.\scripts\stop_sut.ps1
```

独立性能环境：

```powershell
.\scripts\start_performance_sut.ps1
.\scripts\run_performance_smoke.ps1
.\scripts\start_performance_sut.ps1 -Monitoring
.\scripts\verify_observability.ps1 `
  -RunId week26-baseline-run-01,week26-load-run-01
.\scripts\stop_performance_sut.ps1
```

## 可验证边界

- **Android**：已有 Linux API 35 emulator 实跑；Week 16 还记录了双 AVD 与真机混合
  执行，但不等于所有 Android 机型矩阵通过。
- **iOS**：macOS Simulator 是必需执行路径；BrowserStack 设备云是可选路径，试用额度
  到期时保持 `BLOCKED`，不把可选云任务写成已通过。
- **Agent**：Week 32 的 30 条固定 Golden Tasks 达到 100% 准确率，只代表该固定集合；
  Week 39 的 Gemini/OpenAI 云 Provider 分别保持 `BLOCKED`/`NOT RUN`，本地
  OpenAI-compatible Provider 完成了真实 HTTP 验证。
- **性能**：Soak 和容量数字来自隔离测试环境，不是生产压测，也不能外推成生产容量承诺。

## 文档与证据

- [docs/README.md](docs/README.md)：全部设计文档索引
- [docs/GOALS.md](docs/GOALS.md) / [docs/PLAN.md](docs/PLAN.md)：目标与 32 周执行计划
- [reports/README.md](reports/README.md)：Week 1-39 周报、日报与验收记录
- [docs/interview/README.md](docs/interview/README.md)：面试演示、STAR 故事、问题库与证据边界
- [docs/interview/demo-and-evidence.md](docs/interview/demo-and-evidence.md)：15 分钟演示顺序和源码/证据索引
- [docs/runbooks/](docs/runbooks/)：失败排查与恢复手册
- [.github/workflows/week31-quality-pipeline.yml](.github/workflows/week31-quality-pipeline.yml)：统一质量流水线

文档索引由 `uv run python scripts/build_doc_index.py` 生成；使用 `--check` 可检查
索引是否过期。
