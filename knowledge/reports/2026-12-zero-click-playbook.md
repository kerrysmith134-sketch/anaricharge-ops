# 零点击页修复执行单（冻结期后第一天可执行）

> 数据：GSC 28 天（2026-11-02 ~ 11-29，dataState=all，PT）
> 依据：`knowledge/methods/geo-ai-citation.md`（CTR 修复）+ `_LAYERS.md`（书定框架、数据定优先级）
> **状态：仅准备，未改站点**（冻结期 11-29~12-12 禁止 title 改动，本单为 12-13 解冻后第一件事）

## 一、最扎眼的事实
55 个 https 页面「有展示 ≥20 但 0 点击」。其中 **7 个位次 ≤7 却仍然 0 点击**：

| 页面 | 展示 | 位次 | 现标题 | 问题判断 |
|---|---|---|---|---|
| `/blog/ev-charging-revenue-share-hotels-parking` | 89 | **4.6** | Hotel EV Charging Revenue Share: Hosts Keep 5–25% | 位次 4.6 + 0 点击 = **标题/摘要没接住"hosts"的搜索意图** |
| `/about` | 113 | **4.9** | Turnkey EV Charging & BESS Partner: 22 Countries (2026) | 品牌页拿到非品牌曝光，标题讲公司不讲"能解决什么" |
| `/products/` | 63 | **5.2** | Commercial DC Chargers 20–1200 kW & Liquid BESS (O…) | 规格罗列，没有价格/交期/场景钩子 |
| `/products/fora` | 24 | 5.2 | Fora 480–1200 kW Split DC Hub: 6–12 Dispensers, 600 A | 型号前置，搜索者未必知道 Fora |
| `/blog/ev-charging-station-feasibility-checklist` | 67 | **5.6** | EV Charging Feasibility: 9 Go/No-Go Checks (2026) | 已经不错，仍 0 点击 → 需要更强的差异化数字 |
| `/markets/thailand` | 20 | 6.8 | Thailand EV Charging: TIS 61851 and the Year Clock | 标准号太专业，缺"审批要多久/多少钱" |
| `/regulations/saudi-arabia` | 42 | 7.0 | Saudi EV Charging Approvals: SERA, SEC and SABER | 三个缩写堆叠，缺可执行时间线 |

**判读**：位次 4–7 却 0 点击，不是排名问题，是**摘要与意图不匹配**（SERP 上我们的标题没给出"点进去能得到什么"）。
这类修复的性价比最高：**只改 title/meta，不动正文，14 天可测**。

## 二、建议改法（12-13 执行，逐条给理由）

| # | 页面 | 新标题（47–60 字符） | 新 meta（140–160） | 依据 |
|---|---|---|---|---|
| 1 | hotels-parking 收益分成 | `Hotel EV Charger Revenue Share: 5 Host Models` | 现 meta 保留，补一句"含 4 个分成比例区间与谈判清单" | Schwartz 认知级别：搜索者是"方案觉"，要模型不要原则 |
| 2 | `/about` | `Who Builds Your Charging Site: 22 Countries` | 讲交付能力与记录，不讲"我们是谁" | Ogilvy：标题决定 5 倍读者是否读正文 |
| 3 | `/products/` | `DC Fast Chargers 20–1200 kW: Cost, Lead Time` | 给成本与交期区间，而不是只给功率 | Baymard/意图：商业意图搜索要决策信息 |
| 4 | `/products/fora` | `480–1200 kW Split DC Hub: 6–12 Guns, 600 A` | 型号退到副位，规格前置 | 同上：搜索者先找规格不是型号 |
| 5 | feasibility | `EV Charging Site Feasibility: 9 Checks, 1 Page` | 强调"一页判定" | Caples：自利型标题最稳 |
| 6 | thailand | `Thailand EV Charging: Permits Take 3–6 Months` | 给时间线数字 | geo-ai-citation：数字密度提升被引与点击 |
| 7 | saudi-arabia | `Saudi EV Charging Approval: 4 Steps, 8–14 Weeks` | 给步骤与时长 | 同上 |

## 三、为什么不是现在就改
冻结期（11-29~12-12）**禁止 title 改动**（详见 `ops/FREEZE.json`）。
提前改会让 12-15 的验证信号混入新变量 → 我们又将无法回答"skill 升级到底有没有用"。

## 四、执行时的门禁（解冻后必须遵守）
1. 一天最多改 2 页（R2 变更预算：title ≤20/周）
2. 每页改完跑 `node --test tests/site.test.js` + `node validate.js`
3. 记录 before（展示/位次/CTR）到 `knowledge/reports/`
4. 14 天后用 `baseline.py --compare` 看这 7 页的 CTR 变化，不看全站（样本太小）

## 五、预期（保守，不吹）
7 页合计展示 418/28 天。若 CTR 从 0 提到 1.5%（同位置页面常见水平），**约 +6 点击/28 天**。
这个数字很小 —— 但它是"已有曝光被浪费"里最容易捡回的一部分，且不增加任何新内容成本。

## 六、反例
- 若改后位次下降 >3 位 → 说明新标题偏离意图，立即回滚
- 若 14 天无变化 → 记录 `failed`，不再用同一公式套用其它页
