<!-- 提案：seo-keyword-cluster · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：long_tail_precondition, keyword_worksheet_mapping, gsc_topic_coverage_gap -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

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

### gsc_topic_coverage_gap · keyword_strategy
- **主张**：GSC 的查询词可见度低不等于没有数据可用；页面维度能显示「哪些页面有展示但无点击」，这比查询词更能指导选题。
- **适用条件**：低流量站的选题依据
- **反例条件**：若站点日点击 >1000，查询词维度可用，应优先用查询词
- **对 ANARI 的动作**：选题会先看「有展示零点击」清单（当前 21 页），优先修这些页的标题与首段，而不是新增内容
- **出处**：我们的 GSC 实测（2026-11-24：查询词仅覆盖 41% 曝光） · https://www.anaricharge.com/（tier A）
