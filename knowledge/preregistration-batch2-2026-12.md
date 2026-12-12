# 预注册：第二批标题队列（12-14 起 · 6 页）

> 写于 2026-12-06（第一批执行前 7 天）。**目的：第一批（12-13）跑的是"零点击队列"；本批跑"CTR 修复队列"，
> 两批页面完全不重叠，可并行观察。**

## 1. 假设
H2：对**已有展示、位次 4–20、且查询级位次证明有点击机会**的页面，把 title/meta 改成"带具体结果承诺"的形式，
14 天内 CTR 从当前 0–0.6% 提升到 ≥1.5%。

## 2. 干预（6 页；**含 h1 对齐**——2026-12-06 体检后的修正）
**修正原因**：Google 的 title link 不一定是 `<title>`，会参考首个 `<h1>`/og:title 并可能改写（新卡 `title_link_sources_and_rewrites`）。
执行前用 `title_consistency_check.py` 体检 6 页，**4 页存在 h1 或 og:title 不一致**：

| 页面 | h1 重合 | og 不一致 | 本批必须一起改 |
|---|---|---|---|
| `/regulations/eu-afir` | **12%** | **是** | title + **h1** + og:title |
| `/blog/ev-charging-business-plan` | **33%** | 否 | title + **h1** |
| `/blog/gas-station-ev-charging-retrofit` | 50% | **是** | title + og:title |
| `/blog/ev-charger-uptime-sla-measurement` | 67% | **是** | title + og:title |
| `/blog/ev-charging-station-maintenance` | — | 否 | title/meta/og |
| `/blog/ev-charger-maintenance-contracts` | 50% | 否 | title/meta/og |

**干预定义因此为：title + meta + og:title（+ 上述 4 页的 h1 对齐）+ 首屏答案块**。
h1 改写只做「与 title 同义复述」，不引入新事实、不改变意图。

**逐页改写草案（title/h1/og/meta + 正文补块）**：`knowledge/experiments/2026-12-batch2-drafts.md`（12-06 拟，未应用）。

## 2.1 原描述（保留）
| # | 页面 | 主词 | 当前展示/点击/位次（28d 11-08~12-05）|
|---|---|---|---|
| 1 | `/blog/ev-charging-station-maintenance` | ev charger maintenance cost | 739 / 4 / 17.6 |
| 2 | `/blog/ev-charger-maintenance-contracts` | ev charger maintenance contract | 376 / 0 / 13.5 |
| 3 | `/regulations/eu-afir` | AFIR requirements charging operators | 272 / 1 / 15.8 |
| 4 | `/blog/ev-charging-business-plan` | ev charging business plan | 345 / 2 / 19.5 |
| 5 | `/blog/gas-station-ev-charging-retrofit` | gas station ev charging retrofit | 118 / 0 / 16.7 |
| 6 | `/blog/ev-charger-uptime-sla-measurement` | ev charger uptime sla | 24 / 0 / 7.7 |

**来源**：`08-execution/content/content-queue-2026-12-06.json`（E5 队列，含逐条 SERP/差异化/撞车复核）。

## 3. 对照与边界
- **不与第一批 11 页重叠**（已逐条核对 sitemap 与队列 JSON）
- 同站、同期、同模板：作为"同窗口对照"的是**第一批队列页**（干预方向不同：那是零点击长尾页）
- 页面内其它改动一律不做（不改正文事实数字）

## 4. 主指标与阈值
- **主指标**：6 页合计点击（窗口 12-14~12-27，GSC `--data-state all`）
- **基线**：6 页在 11-08~12-05 合计点击 **7**（4+0+1+2+0+0）
- **PASS**：合计点击 **≥14**（翻倍）
- **部分**：**8–13**
- **FAIL**：**≤7**
- 辅指标：CTR（基线 6 页合计约 0.26%）、位次变化

## 5. 前置条件（缺一不执行）
1. 冻结解除（2026-12-13）
2. **第一批 12-13 队列已执行完成**（避免两批抢发布流程）
3. `site/` 干净、`node validate.js` 与 `checks-facts` 全绿
4. 每页改前记录旧 title/meta（备份到 `/tmp/batch2-backup-*`）

## 6. 判读纪律（写死）
- **位次跌 >3 的页 → 从主判剔除并记录**
- 若某页 14 天内被并行团队改过 title → 剔除并注明
- FAIL 时先查：是否被 AI 概览吸收（位次≤3 且 0 点击）、是否查询意图变化；**不写"标题优化无效"**
- 执行前若站点出现大规模改动（>30 页）→ 本批顺延一周

## 7. 止损
- 执行后 7 天（12-21）做方向读数：若 6 页合计点击 **≤2** 且 CTR 无变化 → 停止后续批次，先查页面是否被吸收/意图错配
- 任一门禁红 → 回滚该页（`git revert`），不硬推

## 8. 与第一批的关系
两批**页面不重叠、指令不同、窗口重叠**；判读时互不借用结论。
若两批都 PASS → 说明"标题改写在我们站上有效"，可进第二批扩展；
若第一批 PASS 而本批 FAIL → 说明效果集中在"零点击但接近点击"的页，而不是所有 CTR 低页。

## 8. 修正案 A（2026-12-12）：剔除 1 页 → 主判改为 5 页
**事实**：12-12 04:05 我方存量刷新档位（Pod A，冻结期允许 1 页/天）把
`/blog/ev-charger-maintenance-contracts` 的 title 改为
`EV Charger Maintenance Contract: 12 Clauses That Cap Cost`（原 `…12 Clauses Buyers Miss`）——
**该页是本批 6 页之一**，且改动发生在 12-14 执行之前。

**为什么不改回**：改回会造成第二次 title 变动，等于在窗口前给该页叠加两次干预；
保留现状更干净，但**它已不是"未干预的基线页"**。

**修正**：
- **主判剔除该页** → 主判 **5 页**
- **基线不变**：该页 28 天基线点击为 **0**（见第 3 节表），剔除后 5 页合计仍为 **7 点击**
- **PASS 阈值不变**：≥14（翻倍）
- 该页转入**观察项**：不排除 12-14 草案继续执行（作为"已有一次改动的页"的二次观察），但不计入主判
- 12-29 判定时须在报告里写明「1 页因窗口前干预被剔除」

**连带影响**：`scripts/knowledge/batch2_report.py` 的 PAGES 列表已同步为 5 页；
12-14 操作卡已加排除说明。
