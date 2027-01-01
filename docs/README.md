# 文档索引 / Documentation Index

> 本页由 `scripts/build_doc_index.py` 自动生成，请勿手工编辑。

共 93 篇设计文档，按主题分组。

## 目标与计划 / Goals and Plan

- [项目目标文档](GOALS.md)
- [项目执行计划](PLAN.md)

## 架构与结构图 / Architecture

- [Agent Evidence Adapters](architecture/agent-evidence-adapters.md)
- [Android Device Matrix and Parallel Evidence](architecture/android-device-matrix.md)
- [Android Screen Framework](architecture/android-screen-framework.md)
- [Android System Interactions](architecture/android-system-interactions.md)
- [Community App Release Acceptance](architecture/community-app-acceptance.md)
- [Comprehensive Acceptance and Agent Evaluations](architecture/comprehensive-acceptance-and-agent-evals.md)
- [Controlled LLM Analysis](architecture/controlled-llm-analysis.md)
- [Week 23 Cross-Layer E2E / 跨层 E2E](architecture/cross-layer-e2e.md)
- [Cross-Platform Mobile Framework v1 / 跨平台移动框架 v1](architecture/cross-platform-framework.md)
- [Defect Closure Metrics](architecture/defect-closure-metrics.md)
- [P0 静态证据演示控制台 / Static Evidence Console](architecture/demo-console.md)
- [Week 24 Fault Recovery / 故障注入与恢复](architecture/fault-recovery.md)
- [Flaky Evidence and Failure Clustering](architecture/flaky-evidence-and-clustering.md)
- [iOS Device Matrix and Parallel Isolation](architecture/ios-device-matrix.md)
- [iOS Screen Framework](architecture/ios-screen-framework.md)
- [iOS Stability, Inventory, and Failure Diagnostics](architecture/ios-stability-and-diagnostics.md)
- [iOS System Interactions](architecture/ios-system-interactions.md)
- [Mobile Driver Call Chain](architecture/mobile-driver-call-chain.md)
- [MySQL Compatibility Topic](architecture/mysql-compatibility.md)
- [性能可观测性与 Trace 关联 / Performance Observability and Trace Correlation](architecture/performance-observability.md)
- [项目结构与技术栈总览](architecture/project-overview.md)
- [Quality Pipeline And Trends](architecture/quality-pipeline-and-trends.md)

## 架构决策 / ADR

- [ADR-0001: 本地 SUT 使用 Docker Compose / Local SUT with Docker Compose](adr/0001-local-sut-with-docker-compose.md)
- [ADR-0002: HTTP 客户端超时与重试边界 / HTTP Client Timeout and Retry Boundaries](adr/0002-http-client-timeout-and-retry.md)
- [ADR-0003: 本地 OAuth2/OIDC 认证与刷新轮换边界](adr/0003-local-oauth2-jwt-and-refresh-rotation.md)
- [ADR-0004: OpenAPI 契约来源与兼容性判定](adr/0004-openapi-contract-source-and-compatibility.md)
- [ADR-0005: 错误分类、幂等与状态机契约](adr/0005-api-error-taxonomy-idempotency-and-state-machine.md)
- [ADR-0006: 测试命名空间与并行数据隔离 / Test Namespaces and Parallel Data Isolation](adr/0006-test-namespace-and-parallel-data-isolation.md)
- [ADR-0007: 事务、隔离级别与锁测试策略](adr/0007-transaction-isolation-and-lock-testing.md)
- [ADR-0008: 缓存旁路、TTL 与最终一致性策略](adr/0008-cache-aside-ttl-and-eventual-consistency.md)
- [ADR-0009: RBAC 能力矩阵、BOLA 与输入加固](adr/0009-rbac-bola-and-input-hardening.md)
- [ADR-0010: 并行连接预算、故障注入与缺陷草稿](adr/0010-parallel-budgets-fault-injection-and-defect-drafts.md)
- [ADR-0011: 独立性能环境与机器可判定 SLO](adr/0011-isolated-performance-environment-and-slo-gates.md)
- [ADR-0012: 性能指标、Trace 与监控栈边界](adr/0012-performance-observability-and-trace-correlation.md)
- [ADR-0013: CI Required Evidence, Optional Cloud, and Bounded Trends](adr/0013-ci-pipeline-required-evidence-and-trends.md)
- [ADR-0014: Comprehensive Acceptance Evidence and Agent Guardrails](adr/0014-comprehensive-acceptance-evidence-and-agent-guardrails.md)
- [ADR-0015: Business-Realistic Evidence and Android Device Matrix](adr/0015-business-realism-and-android-device-evidence.md)
- [ADR-0016: Commerce Vertical Slice for Business Complexity Evidence](adr/0016-commerce-vertical-slice.md)

## 面试与复盘 / Interview and Retrospective

- [架构总览 / Architecture Overview](interview/architecture-overview.md)
- [演示脚本与证据索引 / Demo and Evidence Guide](interview/demo-and-evidence.md)
- [面试问题库 / Interview Question Bank](interview/question-bank.md)
- [STAR 故事 / STAR Stories](interview/star-stories.md)

## 测试策略 / Test Strategy

- [Defect Lifecycle, Fingerprint, and Allure Linking](test-strategy/defect-lifecycle-and-allure.md)

## 排障手册 / Runbooks

- [Agent Evidence Triage Runbook](runbooks/agent-evidence-triage.md)
- [Android Wireless ADB Disconnect and Session Recovery](runbooks/android-adb-transport-recovery.md)
- [Android Appium Multi-Instance and Port Isolation](runbooks/android-appium-multi-instance.md)
- [Android Cross-Host Appium Device Pool](runbooks/android-cross-host-device-pool.md)
- [Android Dark Mode, Font Scale, and Display Density](runbooks/android-dark-mode-font-and-density.md)
- [Android Device Matrix Triage](runbooks/android-device-matrix-triage.md)
- [Android Locator and Wait Triage](runbooks/android-locator-and-wait-triage.md)
- [Android Mobile Performance Collection](runbooks/android-mobile-performance.md)
- [Android OEM Settings, Notifications, and Background Policy](runbooks/android-oem-settings-and-background-policy.md)
- [Android Orientation, Locale, and RTL Verification](runbooks/android-orientation-locale-rtl.md)
- [Android Permissions and Recovery Triage](runbooks/android-permissions-and-recovery-triage.md)
- [Android Process Death and Appium Session Recovery](runbooks/android-process-death-and-session-recovery.md)
- [Android Same-Device Multi-Session Port Isolation](runbooks/android-same-device-multi-session.md)
- [Android Session Debugging](runbooks/android-session-debugging.md)
- [负向、幂等与状态机失败排查 / API Negative, Idempotency, and State Failure Triage](runbooks/api-negative-and-state-failures.md)
- [认证失败排查 / Authentication Failure Triage](runbooks/authentication-failures.md)
- [Authorization and Input Security Triage](runbooks/authorization-and-input-security-triage.md)
- [Community App Release Acceptance Runbook](runbooks/community-app-release-acceptance.md)
- [API 契约失败排查 / API Contract Failure Triage](runbooks/contract-test-failures.md)
- [Controlled LLM Analysis Runbook](runbooks/controlled-llm-analysis.md)
- [Cross-Layer E2E Triage / 跨层 E2E 排障](runbooks/cross-layer-e2e-triage.md)
- [Cross-Platform Scenario Failure Triage / 跨平台场景失败排查](runbooks/cross-platform-failure-triage.md)
- [数据库锁等待与死锁排查 / Database Lock-Wait and Deadlock Triage](runbooks/database-lock-and-deadlock-triage.md)
- [Failed Quality Gate Triage Runbook](runbooks/failed-quality-gate.md)
- [Fault Injection and Defect Draft Triage](runbooks/fault-injection-and-defect-drafts.md)
- [Fault Recovery Triage / 故障恢复排障](runbooks/fault-recovery-triage.md)
- [iOS 真机云验收 / iOS Cloud Device Provider Acceptance](runbooks/ios-cloud-device-provider.md)
- [iOS Cloud Performance And Weak Network](runbooks/ios-cloud-performance-and-weak-network.md)
- [iOS Deep Links, Files, and WebView Triage](runbooks/ios-deep-links-files-webview.md)
- [iOS Locator, Wait, and Keyboard Triage](runbooks/ios-locator-wait-keyboard-triage.md)
- [iOS Parallel WDA and DerivedData Triage](runbooks/ios-parallel-wda-deriveddata-triage.md)
- [iOS Permissions and Notifications Triage](runbooks/ios-permissions-notifications-triage.md)
- [iOS Self-Hosted Physical Device Runner](runbooks/ios-self-hosted-device-runner.md)
- [iOS Stability and Flaky Triage](runbooks/ios-stability-and-flaky-triage.md)
- [iOS WDA Build and Signing Triage](runbooks/ios-wda-signing-triage.md)
- [iOS XCUITest Simulator and Device Environment Runbook](runbooks/ios-xcuitest-simulator.md)
- [Local SUT Docker Compose Runbook](runbooks/local-sut-compose.md)
- [监控栈失败排查 / Monitoring Stack Triage](runbooks/monitoring-stack-triage.md)
- [MySQL Compatibility Runbook](runbooks/mysql-compatibility.md)
- [并行数据隔离失败排查 / Parallel Data-Isolation Failure Triage](runbooks/parallel-data-isolation-failures.md)
- [性能 Smoke 失败排查 / Performance Smoke Triage](runbooks/performance-smoke-triage.md)
- [Redis Cache and Consistency Triage](runbooks/redis-cache-and-consistency-triage.md)
- [Week 1 Environment Recovery](runbooks/week1-environment-recovery.md)
- [Week 31 Quality Pipeline](runbooks/week31-quality-pipeline.md)
- [Yuque Project Hub Runbook](runbooks/yuque-project-hub.md)

## 其他 / Other

- [Stress、Spike、容量与拐点 / Stress, Spike, Capacity, and Breakpoints](performance/capacity-and-breakpoints.md)
- [性能负载模型 / Performance Load Model](performance/load-model.md)
- [Mobile Performance Evidence](performance/mobile-performance.md)
