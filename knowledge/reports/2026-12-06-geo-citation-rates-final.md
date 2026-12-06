# 逐页被引率（截至 2026-12-06 13:1x）

> 方法：同查询重复采样（`geo_repeat_sample.py`），限流样本记 `rate_limited` 不计入分母；
> 统计：`geo_citation_rates.py`（Wilson 95% CI）。**门槛：每页 ≥8 次有效采样才可表述被引率。**

## 结果
| 页面 | 查询 | 被引 k/n | 被引率 | 95% CI | 限流 |
|---|---|---|---|---|---|
| `/cost/30-kw` | `30 kW DC fast charger cost` | **1/8** | **12%** | 2%–47% | 2 |
| `/cost/40-kw` | `40 kW DC fast charger cost` | **8/8** | **100%** | 68%–100% | 5 |

**两页都达到 8 次有效采样门槛；95% 区间不重叠（30 kW 2–47% vs 40 kW 68–100%）→ 差异有统计支持。**

## 但差异的原因不是页面
| 对比项 | 30 kW | 40 kW |
|---|---|---|
| 正文字数 | 5,532 | 5,678 |
| h2 / 表格 / FAQ | 7 / 1 / 3 | 7 / 1 / 3 |
| 站内链接 | 60 | 60 |
| dateModified | 2026-11-17 | 2026-11-17 |
| canonical / robots / sitemap / 200 | 全正常 | 全正常 |
| **GSC 11 周累计展示** | **0** | **3** |

→ **30 kW 页在 Google 侧从未被展示**：没有搜索需求 → AI 检索阶段进不了候选池。
这是"需求缺失"而不是"页面质量"问题。

## 结论（写死）
1. **被引率可测，且差异真实**（1/8 vs 7/7，CI 不重叠）
2. **差异归因到搜索需求**（30 kW 档位在我们覆盖的市场没人搜），不是内链、不是结构、不是档位热度
3. **可执行含义**：GEO 投入前先跑 `geo_page_precheck.py`；零展示的页不要做（改标题/加内链都不救）
4. **不可声称**：不能说"30 kW 永远不可能被引"——它是概率 12%，不是 0

## 复跑
```bash
python3 scripts/knowledge/geo_repeat_sample.py --page /cost/30-kw-dc-fast-charging-station \
    --query "30 kW DC fast charger cost" --times 4 --cooldown 420
python3 scripts/knowledge/geo_citation_rates.py
```
