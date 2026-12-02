# GEO 竞争地图：9 个查询、13 个来源域，**没有一个主导者**（2026-12-02）

## 一、数据（Perplexity 单次采样，9 查询）
| 查询簇 | 被引来源 |
|---|---|
| cost | gohoslf.com |
| grid | resources.treehouse.pro · se.com · xinya-ee.com · search.abb.com |
| market | jordanpulse.com · link.springer.com · teison.com · documents1.worldbank.org |
| product | tr.gresgying.global · evb.com · beny.com |

**唯一来源域 13 个；出现 ≥2 次的：0 个。**

## 二、这比"我们 0 被引"更有信息量
- 没有"某个站垄断我们的查询集" → **不存在必须打掉的既有霸主**
- 每个查询由不同来源胜出 → 说明决定因素是**逐查询的相关性**，不是站点权威垄断
- 来源类型分布：同行制造商（teison/beny/evb/gresgying/xinya）、渠道商（se.com/ABB 文档）、
  **机构文献（World Bank 文档、Springer 论文）**、地方媒体（cambodianess/jordanpulse）

## 三、对我们策略的三个含义
1. **market/regulatory 类查询**：对手是机构文献（World Bank、Springer）——
   我们赢不了权威，但**可以赢"可核验的一手数据"**（这正是 `ai_overviews_unique_value` 卡说的）
2. **product 类查询**：对手是同类制造商旗舰产品页 —— 要有具体型号/规格页 + 结构化参数
3. **cost 类查询**：对手是长文含大量价格表（187 处价格 vs 我们 4 处）

## 四、新增卡（带反例条件）
`geo_sources_fragmented`（tier B）
- 主张：在我们这 9 个查询上，AI 来源高度碎片化（13 域 / 0 个重复）→ 进入门槛是逐查询相关性，不是权威垄断
- **反例条件**：若 8 周采样中出现同一域 ≥3 次，说明存在稳定主导者，本卡作废
- 动作：按查询簇分别设计（机构文献类打"一手数据"、产品类打"规格结构化"、成本类打"数值密度"）

## 五、边界
- 单次采样、单引擎、9 个查询 → 只能当**当前快照**
- 该快照的 `sources` 只含"回答里列出的链接域"，未含正文提及但未链接的品牌
- 未比较各来源页面的权威度（DR/引用数），只有域名字符串
