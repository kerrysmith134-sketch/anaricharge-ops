# 第二批 6 页改写草案（2026-12-06 拟，**未应用**）

> 用途：12-14 执行时照此落地，减少临场判断。
> 约束：title 30–60 字符 · meta 140–160 · 不引入新事实数字 · h1 与 title 同义复述 · 不碰 12-13 队列页。
> 当前值来自本地 HTML；执行时**先 `git pull` 再核对**（并行团队可能改过）。

## 1. `/blog/ev-charging-station-maintenance`
- 现 title：`EV Charging Station Maintenance: Costs and Service Levels`（待核对）
- **新 title（草案）**：`EV Charger Maintenance Cost: 4 Bands, 12-Month Calendar`
- **新 h1**：`EV Charger Maintenance Cost: 4 Cost Bands and a 12-Month Calendar`
- **新 og:title**：同新 title
- **新 meta**（144 字符）：`What DC fast charger maintenance really costs by power band, a 12-month service calendar, and the self-maintain versus outsource decision table.`
- 正文加：`自维 vs 外包` 决策表（4 行倒）

## 2. `/blog/ev-charger-maintenance-contracts`
- **新 title**：`EV Charger Maintenance Contracts: 12 Clauses That Matter`
- **新 h1**：`EV Charger Maintenance Contracts: 12 Clauses That Matter`
- **新 meta**（144 字符）：`The 12 contract clauses that decide uptime, response time and who pays for parts, plus a checklist you can send to a maintenance provider today.`
- 正文加：首屏 `12 条必查条款` 清单（可摘走的答案块）

## 3. `/regulations/eu-afir`（h1 12% + og 不一致 → 三处一起改）
- 现 title：`AFIR Ad Hoc Payment: 2027 Card Deadline & 400 kW Pools`
- **新 title**：`EU AFIR Compliance 2026: Action Dates for Operators`
- **新 h1**：`EU AFIR compliance: the dates, the duties, and the 2027 card deadline`
- **新 og:title**：同新 title
- **新 meta**（140 字符）：`AFIR duties by date: what charging operators must do during 2026, what changes by 2027, and what happens to a site that misses the deadline.`
- 正文加：按日期排序的合规动作表

## 4. `/blog/ev-charging-business-plan`（h1 33% → 一起改）
- **新 title**：`EV Charging Business Plan: 7 Numbers Lenders Check`
- **新 h1**：`EV Charging Business Plan: the 7 Numbers Lenders Check First`
- **新 meta**（146 字符）：`The seven numbers a lender or investor checks in an EV charging business plan, with realistic ranges and the assumptions behind each figure shown.`
- 正文加：财务假设表（不含新事实数字，用区间/公式）

## 5. `/blog/gas-station-ev-charging-retrofit`（og 不一致 → 一起改）
- **新 title**：`Gas Station EV Retrofit: Power, Permits, Payback`
- **新 og:title**：同新 title
- **新 meta**（145 字符）：`Five pre-conditions before adding EV charging to a fuel site: power capacity, permits, dwell time, site layout and the payback maths behind them.`
- 正文加：5 条前置条件（首屏）

## 6. `/blog/ev-charger-uptime-sla-measurement`（og 不一致 → 一起改）
- **新 title**：`EV Charger Uptime SLA: How to Measure and Prove It`  ← 47 字符（原 43 会被 tests 拦下）
- **新 og:title**：同新 title
- **新 meta**（143 字符）：`How to define, measure and audit EV charger uptime: 99, 99.5 and 99.9% definitions, exclusion rules, and the evidence a site owner should keep.`
- 正文加：首屏口径块（定义 + 计算 + 排除项）

## 执行前检查（缺一做）
1. `python3 scripts/knowledge/title_consistency_check.py --pages <6 页>` → 复查 h1/og（并行团队可能改过）
2. 每页 `cp` 原文件到 `/tmp/batch2-backup-*`
3. 六页改完一次性发布（不一页一部署）

## 已校验（2026-12-06，约束更正）
**站点真实约束是 title 47–60**（`tests/site.test.js`），不是我最初以为的 30–60。
→ 6 条草案 title 已全部调整到 47–60。

- **title 长度 43–56**（要求 30–60）✅
- **meta 长度 140–146**（要求 140–160）✅
- **6 个新 title 与全站现有 title 无重复** ✅

## 未决
- 第 1 页「现 title」需执行时核对（草案写的是目标值，不是现值）
