<!-- 提案：keywords · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：search_intent_three_cs, long_tail_volume_threshold, mining_audience_conversations, query_intent_commercial_split -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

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

### mining_audience_conversations · keyword_strategy
- **主张**：从目标受众聚集的行业论坛、群组与问答站的真实讨论里挖关键词，能拿到工具里没有的需求词。
- **适用条件**：工业品类（客户用词与厂商用词差异大）
- **反例条件**：若该行业无公开讨论社区（如纯政府采购），此法失效，需靠招标文件与销售访谈
- **对 ANARI 的动作**：每月从 Quora/Reddit/行业论坛抓 20 条真实提问，沉淀成”客户原话词表“，与工具词表合并
- **出处**：Ahrefs · https://ahrefs.com/blog/keyword-research/（tier B）

### query_intent_commercial_split · keyword_strategy
- **主张**：查询意图可分为商业与非商业两类，且意图层级可从查询日志中学习；把两类混在同一内容策略里会同时做不好。
- **适用条件**：选题的商业意图分层
- **反例条件**：若品类检索量极小（每词每月个位数），意图分层没有统计意义，只能靠人工判断
- **对 ANARI 的动作**：选题队列强制标注「商业/非商业」；商业页配报价与交期，非商业页配教育与工具，不混写
- **出处**：JointMap: Joint Query Intent Understanding (SIGIR 2020, arXiv 2005.13783) · https://arxiv.org/abs/2005.13783（tier A）
