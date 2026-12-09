# WEEK-28 - Stress、Spike、容量与拐点 / Stress, Spike, Capacity, and Breakpoints

- 计划 / Plan: Week 28，Stress、Spike、容量与 Little's Law
- 计划日期范围 / Planned Date Range: 2026-11-19 to 2026-11-25
- 实际开启日期 / Opened: 2026-11-14，Week 27 完成后提前开启
- 实际完成日期 / Completed: 2026-11-14；扩展复验 2026-12-02
- 当前工作区 / Current Worktree: `D:\Codex projects\Appium 2 study`
- 当前分支 / Current Branch: `study/week-20-ios-device-matrix`
- 基线提交 / Base Commit: `a1c0306`，其上有未提交的 Week 25/26/27 实现
- 状态 / Status: **通过 / PASS - LATENCY KNEE AT 64-96 USERS, NO THROUGHPUT SATURATION THROUGH 96 USERS**
- iOS 依赖 / iOS Dependency: 无 / None

## 前置周核对 / Previous Week Audit

Week 27 已于 2026-11-14 通过，真实执行证据包括：

- Prometheus、Grafana、Tempo、PostgreSQL/Redis exporter 和 cAdvisor 全部启动。
- 四个 Prometheus target 为 `up`。
- PostgreSQL 和 Redis 指标都能查询到真实 series。
- Baseline `week26-baseline-run-01` 和 Load `week26-load-run-01` 都能在
  Prometheus 时间窗口内查询到样本。
- Grafana Dashboard 已 provisioning。
- Tempo 能按精确 Trace ID 返回请求 Trace。

详细证据：`reports/weekly/WEEK-27.md`。

## 本周目标 / Weekly Goal

Week 28 从“预期负载下未观察到瓶颈”推进到容量探索：

```text
Stress 阶梯增加负载
+ Spike 短时突增与恢复
+ Prometheus 请求/资源时间线
+ Tempo 慢请求 Trace
+ Little's Law 校核
-> 容量与拐点候选
```

本周核心交付：

1. 版本化 Stress 和 Spike profile。
2. test-only 独立数据池与认证读取旅程。
3. 两种负载形状的真实执行结果和失败/过载证据。
4. 按阶段对齐 RPS、p50/p95/p99、错误率和资源指标。
5. 容量和拐点报告，区分事实、候选和未验证项。
6. Little's Law 校核和下一轮实验建议。

## 完成状态 / Completion Status

### 已完成 / Completed

- 定义 `configs/performance-stress.yaml`。
- 定义 `configs/performance-spike.yaml`。
- Stress 使用 4 / 8 / 12 / 16 / 24 users 五个阶段。
- Spike 使用 4 -> 32 -> 4 users 的突增与恢复形状。
- 两份 profile 使用相同独立 workspace、48 个账号的池和认证方式，覆盖 Spike
  阶段 32 个虚拟用户，避免多个用户共享同一刷新 token。
- 创建并验证 test-only 数据池：1 workspace、48 users、100 items。
- Stress 和 Spike 均已真实执行，SLO 全部通过。
- 两个 run ID 均能在 Prometheus 30 分钟窗口和 Grafana 时间线中关联。
- Tempo 精确 Trace 查询通过。
- 新增按阶段对齐 Locust、Prometheus 和 Docker 资源的容量分析器。
- 输出结构化 `capacity-analysis.json`。
- 修复 keep-alive 空闲连接被错误计为 in-progress，以及 `/metrics` 自观测抬高
  并发 Gauge 的问题。
- 新增容量与拐点方法文档。
- 新增 profile 契约测试。
- 2026-12-02 增加版本化的 64/96 用户 Breakpoint Stress profile。
- 96 用户档真实复验达到约 `172.58 req/s`，但客户端 p95 升至 1000 ms、
  p99 升至 2100 ms；API CPU 中位数升至 123.02%。
- 首次 96 用户尝试出现 2 次登录连接失败并以非零码退出，失败工件已保留；
  干净复跑在 0 错误下通过聚合 guardrail。
- 修复性能运行器会覆盖既有证据目录的问题；现在重复使用目录会直接失败。
- 运行中的 Locust 失败会立即写入 `status=RUNNING` manifest，并在失败后更新为
  `status=FAILED`、退出码和错误尾部。
- 容量分析器新增 `latency_knee_stages` 和 `resource_pressure_stages`，明确区分
  “延迟/资源膝点”与“吞吐饱和”。
- 创建本周正式周报并更新计划索引。

### 结论边界 / Conclusion Boundary

- 96 个持续用户内仍未观察到吞吐平台；Prometheus 在最高档达到约
  `172.58 req/s`，因此不能把 64 或 96 用户写成吞吐饱和点。
- 64 用户开始出现延迟/资源膝点：API CPU 中位数 91.83%，Locust p95 中位数
  74 ms、p99 290 ms。
- 96 用户膝点显著增强：API CPU 中位数 123.02%，Locust p95 中位数 1000 ms、
  p99 2100 ms。建议把 64 用户附近作为当前单机环境的运行 guardrail，
  96 用户只作为已验证的短时吞吐下界。
- 没有第二台独立压力机，因此不能排除 Locust/Docker Desktop 先饱和。
- 本轮只执行一次 measured Stress 和一次 measured Spike，长期稳定性留给 Week 29。

## Profile 设计 / Profile Design

| Profile | 阶段 | 目的 | 阈值 |
| --- | --- | --- | --- |
| `week28-stress` | 4 / 8 / 12 / 16 / 24 users，每阶段 20s | 观察吞吐饱和和延迟/错误恶化 | p95 <= 2000ms；error <= 10%；至少 1000 requests；RPS >= 8 |
| `week28-spike` | 4 users 20s -> 32 users 10s -> 4 users 20s | 观察突增吸收和恢复 | p95 <= 2000ms；error <= 10%；至少 400 requests；RPS >= 5 |
| `week28-stress-breakpoint-64` | 4 -> 96 users 的 8 档前缀，最高 64 users | 验证资源压力与延迟膝点 | 与 Stress 相同 guardrail |
| `week28-stress-breakpoint-96` | 4 / ... / 64 / 96 users，每阶段 20s | 验证 64 用户后是否出现硬饱和 | 与 Stress 相同 guardrail |

阈值是当前隔离环境的实验 guardrail，不是生产 SLO。Stress 运行若越过阈值，
必须保留 `FAILED` 证据，不能为了让流程通过而临时放宽。

## 实测结果 / Observed Results

### Stress 分阶段结果

| Users | Prom RPS | Locust RPS 均值 / 峰值 | Locust p95 中位 / 峰值 ms | Prom p95 ms | Prom p99 ms | Error |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 4 | 6.37 | 8.00 / 11.3 | 22 / 24 | 9.77 | 18.66 | 0% |
| 8 | 13.10 | 16.49 / 21.9 | 18 / 26 | 12.50 | 32.13 | 0% |
| 12 | 23.78 | 28.11 / 34.8 | 17.5 / 19 | 14.15 | 28.33 | 0% |
| 16 | 35.12 | 38.95 / 45.9 | 19 / 24 | 16.32 | 25.03 | 0% |
| 24 | 47.43 | 54.28 / 67.1 | 24 / 36 | 19.07 | 38.15 | 0% |

| Users | API CPU | PostgreSQL CPU | Redis CPU | API memory max |
| ---: | ---: | ---: | ---: | ---: |
| 4 | 12.61% | 2.64% | 1.98% | 61.9 MB |
| 8 | 14.45% | 3.47% | 2.16% | 62.0 MB |
| 12 | 18.82% | 4.92% | 2.33% | 62.7 MB |
| 16 | 23.90% | 6.72% | 2.52% | 63.4 MB |
| 24 | 28.86% | 8.26% | 2.73% | 65.9 MB |

Stress 总量：3584 requests、35.55 req/s 全阶段平均、p95 22 ms、p99 37 ms、
0 failures、SLO `PASS`。

### Spike 分阶段结果

| Stage | Users | Prom RPS | Locust RPS 均值 / 峰值 | Locust p95 中位 / 峰值 ms | Prom p95 ms | Prom p99 ms | Error |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| before | 4 | 12.17 | 8.61 / 11.4 | 17 / 23 | 13.07 | 22.20 | 0% |
| spike | 32 | 13.88 | 20.41 / 45.6 | 109.5 / 180 | 30.23 | 113.71 | 0% |
| recovery | 4 | 44.37 | 56.06 / 86.7 | 23 / 37 | 26.55 | 146.01 | 0% |

Spike 峰值阶段 API CPU 15.34%、PostgreSQL CPU 3.02%、Redis CPU 2.08%，
API memory max 66.6 MB。Recovery 阶段的 RPS 高于 before，主要反映积压请求
排空和 30 秒 rate window，不是新的稳定容量档位。

Spike 总量：1553 requests、30.73 req/s 全阶段平均、p95 25 ms、p99 180 ms、
0 failures、SLO `PASS`。分阶段 p99 峰值曾达到 1.3 秒，但整体错误率为 0，
且下一阶段恢复到 p95 26.55 ms。

### 2026-12-02 扩压复验

| Users | Prom RPS | Locust p95 中位 ms | Locust p99 峰值 ms | Prom p95 ms | Prom p99 ms | API CPU 中位 | PostgreSQL CPU 中位 | Error |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 48 | 94.47 | 45 | 170 | 29.32 | 75.93 | 65.50% | 20.06% | 0% |
| 64 | 132.95 | 74 | 290 | 45.25 | 115.48 | 91.83% | 33.12% | 0% |
| 96 | 172.58 | 1000 | 2100 | 79.89 | 193.61 | 123.02% | 37.30% | 0% |

最高档聚合结果：15,335 requests、84.67 req/s 全阶段平均、p95 97 ms、
p99 1100 ms、0 failures，聚合 guardrail `PASS`。聚合 p95 掩盖了最高档的
1000 ms 客户端中位 p95，因此拐点判断必须继续使用分阶段数据。

首次 96 用户尝试在启动阶段出现 2 次 `POST login` 连接失败，Locust 返回
非零退出码；SLO 聚合行仍为 PASS，但脚本正确以失败结束。该失败工件保留在
`stress-breakpoint-96-overwrite-failed/`，用于复盘当时尚未修复的目录覆盖行为。

### 拐点结论

- 用户数从 64 增至 96（+50%）时，Prometheus RPS 从 132.95 增至 172.58
  （+29.8%），仍没有出现“用户继续增加但吞吐停止”的硬饱和形态。
- 64 用户开始同时出现 API CPU >= 90% 和 p95 显著增长，分析器标记为
  `latency_knee_stages = [64, 96]`。
- 96 用户虽然错误率为 0，但 Locust p95 中位数达到 1000 ms、p99 峰值
  2100 ms，已经不适合作为稳定运行档位。
- 因此结论拆成两个边界：
  - `saturation_observed = false`，96 用户内没有吞吐平台。
  - `latency_knee_observed = true`，64 用户开始出现资源/延迟膝点。
  - 96 用户是当前已验证的吞吐下界，64 用户是建议的日常运行 guardrail。

### Little's Law 校核

最高 Stress 档位：

```text
expected request concurrency
= 47.43 req/s x 6.49 ms
= 0.308

observed in-progress Gauge mean = 0.818
```

所有阶段的期望请求并发都小于 1，说明 Latency 为 5 到 10 ms 时，主要时间花在
Locust think time，而不是服务端排队。Gauge 使用 5 秒 scrape，无法精确测量
亚秒级瞬时并发，因此只能判断两者处于同一“单请求以下并发”量级，不能宣布
精确等式通过。修复前 Gauge 会保留空闲 keep-alive 连接和 `/metrics` 自观测，
修复后空闲值为 `0.0`，修复前后的数据没有混用。

96 用户最高档的扩压结果：

```text
expected request concurrency
= 172.58 req/s x 22.83 ms
= 3.94

observed in-progress Gauge mean = 8.55
relative error = 1.17
```

该差异说明请求开始排队，Locust p95 同时升到 1000 ms，与资源/延迟膝点一致。
但由于 5 秒 scrape、rate window 和 Gauge 聚合口径，仍不能把 8.55 当作精确
瞬时并发。

## 术语解释 / Glossary

| 名词 / Term | 简单解释 / Plain Meaning | 作用 / Purpose | 在本项目中的位置 / Position |
| --- | --- | --- | --- |
| Stress | 逐档增加负载，直到系统明显恶化 | 找退化区和拐点候选 | `performance-stress.yaml` |
| Spike | 短时间内突然增加负载，再回落 | 验证突增吸收和恢复 | `performance-spike.yaml` |
| Capacity | 在给定环境、版本和 SLO 下可承受的业务量 | 后续容量建议 | Week 28 报告 |
| Breakpoint | 资源或延迟开始非线性恶化的负载点 | 说明拐点候选 | Prometheus 时间线 |
| Little's Law | 并发 = 到达率 × 平均停留时间 | 校核负载、吞吐和延迟是否一致 | `docs/performance/capacity-and-breakpoints.md` |
| Guardrail | 实验期间不能越过的安全边界 | 防止 silently 接受严重退化 | profile thresholds |
| Coordinated Omission | 慢请求期间少发请求，导致延迟被低估 | 提醒不能只看平均 RPS | Stress 分析 |

## 通俗解读 / Plain-Language Guide

Stress 像逐级给电梯增加重量，观察哪一层开始变慢或报警；Spike 像突然涌进
一群人，观察电梯是否能承受，以及人群离开后是否恢复正常。

```mermaid
flowchart LR
    P["Stress / Spike profile"] --> L["Locust"]
    L --> A["Performance API"]
    A --> PGM["Prometheus"]
    A --> T["Tempo"]
    PGM --> G["Grafana timeline"]
    T --> G
    G --> B["Breakpoint candidates"]
    B --> R["Capacity report<br/>facts + limits"]
```

**一句话理解：** 先逐级加压和突然加压，再用同一时间轴解释系统在哪里开始
变慢、为什么可能变慢。

## 计划位置 / Plan Position

```mermaid
flowchart LR
    W26["Week 26<br/>Baseline / Load<br/>PARTIAL"] --> W27["Week 27<br/>Observability<br/>PASS"]
    W27 --> W28["Week 28<br/>Stress / Spike<br/>PASS"]
    W28 --> W29["Week 29<br/>Soak / Failover"]
    class W28 complete
    classDef complete fill:#1f8f5f,color:#fff,stroke:#12613f,stroke-width:2px
```

Week 27 提供可查询的时间序列和 Trace。Week 28 使用它们寻找拐点，Week 29 再
验证长时间运行、慢查询、锁、连接池、WAL、缓存淘汰和恢复。

## 验收方式 / Acceptance Method

### 前置条件 / Preconditions

- Docker Desktop Linux engine 正在运行。
- 性能 Compose project 为 `quality-engineering-lab-performance`。
- monitoring profile 正常运行。
- 使用项目 `.venv` 和 Python 3.12。
- 不连接生产系统，不运行公共环境压测。

### 数据池 / Data Pool

```powershell
.\scripts\prepare_performance_data.ps1 `
  -RunId week28-capacity `
  -WorkspaceSlug qa-perf-week28-capacity `
  -ItemCount 100 `
  -AccountCount 48
```

扩压复验使用独立 workspace 和 96 个账号：

```powershell
.\scripts\prepare_performance_data.ps1 `
  -RunId week28-breakpoint `
  -WorkspaceSlug qa-perf-week28-breakpoint `
  -ItemCount 100 `
  -AccountCount 96
```

### Stress

```powershell
.\scripts\run_performance_profile.ps1 `
  -Profile configs\performance-stress.yaml `
  -Label stress `
  -OutputDir artifacts\performance\week28\week28-capacity `
  -DataFile artifacts\performance\week26\data\week28-capacity\runtime.json `
  -WarmupSeconds 10 `
  -MeasuredRuns 1
```

### Spike

```powershell
.\scripts\run_performance_profile.ps1 `
  -Profile configs\performance-spike.yaml `
  -Label spike `
  -OutputDir artifacts\performance\week28\week28-capacity `
  -DataFile artifacts\performance\week26\data\week28-capacity\runtime.json `
  -WarmupSeconds 10 `
  -MeasuredRuns 1
```

### 观测关联 / Observability Correlation

```powershell
.\scripts\verify_observability.ps1 `
  -WaitSeconds 90 `
  -WindowMinutes 30 `
  -RunId week28-stress-run-01,week28-spike-run-01
```

### 分阶段容量分析 / Stage Analysis

```powershell
.\scripts\analyze_capacity_results.ps1 `
  -StressProfile configs\performance-stress.yaml `
  -StressRun artifacts\performance\week28\week28-capacity\stress\run-01 `
  -SpikeProfile configs\performance-spike.yaml `
  -SpikeRun artifacts\performance\week28\week28-capacity\spike\run-01
```

### 64/96 用户扩压 / Breakpoint Stress

```powershell
.\scripts\run_performance_profile.ps1 `
  -Profile configs\performance-stress-breakpoint-64.yaml `
  -Label stress-breakpoint-64 `
  -OutputDir artifacts\performance\week28\week28-breakpoint-clean `
  -DataFile artifacts\performance\week26\data\week28-breakpoint\runtime.json `
  -WarmupSeconds 10 `
  -MeasuredRuns 1

.\scripts\run_performance_profile.ps1 `
  -Profile configs\performance-stress-breakpoint-96.yaml `
  -Label stress-breakpoint-96 `
  -OutputDir artifacts\performance\week28\week28-breakpoint-clean `
  -DataFile artifacts\performance\week26\data\week28-breakpoint\runtime.json `
  -WarmupSeconds 10 `
  -MeasuredRuns 1
```

每个输出目录和 run 目录现在都是一次性证据目录。重复运行必须使用新的
`-OutputDir`，否则运行器会拒绝覆盖。

```powershell
.\scripts\verify_observability.ps1 `
  -WaitSeconds 30 `
  -WindowMinutes 30 `
  -RunId week28-stress-breakpoint-96-run-01 `
  -Output artifacts\performance\week28\week28-breakpoint-clean\observability.json

.\scripts\analyze_capacity_results.ps1 `
  -StressProfile configs\performance-stress-breakpoint-96.yaml `
  -StressRun artifacts\performance\week28\week28-breakpoint-clean\stress-breakpoint-96\run-01 `
  -SpikeProfile configs\performance-spike.yaml `
  -SpikeRun artifacts\performance\week28\week28-capacity\spike\run-01 `
  -Output artifacts\performance\week28\week28-breakpoint-clean\capacity-analysis-v2.json
```

### 实际结果 / Actual Results

```text
Stress run: PASS, 3584 requests, p95 22 ms, 0 failures
Spike run: PASS, 1553 requests, p95 25 ms, 0 failures
Prometheus run IDs: both PASS in a 30-minute window
Grafana: dashboard provisioned and health PASS
Tempo: exact trace retrieval PASS
Capacity analysis: latency knee at 64 and 96 users; no saturation through 96
Recovery: PASS after the 32-user spike
Breakpoint Stress 96 clean run: PASS, 15335 requests, p95 97 ms, p99 1100 ms,
  0 failures, 172.58 Prometheus req/s at the highest stage
Latency knee: stage 64 and 96; API CPU medians 91.83% and 123.02%
Throughput saturation: not observed through 96 sustained users
First 96-user attempt: FAILED on 2 login connection attempts, evidence preserved
```

### 证据路径 / Evidence

- Stress profile: `configs/performance-stress.yaml`
- Spike profile: `configs/performance-spike.yaml`
- Locust journeys: `performance/locustfiles/api_journeys.py`
- Capacity method: `docs/performance/capacity-and-breakpoints.md`
- Stage analyzer: `scripts/analyze_capacity_results.py`
- Capacity analysis: `artifacts/performance/week28/week28-capacity/capacity-analysis.json`
- Runtime root: `artifacts/performance/week28/week28-capacity/`（Git 忽略）
- Prometheus/Tempo acceptance: `artifacts/performance/week27/observability.json`
- Stress run: `artifacts/performance/week28/week28-capacity/stress/run-01/`
- Spike run: `artifacts/performance/week28/week28-capacity/spike/run-01/`
- Preserved failed/metadata attempts: `artifacts/performance/week28/week28-capacity/*-invalid-*`,
  `*-pre-in-progress-fix/`
- Breakpoint profiles: `configs/performance-stress-breakpoint-64.yaml`,
  `configs/performance-stress-breakpoint-96.yaml`
- Clean 96-user run:
  `artifacts/performance/week28/week28-breakpoint-clean/stress-breakpoint-96/run-01/`
- Clean 96-user manifest:
  `artifacts/performance/week28/week28-breakpoint-clean/stress-breakpoint-96/run-01/manifest.json`
- Breakpoint capacity analysis:
  `artifacts/performance/week28/week28-breakpoint-clean/capacity-analysis-v2.json`
- Breakpoint observability:
  `artifacts/performance/week28/week28-breakpoint-clean/observability.json`
- Preserved first 96-user failure:
  `artifacts/performance/week28/week28-breakpoint/stress-breakpoint-96-overwrite-failed/`

### 未验证项 / Unverified Items

- 单机压力机是否先于 SUT 饱和。
- 数据库锁、连接池、WAL 和 Redis 淘汰深挖。
- 跨主机压力机和生产容量。
- 96 用户以上持续 Stress 的精确吞吐饱和点。
- Week 29 的 Soak 与 Failover。
- 当前 Docker Desktop 的 Prometheus cAdvisor 只暴露根 cgroup series；
  本轮 per-container CPU 使用 Docker `resources.csv`，没有混用 Prometheus
  的零值。

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 执行环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Week 27 completion audit | 通过 / PASS | Windows + Docker | Monitoring and run-ID timeline verified |
| Week 28 focused contracts | 通过 / PASS | Windows | `20 passed` |
| Full unit regression | 通过 / PASS | Windows | `342 passed in 8.70s` |
| Ruff | 通过 / PASS | Windows | `All checks passed!` |
| Changed-script Mypy | 通过 / PASS | Windows | `Success: no issues found in 2 source files` |
| Windows virtual environment | 通过 / PASS | Windows | `.venv\Scripts\python.exe`, Python 3.12.13 |
| Data pool | 通过 / PASS | PostgreSQL + Redis | 1 workspace, 48 users, 100 items |
| Breakpoint data pool | 通过 / PASS | PostgreSQL + Redis | 1 workspace, 96 users, 100 items |
| Stress real execution | 通过 / PASS | Windows + Compose | 3584 requests, p95 22 ms, 0 failures |
| Spike real execution | 通过 / PASS | Windows + Compose | 1553 requests, p95 25 ms, 0 failures |
| Observability integration | 通过 / PASS | Windows + Compose | `2 passed in 0.20s` |
| Prometheus run-ID correlation | 通过 / PASS | Prometheus | Stress 22 samples / Spike 23 samples |
| In-progress Gauge regression | 通过 / PASS | Windows + Compose | Idle value `0.0` after fix |
| Tempo exact trace retrieval | 通过 / PASS | Tempo | `trace_id=84ab04778857170aacfed40d6229a295` |
| Capacity analysis | 通过 / PASS | Windows + Prometheus | `capacity-analysis.json` |
| Breakpoint conclusion | 通过 / PASS（膝点已观察到） | Windows + Compose | Knee at 64/96; no saturation through 96 |
| Versioned breakpoint profiles | 通过 / PASS | Windows | 64/96-user profile contracts |
| Evidence immutability regression | 通过 / PASS | Windows | Repeated run directory rejected |
| Failed-run manifest regression | 通过 / PASS | Windows | FAILED status, exit code, and log tail |
| 96-user real Stress, clean run | 通过 / PASS | Windows + Compose | 15335 requests, p95 97 ms, 0 failures |
| 96-user first attempt | 失败 / FAILED | Windows + Compose | 2 login connection attempts; artifacts preserved |
| Latency knee analysis | 通过 / PASS | Windows + Docker resources | Knee at 64/96 users; no throughput plateau |
| 96-user observability | 通过 / PASS | Prometheus + Grafana + Tempo | Run ID 13 samples; trace retrieved |
| Data pool cleanup | 通过 / PASS | PostgreSQL + Redis | workspaces/users/items = 0, runtime removed |
| Performance environment shutdown | 通过 / PASS | Docker Compose | All performance and monitoring containers removed |

## 变更文件 / Files Changed

- `apps/compose/api/app.py`（in-progress Gauge 修正）
- `configs/performance-stress.yaml`
- `configs/performance-spike.yaml`
- `configs/performance-stress-breakpoint-64.yaml`
- `configs/performance-stress-breakpoint-96.yaml`
- `scripts/analyze_capacity_results.py`
- `scripts/analyze_capacity_results.ps1`
- `scripts/run_performance_profile.py`（证据目录不可覆盖、失败 manifest）
- `tests/unit/test_week28_capacity.py`
- `tests/unit/test_week27_observability.py`
- `tests/unit/test_week26_performance.py`
- `docs/performance/capacity-and-breakpoints.md`
- `docs/performance/load-model.md`
- `docs/PLAN.md`
- `reports/weekly/WEEK-28.md`
- `reports/README.md`（由索引脚本刷新）

## 风险与限制 / Risks and Limitations

- 当前 SUT、数据库、缓存、监控和 Locust 共用一台 Windows 主机，可能先压到
  压测机或 Docker Desktop 资源边界。
- Windows gevent pure-Python fallback 会降低 Locust 生成能力，因此本轮结果
  只能描述当前环境，不能直接外推生产容量。
- Prometheus 5 秒 scrape 对 sub-request concurrency 的分辨率不足；Little's Law
  只能做量级校核，不能证明精确瞬时并发。
- 96 用户以上没有继续加压，因此“无吞吐饱和”只适用于已经执行的负载范围。
- 96 用户最高档的 Locust p95 中位数达到 1000 ms；虽然聚合 guardrail 通过，
  不能把它作为稳定容量建议。
- 第一轮 96 用户尝试在目录覆盖保护修复前执行，manifest 与结果文件存在时序
  混杂；该目录只用于复盘证据覆盖问题，正式结论引用干净复跑。
- 当前 Prometheus cAdvisor 只返回根 cgroup 的 CPU series，分容器资源结论使用
  Docker `resources.csv`，不是 Prometheus 分容器时间线。
- 当前 Windows 工作区 `.pytest_cache` 不可写，pytest 会输出缓存警告；测试结果
  不受影响，验证使用 workspace-local `--basetemp`。
- 单次 Stress/Spike 不足以证明长期稳定性；Week 29 才覆盖 Soak。
- 阈值越界可能是预期发现，不能为了得到绿色结果修改阈值或隐藏失败。
- Grafana Dashboard 是查询界面，容量结论仍必须引用原始 Prometheus 时间线、
  Locust 结果和 Trace。

## 下一步 / Next Plan

Week 28 完成门已闭合，下一计划为 Week 29：

1. 定义 Soak profile，覆盖更长时间和稳定数据池。
2. 观察内存、连接、队列、Redis key 和 p95/p99 是否随时间退化。
3. 执行数据库慢查询、锁等待、连接池和 WAL 专题。
4. 执行 Redis 淘汰、缓存命中和服务故障恢复专题。
5. 保留恢复时间、错误窗口、数据一致性和未验证项。
