<!-- 提案：geo-ai-visibility · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ai_overviews_unique_value, search_intent_three_cs, long_tail_volume_threshold, objection_mapping_content, ai_known_findable_trusted, content_chunking_for_ai, ai_summary_click_collapse, geo_methods_domain_specific, aeo_multi_source_trust, retrieval_beats_schema, answer_first_brief, citation_without_brand, links_from_assets, question_title_match, retrieval_dominates_citation, citation_absorption, geo_rewrites_can_degrade -->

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

### aeo_multi_source_trust · seo_geo
- **主张**：AI 系统对品牌的信任来自多个独立来源的一致说法；孤立的自述会被弱化或丢弃。
- **适用条件**：被 AI 引用的信任层建设
- **反例条件**：品牌尚无任何第三方提及时，归因句式无处可引
- **对 ANARI 的动作**：把“22 国 100+ 客户”做成可被第三方引用的证据（案例页 + 数据集 + 行业媒体提及），而不是只写在官网上
- **出处**：Rodrigo Stockebrand《Answer Engine Optimization》公开解读 · https://www.twosetai.com/blogs/what-ai-engines-hear-when-a-founder-speaks/（tier B）

### retrieval_beats_schema · seo_geo
- **主张**：页面属性只能解释站内引用差异的 2.8%，而「是否被该引擎检索召回」解释 32%；在跨站对比中 FAQ/schema 看似有效，在站内对比里几乎无效。
- **适用条件**：AI 引用优化投入排序
- **反例条件**：该研究用 API 回放而非完整消费者界面，结论可能不完全等同真实 AI 产品；若后续一手实验推翻则作废
- **对 ANARI 的动作**：GEO 预算先投“可被抓取 + 主题深度”，schema 只做门禁要求的最小集，不再加码结构化
- **出处**：Chen & Koudas《What Drives AI Citations?》(arXiv 2610.15033) · https://arxiv.org/abs/2610.15033（tier A）

### answer_first_brief · seo_geo
- **主张**：AEO 内容 brief 应包含逐节大纲、明确定义的实体与“答案先行”结构，而不是先写背景再给结论。
- **适用条件**：内容 brief 模板
- **反例条件**：深度技术长文（如并网计算）需要前置假设，答案先行会失真
- **对 ANARI 的动作**：内容 brief 增加三字段：逐节大纲、必须定义的实体、答案先行段（H1 后 200 字内）
- **出处**：HubSpot Marketing Blog（2026-11-30，AEO content strategy） · https://blog.hubspot.com/marketing/aeo-content-strategy（tier B）

### citation_without_brand · seo_geo
- **主张**：站点可以在品牌未被点名的情况下被 AI 引用；因此“被引”与“被正确归因”是两个不同指标，必须分开测量。
- **适用条件**：GEO 度量设计
- **反例条件**：若目标是品牌认知而非流量，被引无归因的价值有限，需另设指标
- **对 ANARI 的动作**：geo_audit 增加两列：是否被引 / 是否点名 ANARI；两个数字分别汇报，不合并
- **出处**：Growth Memo（Kevin Indig，引用其 Semrush 合作研究） · https://www.growth-memo.com/p/ai-search-meta-analysis-q4-2026（tier B）

### links_from_assets · link_building
- **主张**：可持续的外链来自可被引用的资产与真实关系，模板化群发的效率低且损伤品牌。
- **适用条件**：外链获取方式选择
- **反例条件**：若已有强势媒体关系（记者主动采访），模板化问题不适用
- **对 ANARI 的动作**：外链动作改为「生产 1 个可被引用的数据/工具 → 定向告知 10 个相关媒体」，而不是群发投稿信
- **出处**：Ross Hudgens《Generative Engine Optimization》公开访谈 · https://podcast.fm/search-with-llm-visibility（tier B）

### question_title_match · seo_geo
- **主张**：站内对比显示：标题与段落「贴近用户实际提问措辞」的页面更容易被 AI 引用；FAQ 块、结构化数据、摘要框、页面速度的效应只在跨站对比时出现，站内几乎看不出。
- **适用条件**：同一站点内的页面优化（我们 318 页的处境）
- **反例条件**：若站点很小（<10 页）或内容高度同质，站内对比样本不足，该结论无法复现
- **对 ANARI 的动作**：标题与首段改用客户原话措辞（从 Quora/Reddit/询盘 payload 抓真实提问），而不是内部术语；schema 保持门禁最小集
- **出处**：Chen & Koudas《What Drives AI Citations?》(arXiv 2610.15033)，158,099 条回答 / 468,037 次引用 · https://arxiv.org/abs/2610.15033（tier A）

### retrieval_dominates_citation · seo_geo
- **主张**：页面属性只能解释站内引用差异的 2.8%，而「是否被该引擎自己的检索召回」解释 32%——ChatGPT 引用的每一页都是它自己检索到的页面。
- **适用条件**：GEO 投入排序（先保可被检索，再谈表达优化）
- **反例条件**：若站点已被主流引擎高频召回（检索不是瓶颈），表达优化的相对收益会上升
- **对 ANARI 的动作**：GEO 预算优先保证「能被检索」：可抓取、结构化字段（title/H 标签）、内容主题与查询语义对齐；表达类优化排在后面
- **出处**：Chen & Koudas《What Drives AI Citations?》(arXiv 2610.15033) · https://arxiv.org/abs/2610.15033（tier A）

### citation_absorption · seo_geo
- **主张**：被引不等于被采用：GEO 应分两阶段测量——引用选择（进入答案来源）与引用吸收（页面内容真正支撑答案）。高吸收页通常更长、更结构化、语义更贴合，且含定义/数字/对比/步骤等可提取证据。
- **适用条件**：GEO 度量与内容优化
- **反例条件**：若目标只是品牌曝光（不要求答案使用我们的数据），吸收层测量可省略
- **对 ANARI 的动作**：geo_audit 增加「吸收」判定：被引时答案里是否出现我们的数字/定义/步骤；只有被引但没被采用，算无效引用
- **出处**：From Citation Selection to Citation Absorption (arXiv 2604.25707)，602 prompts / 21,143 引用 · https://arxiv.org/abs/2604.25707（tier A）

### geo_rewrites_can_degrade · seo_geo
- **主张**：在真实检索-重排-生成流水线里，现有 GEO 改写策略大多不实用，甚至会降低检索与重排表现；结构化信息能缓解，但优化必须按流水线阶段分别做。
- **适用条件**：任何 GEO 内容改写实验
- **反例条件**：若引擎流水线不透明且无法测到改写后的检索变化，则只能用小样本 A/B 逐步验证，不能断定会降级
- **对 ANARI 的动作**：GEO 改写一次只动一处（如只改标题措辞），并同时观察 GSC 展示（检索层）与被引（生成层）；检索层掉就回滚
- **出处**：SAGEO Arena (arXiv 2602.12187, KDD 2026) · https://arxiv.org/abs/2602.12187（tier A）
