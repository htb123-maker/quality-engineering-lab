# 质量工程实验室面试证据包 / Interview Evidence Pack

这组材料用于 15 到 25 分钟的项目演示和追问。它不把“计划完成”写成“执行完成”，
也不把静态检查、Mock 或无证据的总结当作平台验收。

## 使用顺序

1. [架构总览](architecture-overview.md)：先解释系统边界和关键调用链。
2. [STAR 故事](star-stories.md)：按问题、约束、行动、结果回答追问。
3. [面试问题库](question-bank.md)：覆盖 API、数据库、移动端、性能、CI 和 Agent。
4. [演示与证据索引](demo-and-evidence.md)：15 分钟现场演示和可追溯链接。

## 一句话定位

这是一个共享测试核心加独立执行面的质量工程平台：API、数据库、缓存、Android、
iOS、性能和 Agent 使用同一套证据语义，但各平台保留自己的运行环境和失败诊断。

```mermaid
flowchart LR
    U["业务契约与测试数据"] --> C["qa_core 共享核心"]
    C --> A["API / PostgreSQL / Redis"]
    C --> M["Android / iOS Appium"]
    C --> P["Locust / Prometheus"]
    C --> D["Allure / JUnit / JSON"]
    D --> CI["GitHub Actions"]
    CI --> T["趋势与人工评审"]
    D --> AI["只读 Agent Eval"]
```

## 可诚实陈述的边界

- 当前 pytest 收集规模为 926 条：单元 463、API 254、集成 52、Android 60、
  iOS 52、E2E 43、Smoke 2。收集数不等于全量执行通过数，具体结果以报告和 CI
  artifact 为准。
- Android 已有 Linux API 35 emulator 实跑；Week 16 还记录了双 AVD 与真机混合
  执行，但不代表所有 Android 机型矩阵通过。
- iOS 必需路径是 macOS 15 + iOS Simulator 实跑；BrowserStack Free Trial 当前
  额度到期，保留为可选 `BLOCKED` 证据。
- iOS WebView context 只暴露 `NATIVE_APP`，仍是 strict `xfail`。
- 上一主版本 iOS runtime 兼容性仍为环境 `BLOCKED`。
- Notification Center 的系统 UI 交互仍为 `NOT RUN`。
- Week 21 没有重构前 duration 基线，因此不能声称 p95 有前后改进。
- Week 32 的 30 条 Golden Tasks 是确定性只读分诊基线，accuracy `1.0` 只代表
  这个固定集合；Week 38/39 在其上增加了受控 LLM 分析和 Provider 适配层。
- Week 39 的本地 OpenAI-compatible Provider 已做真实 HTTP 验证；Gemini 和
  OpenAI 云 Provider 分别保持 `BLOCKED` / `NOT RUN`，不能改写成云 Provider 已通过。
- Week 38/39 新任务集的人工 review 仍为 `NOT RUN`，不能沿用 Week 32 的批准记录。

## 不能说过头的结论

不说“全平台设备矩阵通过”；实际是单一 Android AOSP ATD emulator、macOS
Simulator 和可选云端的组合覆盖。

不说“Agent 替代测试或缺陷闭环”；实际是 Agent 只分类证据，测试执行、门禁、
缺陷创建和关闭仍由确定性流程与人工决定。

不说“性能已经证明生产容量”；实际是隔离测试环境下的 smoke、load、stress、
soak 和容量证据，不是生产压测。
