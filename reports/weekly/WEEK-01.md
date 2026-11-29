# WEEK-01 - 工程基线与测试执行骨架 / Engineering Baseline

- 计划 / Plan: Week 1，Git、uv、pyproject、pytest、PyCharm 与目录规范
- 日期范围 / Date Range: 2026-09-25 to 2026-09-26
- 分支 / Branch: `main`
- 基线提交 / Base Commit: 无，DAY-01 为根提交
- 历史回填 / Historical Backfill: 2026-11-29，依据 `DAY-01`、`DAY-02`
- Pull Request: 当时尚未配置远端
- 状态 / Status: **通过 / PASS - HISTORICAL BACKFILL**

## 计划目标 / Plan Goal

建立唯一可信的工程起点：项目虚拟环境、依赖锁、测试入口、代码质量工具、
Allure 报告和 PyCharm 运行配置。

English summary: establish a reproducible Python project baseline and the first
unit/smoke/Allure execution path.

## 完成状态 / Completion Status

**通过 / PASS**

- Windows 项目 `.venv` 使用 Python 3.12.14。
- `uv.lock` 可解析，PyCharm 能识别项目解释器和测试依赖。
- Ruff、Mypy、pytest 和 Allure 均完成首次真实验证。
- 当时尚未配置 Git 远端；该限制已在 DAY-04 解决，不影响本周核心验收。

## 来源日报 / Daily Source Mapping

| 周主题 | 来源 | 使用的证据 |
| --- | --- | --- |
| Git/uv/PyCharm 基线 | `reports/daily/DAY-01.md` | 根提交、Python、uv lock、忽略规则、PyCharm SDK |
| 配置、pytest 和 Allure | `reports/daily/DAY-02.md` | Ruff、Mypy、pytest、Allure、PyCharm 包检测 |

本报告按主题整理，不是把一整天机械等同为一周。日报仍是原始事实来源。

## 完成范围 / Scope

- 创建 Git 根提交 `8bf7ef7`。
- 创建 `pyproject.toml`、`.python-version`、`uv.toml`、`.gitignore` 和 `.venv`。
- 创建 `AGENTS.md`、`ai/`、`docs/GOALS.md` 和 `docs/PLAN.md`。
- 建立类型化 `Settings`、共享 `conftest.py`、第一条单元测试和 Smoke 测试。
- 建立 Ruff、Mypy、pytest 和 Allure 的本地执行链。
- 在 `.venv` 中补齐 pip，使 PyCharm 能检测测试依赖。

## 术语解释 / Glossary

| 名词 / Term | 简单解释 | 在本项目中的作用 |
| --- | --- | --- |
| `.venv` | 当前项目专用 Python 环境 | 避免全局 Python 污染 |
| Lock file | 固定依赖精确版本的记录 | 保证本机、IDE 和 CI 一致 |
| Smoke test | 检查最关键链路是否可执行的最小测试 | 快速判断环境是否可用 |
| Allure | 测试结果和证据报告工具 | 保存首次测试执行结果 |

## 通俗解读 / Plain-Language Guide

Week 1 像建房子前确认地基、水电和门禁；还没有业务测试，但已经能确认“房子”
可以按同一套配置建造。

```mermaid
flowchart LR
    V[.venv + uv.lock] --> P[pytest]
    P --> Q[Ruff + Mypy]
    P --> A[Allure]
    I[PyCharm] --> V
```

## 质量检查 / Quality Checks

| 检查项 / Check | 结果 / Status | 执行环境 / Environment | 证据 / Evidence |
| --- | --- | --- | --- |
| Git repository | 通过 / PASS | Windows | root commit `8bf7ef7` |
| Python runtime | 通过 / PASS | Windows `.venv` | CPython 3.12.14 |
| uv lock | 通过 / PASS | Windows | `uv lock --check` |
| Ruff | 通过 / PASS | Windows `.venv` | `All checks passed` |
| Mypy | 通过 / PASS | Windows `.venv` | `Success: no issues found in 9 source files` |
| Unit + smoke | 通过 / PASS | Windows `.venv` | `4 passed in 0.09s` |
| Allure HTML | 通过 / PASS | Windows | `artifacts/allure-report/index.html` |

## 验收方式 / Acceptance Method

```powershell
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pytest tests/unit tests/smoke -q
.\.venv\Scripts\python.exe -m ruff check .
.\.venv\Scripts\python.exe -m mypy packages tests
```

预期结果：

```text
Python 3.12.14
4 passed
All checks passed
Success: no issues found in 9 source files
```

## 未验证项 / Unverified Items

- 当时没有远端仓库，因此 PR 流程未验证；DAY-04 已补齐远端。
- 当时没有 Android/iOS 设备 Session，属于 Week 3 范围。
- pytest、Ruff 和 Mypy 在 DAY-01 尚未安装，DAY-02 才完成验证。

## 风险与限制 / Risks and Limitations

- 系统 Python 是失效的 Windows Store 占位符，必须使用项目 `.venv`。
- PyCharm Python 插件曾记录内部 EDT 异常，但项目解释器和测试运行正常。
- GitHub CLI token 当时无效，无法验证远端工作流。

## 下一步 / Next Plan

进入 SUT 与数据库主题：启动 Docker Compose，验证 API、PostgreSQL、Redis、
Schema/Seed、失败路径和持久化。
