# 全脚本回归（2026-12-02，改过 9 个脚本后的复跑）

## 为什么
今天改了 9 个脚本（cohort_verify / verify / scorecard / signal / send_health /
source_links_check / date_consistency / feedback / doc_counts）。**改完必须全跑一遍**，
否则“文档说对了、脚本却坏了”会等到 12-13/12-28 才暴露。

## 结果：20 项，19 正常 + 1 预期非零
| 脚本 | 结果 | 说明 |
|---|---|---|
| audit · selftest · conflict_scan · freshness · kpi_preflight | ✅ 0 | 门禁层 |
| doc_counts · date_consistency · verify_coverage | ✅ 0 | 今天新增的三项检查 |
| cohort_verify · cohort_verdict --dry · execution_audit | ✅ 0 | 判定链路 |
| scorecard · power_analysis · geo_cadence | ✅ 0 | 报表/统计 |
| verify（未到期）· apply_cohort（dry）· propose | ✅ 0 | **守卫按预期拒绝，不是通过** |
| feedback list · email_domain_check | ✅ 0 | 新功能 |
| **send_health** | **1（预期）** | 退信率 6.7%/20% 触发红线码，不是崩溃 |

## 顺带修一个会误导人的提示
`send_health` 原来对有回复的报告写「立刻跟进（优先级最高）」。
但 2026-12-02 实测：12 条回复里 **0 条 pending**（36 declined / 3 handed off）——
这条提示会让人去做无用功。

改为：
> 有 N 条回复 → **先跑 outreach_triage 定优先级**
> （注：2026-12-02 实测 12 条回复里 0 条 pending）

## 结论
- 判定链路（12-13 执行 → 12-28 判定）**无回归**
- 三处守卫（未到期 / 窗口不足 / 日期一致性）全部按预期拦截
- 唯一“非零”是设计好的红线码，不是故障
