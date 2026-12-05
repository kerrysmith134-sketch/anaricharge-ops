# 检索存在性检查（2026-12-05，GEO 前置指标）

## 这是什么 / 不是什么
- **是**：用搜索工具批量检索 20 条 GEO 查询，看 `anaricharge.com` / `anariev.com` 是否出现在**返回的来源列表**里
- **不是**：AI 引用（Perplexity/Google AIO 的回答级引用）。两者相关但不等价：
  在被检索到的来源里才可能被 AI 引用；没进来源列表，几乎不可能被引用

**记法**：只记「本批来源里有没有我们的域名」，不做逐条归因（工具返回是合并的）。

## 第 1 批（cost + grid，10 条查询）
查询：120kW 站成本 / DC 每 kW 价格 / 商业场地成本 / 60kW 价格 / 变压器升级成本 /
无电网升级装桩 / 高温降额 / 沙漠 45°C / 受限容量方案 / 储能削峰

| 项 | 结果 |
|---|---|
| 我们的域名出现在来源里？| **否** |
| 来源里的主要域名（前 8）| pilotenergystorage.com · patsnap.com · aswanenergy.com · chargerigs.com · l-charge.net · cn-newcom.com · ieee.org · sciencedirect.com |
| 观察 | 同为中国厂商的内容站（aswanenergy / cn-newcom）**出现了**，我们没出现 |

## 第 2 批（cost + grid 混合，10 条）—— 与第 1 批有重叠
| 项 | 结果 |
|---|---|
| 我们的域名出现在来源里？| **否** |
| 新增域名 | allafrica.com · accio.com · elintacharge.com · beamforall.com · ieeexplore |

## 初步结论（方向性，不是判定）
1. 在成本/并网这两簇查询上，**我们的页面没有进入检索来源**——这与 GSC 上「位次 19–28」一致
2. **同为中国出口商的 aswanenergy.com 出现了** → 说明这类中文厂商站能被检索到，**不是"外国站垄断"**
3. 这条前置指标可以在 12-08 采样前重复跑：**检索存在性为 0 时，AI 引用不可能 >0**

## 边界
- 工具返回合并了多条查询，无法逐条归因
- 单次检索 ≠ 多引擎共识
- 不记入 `geo-citations-ai-history.jsonl`（那是 AI 引用台账，口径不同）

## 第 3 批（50kW 专属查询，3 条）
查询：`50kw dc charger price` / `50 kW DC fast charger installation cost` / `how much does a 50kw dc fast charger cost installed`

| 项 | 结果 |
|---|---|
| 我们的域名出现在来源里？| **否** |
| 来源主要域名 | accio.com · pilotenergystorage.com · alibaba.com · gohoslf.com · **made-in-china.com** · springer.com · chargerigs.com · monta.com |
| 关键观察 | **这 3 条查询正好命中我们 `/blog/50kw-dc-charger-installation-cost`（已答案型：50 个价格点）** —— 它**依然未被检索** |

## 对假设的修正（重要）
第 3 批是**判别性证据**：
- 该页已经具备「答案型」特征（问题相关标题、11.8k 字、50 个价格点）
- **却仍然没有进入检索来源** → **「形态」不足以解释检索缺失**
- 更强的候选解释：**域权重/外链/站点整体可信度**，或平台型域名（alibaba / made-in-china）天然占位

**因此：把「改形态」当作 GEO 的主要手段，可能投入产出很低。**

## 排除法：索引不是原因（2026-12-05）
读 `08-execution/tech/index-coverage-full-20261204.json`（全量 328 URL）：

| 项 | 值 |
|---|---|
| Submitted and indexed | **319** |
| URL unknown to Google | **9** |
| 目标页 `/cost/` | **已索引** |
| 目标页 `/blog/50kw-dc-charger-installation-cost` | **已索引** |

**结论：两个目标页都被 Google 收录** → 「未被 AI 检索」**不是索引问题**。

## 假设空间收窄
| 候选原因 | 状态 |
|---|---|
| 未被索引 | ❌ 排除（319/328 已索引，含两目标页）|
| 内容形态不像答案 | ⚠️ 被削弱（50kw 页 50 个价格点仍未进来源）|
| 查询意图不匹配 | ⚠️ 部分（问句/品牌类查询本就难）|
| **域权重 / 外链** | ✅ **剩余最强候选（本轮无法直接测量）** |
| 检索工具本身偏好平台站（alibaba/made-in-china） | ✅ 并列候选，需多引擎验证 |

## 9 个未收录 URL（顺手记下，可申请重新编入索引）
`/blog/fleet-depot-charging-power-upgrade`、`/cost/30-kw-dc-fast-charging-station`、
`/es/cost/estacion-120-240-kw`、`/es/depot/autobuses-y-flotas`、`/es/depot/carga-autopistas-y-gasolineras`、
`/regulations/bulgaria`、`/ru/cost/stanciya-120-240-kvt`、`/ru/depot/elektrobusy-i-avtoparki`、
`/ru/depot/trassy-i-azs-gbt-ccs2`

## 无法用当前工具测量的
- 域权重/外链：无 Ahrefs/Semrush API，GSC 的 Links 报告不在 Search Analytics API 里
- 因此**不能**证明「外链是原因」，只能说「其余候选被排除后它是剩下来最可能的」

## 多引擎验证：当前不可行（2026-12-05 实测）
为检验「检索工具偏好平台站」这一候选，尝试第二引擎：

| 引擎 | 方式 | 结果 |
|---|---|---|
| Bing | `curl bing.com/search` | HTTP 200 但**结果区为空**（JS 渲染/反爬），无 h2、无 cite |
| DuckDuckGo | `curl html.duckduckgo.com/html/` | **HTTP 202**（挑战页），0 条结果 |
| Google | 浏览器桥（`wb.py eval`）| 扩展面板遮挡，evaluate 报错（12-05 已记录）|

**结论：当前只能依赖内置 web_search 单一工具。**
→ 「检索工具偏好」这一候选**无法验证**，与「域权重/外链」一样归入**不可测**。

## 对测量设计的影响
- 任何基于检索存在性的判据，都**只能在单引擎上**成立
- 报告里必须写「单引擎、单批次」，**不得写成"AI 不引用我们"**
- 若要提升可信度，需要：付费搜索 API（Serper/SerpAPI）或多引擎账号，**这需要预算/账号决策**

## 首次捕获到「我们被引用」（2026-12-05，能力探针）
用 `geo_ai_layer.py` 探了 product 簇两条：

| 查询 | 回答 | 来源数 | 被列入来源 | 被提及 |
|---|---|---|---|---|
| Q16 `modular DC charger upgrade 120 kW to 480 kW` | 3,512 字 | 4 | ❌（autelenergy / evb / beny / power-sonic）| ❌ |
| **Q19 `OCPP 1.6J DC fast charger manufacturer`** | 3,113 字 | 8 | **✅** | **✅** |

**Q19 被引用的来源是：`https://www.anariev.com/category/products/dc-ev-charging-stations/`**
（我们的产品规格站，由另一个团队维护；不是 anaricharge.com）

## 三个推断（写清证据强度）
1. **身份型查询会被引用**（`manufacturer` 直指厂商）；成本比较型被聚合/比价站占位（pilotenergystorage / chargerigs / alibaba）
   → 证据：Q19 ✅ vs Q01/Q03/Q13/Q16 ❌，n=5 探针
2. **被引的是 anariev.com 的产品目录页，不是营销站**
   → 证据：`our_sources` 只有那一条 anariev URL
3. **营销站与规格站分工不同**：规格站承载"参数/型号"类可引用事实，营销站承载"成本/并网"叙事
   → 与 GSC 数据一致：anaricharge 位次 19–28 而 AI 引用来自另一域名

## 对策略的含义
- 短期：**别再指望把 anaricharge 的成本页塞进 AI 引用**——那类查询被比价站占据
- 可做：在 anaricharge 建**参数型/型号对照型**页面（不是叙事长文），对齐 Q19 这类身份查询
- 边界：anariev.com 归另一团队，**我们不直接改**；可参考其结构

## 反证：身份型查询在另一个检索工具里也没出现我们（2026-12-05）
为了检验「身份型查询会被引用」，用**内置 web_search** 跑 4 条身份型查询：

| 查询 | 我们的域名出现在来源？ |
|---|---|
| `OCPP 1.6J DC fast charger manufacturer` | ❌（来源：calevip / hiitio / greentech.at / charin.global / chargepoint）|
| `DC fast charger manufacturer China OEM` | ❌ |
| `EV charging station manufacturer 22 countries` | ❌ |
| `commercial DC charger supplier factory` | ❌（来源：en-plustech / motorwatt / hktdc / alibaba / ev-charger-china）|

## 因此对 Q19 的解读必须收窄
- Q19 在 **Perplexity 层**被引用（来源 anariev.com 产品页）——这是**单引擎、单查询**的结果
- 同一类查询在**另一个检索工具**里 4/4 没出现我们
- **不能**得出「身份型查询我们会赢」的结论
- 能说的只有：**「某一引擎上，某条身份查询引用了 anariev 的产品页」**

## 对卡片 identity_queries_get_cited 的修正（写在卡片里）
从「身份型查询会被引用」下调为「**引擎依赖**：Perplexity 层出现一次，web_search 层 0/4」。

## 同一条查询、两个检索层：Perplexity 引我们，web_search 连来源都不含我们（2026-12-05）
8 周协议第 8 次采样里，Perplexity 对这条查询把我们的 `/cost/120-kw-dc-fast-charging-station` 列入来源：

```
how much does a 120 kW DC fast charging station cost   →  Perplexity 来源含 anaricharge.com ✅
```

同一句查询用内置 `web_search` 跑，返回来源为：
`aswanenergy` · `patsnap` · `thenbs` · `pilotenergystorage` · `elintacharge` · `autelenergy` · `alibaba` · `cn-newcom`
→ **完全没有 anaricharge.com**（连"未被引用"都谈不上，是没进来源池）。

### 这说明什么
1. **"引擎依赖"从推断升级为实测**：同一查询、同一天，两个检索层结论相反
2. **web_search 不能当作 Perplexity 的代理指标**——之前"检索存在性 0/2 批"只对 web_search 成立
3. 对 12-28 之外的工作：**不能用 web_search 判定 GEO 成败**，也不能用它做竞品可见度的替代测量

### 同类查询的另外两条（同样 Perplexity 引、web_search 不含）
`EV charging installation cost transformer upgrade` · `modular DC charger upgrade 120 kW to 480 kW`
→ 本次 web_search 返回的来源里同样没有我们。
