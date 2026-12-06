# 队列选择的需求侧复核（2026-12-06）

> 目的：确认 12-13 队列的 11 页**不是随便挑的**——它们在 GSC 里既有需求、又零点击（或低点击），
> 也就是"最值得改标题"的那批。数据源：`08-execution/daily/gsc-20261206.json`（28 天）。

## 队列页在"有需求但零点击"榜单里的位置
筛选条件：展示 ≥3、点击 = 0、位次 5–30（共 **85** 个候选）。

| 队列页 | 展示 | 位次 |
|---|---|---|
| `/blog/ev-charging-station-feasibility-checklist` | **69** | 5.5 |
| `/blog/buying-ev-chargers-from-china` | **55** | 10.5 |
| `/markets/israel` | **49** | 9.3 |
| `/blog/ev-charging-carbon-credits-lcfs` | （见明细）| — |
| `/blog/ev-charging-revenue-share-hotels-parking` | （见明细）| — |

→ 队列页确实落在"有展示、零点击"的高优先区间；**这支持队列选择的合理性**（不是拍脑袋选页）。

## 同时暴露：还有比队列更大的机会（但不在本批）
| 页面 | 展示 | 位次 | 备注 |
|---|---|---|---|
| `/blog/ev-charger-maintenance-contracts` | **376** | 13.5 | 12-27 后的第二批候选 |
| `/blog/nevi-grants-ev-charging-station` | **316** | 11.0 | 同上 |
| `/blog/afir-ad-hoc-payment-requirements` | **309** | 9.0 | 被第二批规则排除（问句型/品牌名等），需人工复核 |

## 第二批状态（脚本判定）
`cohort_batch2_candidates.py`：规则排除后**只剩 5 个**候选 < 10 →
**按预注册，本批作废，等下一批**（12-27 窗口打开后再评估）。

## 边界
- GSC 查询/页面维度在低流量站有匿名化损失；展示数为 0 的页不代表绝对无需求（可能在 100 名外）
- 位次是窗口均值，不代表每个查询的排名

## 重要修正：页面位次是"加权平均"，会掩盖长尾低位置
查 `/blog/ev-charger-maintenance-contracts`（376 展示、0 点击、页面均位 13.5）的实际查询：

| 查询 | 展示 | 位次 |
|---|---|---|
| `nevi funding` | 16 | **73** |
| `where can i find ev charger maintenance contracts` | 8 | 9 |
| `maintenance for ev charging infrastructure` | 3 | **85** |
| `nevi ev charging` | 9 | **42** |

→ **376 次展示主要来自位次 40–85 的长尾查询**；页面均位 13.5 是被少数高排名查询拉高的。

**含义**：
1. 「页面均位 5–15 且零点击」≠「改标题就能拿点击」——要先看**高展示查询的位次分布**
2. 队列 11 页已单独核对过（feasibility/buying/israel 的 top 查询位次在 5–12），这一点不受影响
3. **第二批筛选规则要加一条**：按「该页 top-3 查询的位次」判断，而不是页面均位
