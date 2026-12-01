<!-- 提案：programmatic-seo · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：scaled_content_abuse, programmatic_index_bloat, doorway_abuse, long_tail_precondition, keyword_worksheet_mapping -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### scaled_content_abuse · seo_geo
- **主张**：为操纵排名而大规模生成页面（而非为用户提供价值）属 scaled content abuse，会被人工处置。
- **适用条件**：任何 pSEO / 页面工厂 / 批量生成计划
- **反例条件**：若每页都有独立的、可核对的用户价值（数据、工具、决策依据），则不构成 scale abuse
- **对 ANARI 的动作**：页面工厂上线前必须逐页回答：这页给谁解决什么问题、有什么别处没有的可核对事实；答不出不发
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### programmatic_index_bloat · seo_geo
- **主张**：把大量无独立价值的归档页（标签页/薄页）主动放进 sitemap 并允许索引，会摊薄抓取预算并拉低站点平均质量判断。
- **适用条件**：站点结构审查（对照 2026-11-27 anariev 审阅结论）
- **反例条件**：若归档页确有独立搜索需求（如高流量标签），可保留但需独立内容与内链
- **对 ANARI 的动作**：每季度审 sitemap：把零点击、无独立价值的归档页移出 sitemap 或改 noindex,follow；记录移出前后的索引数
- **出处**：Google Search Central（spam policies: scaled content / thin） · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### doorway_abuse · seo_geo
- **主张**：为相似查询批量造页并把人导到中间页（doorway abuse）属垃圾策略。
- **适用条件**：程序化页面与国别页矩阵
- **反例条件**：若每页直接给出该查询的完整答案（无中间跳转），不属 doorway
- **对 ANARI 的动作**：pSEO 规则加一条：页面必须是最终答案页，禁止”先落地再跳转“的两段式设计
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### long_tail_precondition · seo_geo
- **主张**：长尾的合计价值可以超过头部，但前提是检索与分发成本接近于零，且这些细分需求真实存在。
- **适用条件**：长尾页矩阵扩展
- **反例条件**：若细分需求本身不存在（无搜索、无社区、无采购记录），长尾页只是自我制造的库存
- **对 ANARI 的动作**：新增长尾页前必须有一个需求证据：GSC 展示、论坛提问或销售记录；三者皆无则不发
- **出处**：Chris Anderson《The Long Tail》出版方简介 · https://books.google.com.sg/books?id=-TEJHt3rB40C（tier B）

### keyword_worksheet_mapping · keyword_strategy
- **主张**：关键词工作表是核心资产：每个高价值词必须映射到唯一页面，否则会自我竞争（蚕食）。
- **适用条件**：选题与页面规划
- **反例条件**：若站点页面数极少（<20），映射关系可临时口头维护
- **对 ANARI 的动作**：建立 keyword→URL 单值映射表并纳入门禁：同一主词出现两个页面即报错
- **出处**：Jason McDonald《SEO Workbook》公开简介 · https://www.amazon.co.uk/SEO-Fitness-Workbook-Optimization-Success/dp/1492740918（tier B）
