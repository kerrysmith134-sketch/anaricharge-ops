# PR #9 真实 D1/GSC 数据回放 · 2026-12-18

> 来源：ChatGPT 在 anaricharge-ops 的最新提交 —— PR #9 `feat(metrics): surface unmapped commercial page feedback`
> 分支 `feat/lead-page-feedback-coverage-2026-12-17` · head **`7444a936`** · 18 commits · +662/−3 · 5 files · Draft
> 目的：把"商业转化"接进选题优先级，而不是只看曝光 / AI 引用数。

## 1) PR #9 是什么（本轮查到的 ChatGPT 最新提交）
- `commercial_topic_priority.py` 新增顶层 `attribution_coverage` 与 `commercial_page_feedback`
- 新增 `knowledge/attribution/commercial-page-family-registry.json`：14 个 route family（product / solution / cost / depot / case / tool / market / regulation / partner / inquiry / turnkey / buyer_role / maintenance_service / technical_data）
- 只做**诊断**：`unmapped_direct_content_paths` 把「有 D1 直接路径证据但不在任何 topic 覆盖里」的路径显式列出；**不自动归因、不把 family 升级成 P1**
- CI：Python 3.12/3.13 通过（run 50233152757）；**本地独立复跑 110/110 tests OK**（python3.12）
- 验收边界（PR 自己写的）：真实 D1/GSC 数据回放尚未做 → 本轮补上

## 2) 回放输入（全部是真数据）
| 输入 | 窗口 | 文件 |
|---|---|---|
| GSC 快照 | **11-19 ~ 12-16** · data_state all · 837 queries / 332 pages | `08-execution/gsc-20261218.json` |
| 需求闸门（queue 12-14） | 同窗口 | `08-execution/tech/2026-12-18-topic-demand.json`（PASS 5 / REVIEW 8 / FAIL 2）|
| 机会排序 | 同窗口 | `08-execution/tech/2026-12-18-opportunity-rank.json`（150 页）|
| 线索反馈（D1 ledger 2 条） | 60d | `08-execution/tech/2026-12-18-lead-feedback.json`（generated 05:38Z）|
| 输出 | — | `08-execution/tech/2026-12-18-commercial-priority-replay.json` |

对齐检查：`opportunity_window_alignment=aligned` · `opportunity_data_used=true` · lead feedback usable=true。
（第一次用 gsc-20261217 跑时出现 mismatch → 改用 12-18 快照后对齐；这一步就说明为什么必须用最新数据回放）

## 3) 回放结果
**priority_counts**：`P1_COMMERCIAL_PROOF 0` · `P2_COMMERCIAL_SIGNAL 9` · `P2_SEARCH_OPPORTUNITY 3` · `P3_DEMAND_VALIDATED 0` · `P3_WEAK_DEMAND_REVIEW 1` · `HOLD_INSUFFICIENT_EVIDENCE 2`（15 topics）

**attribution_coverage**
- status = `unmapped_paths` · topic_covered_path_count 23 · attributed_feedback_path_count **1** · mapped_feedback_path_count **0**
- `unmapped_direct_content_paths` = **1 条：`/products/aquila`**（page_family = **product**，topic_slugs = []，records 1，saqo_current 0，won 0，pipeline_usd_confirmed 0）
- `unknown_path_feedback` = **1 条：saqo_current 1 · pipeline_usd_confirmed $80,000**（路径为空 → 无法归到任何页）

**commercial_page_feedback**（family_counts）
- `product`：paths 1 · records 1 · saqo 0 · won 0 · pipeline 0
- 其余 13 个 family：**0**（solution / cost / partner 全 0）
- unclassified_paths = []

## 4) 回答：哪些产品 / 解决方案 / 成本 / 合作伙伴页面真正带来高意向询盘？
**按 D1 生命周期证据（唯一真值）：**
| 页面 | family | 证据 | 判定 |
|---|---|---|---|
| `/products/aquila` | product | **1 条 SAL**（qualification 2/6；来源 = content_path 进 `/inquiry` 后回退 attr_first.referrer `/products/aquila`）| **唯一有直接路径证据的页面**；只有 SAL，不是 SAQO |
| SAQO（$80k，Sénégal）| — | content_path / attr_first / anon / session **全 NULL**（11-11 旧采集）| **无法归因** → 不能算给任何页面 |
| solution / cost / partner | — | 0 条 direct path 记录 | **无证据，不编** |

**结论：当前真实数据下，没有任何页面有"可证实的 SAQO 级"页面路径证据。**
唯一的高意向信号是 **product 家族 `/products/aquila` 的 1 条 SAL**（不是 SAQO）。**P1_COMMERCIAL_PROOF = 0 是如实结果**。

补充 GSC 侧（不是归因，只是佐证）：`/products/aquila` 24 展示 · 0 点击 · 位次 15.4；query `aquila dc` 5 展示 · 位次 5.8 · 0 点击 → 有需求且位次不差，**转化内容/CTA 是候选问题，不是流量问题**。

## 5) 反馈 → 内容选题优先级：接上了吗？
**已接上（PR #9 的产出）**：`commercial_page_feedback` 把 `/products/aquila` 标成 `product` family、`unmapped_to_topic_coverage`；`attribution_coverage` 把 `unmapped_paths` 与 `unknown_path_feedback` 单列。报告 reader 能直接看到"有线索但没映射"。
**还没接上（本轮明确缺口）**：
1. `/products/aquila` 不在任何 topic 的 GSC coverage 里 → **不能**自动升 P1/P2（PR 设计如此，避免造假归因）
2. SAQO 的路径缺失 → 最值钱的那条（$80k）无法进入内容反馈
3. 下一步（下一轮）：把这个 unmapped path 交给**人工映射**：确认 `/products/aquila` 是否该进「产品页内容评审」候选（现有 queue 里 0 条 aquila 相关题；`aquila dc` 查询 5 展示）
4. 同时修 D1 采集（content_path/attr_first NULL）—— 否则 SAQO 永远归因不了

## 6) 本轮判定
- PR #9 的真实 D1/GSC 数据回放：**通过**（能跑通、口径对齐、无误报；输出与边界符合设计）
- 数据结论：**P1 = 0 条**；product `/products/aquila` 是唯一直连路径（1 SAL）；solution / cost / partner 无直接证据；SAQO 路径 unknown
- 建议：PR #9 可进 main（纯只读诊断，无站点/数据改动）；下一轮把 unmapped path 的人工映射 + D1 路径采集修复接上

## 7) 边界
- 所有数字来自上述真实文件；未改 D1/Brevo/站点；R16 冻结仍生效（freeze_active true）
- 未把 family 标签当作 topic 归因；未给未映射页 P1
- 2 条 ledger 样本极小 → 只能描述计数，不能算转化率
