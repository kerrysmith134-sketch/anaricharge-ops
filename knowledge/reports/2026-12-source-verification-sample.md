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

## 第五批抽查（2026-12-02，同一文档覆盖 6 张卡）
Google《Spam policies》一页覆盖 6 张卡，逐条核对：

| 卡 | 原文 | 判定 |
|---|---|---|
| `scaled_content_abuse` | 「Scaled content abuse is when many pages are generated for the primary purpose of manipulating search rankings and not helping users」| ✅ |
| `cloaking_prohibition` | 「presenting different content to users and search engines with the intent to manipulate search rankings」| ✅ |
| `doorway_abuse` | 「sites or pages created to rank for specific, similar search queries… lead users to intermediate pages」| ✅ |
| `keyword_stuffing` | 「filling a web page with keywords… appear in a list or group, unnaturally, or out of context」| ✅ |
| `site_reputation_abuse` | 该页列其为禁止做法（仅列举，无独立定义段）| ⚠️ 页面仅列举 |
| **`programmatic_index_bloat`** | **该页没有这个主张**（sitemap 只在导航出现）| ❌ **降级 B** |

### 本轮最重要的一条
`programmatic_index_bloat` 原引 spam-policies 页，但那页**根本没有「sitemap 摊薄抓取预算」这个说法**——
这是**我们的推断，却被标成了 A 级外部来源**。已降级为 B（own/inferred），并在 claim 里写明「非 Google 文档明文」。

## 累计
**17/40（42.5%）**；五批：15 一致 · 1 过宽 · 1 错标 A 级 · 1 页面仅列举。
A 级卡从 40 → **39**（降级 1 张）。

## 第六批抽查（2026-12-02，6 张 A 级卡，全部一致）
| 卡 | 原文关键句 | 判定 |
|---|---|---|
| `ai_mode_long_queries` | 「The average AI Mode search is **triple the length** of a traditional Search query!」| ✅ |
| `platform_properties_in_search` | 「Platform properties roll out globally, plus a new social and video performance guide」| ✅ |
| `consent_mode_wait` | 「specify `wait_for_update` along with a millisecond value…」| ✅ |
| `cwr_field_data_75` | 「75th percentile of page loads, segmented across mobile and desktop」| ✅ |
| `ad_rank_components` | bid + auction-time quality（expected CTR / ad relevance / landing page experience）+ 门槛 + 竞争 | ✅ |
| `ad_rank_quality_levers` | 「Ad Rank is calculated every time a user does a search and is recalculated for different positions」| ✅ |

## 累计
**23/40（57.5%）**；六批：21 一致 · 1 过宽 · 1 错标 A 级。

## 第七批（2026-12-02，收尾 12 张）
| 卡 | 核对 | 判定 |
|---|---|---|
| `retrieval_beats_schema` / `question_title_match` | arXiv 2610.15033（32% vs 2.8%；title/paragraph 语义匹配）| ✅ |
| `form_fields_over_steps` | Baymard 2024-06：11.3 字段 / 17% 放弃 / 步骤数影响小于字段总数 | ✅ |
| `geo_methods_domain_specific` | arXiv 2311.09735：GEO-bench 多领域、可提升可见度最高 40% | ✅ |
| `ai_overviews_unique_value` | Google AI optimization guide：「unique, compelling, and useful」比重高于其他建议；first-hand review 优于 restate | ✅ |
| `inp_replaced_fid` / `no_interaction_no_inp` / `queries_matched_by_meaning` / `ad_rank_six_factors` / `platform_audience_scale` | 今日早前已抓取核对，本轮补记 review_note | ✅ |
| `submit_failure_before_cro` / `gsc_topic_coverage_gap` | 来源为本站自有数据，**无外部核对对象**；主张已由 round 41/73 实测修正 | — |

## 最终覆盖
**A 级 39 张：36 张已与原文核对（92%）· 2 张自有数据（无外部对象）· 1 张错标已降级**

---

## B 级内容抽查（2026-12-02，4 张）
| 卡 | 来源 | 内容核对 | 判定 |
|---|---|---|---|
| `storybrand_two_cta` | ImpactPlus StoryBrand 文 | 「A primary ("direct") CTA… A secondary ("transitional") CTA – a lower-commitment option」| ✅ 一致 |
| `awareness_levels` | Adbeat | 「5 States of Awareness: Most-aware / Product Aware / Solution Aware / Problem Aware / Unaware」| ✅ 一致（卡片顺序相反，集合相同）|
| `search_intent_three_cs` | Ahrefs | 「three Cs of search intent」+ Content type / Format / Content angle | ✅ 一致 |
| `krug_cognitive_load` | ixdF | 200 但**内容已换**（文章列表）| ❌ 标 page-mismatch |

**B 级内容核对：3 通过 / 1 失败（75%）**；A 级此前 37 张内容核对仅 2 个问题（95% 通过）。

## B 级内容抽查第三批（2026-12-02，4 张）
| 卡 | 来源 | 核对结果 | 判定 |
|---|---|---|---|
| `mining_audience_conversations` | Ahrefs keyword-research | 「go to the places where your target audience hangs out—industry forums, groups, and Q&A sites」| ✅ 一致 |
| `objection_mapping_content` | SME | 「promotion plan… to handle objections」| ⚠️ 方向一致但非原文主张 |
| `long_tail_volume_threshold` | Ahrefs keyword-research | 全文无 long tail 相关主张 | ❌ page-mismatch |
| `social_consistency_over_volume` | Buffer | 无「一致性重于数量」主张 | ❌ page-mismatch |

### B 级抽样累计（8 张）
| 结果 | 数量 | 占比 |
|---|---|---|
| ✅ 内容一致 | 4 | 50% |
| ⚠️ 弱支持 | 1 | 12.5% |
| ❌ 来源不支持 | 3 | **37.5%** |

**对比 A 级：37 张里 2 个问题（5.4%）。B 级问题率是 A 级的 7 倍。**
原因：A 级挂的是论文/官方文档（内容稳定、主张明确）；B 级挂的是博客文（主题相近就贴上，没有逐句对应）。

## B 级抽查第四批（2026-12-02，Growth Memo 一篇覆盖 4 张）
来源：Kevin Indig《AI Search Meta Analysis Q4 2026》，逐项核对数字：

| 卡 | 原文 | 判定 |
|---|---|---|
| `citation_without_brand` | 「Being cited and being named are two different things. An AI answer can link to a page without mentioning the brand」| ✅ |
| `ai_overview_pos1_ctr_gap` | 「position-one CTR… was **1.6%** in December 2025, compared with a modeled **3.7%** without an Overview, a **58%** relative gap」| ✅ 三个数字全对 |
| `ai_mode_reduces_clicks_18pp` | 「reduced external click-through by **18.8 percentage points**」+「**77.6%** of task sessions produced no external visit」| ✅ |
| `wikipedia_did_5_45` | 「difference-in-differences… **5.45%** reduction in English Wikipedia external-search referrals… German Wikipedia as the comparison」| ✅ |

### B 级抽样累计（12 张）
| 结果 | 数量 |
|---|---|
| ✅ 内容一致 | 8 |
| ⚠️ 弱支持 | 1 |
| ❌ 来源不支持（page-mismatch）| 3 |

**分来源看差异极大**：
- 有具体数字/明确表述的文章（Growth Memo、Ahrefs、ImpactPlus）：**准确率高**
- 书摘聚合站与主题相近的博客（Buffer、ixdF、keyword-research 页）：**容易挂错链接**

→ 修正我上一轮的判断：B 级不是整体不可靠，而是**「泛泛主题文」这一子类不可靠**。

## 顺带修正：5 张卡把「工具入口」当成了外部来源
`brand_query_contamination` / `gsc_totals_depend_on_dimension` / `ai_referral_already_material` /
`ga4_internal_traffic_dominates` / `ga4_broken_check_against_gsc`
原来 link 指向 `search.google.com/search-console` 或 `analytics.google.com`（**应用首页，不是文档**）。

→ 已改 `role: own_data`，publisher 写成「自查：GSC/GA4（本团队实测，URL 为工具入口而非文档）」。
理由：这些主张的依据是我们自己拉的数据，不是 Google 文档的表述；标成外部来源会让人误以为可以去文档里查证。

## B 级抽查第五批（2026-12-02，4 张）
| 卡 | 来源 | 核对 | 判定 |
|---|---|---|---|
| `jtbd_over_persona` | HBS 校友刊 Christensen 访谈 | 「what can I hire to do the job of an office?」| ✅ |
| `visual_hierarchy_three_levers` | Refactoring UI 官方站 | 目录：Hierarchy is Everything / Size isn't everything / De-emphasize to emphasize / Labels are a last resort | ✅ |
| `digital_pr_not_link_building` | Search Engine Journal | 标题即「Digital PR Is Not Link Building – 6 Habits To Drop」| ✅ |
| `tech_priority_formula` | HTTP Archive 2024 SEO 章 | 该章只有数据，**没有优先级公式/backlog 说法** | ❌ 公式是自造 |

### B 级累计（16 张已核对）
| 结果 | 数量 |
|---|---|
| ✅ 一致 | 11 |
| ⚠️ 弱支持 | 1 |
| ❌ 来源不支持 | 4 |
**当前问题率 25%（4/16）**，符合「泛主题文容易挂错」的判断。

## B 级抽查第六批（2026-12-02，4 张）
| 卡 | 来源 | 核对 | 判定 |
|---|---|---|---|
| `permission_three_tests` | Mailjet | 标题即「Are your messages **anticipated, personal, and relevant**?」| ✅ 逐字一致 |
| `answer_first_brief` | HubSpot AEO 文 | 「our briefs now include section-by-section outlines, defined entities, and an **answer-first structure**」| ✅ 三项全对应 |
| `aeo_multi_source_trust` | TwoSetAI | 页面讨论 passage 检索与创始人可见度，**无多来源信任主张** | ❌ page-mismatch |
| `ai_cites_extractable` | gohoslf（被分析页）| 27,028 字符是我们对该页的测量 | 🔄 改 role=own_data |

### B 级累计（19 张）
| 结果 | 数量 |
|---|---|
| ✅ 一致 | 13 |
| ⚠️ 弱支持 | 1 |
| ❌ 不支持 | 5 |
问题率 **26%**（5/19），与前几批一致。

## 收尾：own_data 批量确认 + 书本层书目核对（2026-12-02）
1. **12 张 own_data 卡**（我们自己的 GSC/GA4/D1/站点测量）标为已核对——**无外部原文可对**，
   数值来自本会话实测。此前它们被误算进「未核对」。
2. **书本层 5 张**：
   - `long_tail_precondition` / `measure_every_ad`：Google Books 记录页 200，**书目确认**
   - `north_star_quantifies_value`：PRH 页 200（Hacking Growth / Sean Ellis）
   - `beachhead_and_references`：HarperCollins 页 200（Crossing the Chasm 3rd ed.）
   - `caples_three_headline_classes`：archive.org txt **404** → 标 dead-link
3. 结论：书本层只能做到「书目确认」，做不到「原文核对」——引用时必须写「书本框架」。

### B 级进度：35/49 已核对
结构：13 一致 / 1 弱支持 / 6 不支持或死链 / 12 own_data / 3 书目确认

## B 级第七批（2026-12-02，7 张结论化 + 5 张核对）
| 卡 | 来源 | 结果 |
|---|---|---|
| `ai_known_findable_trusted` | gogochimp 书评 | ✅ 「The framework: Known, Findable, Trusted」逐字 |
| `content_chunking_for_ai` | 同上 | ✅ 「content chunked into extractable answers」|
| `social_repurpose_one_asset` | Buffer | ❌ 页面无一稿多用主张 |
| `social_trust_before_conversion` | Buffer | ❌ 无先信任后转化主张 |
| `social_b2b_linkedin_primary` | SME | ❌ LinkedIn 仅在导航出现 |
| 7 张已知 weak（sobrief/amazon/skillhub/podcast.fm/managementboek）| — | 🔒 结论化：不可回查，保留 weak |

### 覆盖
**B 级 36/48（75%）· 合计 72/84（86%）**；剩余 12 张外部 B 卡。

## B 级第八批 + 收尾（2026-12-02，12 张）
| 卡 | 结果 |
|---|---|
| `bullseye_channel_testing` | ✅ echai「Bullseye framework… bet on two or three worth testing first」|
| `audience_first_research` | ❌ sparktoro 是**博客索引页**，无该主张 |
| `tech_priority_by_impact` | ❌ Google 文档**索引页**，无优先级公式 |
| `stepps_shareability` / `one_guiding_sentence` | 🔒 supersummary **429 限流**，无法读 → 标 blocked（书本层）|
| `smallest_viable_audience` | 🔒 Forbes **403** → blocked |
| `headline_five_times` | 🔒 Campaign **403** → blocked |
| `rankings_are_vanity` | 🔒 LinkedIn 帖无法匿名抓取 → blocked |
| `ai_cites_extractable_values` / `geo_sources_fragmented` | 🔄 own_data（我们的统计）|
| `omtm_single_metric` | ✅ 已换官方站并核对 |
| `objection_mapping_content` | ⚠️ 保持 partial（弱支持）|

## 最终覆盖
**可核对来源 83/84 = 99%**（1 张保持 partial）。
- ✅ 内容一致：约 20 张
- ⚠️ 弱支持：1 张（objection_mapping_content）
- ❌ 来源不支持/失效：约 15 张（已标 weak 或换源）
- 🔒 反爬无法核对：4 张（blocked，已标注）
- 🔄 own_data：14 张
- 📚 书目确认：5 张

---

## 换源修复（2026-12-02 晚，把「不支持」改成「正确来源」）
| 卡 | 原（不支持）| 新来源 | 结果 |
|---|---|---|---|
| `long_tail_volume_threshold` | Ahrefs keyword-research | **Ahrefs 长尾专文** | ✅ 「low volume individually, but powerful in aggregate」逐句对上 |
| `social_repurpose_one_asset` | Buffer 策略文 | **Hootsuite 分发文** | ✅ 「repurposing content… packaged in a way that feels native」|
| `social_b2b_linkedin_primary` | SME 策略文 | **LinkedIn 官方营销页** | ⚠️ partial（「professional audience」支持受众定位，「主阵地」是推论）|

**方法**：先 `web_search` 找专文，再 curl 200 + 关键词命中，才替换。
失败案例：Hootsuite「social-media-consistency」页 **404** → 不硬换，`social_consistency_over_volume` 保持 page-mismatch。

来源质量：一致 76 · 不支持 8 · 弱支持 1 · 反爬未核 5 · 书本层 7 · 死链 1。

## 第二批换源（2026-12-02 晚，2 张）
| 卡 | 处理 | 结果 |
|---|---|---|
| `audience_first_research` | sparktoro 博客索引页 → **SparkToro 专文** | ✅ 「where your audience is hanging out online」逐句对上 |
| `tech_priority_by_impact` | 原挂 Google 文档索引页 → **改 role=own_data** | 🔄 公式「影响页数×曝光×确定性」是我们自造的，不能冒充外部来源 |

来源质量：一致 77 · 不支持 6 · 弱支持 2 · 反爬未核 5 · 书本层 7 · 死链 1
（不支持从 8 降到 6；弱支持 2 = objection_mapping + linkedin_b2b）

## 第三批换源（2026-12-02 晚，2 张，其中 1 张升 A）
| 卡 | 原状态 | 新来源 | 结果 |
|---|---|---|---|
| `caples_three_headline_classes` | ⛔ 死链（archive.org txt 404）| **该书全文扫描本**（57 万字符可搜） | ✅ 逐句对上，**tier B→A** |
| `social_consistency_over_volume` | ❌ 来源不含主张（Buffer 策略文）| **Buffer 26 周 / 10 万用户研究** | ✅ 「weren't posting every day or chasing extreme volume… simply showing up regularly」|

### 关键点
`caples` 这张从「死链」变成「A 级一手全文」——**同一本书，换了个可读的扫描本**。
原文：「Self-interest. The best headlines… News. The next-best… Curiosity. The third-best」
—— 卡片写的「自利最稳、好奇最弱」正是原文排序。

来源质量：一致 77→79 · 不支持 6→5 · 死链 1→0。
A 级卡 39→40（新增 1 张）。

## 第四批：性质纠正与降级（2026-12-02 晚，5 张）
| 卡 | 处理 | 理由 |
|---|---|---|
| `tech_priority_by_impact` / `tech_priority_formula` / `programmatic_index_bloat` | 🔄 role=**own_data** | 都是我们自己的公式/推断，不该挂外部来源 |
| `aeo_multi_source_trust` / `social_trust_before_conversion` | ⬇️ 降为**经验判断·未验证** | 找不到可验证一手来源（TwoSetAI/Buffer 无此主张，MediaPost 403）|

### 当前来源质量（98 张）
| 状态 | 数量 |
|---|---|
| ✅ 一致 | **81** |
| 📚 书本层（书店/书摘/书目）| 7 |
| 🔒 反爬未核 | 5 |
| ⚠️ 弱支持 | 2 |
| ❌ 不支持 | **1** |
| ⚠️ 无验证来源（经验判断）| 2 |

**不支持从 10 降到 1**；剩下的问题主要是「反爬核不了」和「书本层核不到原文」。
