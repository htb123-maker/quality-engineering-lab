# P0 静态证据演示控制台 / Static Evidence Console

## 1. 定位

演示控制台是现有质量工程平台的展示层，不是新的测试平台，也不替代
`packages/qa_core`、`apps/compose`、Appium、Locust 或 Agent 执行。

它解决的是“证据已经存在，但面试官需要读很多代码和报告才能看懂”的问题。
控制台把仓库报告和 GitHub Actions 结果转换成浏览器可读的页面，同时保留每条
结论的来源和限制。

```mermaid
flowchart LR
    EXEC["执行层<br/>pytest / Appium / Locust / Agent Eval"] --> EVID["证据层<br/>reports / docs / Actions artifacts"]
    EVID --> EXP["scripts/export_demo_evidence.py"]
    EXP --> JSON["evidence.json<br/>schema_version = 1"]
    JSON --> UI["apps/demo-console<br/>React + TypeScript + Vite"]
    UI --> PAGES["GitHub Pages<br/>公开只读站点"]
```

依赖方向保持单向：执行层产生证据，证据层被导出器读取，前端只消费
`evidence.json`。前端不直接访问 PostgreSQL、Redis、Appium、Locust 或模型
Provider。

## 2. P0 边界

### 包含

- 公开只读的静态站点，不需要服务器、登录或数据库。
- 四个视图：项目总览、测试与 CI、性能与响应、Agent 与边界。
- 真实证据数字、状态、来源路径和 GitHub 链接。
- 桌面与移动端响应式布局。
- 通过 GitHub Actions 重新生成数据并部署。

### 不包含

- 不提供任意命令、SQL、URL 或文件路径输入。
- 不在浏览器里启动 Appium、Locust、Docker 或模型调用。
- 不使用登录、多租户、计费、表单提交或后台管理。
- 不提交原始测试报告、截图、日志或设备 artifact。
- 不把 `NOT RUN`、`BLOCKED` 或排队状态显示为成功。

后续如果增加“在线安全 Smoke”，应作为独立 P1 后端设计，不改变 P0 静态站点
的只读边界。

## 3. 数据契约

导出器输出 UTF-8 JSON，顶层字段如下：

| 字段 | 含义 |
| --- | --- |
| `schema_version` | 当前为 `1` |
| `generated_at` | 导出时间，UTC ISO 8601 |
| `project` | 项目名、摘要、仓库地址、分支、提交和仓库链接 |
| `suites` | 各测试层的 pytest 收集数量和源码/报告链接 |
| `golden_tasks` | 各 Golden Task 数据集、实际行数和总计 |
| `performance` | Week 29 Soak 关键指标、原始表格行和报告链接 |
| `ci` | 可选的最新 `Quality Pipeline` run 快照和 job 状态 |
| `limitations` | 真实能力边界、状态、说明和来源 |
| `links` | 根 README、架构、面试证据、报告索引和 Actions 入口 |

事实来源规则：

- 测试数量通过 `pytest --collect-only -q --color=no` 从实际测试目录读取。
- Golden Tasks 数量通过读取 `ai/golden_tasks/*.jsonl` 的非空行计算。
- Soak 指标从 `docs/performance/load-model.md` 的 Week 29 表格解析。
- 限制说明只引用已落库报告，不能由前端临时生成。
- CI 快照由部署 workflow 调用 GitHub CLI 获取，导出器只负责校验和转换。
- `configs/demo-console.yaml` 只保存元数据和路径，不保存结果数字。

## 4. 前端视图

### 4.1 总览

- 项目定位与当前提交。
- pytest 收集总数、Golden Tasks 总数、Soak 请求数和 P95/P99 延迟。
- 执行层、证据层、展示层的关系图。
- 最新 CI 摘要和能力边界摘要。

### 4.2 测试与 CI

- 各测试层的收集数量和源码目录。
- 最新 `Quality Pipeline` 的 job 状态、结论和 job 链接。
- 没有 CI 快照时明确显示未绑定状态，不合成 job。

### 4.3 性能与响应

- 600 秒 Soak 的请求数、吞吐、P95/P99、错误率和资源摘要。
- P95/P99 对比和原始表格行。
- Week 25-29 性能报告入口和“隔离环境，不是生产压测”的边界。

### 4.4 Agent 与边界

- Week 32、Week 38、Week 39 三组 Golden Tasks 的实际行数。
- 固定集准确率与通用模型准确率的边界。
- 云设备额度、人工 review、生产容量等 `BLOCKED` / `NOT RUN` 项。

## 5. 交互与视觉

- 使用 hash 导航（`#/overview`、`#/quality`、`#/performance`、`#/agent`），
  静态托管不需要服务端重写规则。
- 状态同时用文字、图标和颜色表达，避免只靠颜色判断。
- 采用工作台式信息布局，不使用营销落地页或大面积装饰性内容。
- 图标使用 `lucide-react`，字体使用系统字体，不请求远程字体。
- 所有外链使用 `target="_blank"` 和 `rel="noreferrer"`。

## 6. 部署

`.github/workflows/demo-console-pages.yml` 在 `main` 更新或手动触发时执行：

1. 安装 Python、uv 和 Node.js。
2. 使用 `uv sync --frozen` 同步 Python 依赖。
3. 获取当前提交关联的最新 `Quality Pipeline` run 快照。
4. 运行证据导出器生成 `apps/demo-console/public/data/evidence.json`。
5. 执行前端测试和生产构建。
6. 上传静态目录并通过 `actions/deploy-pages` 部署。

站点首次部署前需要在 GitHub 仓库设置中启用 Pages，并把 Source 设为
`GitHub Actions`。功能分支只验证构建；合并到 `main` 后才创建线上验收证据。

## 7. 本地验证

```powershell
uv sync --frozen
uv run python scripts/export_demo_evidence.py `
  --output apps\demo-console\public\data\evidence.json
npm --prefix apps/demo-console ci
npm --prefix apps/demo-console test -- --run
npm --prefix apps/demo-console run build
```

本地预览：

```powershell
npm --prefix apps/demo-console run dev
```

导出器单元测试：

```powershell
uv run pytest tests/unit/test_demo_evidence.py -q
```
