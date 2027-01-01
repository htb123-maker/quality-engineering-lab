# 项目执行计划

版本：2.8<br>
日期：2026-10-31<br>
周期：32 周，建议每周 10 到 12 小时  
主线：接口自动化 + 数据库/缓存测试 + Android/iOS Appium 2 + 性能测试 + 缺陷闭环 + AI/Agent 增强  
开发环境：Windows + PyCharm，iOS 使用 macOS、macOS CI 或设备云

配套稳定性目标、能力边界和最终验收标准，统一见 [项目目标文档](GOALS.md)。

## 目录

1. 计划用途
2. 学习原则
3. 设备、软件和账号准备
4. 企业级项目蓝图
5. 32 周总课表
6. 分阶段详细计划
7. 核心测试方向深度标准
8. Android 与 iOS 双生态要求
9. PyCharm 学习与调试方法
10. 每周学习节奏
11. Git、文档和知识管理
12. 质量指标与验收标准
13. 面试准备与证据包
14. 风险与应对
15. 第一周行动清单
16. AI 与 Agent 融合方案
17. 缺陷管理与质量闭环方案
18. 配套文档

## 1. 计划用途

本文件只负责“如何执行”，记录环境准备、工程结构、技术栈、数据库与缺陷管理方案、32 周课表、阶段任务、学习节奏和第一周行动。项目目标、能力深度、规模目标和验收标准见 [项目目标文档](GOALS.md)。

执行前先阅读目标文档。计划中的每周任务必须服务于目标文档中的能力和验收标准，不能为了完成周数而跳过失败验证、设备覆盖、性能分析或文档证据。

## 2. 学习原则

### 2.1 先最小闭环，再增加复杂度

顺序必须是：

```text
能启动
-> 能调试
-> 能稳定运行
-> 能并行
-> 能诊断
-> 能进 CI
-> 能扩展到 Android/iOS 双生态
-> 能执行性能测试和分析
```

不要一开始同时研究所有 Driver、所有测试框架和所有监控组件。

### 2.2 每个能力都要经过失败验证

只跑通正向流程，仍然是 Demo。每个专题都必须制造至少一种失败：

- API：超时、token 过期、权限不足、重复提交、服务依赖失败。
- Android：系统弹窗、元素不可点击、ADB 掉线、应用被杀。
- iOS：WDA 失败、签名失败、系统权限、Simulator 端口冲突。
- 性能：压测机瓶颈、数据库锁、连接池耗尽、Coordinated Omission。
- CI：设备失联、报告缺失、Secret 失效、测试分片不均。

### 2.3 每一层都必须可调试

PyCharm 断点必须能够进入：

- pytest collection 和 fixture。
- 配置加载和 capability 合并。
- API Client 和认证刷新。
- Appium Python Client。
- Driver Factory 和页面交互。
- Locust User 和负载 Shape。
- 自定义 pytest 插件和失败 hook。

### 2.4 每个关键决策都要留下证据

一个专题结束至少要留下以下一种材料：

- ADR。
- runbook。
- 调用链图。
- 最小复现。
- 故障复盘。
- 性能对照报告。
- 稳定性趋势。
- 面试用 STAR 描述。

### 2.5 不用用例数量制造“大项目”

项目规模来自：

- 多接口和多业务域。
- 多端和多设备。
- 多环境。
- 多测试类型。
- 并发和数据隔离。
- 故障和恢复。
- 性能建模和分析。
- CI 和质量治理。

重复 1000 条同类点击，不会变成企业级项目。

### 2.6 AI 是加速器，不是事实来源

- 传统协议、系统、调试、并发和性能分析能力必须保留。
- AI 可以帮助理解、生成候选、分诊和总结，不能替代真实执行。
- 测试是否通过由 pytest、Appium、Locust 和设备结果决定。
- AI 生成的内容必须经过评审、运行、失败验证和人工批准。
- Agent 默认只读，写操作只能进入受控分支和 PR。
- 任何 Agent 都必须有权限边界、评测数据、Trace 和成本指标。

## 3. 设备、软件和账号准备

### 3.1 必需环境

| 类别 | 要求 |
| --- | --- |
| Windows | 16 GB 内存起步，建议 32 GB |
| CPU | 支持虚拟化，BIOS 中开启 VT-x 或 AMD-V |
| Android | Android Studio、SDK、ADB 和至少两个 AVD |
| iOS | Mac、Xcode、Simulator、真机或设备云 |
| Python | 3.11 或 3.12 |
| IDE | PyCharm Professional 或 Community |
| Node.js | LTS，通过 nvm-windows 管理 |
| Appium | Appium 2.x |
| Android Driver | UiAutomator2 |
| iOS Driver | XCUITest + WebDriverAgent |
| 报告 | Allure CLI |
| 容器 | Docker Desktop 或独立 Docker 环境 |
| 性能监控 | Prometheus + Grafana |
| 网络故障 | Toxiproxy |
| 接口调试 | Postman、Insomnia 或 HTTP Client |
| App 调试 | Appium Inspector |

### 3.2 iOS 的三种可选路径

1. 本地 Mac mini 或 Mac 工作站。
2. macOS CI Runner。
3. Appium 2 兼容的设备云。

纯 Windows 不能完成本地 iOS Simulator、WDA 构建和真机签名链路。

### 3.3 账号和设备建议

- Apple Developer 账号，真机测试通常需要签名能力。
- Android 真机一台，中低端机优先，比只使用旗舰模拟器更有价值。
- iPhone 真机一台，或准备稳定的设备云配额。
- 至少 60 GB 可用磁盘空间。
- 性能环境必须与日常功能测试环境隔离。

## 4. 企业级项目蓝图

### 4.1 推荐仓库结构

```text
quality-engineering-lab/
├── AGENTS.md
├── pyproject.toml
├── uv.lock
├── pytest.ini
├── .env.example
├── apps/
│   ├── compose/
│   ├── fixtures/
│   └── seed/
├── packages/
│   └── qa_core/
│       ├── config/
│       ├── auth/
│       ├── http/
│       ├── ws/
│       ├── contracts/
│       ├── models/
│       ├── db/
│       │   ├── clients/
│       │   ├── repositories/
│       │   ├── queries/
│       │   ├── schema/
│       │   └── fixtures/
│       ├── cache/
│       ├── integrations/
│       │   ├── test_management/
│       │   └── defect_tracking/
│       ├── platforms/
│       │   ├── android/
│       │   └── ios/
│       ├── data_factories/
│       ├── resource_pools/
│       ├── reporting/
│       ├── observability/
│       ├── diagnostics/
│       └── plugins/
├── tests/
│   ├── contract/
│   ├── api/
│   ├── database/
│   ├── cache/
│   ├── integration/
│   ├── mobile/
│   ├── e2e/
│   ├── resilience/
│   └── security_lite/
├── performance/
│   ├── locustfiles/
│   ├── workloads/
│   ├── profiles/
│   ├── data/
│   ├── thresholds/
│   └── listeners/
├── infra/
│   ├── docker/
│   ├── database/
│   ├── devices/
│   ├── device_farms/
│   ├── monitoring/
│   ├── fault_injection/
│   └── ci/
├── ai/
│   ├── agents/
│   ├── prompts/
│   ├── policies/
│   ├── tools/
│   ├── evals/
│   ├── knowledge/
│   └── runs/
├── governance/
│   ├── defect_policy/
│   ├── owner_mapping/
│   └── quality_metrics/
├── configs/
├── testdata/
├── scripts/
├── docs/
│   ├── adr/
│   └── runbooks/
└── artifacts/
```

### 4.2 技术栈

| 领域 | 主选 | 后续扩展 |
| --- | --- | --- |
| 测试框架 | pytest 8 | pytest 插件开发 |
| API Client | httpx | requests 对照 |
| 数据建模 | Pydantic | dataclass |
| API 契约 | OpenAPI + JSON Schema | Schemathesis |
| 关系型数据库 | PostgreSQL + psycopg 3 | MySQL、SQL Server、Oracle |
| 缓存 | Redis | Valkey、Memcached |
| 文档/搜索 | 可选 MongoDB/Elasticsearch | Cassandra、HBase |
| 数据库迁移 | Alembic | Flyway、Liquibase |
| SQL 运维工具 | `psql`、`pg_dump`、`pg_restore` | `mysql`、`redis-cli` |
| 移动端 | Appium 2 + Python Client | Flutter、Espresso |
| Android Driver | UiAutomator2 | Espresso |
| iOS Driver | XCUITest + WDA | 设备云 |
| 报告 | Allure | 历史趋势 |
| 测试分析 | Allure + ReportPortal | 自研质量看板 |
| 测试管理 | Kiwi TCMS | TestLink、自研平台 |
| 缺陷管理 | GitLab Issues + OpenProject | MantisBT、Jira、Bugzilla |
| 并发 | pytest-xdist | 自研调度插件 |
| 日志 | structlog | OpenTelemetry |
| 性能 | Locust | k6、JMeter、Gatling 对比 |
| 监控 | Prometheus + Grafana | Tempo、Loki |
| 故障注入 | Toxiproxy | Chaos Mesh |
| 环境 | Docker Compose | Kubernetes |
| CI/CD | Jenkins | GitHub Actions、GitLab CI |

### 4.3 被测系统

推荐顺序：

1. 小型 Demo App，用于理解基本 Appium 机制。
2. WordPress Server + WordPress Android/iOS，用于建立完整闭环。
3. Mattermost Server + Mattermost Android/iOS，用于大型企业级实战。

不要求覆盖整个 App。选择 6 到 8 个业务域，建立完整、稳定、可诊断的测试体系。

## 5. 32 周总课表

每周固定产出：代码、测试、调试记录、文档和改进项。验收标准以“可以独立解释并处理失败”为准。

| 周 | 阶段 | 学习与实现重点 | 本周交付 |
| --- | --- | --- | --- |
| 1 | 基础设施 | Git、uv、pyproject、pytest、PyCharm、目录规范 | 可运行工程骨架 |
| 2 | 基础设施 | Docker SUT、PostgreSQL、Redis、`psql`、健康检查和 Secrets | 一键启动测试环境 |
| 3 | 基础设施 | Android/iOS 最小 Appium session、CI 骨架 | 双平台 Hello Test |
| 4 | 接口 | httpx、配置、超时、重试、日志、Allure | API Client v1 |
| 5 | 接口 | OAuth2/OIDC、JWT、Cookie、并发刷新 | 认证 SDK |
| 6 | 接口 | Pydantic、JSON Schema、OpenAPI、兼容性 | 契约测试 |
| 7 | 接口 | 负向、边界、错误码、幂等和状态机 | API P0/P1 测试集 |
| 8 | 接口 | 数据工厂、数据库种子、清理、资源池、并行隔离 | 120 条 API 测试 |
| 9 | 数据库 | Schema、事务、隔离级别、锁、死锁、索引和查询计划 | API + DB 集成测试 |
| 10 | 数据一致性 | Redis TTL、缓存失效、WebSocket、异步任务和最终一致性 | 一致性测试集 |
| 11 | 接口 | RBAC、BOLA/IDOR、限流、输入安全、失败分类 | 安全基础测试集 |
| 12 | 质量闭环 | 并行、隔离、Mock、Toxiproxy、缺陷生命周期和追踪 | 220 条 API 测试 |
| 13 | Android | Appium 架构、UiAutomator2、ADB、PyCharm 调试 | Android 调用链文档 |
| 14 | Android | Locator、等待、手势、Page/Screen/Component/Flow | Android 框架骨架 |
| 15 | Android | 权限、系统弹窗、Hybrid、文件、深链接、后台恢复 | Android 业务测试 |
| 16 | Android | 双 AVD、真机、设备矩阵、日志和 Allure | 60 条 Android 测试 |
| 17 | iOS | macOS、Xcode、XCUITest、WDA、签名和 Simulator | iOS 环境 runbook |
| 18 | iOS | iOS capabilities、定位、键盘、手势和调试 | iOS 框架骨架 |
| 19 | iOS | 权限、系统弹窗、通知、深链接、文件和 WebView | iOS 业务测试 |
| 20 | iOS | 真机、设备云、WDA 并行和 DerivedData 隔离 | iOS 设备矩阵 |
| 21 | iOS | 稳定性、版本矩阵、失败诊断和重构 | 50 条 iOS 测试 |
| 22 | 跨平台 | PlatformAdapter、公共 Flow、Locator Set | 跨平台框架 v1 |
| 23 | E2E | API 建数、UI 操作、API 验证、缺陷证据和追踪链接 | 30 条 E2E |
| 24 | 恢复 | 网络、服务、App、WDA、ADB 故障、恢复和缺陷闭环 | 故障注入测试集 |
| 25 | 性能 | SLI、SLO、负载模型、Locust 和独立环境 | 性能方案和 Smoke |
| 26 | 性能 | Baseline、Load、数据库数据池、分布式 Locust | Baseline/Load 报告 |
| 27 | 性能 | Prometheus、Grafana、Trace、PostgreSQL/Redis 指标 | 性能监控面板 |
| 28 | 性能 | Stress、Spike、容量、Little's Law | 容量和拐点报告 |
| 29 | 性能 | Soak、Failover、慢查询、锁、连接池、WAL 和缓存分析 | 长稳和恢复报告 |
| 30 | 移动性能 | 启动、jank、内存、CPU、电量、弱网 | 移动性能报告 |
| 31 | CI | Android/iOS/性能流水线、缺陷系统集成、门禁和趋势 | 完整质量流水线 |
| 32 | 验收 | 综合链路、缺陷闭环、面试证据、架构图、ADR 和复盘 | 可演示的完整项目 |

数据库主线不额外增加项目周期，直接嵌入 Week 2、8、9、10、12、26、27 和 29。由于你已有 SQL 基础，目标是在现有 32 周内完成 PostgreSQL、Redis、API + DB 和数据库性能专题。若后续决定加入完整 MongoDB、Elasticsearch 或多种关系型数据库深挖，可额外预留 1 到 2 周。

缺陷管理不单独增加一套框架，直接嵌入 Week 11、12、23、24、31 和 32。先跑通轻量闭环 `Jenkins/GitLab CI + Allure + GitLab Issues`，再接入 `Kiwi TCMS + OpenProject/ReportPortal` 等开源增强组件。任何新增平台都必须能通过 API 适配器接入，不能把核心测试代码绑定到单一缺陷系统。

### 5.1 iOS 环境门与执行顺序

2026-10-31 已通过 GitHub 托管 `macos-15-arm64` Runner 完成 Week 17 运行验收
（[成功 Run 41167106841](https://github.com/htb123-maker/quality-engineering-lab/actions/runs/41167106841)）：

- Xcode 16.4、iOS 18.5 Simulator 和 WDA 构建通过。
- Appium 2.19.0 `/status` ready。
- XCUITest session 创建、窗口尺寸读取和 session 退出通过。
- `ios-environment.json`、Appium 日志和 Allure 结果已归档。

当前两道门状态：

| 门 / Gate | 当前状态 / Current Status | 可继续内容 / Allowed Work |
| --- | --- | --- |
| macOS 运行门 | **PASS，2026-10-31** | Week 18 到 21 Simulator、Week 22 到 24 跨平台 |
| 物理设备门 | **PASS（基线）**：项目 fixture 已上传并完成真实云系统交互 | Week 20/21 继续多设备矩阵 |

物理门当前改走设备云路线：

- 默认 provider 为 BrowserStack，同时支持 Sauce Labs 和 LambdaTest。
- `qa_core.driver.ios` 根据 provider 生成 vendor capability。
- `ios-cloud-smoke.yml` 从 `IOS_CLOUD_USER`、`IOS_CLOUD_ACCESS_KEY` 和
  `IOS_CLOUD_APP` 读取配置。
- `IOS_CLOUD_USER` 和 `IOS_CLOUD_ACCESS_KEY` 已配置。
- sample session 已通过。
- macOS Runner 从 `apps/ios-fixture` 源码构建 IPA，自动上传 BrowserStack，
  并在运行内设置 `IOS_CLOUD_APP`。
- [Week 19 cloud acceptance Run 41275681929](https://github.com/htb123-maker/quality-engineering-lab/actions/runs/41275681929)
  在 iPhone 15 / iOS 17 + Appium 2.19.0 上执行 10 条用例，结果为
  `9 passed, 1 xfailed`。
- 权限重置、外部冷启动深链接、通知授权/调度、文件和恢复已通过。
- WebView 等待 70 秒后仍只暴露 `NATIVE_APP`，context 用例保持严格
  `xfail`；通知中心系统 UI 仍未执行。
- 多设备、多 iOS 版本和并行 WDA 仍属于 Week 20/21。

恢复后的 iOS 执行队列：

```text
Week 17 运行验收（PASS）
-> Week 18 iOS capabilities / locators / keyboard / gestures
-> Week 19 iOS system interactions
-> Week 20 Simulator profiles / WDA port / DerivedData isolation
-> Week 21 Simulator stability and smoke evidence
-> Week 22 cross-platform framework
-> Week 23 E2E (API + Android/iOS Simulator)
-> Week 24 recovery workflows
-> 物理设备门
-> Week 20/21 physical matrix -> Week 30 iOS performance
-> Week 31 iOS CI -> Week 32 comprehensive acceptance
```

Week 25 性能 Smoke 已完成。Week 26 的单机范围已全部完成，包括 Baseline、
Load、双 run 数据池隔离、资源采样和单主机 Locust master/worker 验收；由于
没有第二台独立压力机，跨主机分布式验收保持 `DEFERRED`，Week 26 整体结论仍为
`PARTIAL`。Week 28 到 29 保留在后续容量、长稳与恢复阶段。Week 19 设备云核心链路
已验收，但 WebView context 和通知中心仍不能写成 `PASS`。若继续 iOS，不能跳过
Week 18 直接宣称 Week 20 或 Week 21 完成。若切回性能，也不能用性能阶段替代
iOS 阶段门。所有未执行项保留 `SKIPPED`、`NOT RUN` 或 `DEFERRED` 语义。

Week 27 已于 2026-11-14 完成并通过。API 的 Prometheus metrics、请求/Trace
关联头、OTLP 导出、Prometheus/Grafana/Tempo 监控栈、PostgreSQL/Redis/cAdvisor
指标和 Week 26 Baseline/Load run ID 时间线均已真实执行。完整验收命令与证据见
`reports/weekly/WEEK-27.md`。Week 28 按顺序进入 Stress、Spike、容量与拐点分析。
Week 28 已于 2026-11-14 提前开启，当前已定义 Stress/Spike profile 和容量实验
契约，并完成真实 Stress/Spike、Prometheus run ID 关联、分阶段资源分析和容量
报告。测试范围内未观察到拐点，24 个持续用户是当前环境的已验证下界，不是容量
上限。Week 28 状态为 `PASS`，完整记录见 `reports/weekly/WEEK-28.md`。

Week 29 已于 2026-11-17 完成并通过。600 秒 Soak 执行 13,304 requests，
p95 23 ms、0 failures；首尾窗口延迟未退化，API 内存增长 0.83%。Redis、
PostgreSQL 和 API restart recovery 均通过，数据库查询计划、行锁、死锁、
连接池、WAL、Redis TTL 与负缓存均留下真实执行证据。完整记录见
`reports/weekly/WEEK-29.md`。

Week 30 已于 2026-11-17 提前开启。Android 真机采集已完成并通过核心
guardrail：10 次冷启动 p95 536.2 ms、10 次热启动 p95 73.55 ms、后台恢复
73 ms、944 帧中 jank 1.48%，PSS/RSS 和 CPU 均写入结构化证据。Week 30 整体
仍为 `PARTIAL`：设备处于 USB 充电，电量差异不可解释。iOS 设备云补充已完成：
iPhone 15 / iOS 17.3 冷启动控制路径 p95 2356.514 ms、热恢复 p95 990.331 ms；
`3g-umts-lossy` 使受控请求从 633.555 ms 增至 1563.99 ms，`no-network` 出现
可观察 `NSURLError`，reset 后恢复到 589.499 ms。原生 Instruments、`xctrace`
和 MetricKit 仍未执行，因此不能把设备云控制路径写成 iOS 原生首帧通过。完整
记录见 `reports/weekly/WEEK-30.md`。

Week 31 已于 2026-11-18 提前开启。统一质量 pipeline 已实现，包含 Quality、
Compose SUT、Linux Android emulator、iOS 设备云、性能 Smoke 和趋势聚合；
owner/quarantine 治理与 JUnit/JSON 趋势脚本已通过本地单元测试。当前状态为
`PASS`：Run `44560844554` 的 Quality、SUT、Android、iOS Simulator、
Performance 和 Trend 全部通过；趋势 cache 保留前几轮 FAILED/BLOCKED 历史。
BrowserStack 云仍因 Free Trial 到期为可选 `BLOCKED`，由必需 macOS Simulator
路径满足本周 iOS 门禁。详细记录见 `reports/weekly/WEEK-31.md`。

### 5.2 计划验收与周报协议

每一个 Plan（通常对应课表中的一周）完成后，必须生成
`reports/weekly/WEEK-XX.md`。日报可以继续作为过程记录，但不能替代计划总结。

每份计划总结必须同时提供以下内容：

```text
完成范围
+ 专业名词的简单解释、作用和在项目中的位置
+ 用通俗语言和一张生活化结构图解释本计划主链路
+ 当前 Plan 在整体学习路线中的结构图
+ 可复制执行的验收命令
+ 预期输出或通过标准
+ 证据文件或报告路径
+ 已知限制和未验证项
+ 下一计划的最小任务和验收目标
```

计划总结不能只停留在聊天记录中。若同一计划持续多天，可以继续使用
`reports/daily/DAY-XX.md` 记录过程，并在计划收口时汇总为周报。周末、跨环境
验收或阶段交付存在差异时，周报必须明确区分“本机执行”“Linux 容器执行”
和“macOS/设备云执行”，不能把 skip 写成 pass。

AI/Agent 不作为独立第四门课程抢走传统测试时间。每周用 1 到 2 小时，把 Agent 嵌入当前正在学习的真实任务：

| 周 | AI/Agent 融入 |
| --- | --- |
| 1-3 | `AGENTS.md`、仓库 map、只读代码与文档助手 |
| 4-8 | OpenAPI 契约审查、测试场景草稿、结构化输出 |
| 9-12 | 失败分诊、PR 变更影响分析、Eval v1 |
| 13-16 | Android page source、定位器顾问、日志分诊 |
| 17-21 | iOS WDA/签名日志分析、跨平台覆盖缺口 |
| 22-24 | E2E 影响分析、跨层失败归因、flaky 聚类 |
| 25-30 | 性能指标关联、报告生成、瓶颈实验建议 |
| 31-32 | CI Agent、定时维护、Trace、成本和质量看板 |

## 6. 分阶段详细计划

### 6.1 第一阶段：基础设施，Week 1 到 3

#### 目标

- 建立唯一可信的 Python 环境。
- 用 PyCharm 打开并调试整个工程。
- 启动 SUT、数据库、缓存和监控。
- Android 和 iOS 各跑通一条最小测试。

#### 核心任务

- 初始化 Git、pyproject、uv 和目录。
- PyCharm 指向项目虚拟环境。
- 建立 pytest Run Configuration。
- Docker Compose 启动 SUT。
- 配置 `.env.example` 和本地 Secret。
- 安装 Appium 2、UiAutomator2 和 XCUITest Driver。
- 建立 Android AVD 和 iOS Simulator。
- 写 Driver、配置、日志和 Allure 的最小实现。

#### 本周级验收

- `uv sync` 后测试可运行。
- 终端和 PyCharm 使用同一个解释器。
- Android/iOS 各有一条 smoke。
- 失败时能附加截图、page source 和日志。
- 能画出 Client、Server、Driver、设备端组件的关系图。

### 6.2 第二阶段：接口自动化，Week 4 到 12

#### 目标

从 HTTP 调用封装升级到完整接口测试平台。

#### 核心任务

- HTTP 协议和 Client 设计。
- OAuth2/OIDC、JWT、Cookie 和并发刷新。
- OpenAPI、JSON Schema 和 Pydantic。
- 正负向、边界、错误码、幂等和状态转换。
- 数据工厂、数据库种子、资源池、并行隔离和幂等清理。
- PostgreSQL Schema、事务、隔离级别、锁、死锁和查询计划。
- API 写入后的数据库状态断言和数据库预置后的 API 验证。
- Redis key、TTL、缓存失效、缓存穿透和数据库一致性。
- 队列、WebSocket、Webhook 和最终一致性。
- RBAC、BOLA/IDOR、限流和输入安全。
- Mock、Toxiproxy、超时、重试和降级。
- 失败分类、Allure、日志和 Trace。

#### 阶段验收

- 220 条以上 API 测试。
- 30 条以上契约测试。
- 20 条以上权限和安全基础测试。
- 至少 20 条负向和边界测试。
- 至少 80 条数据库、事务、并发或数据一致性测试。
- 至少 20 条 API + DB 联合状态验证。
- 覆盖一个真实死锁或锁等待案例。
- 覆盖 Redis TTL 和缓存失效案例。
- 完成一个 MySQL 兼容专题，MongoDB/Elasticsearch 作为可选扩展。
- 可以由 Appium 和 Locust 复用统一 SDK。
- 多 worker 运行无数据污染。
- 失败报告能区分产品、测试、环境和基础设施问题。

### 6.3 第三阶段：Android 深度，Week 13 到 16

#### 目标

掌握 Android 从 Python Client 到 UiAutomator2、ADB 和系统生态的完整链路。

#### 核心任务

- UiAutomator2、Espresso Driver 和 WDA 对比。
- capabilities、APK 安装和 Activity。
- Locator、显式等待、手势和输入。
- 权限、系统弹窗、通知、文件和 Hybrid。
- App 后台、进程死亡、深链接和恢复。
- 双 AVD、真机和设备云。
- `adb`、`logcat`、`dumpsys` 和 Appium 日志。

#### 阶段验收

- 60 条以上 Android 测试。
- 两个 Android 设备并行。
- 至少一条真机或设备云测试链路。
- 至少 3 份 Android runbook。
- 能解释 Android 元素可见但不可点击的原因。

### 6.4 第四阶段：iOS 深度，Week 17 到 21

#### 目标

掌握 XCUITest、WebDriverAgent、Simulator、真机签名和 iOS 特有交互。

#### 核心任务

- macOS、Xcode 和 Simulator。
- XCUITest Driver、WDA 和 XCTest。
- Simulator 与真机 capabilities。
- Apple Team、证书、Provisioning Profile 和设备信任。
- 权限、系统弹窗、通知、深链接、键盘和 WebView。
- 多 Simulator、WDA 端口和 DerivedData。
- 真机或 iOS 设备云。
- Xcode、WDA、Simulator 和 Appium 日志。

#### 阶段验收

- 50 条以上 iOS 测试。
- 两个 iOS Simulator 版本。
- 至少一台真机或设备云真机。
- 至少 5 份 iOS runbook。
- 能解释 Simulator 和真机失败的差异。

**验收调度：** Week 17 的 macOS Simulator、WDA 构建、Appium session 和
当前 iOS 分支 smoke 已于 2026-10-31 通过。Week 18 现在可以恢复 capability、
定位器、键盘、手势和 Screen/Flow 建设，并使用同一 macOS Runner 记录真实
页面操作。Week 21 仍要使用当时最新 iOS 分支验证完整能力，不能用 Week 17
环境结果替代阶段验收。真机签名和设备矩阵仍由物理设备门控制。

### 6.5 第五阶段：跨平台与 E2E，Week 22 到 24

#### 目标

让 Android 和 iOS 共享业务语义，同时保留真实平台差异。

#### 核心任务

- 建立 `PlatformAdapter`。
- 建立公共 Flow、Locator Set 和业务断言。
- API 建数，Appium 操作，API 验证。
- 测试数据、账号、设备、端口和 session 隔离。
- 网络、服务、App、WDA 和 ADB 故障注入。
- 恢复、重试、幂等和最终一致性。

#### 阶段验收

- 30 条以上跨层 E2E。
- Android 和 iOS 都可运行核心旅程。
- 平台分支集中，不散落在业务测试中。
- 一次失败可以回溯到 API、UI、设备和报告。
- 至少 5 条故障恢复测试。

### 6.6 第六阶段：性能工程，Week 25 到 30

#### 目标

不仅执行压测，还能设计负载模型、发现瓶颈并给出容量建议。

#### 核心任务

- SLI、SLO、SLA 和性能预算。
- Locust 用户模型、TaskSet、Shape 和数据池。
- 开环、闭环、Little's Law 和 Coordinated Omission。
- Smoke、Baseline、Load、Stress、Spike、Soak 和 Capacity。
- 分布式 Locust、Master、Worker 和压力机。
- Prometheus、Grafana、PostgreSQL、Redis 和容器指标。
- Go Profile、`EXPLAIN ANALYZE`、`pg_stat_statements`、慢查询、锁和连接池。
- WAL、磁盘 IO、Autovacuum、Redis 内存和缓存命中率。
- Android/iOS 启动、jank、内存、CPU 和弱网。

#### 阶段验收

- 8 到 10 条性能用户旅程。
- 6 种以上负载档位。
- 有独立性能环境和数据池。
- 有 SLO 和阈值。
- 有明确拐点和容量报告。
- 能把 API 延迟、数据库指标和 Redis 指标对齐到同一时间线。
- 能区分应用、数据库、网络和压测机瓶颈。

### 6.7 第七阶段：CI 与综合验收，Week 31 到 32

#### 目标

把项目变成可以持续运行和面试展示的完整质量平台。

#### 核心任务

- PR、Main、Nightly 和 Weekly 流水线。
- Android Linux Runner。
- iOS macOS Runner 或设备云。
- 性能独立 Runner。
- 测试分片、设备池、报告归档和 Secrets。
- 质量门禁、quarantine、owner 和趋势。
- 综合业务链路演示。
- 面试证据包和 STAR 故事。

#### 阶段验收

- 一个 commit 可以触发完整质量流水线。
- 报告可以直接定位失败。
- 性能结果有历史趋势。
- 所有关键决策有 ADR。
- 所有常见故障有 runbook。

## 7. 核心测试方向深度标准

### 7.1 接口自动化

不能只会：

```python
response = requests.get(url)
assert response.status_code == 200
```

必须掌握：

- HTTP 和连接层行为。
- 认证状态机。
- 契约和兼容性。
- 业务状态和副作用。
- 数据生命周期。
- 并发和隔离。
- 故障和降级。
- 可观测性。
- 与 Appium 和 Locust 的复用。

### 7.2 Appium

不能只会：

- 单设备。
- 固定 XPath。
- `sleep`。
- 单条登录测试。
- 只跑 Android Simulator。

必须掌握：

- Android UiAutomator2。
- iOS XCUITest 和 WebDriverAgent。
- 双平台 Simulator、真机和设备云。
- 定位、等待、手势和系统交互。
- Hybrid、文件、通知和深链接。
- 多设备并行。
- 跨平台抽象。
- 完整诊断链。

### 7.3 性能测试

不能只会：

- 设置 1000 用户。
- 压一个 GET 接口。
- 输出 Locust HTML。

必须掌握：

- 业务和负载建模。
- SLO 和容量目标。
- 开环、闭环和排队。
- 分布式压测。
- 监控和瓶颈定位。
- Stress、Spike、Soak 和容量。
- 移动端性能指标。
- 性能优化和容量建议。

### 7.4 数据与数据库测试

不能只会：

```sql
SELECT * FROM users WHERE id = 1;
```

必须掌握：

- 多表 JOIN、聚合、窗口函数、CTE 和批量操作。
- 主键、外键、唯一约束、CHECK、默认值和级联。
- 索引、复合索引、覆盖索引、失效索引和查询计划。
- ACID、事务边界、提交、回滚、保存点和幂等。
- 隔离级别、读取异常、行锁、死锁和锁等待。
- 乐观锁、版本冲突、并发更新和唯一约束竞争。
- Schema 迁移、Seed、快照、重置和脱敏。
- API + DB 联合状态验证和精确清理。
- Redis TTL、缓存失效、缓存穿透和数据库一致性。
- `EXPLAIN ANALYZE`、`pg_stat_statements`、连接池和慢查询分析。
- MongoDB/Elasticsearch 最终一致性、索引和文档版本。

## 8. Android 与 iOS 双生态要求

### 8.1 Android 设备矩阵

| 类型 | 最低要求 |
| --- | --- |
| AVD 新版本 | 主回归 |
| AVD 旧版本 | 兼容性 |
| Android 真机 | 系统生态和小版本差异 |
| 设备云 Android | CI 扩展 |

### 8.2 iOS 设备矩阵

| 类型 | 最低要求 |
| --- | --- |
| iOS Simulator 当前主版本 | 主回归 |
| iOS Simulator 前一主版本 | 兼容性 |
| iPhone 真机 | WDA、签名和真实系统行为 |
| 设备云 iOS | CI 和真实设备扩展 |

### 8.3 跨平台共享边界

共享：

- 业务 Flow。
- Scenario。
- 测试数据。
- 业务断言。
- API 建数和验证。
- 报告和诊断接口。

隔离：

- capabilities。
- 定位器。
- 手势和键盘。
- 权限和系统弹窗。
- 深链接、文件、通知。
- 设备和日志采集。

## 9. PyCharm 学习与调试方法

### 9.1 基础设置

1. 项目解释器选择 `.venv\Scripts\python.exe`。
2. 工作目录设置为项目根目录。
3. 建立 pytest Run Configuration。
4. 添加 `--alluredir=artifacts/allure-results`。
5. 测试环境变量通过本地 `.env` 或系统 Secret 注入。
6. 配置单个测试、测试文件、marker、xdist 和 Locust 的运行模板。

### 9.2 必设断点

- 配置加载。
- capability 合并。
- Driver 创建。
- fixture setup 和 teardown。
- 认证和 token refresh。
- API Client 发送和响应。
- 页面交互和显式等待。
- Allure 附件。
- pytest failure hook。
- Locust User 和 Load Shape。

### 9.3 调试顺序

API：

```text
pytest
-> fixture
-> config
-> auth
-> request
-> response
-> model
-> business assertion
-> report
```

Appium：

```text
pytest
-> fixture
-> capabilities
-> Appium Client
-> Server
-> Driver
-> device
-> locator
-> action
-> assertion
-> diagnostics
```

性能：

```text
Locust
-> User
-> TaskSet
-> auth
-> data pool
-> request
-> metrics
-> backend
-> database/cache
-> bottleneck
```

### 9.4 调试技巧

- Conditional Breakpoint 只暂停指定 worker、设备或测试。
- Evaluate Expression 检查最终 capabilities 和响应对象。
- Exception Breakpoint 捕获被框架包装的真实异常。
- Watch 观察 worker、UDID、session id、context 和 token。
- 先单 worker 复现，再恢复并行。
- 同时观察 PyCharm、Appium Server、ADB、logcat、WDA 和 Xcode。

## 10. 每周学习节奏

建议每周安排：

| 时间 | 内容 |
| --- | --- |
| 周一 | 官方文档、源码和问题定义 |
| 周二 | 最小 experiment 和断点调试 |
| 周三 | 融入共享平台 |
| 周四 | 制造失败、并发或故障 |
| 周五 | 报告、重构、测试稳定性 |
| 周六 | 回归、性能或设备矩阵 |
| 周日 | ADR、runbook 和周复盘 |

每天结束时回答：

1. 今天解决了什么具体问题？
2. 哪个断点帮助最大？
3. 哪个假设立场被推翻？
4. 今天新增了什么可复现证据？
5. 明天最小任务是什么？

每天不要只记录“学习了什么”，要记录“验证了什么”。

## 11. Git、文档和知识管理

### 11.1 分支策略

建议按学习主题创建短分支：

```text
study/week-04-http-client
study/week-05-auth
study/week-14-android-locators
study/week-18-ios-capabilities
study/week-25-locust-baseline
```

每个分支完成后合并，保持主干始终可运行。

### 11.2 提交要求

每个提交尽量保持单一目的：

```text
feat(core): add layered settings loader
test(api): add contract validation for login
fix(mobile): isolate android app state per worker
perf(locust): add baseline load shape
docs(adr): record ios wda signing strategy
```

### 11.3 每阶段文档

- `docs/adr`：架构决策。
- `docs/runbooks`：故障处理。
- `docs/architecture`：架构和调用链。
- `docs/test-strategy`：测试策略。
- `docs/interview`：STAR 故事。
- `artifacts`：测试和性能制品。

## 12. 质量指标与验收标准

### 12.1 功能自动化指标

- Smoke 通过率大于等于 98%。
- flaky rate 低于 2%。
- 单条测试可以独立运行。
- 全量测试不依赖固定顺序。
- 失败报告 100% 包含分类和诊断材料。
- Android/iOS 核心业务覆盖率有矩阵，不只统计代码行。

### 12.2 性能指标

- 每个核心旅程有 SLO。
- 每次性能测试有基线可比。
- p95、p99、错误率和吞吐量必须同时记录。
- 性能环境、数据池和压力机独立。
- 性能结果必须关联服务端资源指标。
- 有容量、拐点和恢复时间结论。

### 12.3 数据与数据库指标

- 数据库测试和 API 测试共享数据工厂与资源池。
- 每条数据写入都有唯一命名、owner 和清理策略。
- 不依赖固定顺序或固定 `sleep`。
- API 写入后能验证真实数据库状态。
- 覆盖事务回滚、并发更新、锁等待、死锁和幂等。
- 覆盖 Redis TTL、缓存失效和数据库一致性。
- 数据库性能指标可以与 API/Locust 结果对齐。
- 不直接连接生产数据库。

### 12.4 工程指标

- 依赖有锁文件。
- 配置有类型校验。
- Secret 不进入 Git。
- 关键设计有 ADR。
- 常见故障有 runbook。
- CI 结果可追溯 commit 和 App/API 版本。

### 12.5 AI/Agent 指标

- Golden Task 完成率和准确率。
- 幻觉率和错误建议率。
- 人工修改比例。
- 平均节省时间。
- 单任务 Token、成本和 P95 延迟。
- 工具调用成功率和写操作回滚率。
- Agent 结论的证据引用完整率。

### 12.6 缺陷闭环指标

- 缺陷发现、确认和修复时间。
- MTTR 和关闭 SLA。
- 重开率和重复缺陷率。
- Defect Leakage。
- 自动分诊准确率和自动去重准确率。
- 关联测试用例、Run、PR 和回归结果的完整率。
- 自动创建草稿和人工审批比例。
- 自动关闭数量必须为 0。

## 13. 面试准备与证据包

### 13.1 必须准备的架构题

1. 为什么用 monorepo，而不是三个仓库？
2. API、Appium 和 Locust 如何共享认证与模型？
3. Android 和 iOS 如何共享业务测试？
4. 如何隔离 pytest-xdist 的数据和设备？
5. 如何定位并行时才出现的问题？
6. 如何处理 token 并发刷新？
7. 如何设计契约测试？
8. 如何测试对象级越权？
9. 如何设计 API 写入后的数据库状态断言？
10. 为什么测试事务回滚不能替代所有数据库隔离方案？
11. 如何测试并发更新、锁等待和死锁？
12. 如何验证数据库、Redis 和搜索索引的最终一致性？
13. 如何用执行计划解释慢查询？
14. 如何设计性能负载模型？
15. 如何找系统拐点？
16. 如何区分产品、测试、设备和环境失败？
17. 如何治理 flaky test？
18. iOS WDA 和签名失败如何排查？
19. 如何让 CI 在 Android 和 iOS 上稳定运行？
20. 如何让 Agent 参与失败分诊但不自动掩盖问题？
21. 如何控制 Agent 工具权限和 Prompt Injection？
22. 如何评测测试 Agent 的准确率和收益？
23. 为什么小仓库可能不需要向量数据库？
24. 哪些质量步骤不能交给 Agent？
25. 如何量化 Agent 节省的时间和成本？

### 13.2 STAR 故事模板

```text
背景：
目标：
约束：
方案选择：
实施过程：
遇到的失败：
指标变化：
最终结果：
复盘和改进：
```

至少准备：

- 一次 Android/iOS 跨平台重构。
- 一次并行状态污染定位。
- 一次认证并发问题。
- 一次契约兼容性回归。
- 一次数据库并发、锁或死锁定位。
- 一次缓存与数据库一致性排查。
- 一次性能拐点分析。
- 一次 iOS WDA 或签名故障。
- 一次 CI 设备稳定性治理。
- 一次 flaky test 治理。
- 一次 Agent 误判、Eval 和权限修正。
- 一次 AI 失败分诊带来的效率提升。

### 13.3 面试演示材料

- 架构图。
- 目录结构。
- 一条完整业务链路。
- API 测试报告。
- Android 测试报告。
- iOS 测试报告。
- Locust 和 Grafana 性能报告。
- CI 运行记录。
- ADR 和 runbook。
- 失败复盘和优化前后对比。

## 14. 风险与应对

| 风险 | 应对 |
| --- | --- |
| 没有 Mac | 使用 macOS CI 或设备云，先完成 iOS 框架和 Simulator 设计 |
| 设备云成本高 | 本地 Android 为主，iOS 使用临时配额或分阶段执行 |
| Docker 环境过重 | 先启动 SUT、数据库、缓存，再逐步增加监控 |
| 学习范围过大 | 每周只执行课表任务，不在周中临时换工具 |
| 测试频繁 flaky | 先单 worker 复现，收集证据，再治理根因 |
| 性能环境不稳定 | 固定版本、数据、资源和运行窗口 |
| 用例多但质量低 | 用业务覆盖、失败分类和趋势替代数量崇拜 |
| 只看文档不动手 | 每个专题必须留下 experiment 和断点记录 |
| 代码只在本机可跑 | 每个阶段都加入 CI 或可重复脚本 |
| 过度依赖 AI | AI 只生成候选，测试执行和人工评审决定结果 |
| Agent 权限过大 | 默认只读、工具白名单、分支写入和审批 |
| AI 幻觉和技术债 | 用 Eval、证据引用、复现和人工修改率控制 |
| Prompt Injection | 将日志、页面和网页视为不可信输入，隔离工具权限 |
| 数据库测试污染 | 每个 worker 使用唯一命名空间，清理必须幂等 |
| 事务回滚隔离失效 | 验证被测应用是否使用独立连接，必要时使用快照或租户隔离 |
| 直接连接生产库 | 数据库账号只授予测试环境最小权限 |
| 最终一致性误判 | 使用带超时的条件轮询和事件证据，不用固定 sleep |
| 缺陷重复创建 | 使用测试 ID、错误签名、堆栈、设备和版本构成缺陷指纹 |
| 缺陷流程绑定单一平台 | 核心代码只依赖统一 Defect Adapter，平台通过 Adapter 接入 |
| Agent 自动关闭缺陷 | 缺陷关闭必须人工审批，保留修复和回归证据 |
| Allure 被误当缺陷系统 | Allure 只负责证据和可视化，缺陷状态由 Issue/测试管理平台负责 |

## 15. 第一周行动清单

### Day 1

- 初始化 Git。
- 创建 `pyproject.toml`。
- 创建 `AGENTS.md` 和 `ai/` 目录骨架。
- 使用 uv 创建 Python 3.12 环境。
- 在 PyCharm 中选择项目虚拟环境。

### Day 2

- 创建基础目录。
- 加入 pytest、Allure、HTTP Client、Pydantic、psycopg 和 Redis Client。
- 执行 `ensurepip`，让 PyCharm 能通过 pip 检测 pytest。
- 建立第一条单元测试和第一条 smoke 测试。
- 配置 PyCharm pytest Run Configuration。

### Day 3

- 安装并验证 Appium 2。
- 安装 UiAutomator2 Driver。
- 启动 Android AVD。
- 在 PyCharm 中调试 Driver 创建。

### Day 4

- 准备 macOS CI 或设备云。
- 安装并验证 XCUITest Driver。
- 启动 iOS Simulator。
- 建立 iOS 最小 session experiment。
- 让只读 Agent 分析一次 Driver 创建调用链。

### Day 5

- 创建 Docker Compose SUT。
- 验证 API、PostgreSQL 和 Redis。
- 使用 `psql` 验证 Schema、种子数据和只读查询。
- 建立健康检查和 SUT 启动脚本。

### Day 6

- 建立第一份 ADR。
- 建立第一份 runbook。
- 确定缺陷生命周期、缺陷指纹和 Allure 链接规范。
- 让 Android、iOS 和 API 三类 smoke 都能执行。

### Day 7

- 连续运行 smoke 10 次。
- 检查 session、进程和端口是否泄漏。
- 生成第一份 Allure 报告。
- 写下本周最难的 3 个问题和最小复现。

第一周结束时必须达到：

```text
PyCharm 可调试
+ Android smoke 可运行
+ iOS smoke 可运行
+ API smoke 可运行
+ SUT 可启动
+ Allure 有报告
+ 无 session 泄漏
```

## 16. AI 与 Agent 融合方案

AI 与 Agent 的目标、等级、边界和最终验收标准见 [项目目标文档](GOALS.md)。

### 16.1 目标层级

| 层级 | 能力 | 项目目标 |
| --- | --- | --- |
| L0 | 个人聊天辅助 | 第一周达到 |
| L1 | 仓库感知助手 | API 阶段达到 |
| L2 | 只读任务 Agent | Appium/性能阶段达到 |
| L3 | 受控写入 Agent | CI 阶段达到 |
| L4 | 受限自治维护 | 完成设计和 Eval，不追求全面自治 |

### 16.2 必须实现的 Agent

1. 需求到测试 Agent。
2. PR 变更影响分析 Agent。
3. API 契约审查 Agent。
4. 测试数据和边界 Agent。
5. Android/iOS 定位器顾问 Agent。
6. 失败分诊与缺陷草稿 Agent。
7. Flaky 聚类 Agent。
8. 性能指标分析 Agent。
9. CI 修复建议 Agent。
10. 每周测试维护 Agent。

### 16.3 Agent 技术栈

- 仓库上下文：`AGENTS.md`、OpenAPI、测试目录、ADR 和 runbook。
- 工具调用：Git、pytest、Appium、ADB、XCUITest、Allure、Locust、Docker、Prometheus。
- 结构化输出：Pydantic 或 JSON Schema。
- 检索：优先文件、`rg` 和测试索引，确有需要再引入向量检索。
- 编排：先确定性工作流，再考虑状态机、LangGraph、Temporal 等方案。
- 可观测性：Agent Trace、工具调用、Token、成本、延迟和结果。
- Eval：30 到 50 个 Golden Tasks 和历史失败集。
- 安全：只读默认、工具白名单、Secret 隔离、Prompt Injection 防护和人工审批。

### 16.4 不能交给 Agent 的操作

- 生产数据库写操作。
- 生产压测。
- 发布和回滚。
- 自动合并。
- 自动修改权限。
- 读取和传输证书、私钥、真 Secret。
- 绕过测试或质量门禁。
- 自动创建大量重复缺陷。
- 自动修改缺陷优先级或自动关闭缺陷。

### 16.5 AI 项目验收

- 每个 Agent 都有输入、工具、输出、权限和失败兜底。
- 每个 Agent 都有 Eval，不靠演示判断好坏。
- 所有建议都引用仓库、日志或指标证据。
- 写操作只能进入受控分支或 PR。
- 有人工修改率、准确率、成本、延迟和节省时间。
- 至少展示一次 Agent 误判、修正和防护改进。

第一周需要额外完成：

- 创建 `AGENTS.md`。
- 创建 `ai/` 目录骨架。
- 建立一个只读仓库问答或代码解释流程。
- 记录一次 AI 建议被验证或推翻的案例。

### 16.6 只读 Agent 监控 Workflow

Agent 监控作为基础项目完成后的增强层，不提前阻塞 Week 25 到 Week 30 的
性能主线和基础 CI。执行顺序保持为：

```text
确定性测试与 SLO
-> 基础报告和工件归档
-> 定时任务与事件触发
-> 只读 Agent 监控
-> Agent Eval 和成本评估
```

监控 Workflow 统一采用：

```text
Scheduler / CI Event
-> Rule Detector
-> Evidence Collector
-> Read-Only Agent
-> Structured Finding
-> Human Review / Controlled Workflow
-> Eval Feedback
```

#### 触发方式

1. Nightly、Weekly 或固定时间由 Jenkins/GitHub Actions 触发只读扫描。
2. 测试失败、SLO 越界、工件缺失或设备预检失败时按事件触发。
3. 人工指定 Run ID 或报告目录进行复现和诊断。
4. 不允许常驻 Agent 无边界读取所有日志或生产数据。

#### 首批监控 Agent

| Agent | 输入 | 输出 | 权限 |
| --- | --- | --- | --- |
| 性能监控 Agent | Locust CSV/HTML、SLO 结果、PostgreSQL/Redis/系统指标 | 退化判断、指标关联、瓶颈假设和补充实验 | 只读 |
| Flaky 监控 Agent | pytest/Allure 历史、失败指纹、重跑记录 | 聚类、趋势、根因候选和 quarantine 建议 | 只读 |
| CI 监控 Agent | Job 日志、测试摘要、工件清单和 commit | 失败分层、缺失证据和修复建议 | 只读 |
| iOS 环境 Agent | preflight JSON、Runner 状态、WDA/Xcode 日志 | 缺失前置和明确的延期原因 | 只读 |
| 每周维护 Agent | 周报、ADR、runbook、趋势和未验证项 | 过期项、风险和下周任务候选 | 只读 |

#### 结构化输出

Agent 结果写入 `ai/runs/<run-id>/`，至少包含：

```text
run_id
trigger
schema_version
model_config
evidence_paths
findings
severity
suspected_layer
confidence
proposed_actions
requires_human_approval
token_usage
cost
latency_ms
human_modified
accepted
```

证据缺失时使用 `INSUFFICIENT_EVIDENCE`。Agent 不得把 `SKIPPED`、
`NOT RUN` 或 `DEFERRED` 改写为 `PASS`。

#### 周次安排

| 阶段 | 工作 | 验收 |
| --- | --- | --- |
| Week 25-29 | 不依赖 Agent 完成 profile、baseline、指标和报告 | 确定性结果和原始证据可追溯 |
| Week 30 | Android 真机与 iOS 云控制路径/弱网指标；native iOS 继续延期 | 数据格式可供后续 Agent 读取 |
| Week 31 | 建立定时/事件触发、证据包和只读 Agent 骨架 | 至少一条失败事件可生成结构化诊断 |
| Week 32 | 运行 Golden Tasks，展示误判和人工修正 | 有准确率、证据引用率、成本、延迟和采纳率 |

性能指标分析 Agent 可以在 Week 27 作为人工触发的只读实验提前验证，但不能
替代 Prometheus/Grafana、SLO 阈值或人工瓶颈判断。Agent 监控不是 Week 25 的
完成条件，避免为了 AI 演示延迟基础性能基线。

#### 权限与失败兜底

- 默认只读，工具白名单只包含报告、指标、代码和日志读取。
- 不直接执行修复、压测、合并、关闭缺陷或修改阈值。
- 写操作只能生成草稿或受控分支，并且需要人工批准。
- Agent 超时、模型失败或证据缺失时，基础监控仍按确定性规则工作。
- Agent 建议必须引用具体文件、指标、日志或 Run ID。
- 同一异常重复出现时使用指纹去重，不重复生成大量报告或缺陷草稿。

#### Agent 自身指标

- Golden Task 准确率。
- 证据引用完整率。
- 误报率和漏报率。
- 人工修改率和建议采纳率。
- 单次运行的 P95 延迟、Token 和成本。
- 从确定性告警到诊断报告的处理时间。

## 17. 缺陷管理与质量闭环方案

### 17.1 系统边界

Jenkins 是开源 CI/CD，不是缺陷管理系统。它可以执行任务、触发测试、展示结果和调用缺陷系统 API，但不负责缺陷状态、owner、优先级、重复判定和关闭流程。

Allure 是测试报告和可视化系统，不是测试管理或缺陷管理系统。它可以展示测试用例、失败分类、附件和历史，但不能替代缺陷生命周期。

职责划分：

```text
Jenkins/GitLab CI
-> 执行、调度、归档和质量门禁

Allure/ReportPortal
-> 测试证据、历史、趋势和失败分析

Kiwi TCMS/TestLink
-> 测试用例、计划、运行和可追溯性

GitLab Issues/OpenProject/MantisBT/Jira
-> 缺陷状态、负责人、优先级和修复验证
```

### 17.2 开源方案选择

| 方案 | 组件 | 适用阶段 |
| --- | --- | --- |
| 轻量闭环 | Jenkins + Allure + GitLab Issues | Week 11 到 12 |
| 测试管理增强 | Jenkins + Allure + Kiwi TCMS + GitLab Issues | Week 23 到 24 |
| 质量分析增强 | Allure + ReportPortal + GitLab Issues/OpenProject | Week 31 |
| 企业兼容 | 统一 Adapter + Jira/GitLab/OpenProject/MantisBT | 后续扩展 |

ReportPortal 和 Kiwi TCMS 有功能重叠，必须选择一个作为测试结果和测试资产的事实来源：

- Kiwi TCMS：测试用例、计划、执行、Bug 关联和测试追踪。
- ReportPortal：测试结果聚合、失败分类、flaky 和趋势分析。
- GitLab Issues/OpenProject：缺陷流程和负责人。
- Jira：企业常见商业方案，通过 Adapter 接入，不绑定核心代码。

### 17.3 闭环流程

```text
测试失败
-> Allure 保存证据
-> 失败指纹和分类
-> 查询疑似重复缺陷
-> 创建缺陷草稿
-> 人工确认
-> 创建缺陷并关联 Run/TestCase
-> 修复和关联 PR
-> Jenkins 触发回归
-> Allure 保存验证证据
-> 人工批准关闭
```

缺陷状态：

```text
New
-> Triage
-> Confirmed
-> In Progress
-> Ready for Verification
-> Verified
-> Closed
```

异常状态：

- Duplicate
- Rejected
- Deferred
- Won't Fix
- Reopened

### 17.4 统一适配器

在 `qa_core/integrations/defect_tracking` 中实现统一接口：

```text
find_similar
create_draft
create_issue
update_issue
add_comment
attach_evidence
link_test_case
link_pull_request
transition
close
```

后端适配器：

- GitLab
- OpenProject
- MantisBT
- Jira
- GitHub Issues

业务测试和 CI 只能依赖统一接口，不能直接调用某个平台的 SDK。

### 17.5 缺陷指纹和去重

候选指纹：

```text
test_id
+ failure_type
+ top_stack_frames
+ error_signature
+ platform
+ device_class
+ app_version_bucket
+ environment
```

去重流程：

1. 先按测试 ID 和错误签名查询。
2. 再按堆栈、设备和版本聚类。
3. 由 Agent 生成相似度说明。
4. 人工确认复用还是新建。

不能只按失败文本去重，因为相同文本可能来自不同根因。

### 17.6 Allure 追踪

测试代码至少使用：

```python
import allure

@allure.testcase("TC-123")
@allure.issue("BUG-456")
@allure.link("https://jenkins.example/job/123", name="Jenkins Run")
def test_login_success():
    ...
```

缺陷创建后，将缺陷 ID、Run ID、Jenkins URL、设备和 commit 回写到 Allure 结果与测试管理平台。

### 17.7 自动化审批边界

允许自动化：

- 收集失败证据。
- 失败分类。
- 查询重复缺陷。
- 生成缺陷草稿。
- 更新已有缺陷的复现次数和回归结果。
- 在修复 PR 上添加验证结果。

必须人工审批：

- 创建正式缺陷。
- 修改优先级和 owner。
- 拒绝、延迟或关闭缺陷。
- 处理生产或安全缺陷。

禁止：

- 每次失败自动创建新缺陷。
- 自动关闭缺陷。
- 自动修改生产系统。
- 将 Secret、个人信息或生产数据写入缺陷。

### 17.8 缺陷闭环指标

- Defect Detection Time。
- Defect Confirmation Time。
- MTTR。
- Reopen Rate。
- Duplicate Rate。
- Defect Leakage。
- Automatic Triage Precision。
- Automatic Deduplication Precision。
- Link Completeness。
- Manual Approval Rate。

## 18. 配套文档

- [项目目标文档](GOALS.md)

执行原则：

```text
计划书负责方向
课表负责节奏
每阶段验收负责质量
Git 和文档负责证据
面试目标负责深度
AI 负责提效
执行结果负责真相
```

## 19. Week34 Agent 监控加固执行计划

状态：PASS；final-commit Run `46169381411` all required jobs green<br>
日期：2026-11-23<br>
目标：把 Agent 层从“静态 Golden Task 规则基线”推进到“真实 CI artifact
驱动、required evidence 完整、人工审查可失效”的只读监控闭环。

### P1-A Performance 证据归一化

问题：Performance artifact 使用 `slo_passed`，Trend 只识别
`status/passed/all_passed`，导致 Performance 证据未进入历史点。

执行：

1. 扩展 JSON outcome 归一化，支持 `slo_passed`。
2. 增加 PASS 和失败回归。
3. 用本次真实 Performance artifact 验证 Trend 出现 Performance 检查。

验收：Trend 中必须有 `json:smoke/result`，且 `slo_passed=false` 映射为 `FAILED`。

### P1-B Required Evidence 清单

问题：required job 成功但 artifact 缺失时，Trend 仍可能通过。

执行：

1. 定义统一 required check profile。
2. 缺失 check 自动注入 `NOT RUN` 证据，而不是静默忽略。
3. CI Trend 强制启用 required profile。
4. 增加“job 成功但 artifact 缺失”的回归测试。

验收：缺少 Quality、SUT、Android、iOS、Performance、Agent Eval 或 Agent
Monitor 任一证据时，Trend 不允许 PASS。

### P1-C 真实 Artifact Agent Monitor

问题：Evidence Triage 目前从静态 JSONL 接收 signals，没有读取真实 JUnit、JSON
或 CI 状态。

执行：

1. 新增 artifact-to-signal collector。
2. 将 JUnit、Performance `result.json`、Agent Eval 和状态 JSON 映射为已知
   signal。
3. 调用只读 Evidence Triage Agent 生成结构化 `agent-monitor.json`。
4. 在 Trend job 中先运行 Monitor，再构建 Trend。

验收：Monitor 输出必须包含 `run_id`、commit、evidence paths、missing signals、
agents、`requires_human_approval` 和最终 outcome；缺证据返回
`INSUFFICIENT_EVIDENCE`。

### P2-A Agent Eval 门禁强化

问题：Eval CLI 当前只按 accuracy 决定退出码；人工审查没有任务集 hash 或有效期。

执行：

1. 增加任务集 SHA-256。
2. 人类审查文件绑定任务集 hash 和 `valid_until`。
3. Eval gate 同时检查 accuracy、evidence rate、false-pass、任务数和人工审查。
4. 修改 CI 使用 `--require-human-review`。

验收：任务集变化、审查过期或人工审查缺失时 AI Eval job 必须失败。

### P2-B 运行时监控接线

问题：五类 Agent 只有声明式 trigger，没有运行时消费者。

执行顺序：

1. 先接 `ci-monitor`：读取 required job 与 artifact inventory。
2. 再接 `performance-monitor`：读取 SLO result 与 Trend 历史。
3. `flaky-monitor`、`ios-environment-monitor` 后续接 JUnit/Allure 与 preflight。
4. `weekly-maintenance` 保持 weekly/manual，不进入每次 push 的阻塞路径。

验收：至少 CI 和 Performance 两个 Monitor 在本轮真实 CI 运行中产出 finding。

### P3 可选云工作流降噪

问题：BrowserStack 返回 403 时，历史 cloud workflow 以红色失败结束，而不是
结构化 `BLOCKED`。

执行：

1. 上传失败区分为 `BLOCKED` 与真实 `FAILED`。
2. 403、额度耗尽和 provider 不可用写 `BLOCKED` artifact。
3. 真实产品/测试失败保持 FAILED。

验收：外部额度阻断不再污染仓库红灯，但必需 iOS Simulator 证据不受影响。

### P4 文档与最终验收

执行：

1. 更新 Week34 周报和 Agent 架构说明。
2. 重建文档索引。
3. 本地运行 Ruff、Mypy、Unit、API、Integration。
4. 提交、推送并运行 GitHub Actions。
5. 只有 CI 通过后，Week34 才标记 PASS。

## 20. Week35 质量收口执行计划

状态：PASS；local and PR CI verified in Run `46229179338`<br>
日期：2026-11-29<br>
目标：补 MySQL 兼容专题、缺陷闭环统计、剩余 Agent runtime bridge 和周报/PR
可追溯性。硬件相关 P1 保持显式 `BLOCKED/DEFERRED`，不作为本轮完成前提。

### P1-A MySQL 兼容专题

1. 增加 opt-in `mysql` Compose profile 和独立 MySQL 8.4 数据卷。
2. 增加薄 `MysqlCompatibilityClient`，不引入 ORM。
3. 验证事务回滚、唯一约束、Upsert、JSON、索引和默认隔离级别。
4. 将 MySQL JUnit 接入统一 Quality Pipeline 和 Trend required checks。

验收：CI 在真实 MySQL 8.4 服务上执行兼容套件并产出 `mysql-junit.xml`。

### P1-B 缺陷闭环统计

1. 通过只读 GitHub API 读取 Issue 和时间线。
2. 由仓库配置补充生产泄漏、triage 结果和测试/Run/commit 链接元数据。
3. 计算 MTTR、重开率、重复率、泄漏率、链接完整率、人工审批率和 triage
   precision。
4. 缺数据保持 `null` 或 `INSUFFICIENT_EVIDENCE`，不把空数据写成 100%。

验收：Issue `#16` 的真实 API 证据生成 PASS 报告，`automatic_writes=0`。

### P1-C Agent runtime bridge

1. `flaky-monitor` 读取跨 Run 的 JUnit test case 结果。
2. `ios-environment-monitor` 读取真实 `ios-environment.json`。
3. `weekly-maintenance` 在统一 Pipeline 的 weekly/manual job 输出报告缺口和未闭合状态。
4. Flaky 首次只有单次历史时保持 `INSUFFICIENT_EVIDENCE`。

验收：统一 Pipeline 和 weekly workflow 均产出结构化 Agent artifact。

### P2 周报与 PR

1. 写 `reports/weekly/WEEK-35.md` 并重建索引。
2. 为 Week34、Week35 建立 stacked draft PR。
3. 记录旧 PR 的合并顺序和待人工处理项，不自动关闭或合并。
4. 保留硬件缺口：跨主机压力机、设备池、旧 iOS runtime、非充电电量等。

## 21. Week36 Agent 证据深度执行计划

状态：PASS；local and PR CI verified in Run `46270504701`<br>
日期：2026-11-29<br>
目标：不增加 Agent 数量，先提高 CI 与性能证据的可解释性，为后续受控 LLM
分析层提供稳定输入。

### P1-A GitHub Actions Runtime Evidence

1. 新增只读 GitHub API 采集器，读取当前 Run 的 job/step 状态。
2. 仅对 failed/cancelled/timed-out job 下载有界日志。
3. 生成 `github-actions/jobs.json` 和失败日志 artifact。
4. `ci-monitor` 将 runtime summary 和证据路径写入 `agent-monitor.json`。

验收：真实 Run 可采集 job/step；失败 fixture 能保留 failed step 和 cause marker。

### P1-B Performance Evidence Adapter

1. 通过 `slo_passed` schema 定位真实 performance run。
2. 读取 Locust history、failures、resources 和 SLO result。
3. 输出 peak users、RPS、p95、failure rows、service resource medians。
4. 缺少 CSV 或资源证据时返回 `INSUFFICIENT_EVIDENCE`。

验收：真实 Week25 smoke artifact 返回 PASS；缺少 history 的 fixture 被拒绝。

### P2 文档与验收

1. 更新 Agent 架构和 evidence triage runbook。
2. 更新 Week36 周报和文档索引。
3. 运行 Unit、Ruff、Mypy 和统一 PR CI。
4. LLM 调用仍不进入本轮，避免 token、成本和幻觉指标失真。

## 22. Week37 Flaky 证据与失败聚类执行计划

状态：PASS；local and PR CI verified in Run `46680472572`<br>
日期：2026-11-29<br>
目标：把 `flaky-monitor` 从单一 JUnit 历史比较扩展到 JUnit + Allure +
pytest rerun evidence，并输出失败签名聚类。

### P1-A Allure 证据

1. 解析 Allure `*-result.json`。
2. 使用 `fullName` 生成 canonical node id，并保留 `historyId`。
3. 与 JUnit 同名 case 合并；失败状态优先保留。
4. 缺少 Allure 时仍可使用 JUnit，但不能声称拥有 Allure 证据。

### P1-B Rerun 证据

1. 新增 pytest rerun evidence plugin。
2. 仅记录 `outcome=rerun` 的中间 attempt。
3. 按 job 隔离 JSONL 路径，并上传到 CI artifact。
4. 当前 rerun 可在没有历史点时直接形成 flaky candidate。

### P1-C 失败聚类

1. 规范化 failure signature。
2. 生成稳定 SHA-256 cluster ID。
3. 保留 node ids、候选来源、historyId 和 rerun attempts。
4. 聚类只作为诊断证据，不自动隔离或创建缺陷。

验收：真实 Allure artifacts 可解析；真实 pytest rerun 生成 candidate；
统一 PR CI 通过。

## 23. Week38 受控 LLM 证据分析执行计划

状态：PASS；Codex CLI 真实只读 provider 完成 10 条历史证据评测，准确率 1.0，
审查门通过。OpenAI Responses 与 Gemini adapter 已实现，但本机 API 运行分别
为 `NOT RUN` 和 `BLOCKED`<br>
日期：2026-12-03 to 2026-12-08<br>
目标：在 Week 37 的确定性 flaky 与失败聚类证据之上增加受控 LLM 解释层，
不改变测试结论，不扩大 Agent 权限。

### P1-A 证据包与严格输出

1. 从 `agent-monitor.json` 生成最多 24 个稳定 evidence ID。
2. 脱敏 token、password、secret、access key 等值并限制文本长度。
3. 使用 Pydantic 严格校验 summary、layer、severity、confidence、citations
   和 proposed actions。
4. 模型输出不得包含 final outcome，不能覆盖确定性结论。

### P1-B Provider 适配

1. 提供 OpenAI Responses strict JSON Schema adapter。
2. 提供 Gemini generateContent adapter，并支持 API 失败降级。
3. 提供显式 Codex CLI adapter：临时空目录、只读 sandbox、stdin prompt。
4. 不在 run record 中序列化 API Key，并脱敏 provider 错误文本。
5. 不自动重试，避免隐藏的重复调用成本。

### P1-C 失败降级与运行记录

1. 缺少 provider 时输出 `BLOCKED`。
2. 网络、格式或 citation 校验失败时输出 `FAILED`。
3. 证据包为空时输出 `INSUFFICIENT_EVIDENCE`，不得调用 provider。
4. 始终保留 `deterministic_status` 和 `final_outcome`。
5. 记录 Token、请求 ID、Prompt hash、延迟、成本和人工审查字段。

### P2-A 批量评测

1. 每个任务绑定一份真实 `agent-monitor.json` 和预期 layer/severity/citations。
2. 校验 final outcome、准确性、required evidence、false pass 和 provider 失败。
3. 汇总 Token、P95 延迟和可选、显式的价格表成本。
4. 人工审查绑定 LF 规范化任务集 hash，并支持过期和逐任务覆盖检查。
5. 默认强制至少 10 条任务，防止单条契约 fixture 被误当成完整模型评测。

验收：provider 缺失时评测必须失败；10 条真实历史 failure 证据通过 Codex CLI
产生 accuracy 1.0、Token、P95 延迟和审查结果。

### P2-B 验收

1. 真实 Codex CLI provider 执行 10 条任务并记录 Token/延迟。
2. 未知 citation、provider 缺失和 provider-required 非零退出均有验证。
3. CI Unit、Ruff、Mypy 和文档索引通过。
4. OpenAI/Gemini API 的 `NOT RUN/BLOCKED` 保持原状态，不覆盖 Codex CLI 证据。

## 24. Week39 API Provider 验证与成本证据执行计划

状态：PASS；Gemini 真实调用因项目 billing 返回 403，保持 BLOCKED；
OpenAI 缺 key/model，保持 NOT RUN；本地 OpenAI-compatible HTTP Provider
使用真实 Qwen 模型完成 11/11 评测<br>
日期：2026-12-09<br>
目标：在不猜测价格、不替换 deterministic outcome 的前提下，验证 API
Provider 的真实可访问性，建立 provider:model 级版本化成本表，并扩充真实
Provider 阻断任务。

### P1-A Provider 真实性验证

1. 只用受控的最小证据调用一次 Gemini，不自动重试。
2. 检查 OpenAI、Gemini key/model 是否存在，不输出 Secret。
3. HTTP 401/403/429、配额、网络阻断记为 `BLOCKED`。
4. Schema、citation 和未知证据引用记为 `FAILED`。
5. 输出 `failure_class`，区分 provider 与 contract。
6. 提供本地 OpenAI-compatible fallback，使用真实 HTTP、严格 JSON Schema 和
   provider/model 选择。

验收：Gemini 真实 403 被记录为 `BLOCKED`，deterministic `FAILED` 不变；
OpenAI 缺配置保持 `NOT RUN`。

### P1-B 版本化成本证据

1. 支持 pricing schema 2，要求 table source、retrieved_at 和 model
   provider/source/effective_date。
2. 只按 `provider:model` 精确匹配，不使用其他 Provider 的价格。
3. 缺少价格时返回 `cost_status=INCOMPLETE`、`total_cost_usd=null` 和
   `unpriced_models`。
4. 不把订阅制 Codex CLI 猜成 API token 价格。

验收：版本化价格、provider mismatch、缺失价格和真实 token/cost 计算均有回归测试。

### P2 Golden Task 扩充

1. 保留 Week 38 的 10 条历史 MySQL、Prometheus、BrowserStack 和 rerun 任务。
2. 新增一条 Week 39 真实 Gemini 403 provider-access 任务。
3. 使用真实只读 Codex CLI provider 运行 11 条任务。
4. 使用 llama.cpp + Qwen 的 OpenAI-compatible HTTP Provider 运行同一任务集。
5. 新任务集没有逐条人工审查时保持 `NOT RUN`，不伪造采纳率。

验收：Codex CLI 与本地 HTTP Provider 均为 11/11、accuracy 1.0、false pass 0，
Token 和 P95 latency 有真实记录。

## 25. P0 静态证据演示控制台执行计划

状态：PASS；本地实现、必需 PR CI 与 GitHub Pages 线上部署均已验证<br>
日期：2026-12-14；线上验收：2026-12-31<br>
目标：给现有质量工程平台增加只读展示层，通过 GitHub Pages 让面试官在浏览器中
直接查看真实测试、CI、性能和 Agent 证据，不新增云端执行后端。

### P0-A 目标、数据协议与设计

1. 更新 `docs/GOALS.md`，明确静态演示控制台的范围、证据规则和验收条件。
2. 在本文件记录执行任务，不创建第三份项目规划文档。
3. 新增 `docs/architecture/demo-console.md`，说明“执行层 -> 证据层 -> 导出器 ->
   前端 -> GitHub Pages”的依赖方向。
4. 定义版本化 `evidence.json` 协议，覆盖项目、测试套件、Golden Tasks、Soak、
   CI run 和限制说明。

### P0-B 证据导出器

1. 新增 `configs/demo-console.yaml`，只配置套件目录、Golden Task 文件、报告入口
   和展示标签，不复制性能数字或通过结论。
2. 新增 `scripts/export_demo_evidence.py`，从仓库实际文件读取测试收集数量、
   Golden Tasks 行数、Week 29 Soak 表格和限制说明。
3. 支持可选 GitHub Actions run JSON；没有 CI 快照时保留明确状态，不伪造 job。
4. 指标、JSONL 或 CI 快照格式不符合预期时抛出明确错误。
5. 导出结果写入被 Git 忽略的前端 `public/data/evidence.json`。

验收：真实仓库快照输出 938 条收集用例、51 条 Golden Tasks 和 Week 29 Soak
关键指标；缺少 Soak 段或损坏 CI JSON 时测试失败。

### P0-C 静态演示控制台

1. 在 `apps/demo-console/` 建立 React + TypeScript + Vite 应用，使用 `lucide-react`
   图标和本地 CSS，不引入远程字体或运行时 API。
2. 实现四个视图：总览、测试与 CI、性能与响应、Agent 与边界。
3. 用 hash 导航或页内状态实现视图切换，确保 GitHub Pages 静态托管刷新不 404。
4. 所有状态以文字和颜色共同表达；每项证据提供仓库或 Actions 链接。
5. 增加组件测试和生产构建，页面在桌面与移动宽度下保持可读且不重叠。

验收：前端测试通过，`npm run build` 生成可部署静态目录；页面能从生成的
`evidence.json` 展示真实测试、CI、性能和限制数据。

### P0-D Pages 部署与文档

1. 新增 `.github/workflows/demo-console-pages.yml`，在 `main` 更新或手动触发时
   导出证据、构建前端并部署 GitHub Pages。
2. 工作流在部署前下载当前提交关联的最新 `Quality Pipeline` run 快照。
3. 更新根 README、文档索引和架构索引，加入本地构建、预览和部署说明。
4. 不提交 `node_modules/`、`dist/`、`evidence.json` 或设备/性能原始 artifact。

验收：工作流 YAML 合法；本地导出、前端测试、生产构建、Python 单元测试、Ruff、
Mypy 和文档索引检查通过。实际 Pages URL 只有在合并到 `main` 并完成部署后才能
标记为线上 `PASS`。

### 本地验收结果

- 证据导出：`suites=7`、`collected=938`、`golden_tasks=51`，并成功绑定
  `Quality Pipeline` Run `49315112278` 的 11 个 job 快照。
- Python 单元测试：`475 passed`。
- 前端测试：3 个组件/交互测试通过。
- 前端生产构建：`tsc --noEmit` 与 `vite build` 通过。
- 静态检查：Ruff 通过；Mypy 检查 266 个源文件无问题；文档索引检查通过。
- 浏览器验收：Playwright 检查桌面四视图和 390x844 移动视图，生产预览无控制台
  错误，导航、状态和数字未出现遮挡。

### 线上验收结果

- PR #27 已合并到 `main`，合并提交：`76eb2ce6eac5504bbbbe6a09f5211c1a6a3525dc`。
- `Quality Pipeline` Run `53052392013` 在该合并提交上完成，11 个 job 全部
  `success`。
- `Demo Console Pages` Run `53054246189` 完成证据导出、前端测试、生产构建和
  GitHub Pages 部署，两个 job 均为 `success`。
- 公开地址 <https://htb123-maker.github.io/quality-engineering-lab/> 返回
  HTTP 200；favicon、JavaScript、CSS 和 `data/evidence.json` 静态资源均返回
  HTTP 200。
- 线上 `evidence.json` 使用 schema 1，标记 `branch=main`、当前合并提交、7 个
  测试套件、938 条收集用例、51 条 Golden Tasks、5 项限制说明，并绑定
  `Quality Pipeline` Run `53052392013` 的 11 个成功 job 快照。

## 26. 开源发布 App 真实业务验收执行计划

状态：PARTIAL；本地 API 35 真实流程与截图采集 PASS，GitHub Actions 和 Pages
发布待提交后执行<br>
日期：2027-01-01<br>
目标：选择一个已经公开发布、允许测试且有复杂业务的开源 App，以固定 Release
APK 执行黑盒业务验收，把版本、APK 摘要、设备、业务检查点、JUnit/Allure 和
截图发布到只读控制台。

### 目标选择

- 目标：Tasks.org Android `15.16.1`，上游 `tasks/tasks`。
- 发布资产：`tasks-fdroid-15.16.1.apk`。
- 许可证：GPL-3.0。
- 固定摘要：
  `9d31779ca6d430c1ef690b4650d1ba3a8b27d4675e81c320a7b74dd214d9f52f`。
- 边界：只执行离线功能验收，不测试账号同步、第三方云服务或生产压测。

### P0 真实业务旅程

1. 离线首次启动并进入真实 `My Tasks` 工作区。
2. 创建带 Tomorrow 到期、优先级、`release` 标签和两条子任务的任务。
3. 验证标签与关键字搜索。
4. 完成一条子任务并验证父任务进度从 2 更新为 1。
5. 终止并重启 App 进程，验证本地持久化。
6. 完成父任务并验证进入 `Completed` 历史。

验收：每个检查点都有真实断言；结果 JSON 状态为 `PASS` 时至少包含 5 个业务
检查点和 5 张截图。

### P1 证据与发布

1. Quality Pipeline 新增 `community-app` 必需 job，下载并校验固定 APK。
2. 在 `google_apis` API 35 模拟器执行 Appium 测试和真实截图采集。
3. 上传 `week31-community-app`、JUnit、Allure、结果 JSON 与 PNG。
4. 趋势要求 `json:collected/community-app-result`，缺失时不得通过。
5. Pages 工作流下载本轮社区 App 工件，验证版本和摘要一致后发布静态截图。
6. 控制台新增“真实 App 验收”视图，展示目标、业务检查点、设备与截图。

验收：Quality Pipeline 的社区 App job 和 Pages 发布 job 均真实成功；公开页面
展示非空真实截图，生成图片不提交到 Git。
