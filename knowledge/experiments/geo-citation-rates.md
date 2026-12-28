# GEO 被引率（重复采样 · Wilson 95% CI）

> 由 `geo_citation_rates.py` 生成。**n<8 时不要下结论**（区间太宽）。

| 页面 | 查询 | 被引 k/n | 被引率 | 95% CI | 限流/低检索 | 判读 |
|---|---|---|---|---|---|---|
| `/cost/30-kw-dc-fast-charging-station` | 30 kW DC fast charger cost | **1/8** | 12% | 2%–47% | 2 | 区间不跨 50% → 可下结论 |
| `/cost/40-kw-dc-fast-charging-station` | 40 kW DC fast charger cost | **8/8** | 100% | 68%–100% | 7 | 区间不跨 50% → 可下结论 |
| `/cost/90-kw-dc-fast-charging-station` | 90 kW DC fast charger cost | **4/8** | 50% | 22%–78% | 8 | 仍无法区分 50% |
| `/cost/120-kw-dc-fast-charging-station` | 120 kW DC fast charger cost | **3/8** | 38% | 14%–69% | 7 | 仍无法区分 50% |
| `/cost/240-kw-dc-fast-charging-station` | 240 kW DC fast charger cost | **3/3** | 100% | 44%–100% | 6 | 样本不足（<8） |

## 结论门槛
- **每页 ≥8 次有效采样**才可表述被引率；<8 只写「k/n（样本不足）」
- 两页要判定「有差异」：需 CI 不重叠或做两比例检验

