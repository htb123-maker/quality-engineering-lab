# WEEK-02 - 本地 SUT、PostgreSQL 与 Redis / Local SUT and Data Services

- 计划 / Plan: Week 2，Docker SUT、PostgreSQL、Redis、健康检查和 Secrets
- 日期范围 / Date Range: 2026-09-30 to 2026-10-03（按主题回填）
- 分支 / Branch: `main`
- 基线提交 / Base Commit: `4f5f297`
- 关键收口提交 / Closure Commit: `f165884`、`ff47a07`
- 历史回填 / Historical Backfill: 2026-11-29，依据 `DAY-05`、`DAY-07`
- Pull Request: 历史远端流程见后续 PR #1–#6
- 状态 / Status: **通过 / PASS - HISTORICAL BACKFILL WITH RECORDED LIMITS**

## 计划目标 / Plan Goal

提供可重复启动的本地被测系统：API、PostgreSQL 16、Redis 7、健康检查、
Schema/Seed、只读验证和失败检测。

English summary: provide a reproducible Compose SUT with real database, cache,
health, failure, persistence, and CI evidence.

## 完成状态 / Completion Status

**通过 / PASS**

- Windows + Docker Desktop 4.93.0 + WSL2 真实验证。
- API、PostgreSQL、Redis 三个服务均为 `healthy`。
- PostgreSQL schema/seed 计数为 `2/3/4`，Redis `PONG`。
- 停止/重启后 volume 数据保持。
- 停止服务后的失败检查返回非零退出码。
- Ubuntu SUT Integration Run `37130251742` 完成集成测试和 API smoke。

## 来源日报 / Daily Source Mapping

| 周主题 | 来源 | 使用的证据 |
| --- | --- | --- |
| Compose、API、数据库和缓存 | `reports/daily/DAY-05.md` | 健康、Schema/Seed、失败、重启和集成测试 |
| 同基线 CI 与收口 | `reports/daily/DAY-07.md` | Quality Gates、SUT Integration、最终提交 |

DAY-05 记录的历史 Redis 宿主端口是 `16379`；后续配置可能变化，本报告不篡改
当时的验证事实。

## 完成范围 / Scope

- 建立 `apps/compose/compose.yaml`、SUT API 和 PostgreSQL/Redis 服务。
- 建立 Schema、Seed 和只读汇总视图。
- 建立 `start_sut.ps1`、`stop_sut.ps1`、`check_sut.py` 和数据库验证脚本。
- 建立 Docker Compose 集成测试和 Ubuntu CI。
- 完成正向、失败、停止/重启和 volume 持久化验证。
- Day 5/Day 6 改动在 Day 7 合并收口为 `f165884`。

## 术语解释 / Glossary

| 名词 / Term | 简单解释 | 在本项目中的作用 |
| --- | --- | --- |
| SUT | System Under Test，被测系统 | API 和依赖服务的统一测试目标 |
| Docker Compose | 用 YAML 启动多个关联容器 | 一条命令启动 API/PostgreSQL/Redis |
| Volume | 容器删除后仍保留的数据区域 | 验证重启后的 Schema 和 Seed |
| Seed | 初始化数据 | 提供可预测的测试查询结果 |

## 通俗解读 / Plain-Language Guide

Week 2 像把厨房、冰箱和储物柜一起搭好：API 是出餐口，PostgreSQL 是账本，
Redis 是临时便签，三者必须同时健康才算环境可用。

```mermaid
flowchart LR
    API[API] --> PG[PostgreSQL]
    API --> R[Redis]
    C[Compose] --> API
    C --> PG
    C --> R
```

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 执行环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Compose health | 通过 / PASS | Windows + Docker | API/PostgreSQL/Redis healthy |
| PostgreSQL schema/seed | 通过 / PASS | PostgreSQL 16 | `2/3/4` |
| Redis | 通过 / PASS | Redis 7 | `PONG` |
| Unit + smoke + integration | 通过 / PASS | Windows | `10 passed in 0.51s` |
| Failure validation | 通过 / PASS | Windows | `SUT ready: False`, exit 1 |
| Persistence | 通过 / PASS | Windows + Docker | stop/start 后 `2/3/4` |
| Linux integration CI | 通过 / PASS | Ubuntu Runner | Run `37130251742`，`4 passed` |

## 验收方式 / Acceptance Method

```powershell
.\scripts\start_sut.ps1
uv run --no-sync python scripts/check_sut.py --json
.\scripts\verify_sut_database.ps1
uv run --no-sync pytest tests/integration -q
```

关键预期：

```text
SUT ready: True
Day 5 database verification: PASS
4 passed
```

## 未验证项 / Unverified Items

- 本周只验证本地测试环境，不连接生产数据库。
- Compose 默认凭据只能用于本地一次性测试环境。
- 动态多主机数据库池、生产容量和高级故障不在本周范围。

## 风险与限制 / Risks and Limitations

- Docker Desktop Linux engine 空闲后曾关闭，后续通过启动脚本自动恢复。
- 修改 init SQL 后，已有 volume 不会自动重放脚本，需要显式重建。
- 当时本机代理阻断 Docker registry，后来使用可访问镜像并重标记本地标签。
- Smart App Control 曾在 DAY-07 拦截部分 Python 二进制扩展；后续复核已恢复，
  且 Linux CI 仍独立承担集成测试证据。

## 下一步 / Next Plan

进入双平台最小移动自动化：Android AVD/Appium session、iOS macOS Runner/WDA
session、三类 smoke 与 CI 骨架。
