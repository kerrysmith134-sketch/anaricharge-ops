# 质量冲刺包 · rollout 结束后执行（2026-12-17 备好）

> 触发：用户 12-17 同意「12-22 裁决顺延到 12-24~26（December core update rollout 结束后）」。
> 依据：7d vs 7d（12-09~12-15 vs 12-02~12-08）点击 21→8（−62%）· 曝光 4,008→2,887（−28%）· 位次 21.06→26.07。
> **本包现在不执行** —— 等 rollout 结束（约 12-23）且用户批准冻结例外。
> 每页做完要过：node validate.js · check-facts.js · 入链审计；逐页 commit，**不再批量改 title**。

## 1) 名单：7d 跌幅 Top 10（仍有展示的页优先）

| # | 页面 | 曝光 7d | 点击 | 位次 | 诊断 | 冲刺动作（Q1–Q6） |
|---|---|---:|---:|---:|---|---|
| 1 | `/regulations/eu-afir` | 147→48（−99）| 1 | 12.0 | 位次好但 CTR 0.26%（期望 ~3.5%）| **Q3/Q4**：首屏放「2027 卡支付 + 400kW 池」的日期表；Q2 加自有的 AFIR 合规检查清单 |
| 2 | `/blog/ev-charging-load-management` | 165→80（−85）| 0 | 39.8 | 位次太远 | **Q5**：把 load-management 计算器/选型工具入口放首屏；**内链** 从 /solutions 与 /cost 加 2 条 |
| 3 | `/blog/ev-charging-station-maintenance` | 188→109（−79）| 3 | 16.1 | 位次尚可，CTR 0.48% | **Q1**：intent=「cost」→ 首屏给 2026 成本带表（含来源）；Q4 front-load |
| 4 | `/blog/ev-charging-carbon-credits-lcfs` | 106→48（−58）| 0 | — | 跌幅 54% | **Q2**：补「只有我们有的」LCFS 实测/口径；Q4 |
| 5 | `/blog/afir-ad-hoc-payment-requirements` | 106→54（−52）| 0 | 10.6 | 与 #1 同题 **自相蚕食** | **合并候选**：与 /regulations/eu-afir 二选一（canonical 或 301）——这是解冻后「合并/301」候选，需用户批 |
| 6 | `/blog/ev-charger-uptime-sla-measurement` | 48→0（−48）| 0 | 8.5 | 位次 8.5，0 点击 | **Q3/Q4**：首屏给 SLA 公式 + 可下载模板；Q2 |
| 7 | `/blog/nevi-grants-ev-charging-station` | 88→45（−43）| 0 | 13.1 | 位次尚可，0 点击 | **Q4**：首屏给「开放州 + 80/20 match」表；Q3 |
| 8 | `/blog/ev-charging-franchise-kenya` | 95→55（−40）| 8 | 5.2 | CTR 3.46% 正常 → 曝光掉了 | **Q2**：补本地证据（汇率/许可/合作方）；外链 |
| 9 | `/blog/ev-charging-station-franchise-profit` | 111→71（−40）| 3 | 16.9 | 位次 16.9 | **Q1**：intent=「profit」→ 首屏给利润模型表 + 假设；Q5 工具 |
| 10 | `/blog/ev-fast-charger-ocpp-2-0-1-csms-integration-guide` | 60→23（−37）| 1 | 59.2 | 位次太远 | **外链/内链**：从 OCPP 相关页加 2 条内链；不急着重写 |

> 备注：#5 与 #1 同题（AFIR 支付）→ 先做「蚕食检查」（cohort_query_mix / 查询重叠）再决定合并/301（属冻结的禁止项，需你书面批准）。
> 另外：**1,346 条内链 → noindex 页**（170 页）也在同一窗口处理（PT 簇 → EN 页或 /pt/ hub）。

## 2) 每页都套的 6 条质量门（`knowledge/SEO-ART-PLAYBOOK.md`）
- **Q1 意图**：先写 `intent: know/do/go/buy`；「Do」优先
- **Q2 logo-swap**：这一页有哪条只有 ANARI 有的（实测数据/工厂事实/案例）？没有 → 不立项
- **Q3 2-scroll**：答案/结论/工具在前 2 屏
- **Q4 front-load**：首段 ≤80 词先答
- **Q5 utility**：能做成工具/计算器/清单的，不做 2000 字文章
- **Q6 冻结**：现在仍冻结 → 只是「备好」

## 3) 执行顺序（rollout 结束后）
1. 12-24~26 复核：`goal_activation.py --write`；周曝光 ≥3,800 → 恢复判据；<2,500 → 止损（转外联/社区）
2. 用户批准冻结例外 → 按 #1→#10 逐页做（每页 1 commit，门禁全绿）
3. 12-28 cohort 判定（单独实验，别混淆）；01-05 冻结终审
4. 同时：`/data/` 4 个 Dataset schema 字段（datePublished/keywords/variableMeasured/spatialCoverage）+ 内链泄漏清理
