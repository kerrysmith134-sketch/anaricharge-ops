# A 级来源抽查：3 张卡与官方原文逐句核对（2026-12-02）

## 为什么做
93→94 张卡里 A 级有 40 张。A 级意味着"一手来源"，但**摘要仍可能走样**。
抽 3 张 link_building 域的 A 级卡，回原文核对。

## 核对结果（全部一致）

### 1. `crawlable_anchors`
- **卡片**：Google 只能抓取带 `href` 的 `<a>` 元素；锚文本应让读者与搜索引擎都能理解目标页。
- **原文**（links-crawlable）：
  > "Generally, Google can only crawl your link if it's an `<a>` HTML element with an `href` attribute."
  > "…improve your anchor text so that it's easier for people and Google to make sense of your content."
- **判定**：✅ 一致

### 2. `nofollow_usage`
- **卡片**：nofollow 应只用于不信任的来源，不应给站点所有外链都加。
- **原文**：
  > "Use nofollow only when you don't trust the source, and not for every external link on your site."
- **判定**：✅ 几乎逐字一致

### 3. `link_spam_definition`
- **卡片**：以操纵排名为主要目的创建指向或来自某站点的链接属 link spam，包括买链接与大规模交换。
- **原文**（spam-policies）：
  > "Link spam is the practice of creating links to or from a site primarily for the purpose of manipulating search rankings."
  > 示例含 "Buying or selling links for ranking purposes" 与 "Excessive link exchanges ('Link to me and I'll link to you')"。
- **判定**：✅ 一致

## 已做
三张卡的 `review_note` 写入原文引用与核对日期，`reviewed_at=2026-12-02`。

## 边界
- 只抽查 3 张（link_building 域），其余 37 张 A 级卡未逐句核对
- 核对靠抓取页面文本，未处理页面改版后的措辞微调
- 建议：每次月度循环抽查 3 张不同域的 A 级卡（滚动覆盖）

---

## 第二批抽查（2026-12-02，另外 3 张 A 级卡，跨 3 个域）

| 卡 | 域 | 原文核对 | 判定 |
|---|---|---|---|
| `consent_denied_default` | online_marketing | Google tag-platform consent 指南示例：default 时四参数全 `denied`（含 ad_user_data / ad_personalization）| ✅ 一致 |
| `retrieval_dominates_citation` | seo_geo | arXiv 2610.15033 摘要：引擎检索解释 **32%** 变异、页面属性 **2.8%** | ✅ 一致 |
| `query_intent_commercial_split` | keyword_strategy | arXiv 2005.13783（JointMap）摘要：联合建模意图层级+类目；**1.5%（2019 年 3,300 万条）为非商业意图** | ⚠️ **主张已收紧** |

### 第三张为什么收紧
原卡写「意图层级可从查询日志中学习」——论文实际是**联合建模查询意图层级与商品类目**，
并给出"非商业意图占 1.5%"这个具体事实。原写法比论文宽，已改成与摘要一致的表述。

## 累计覆盖率
6/40 张 A 级卡已与原文核对（15%）。建议每月滚动抽查 3 张不同域。

## 第三批抽查（2026-12-02，2 张 A 级卡）

| 卡 | 域 | 原文核对 | 判定 |
|---|---|---|---|
| `paid_search_causal_lift` | ads | NBER w20171 摘要：eBay 田野实验；品牌词广告**无可测短期收益**；非品牌词仅新/低频用户受影响，高频用户不受影响且占大部分花费 → 平均回报为负 | ✅ 一致（几乎逐句）|
| `cwv_thresholds` | site_building | web.dev vitals：LCP ≤2.5s · INP ≤200ms · CLS ≤0.1，且以 75 分位测 | ✅ 一致 |

## 累计覆盖率
**8/40 张 A 级卡已与原文核对（20%）**。
三轮抽查结果：7 张一致、1 张主张过宽（`query_intent_commercial_split` 已收紧）。

## 第四批抽查（2026-12-02，3 张 A 级卡）

| 卡 | 域 | 原文核对 | 判定 |
|---|---|---|---|
| `geo_rewrites_can_degrade` | seo_geo | arXiv 2602.12187（SAGEO Arena）摘要：「existing approaches ... often **degrade** performance in retrieval and reranking」| ✅ 一致 |
| `citation_absorption` | seo_geo | arXiv 2604.25707 标题：「From Citation Selection to **Citation Absorption**: A Measurement Framework for GEO」| ✅ 一致 |
| `people_first_content` | online_marketing | Google《Creating Helpful, Reliable, People-First Content》：first-hand expertise + Who/How/Why 框架 | ✅ 一致 |

## 累计覆盖率
**11/40 张 A 级卡已与原文核对（27.5%）**。
四批结果：10 一致 · 1 主张过宽（已收紧）。
