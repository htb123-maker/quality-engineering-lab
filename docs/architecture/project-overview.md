# 项目结构与技术栈总览

- 用途：一页看懂仓库结构、技术栈和测试执行链路，也是手机端阅读时的结构图来源。
- 事实来源：[项目目标文档](../GOALS.md)、[项目执行计划](../PLAN.md)。
- 更新时机：目录结构、技术栈或执行链路发生变化时同步更新本页。

## 1. 仓库结构

### 1.1 代码与运行

```mermaid
flowchart TB
    TESTS["tests<br/>unit / api / integration / android / ios / e2e / smoke"] --> CORE["packages/qa_core<br/>共享测试核心"]
    PERF["performance<br/>Locust journeys / profiles"] --> CORE
    AI["ai<br/>agents / evals / golden_tasks"] --> GUARD["证据引用 / 成本 / fail-closed 门禁"]
    CORE --> APPS["apps/compose<br/>本地被测系统 SUT"]
    APPS --> PG[("PostgreSQL 16")]
    APPS --> RD[("Redis 7")]
    APPS --> MY[("MySQL 兼容层")]
    CORE --> APPIUM["Appium 2<br/>UiAutomator2 / XCUITest"]
    APPIUM --> DEV["Android / iOS Simulator / 设备云"]
    SCRIPTS["scripts<br/>环境检查、启动、收尾、索引生成"] --> APPS
    SCRIPTS --> TESTS
```

### 1.2 文档与证据

```mermaid
flowchart TB
    DOCS["docs<br/>目标、计划、ADR、架构、排障手册、测试策略"] --> REPORTS["reports<br/>DAY-xx 日报与 WEEK-xx 周报"]
    DOCS --> README["README.md 与两个索引页<br/>手机端阅读入口"]
    REPORTS --> README
    REPORTS --> EXPORT["scripts/export_demo_evidence.py<br/>只读证据导出"]
    EXPORT --> CONSOLE["apps/demo-console<br/>React / Vite 演示控制台"]
    CONSOLE --> PAGES["GitHub Pages<br/>公开静态展示"]
```

依赖方向只有一个：`tests` 使用 `packages/qa_core`，`qa_core` 通过 HTTP、SQL、
Redis 协议和 Appium 会话访问 `apps/compose` 提供的被测系统。`ai/` 存放只读
Agent、Provider 适配、Golden Tasks 与评测结果；`docs` 与 `reports` 是证据，
`artifacts/` 是测试与 CI 产物，不入库。

## 2. 技术栈

| 层 | 当前实现 | 代码位置 |
| --- | --- | --- |
| 运行环境 | Python 3.12、uv、项目内 `.venv` 与 `.uv/cache` | `pyproject.toml`、`uv.toml` |
| 配置 | pydantic-settings，`QA_` 前缀，从 `.env` 读取 | `packages/qa_core/config/settings.py` |
| API 客户端 | httpx，含超时、重试、退避与抖动 | `packages/qa_core/http/client.py` |
| 认证 | 本地 OAuth2/OIDC、JWT、refresh 轮换 | `packages/qa_core/auth/` |
| 契约 | OpenAPI 与 JSON Schema 兼容性校验 | `packages/qa_core/contracts/` |
| 数据库 | PostgreSQL 16、psycopg 3、schema 只读契约、事务与锁；MySQL 兼容层 | `packages/qa_core/db/`、`tests/integration/test_mysql_compatibility.py` |
| 缓存 | Redis 7、TTL 与幂等键 | `packages/qa_core/cache/` |
| 测试数据 | 数据工厂、测试命名空间隔离、资源池 | `packages/qa_core/data_factories/`、`resource_pools/` |
| 移动端 | Appium 2 Python Client、UiAutomator2、XCUITest + WDA | `packages/qa_core/driver/` |
| Android UI 框架 | 类型化 Locator、显式等待、Screen/Component/Flow 与手势 | `packages/qa_core/mobile/`、`packages/qa_core/platforms/android/` |
| Android 系统交互 | 权限、Hybrid、文件、剪贴板、Intent 与前台恢复 | `packages/qa_core/platforms/android/` |
| Android 测试夹具 | 可构建的权限弹窗、WebView、深链接与恢复 App | `apps/android-fixture/` |
| Android 设备矩阵 | YAML 设备画像、xdist worker 绑定、双 AVD 与真机扩展点 | `configs/android-device-matrix.yaml`、`packages/qa_core/platforms/android/devices.py` |
| iOS 框架与设备矩阵 | Screen/Component/Flow、并行 WDA、Simulator 与可选设备云适配 | `packages/qa_core/platforms/ios/`、`apps/ios-fixture/`、`tests/ios/` |
| 跨层 E2E | API 建数、移动 UI 操作、数据库/API 验证与故障恢复 | `tests/e2e/`、`packages/qa_core/e2e/` |
| 报告与趋势 | Allure、JUnit、缺陷指纹、质量趋势、owner/quarantine 治理 | `packages/qa_core/reporting/`、`scripts/build_quality_trends.py` |
| 并发 | pytest-xdist；API 默认 `-n 4`，Android 双 AVD 使用 `-n 2` | `pyproject.toml`、`scripts/run_android_matrix.ps1` |
| 性能与可观测性 | Locust 负载形状、YAML profile、机器可判定 SLO、Prometheus/Grafana/Tempo | `performance/`、`configs/`、`infra/monitoring/`、`packages/qa_core/performance/` |
| AI/Agent | 确定性证据分诊、Golden Tasks、受控 LLM 与 OpenAI-compatible Provider | `ai/agents/`、`ai/evals/`、`ai/golden_tasks/` |
| 演示控制台 | React + TypeScript + Vite，读取只读证据 JSON 并由 GitHub Pages 发布 | `apps/demo-console/`、`scripts/export_demo_evidence.py`、`configs/demo-console.yaml` |
| 日志 | structlog | `packages/qa_core/http/client.py` |
| 本地环境 | Docker Compose：API + PostgreSQL 16 + Redis 7 + 可选 MySQL | `apps/compose/compose.yaml` |
| CI | GitHub Actions：质量门、Golden Tasks、SUT、Android、MySQL、iOS Simulator/可选云、性能 Smoke、趋势聚合 | `.github/workflows/week31-quality-pipeline.yml` |
| 文档入口 | `build_doc_index.py` 生成 README 索引页，GitHub 渲染 Markdown 与 Mermaid | `docs/README.md`、`reports/README.md` |
| 语雀发布（可选，需付费会员） | 语雀开放 API v2 | `scripts/sync_yuque.py` |

## 3. 测试执行链路

| 测试层 | 入口模块 | 最终目标 |
| --- | --- | --- |
| 接口 | `qa_core.http`：httpx、超时、重试、退避 | 本地 SUT 的 HTTP 接口 |
| 数据库 | `qa_core.db`：psycopg 3 | PostgreSQL 16 |
| 缓存 | `qa_core.cache`：redis | Redis 7 |
| 移动端 | `qa_core.driver` + `qa_core.mobile`：会话、定位、等待与 Flow | Appium Server 2 到 UiAutomator2 / XCUITest 到设备 |
| 跨层 E2E | `tests/e2e` + 移动夹具 + API/数据库状态核对 | API、设备 UI 与业务数据一致 |
| 性能 | `performance/locustfiles` + `qa_core.performance` | Locust 到独立性能 SUT，结果写入 CSV/HTML |
| Agent Eval | `ai/agents` + `ai/evals` + `ai/golden_tasks` | 只读证据分类、引用与成本校验，不自动改系统 |
| 全部 | `qa_core.config`：pydantic-settings | 从 `.env` 读取地址与开关 |

接口、数据库与缓存三类测试直接打到同一个被测系统，移动端测试再经过 Appium
服务转发到设备，因此同一份数据契约在四条链路上保持一致。

设备侧的逐步调用链（Android 与 iOS 分开）见
[Mobile Driver Call Chain](mobile-driver-call-chain.md)。

Android UI 分层、定位策略与显式等待边界见
[Android Screen Framework](android-screen-framework.md)。
权限弹窗、Hybrid、文件和恢复调用见
[Android System Interactions](android-system-interactions.md)。
双 AVD、设备画像、worker 分配和 Allure 证据见
[Android Device Matrix and Parallel Evidence](android-device-matrix.md)。

## 4. 建议阅读顺序

1. [项目目标文档](../GOALS.md)：先确认要做成什么。
2. [项目执行计划](../PLAN.md)：再看每周怎么推进。
3. 本页：建立结构与技术栈的整体印象。
4. `docs/adr/`：逐个决策的取舍理由。
5. `docs/runbooks/`：出现失败时按手册定位。
