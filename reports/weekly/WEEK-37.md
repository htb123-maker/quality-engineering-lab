# WEEK-37 - Flaky 证据与失败聚类 / Flaky Evidence and Clustering

- 计划 / Plan: Week37，JUnit + Allure + pytest rerun + failure clustering
- 日期 / Date: 2026-11-29 to 2026-12-02
- 分支 / Branch: `study/week-37-flaky-evidence-depth`
- 基线提交 / Base Commit: `9733204`
- 验证提交 / Verified Commit: `c4e56ff`
- 实际完成日期 / Completed: 2026-12-02
- PR: [#26](https://github.com/htb123-maker/quality-engineering-lab/pull/26)
- 状态 / Status: **通过 / PASS - LOCAL AND PR CI VERIFIED**

## 计划目标 / Plan Goal

```text
JUnit per-test outcomes
+ Allure historyId and statusDetails
+ pytest-rerunfailures intermediate reports
-> canonical flaky candidates
-> stable failure-signature clusters
```

本轮仍不调用 LLM。重点是让 flaky 判定拥有可追溯的多源证据。

## 完成范围 / Implemented Scope

### Allure

- 解析 `*-result.json`。
- 使用 `fullName#test` -> canonical `::` node id。
- 保留 `historyId`、status details 和 duration。
- JUnit/Allure 同名 case 合并，任一 FAILED 时合并结果为 FAILED。

### Rerun

- 新增 `qa_core.plugins.rerun_evidence`。
- 只记录中间 `outcome=rerun` report。
- 按 GitHub job 隔离 `reruns/<job>/reruns.jsonl`。
- Quality job artifact 已包含 rerun 证据。

### Clustering

- failure signature 规范化并计算 SHA-256。
- 输出 `CLS-...`、node ids、candidate sources、rerun attempts。
- rerun 可在没有历史点时直接形成 flaky candidate。

## 本地验证 / Local Verification

| Check | Result | Evidence |
| --- | --- | --- |
| Real Allure parsing | PASS | 582 Allure cases |
| JUnit + Allure merge | PASS | 775 canonical cases |
| Merged sources | PASS | `allure`、`junit`、`merged` |
| Real rerun probe | PASS | `1 passed, 1 rerun` |
| Rerun evidence | PASS | 1 JSONL attempt + failure signature |
| Flaky candidate | PASS | 1 candidate，cluster `CLS-...` |
| Full unit regression | PASS | `437 passed` |
| Ruff | PASS | `All checks passed!` |
| Mypy | PASS | no issues in 255 source files |
| Allure final CI cases | PASS | 40 Allure-only + 594 merged |
| Merged history IDs | PASS | 634 history identifiers |
| Flaky final CI | PASS | 820 observed tests，0 candidates |
| Unified PR CI | PASS | Run `46680472572` 全部 required jobs 与 Trend |

## 未验证项 / Unverified Items

- 主测试套件当前没有长期随机 flaky case；真实 rerun 由隔离 probe 验证。
- Allure parsed evidence 目前只用于 case/history 元数据，不读取附件图片。
- failure cluster 是签名聚类，不等于已确认的同一根因。
- 历史 artifact 中仍保留一个真实 BrowserStack quota failure cluster；
  它不是当前 flaky candidate。
- LLM 分析、token、成本和模型延迟仍不适用。

## 下一步 / Next

1. 人工评审 PR #26。
2. 后续再决定是否进入受控 LLM 分析层。
