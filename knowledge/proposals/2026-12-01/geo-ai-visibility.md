<!-- 提案：geo-ai-visibility · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ai_overviews_unique_value, search_intent_three_cs, long_tail_volume_threshold, objection_mapping_content, ai_known_findable_trusted, content_chunking_for_ai, ai_summary_click_collapse, geo_methods_domain_specific -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### ai_overviews_unique_value · seo_geo
- **主张**：Google 官方指出：为受众创造独特、非商品化的内容，长期看比任何其他建议都更能影响站点在生成式 AI 搜索中的表现。
- **适用条件**：GEO / AI 引用优化相关的一切动作
- **反例条件**：若站点内容本身就是聚合/转载（无独有内容），此条不适用于该页
- **对 ANARI 的动作**：GEO 投入优先做“只有我们能产出”的资产（实测数据集/DOI/原始测量），而不是改写别人的综述
- **出处**：Google Search Central · https://developers.google.com/search/docs/fundamentals/ai-optimization-guide（tier A）

### search_intent_three_cs · keyword_strategy
- **主张**：搜索意图是内容策略的起点；Ahrefs 用“三种 C（内容类型、格式、角度）”对齐意图，且许多关键词同时具备多重意图。
- **适用条件**：选题与页面类型决策
- **反例条件**：若关键词数据缺失（低流量站被匿名化），只能靠 SERP 现状与自家点击数据判断，不能照搬工具分类
- **对 ANARI 的动作**：每个选题必须写清：SERP 现有内容类型/格式/角度，以及我们凭什么做得更好；写不出就换词
- **出处**：Ahrefs · https://ahrefs.com/blog/search-intent/（tier B）

### long_tail_volume_threshold · keyword_strategy
- **主张**：长尾词单个搜索量很低，但聚合起来可贡献可观流量；因其竞争小，是低权重站的现实起点。
- **适用条件**：新站或权重低的站（我们 DR 低、位次 20 名）
- **反例条件**：若品类搜索总量本身极小（如超细分工业件），长尾聚合也不足，需要换渠道而非换词
- **对 ANARI 的动作**：选题评审时不再以单月搜索量为淘汰依据；改为”该词对应的决策问题是否真实存在 + 我们能否给出唯一答案“
- **出处**：Ahrefs · https://ahrefs.com/blog/keyword-research/（tier B）

### objection_mapping_content · social
- **主张**：内容应先映射目标受众的疑虑与反对意见，再谈价值主张；否则信息对不上决策阶段。
- **适用条件**：B2B 长决策链（我们的 6–18 个月项目周期）
- **反例条件**：若受众尚未意识到问题（早期市场），应先做教育内容而非答疑内容
- **对 ANARI 的动作**：内容 brief 增加”反对意见“字段：这页要打消哪个具体疑虑（价格/交期/并网/售后），写不出不发
- **出处**：Social Media Examiner · https://www.socialmediaexaminer.com/social-media-marketing-strategy/（tier B）

### ai_known_findable_trusted · seo_geo
- **主张**：AI 引擎在推荐品牌前评估三件事：实体是否清晰（Known）、是否可被抓取与结构化（Findable）、是否有可信来源引用（Trusted）。
- **适用条件**：GEO 优化动作排序
- **反例条件**：若品牌在新市场尚无任何实体信号，仅做结构化不足以被引用
- **对 ANARI 的动作**：GEO 工作按 Known→Findable→Trusted 三段自查，缺哪段补哪段，不要只做 schema
- **出处**：Chris McCarron《CITED》公开书评 · https://www.gogochimp.com/blog/best-ai-seo-books-2026（tier B）

### content_chunking_for_ai · seo_geo
- **主张**：内容要做得可被切片引用：把答案做成可独立提取的段落或表格，而不是长文一段到底。
- **适用条件**：所有面向 AI 引用的页面
- **反例条件**：若页面是深度报告（需要上下文才能理解），强行切片会失真
- **对 ANARI 的动作**：重点页加”直接回答“块：3–5 句独立成段 + 一张决策表，便于被 AI 摘取
- **出处**：Chris McCarron《CITED》公开书评 · https://www.gogochimp.com/blog/best-ai-seo-books-2026（tier B）

### ai_summary_click_collapse · seo_geo
- **主张**：出现 AI 摘要的搜索页，用户点击结果链接的比例为 8%（无摘要时 15%，摘要内引用点击仅 1%）。
- **适用条件**：所有自然搜索 KPI 解读与 GEO 目标设定
- **反例条件**：若目标市场 AI 摘要渗透率低，点击衰减幅度会小得多
- **对 ANARI 的动作**：周报把曝光涨而点击不涨列为可解释状态而非事故；GEO 的 KPI 改为被引次数与被正确归因
- **出处**：Pew Research Center（900 人浏览数据，2025-07） · https://www.pewresearch.org/short-reads/2025/07/22/google-users-are-less-likely-to-click-on-links-when-an-ai-summary-appears-in-the-results/（tier A）

### geo_methods_domain_specific · seo_geo
- **主张**：GEO 论文提出黑盒优化框架（引用来源、引用原话、加统计数字、权威口吻等），但明确指出这些策略效果因领域而异。
- **适用条件**：AI 引用优化方法选择
- **反例条件**：若品类内没有可引用的权威标准或事实数据，这些方法无从落地
- **对 ANARI 的动作**：GEO 方法必须在我们品类自测：一次只上一种表达优化，用 geo_audit 对比被引次数
- **出处**：arXiv 2311.09735 GEO: Generative Engine Optimization (KDD 2024) · https://arxiv.org/abs/2311.09735（tier A）
