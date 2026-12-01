<!-- 提案：seo-geo · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ai_overviews_unique_value, cloaking_prohibition, rankings_are_vanity, tech_priority_by_impact, trend_not_single_week, tech_priority_formula, four_jobs_of_seo, seo_four_jobs_order -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### ai_overviews_unique_value · seo_geo
- **主张**：Google 官方指出：为受众创造独特、非商品化的内容，长期看比任何其他建议都更能影响站点在生成式 AI 搜索中的表现。
- **适用条件**：GEO / AI 引用优化相关的一切动作
- **反例条件**：若站点内容本身就是聚合/转载（无独有内容），此条不适用于该页
- **对 ANARI 的动作**：GEO 投入优先做“只有我们能产出”的资产（实测数据集/DOI/原始测量），而不是改写别人的综述
- **出处**：Google Search Central · https://developers.google.com/search/docs/fundamentals/ai-optimization-guide（tier A）

### cloaking_prohibition · seo_geo
- **主张**：对用户与搜索引擎呈现不同内容（cloaking）属于明令禁止的操纵行为，会被处置。
- **适用条件**：任何按 UA/地理位置/登录态差异化呈现内容的实现
- **反例条件**：若差异化是为合规或本地化且双方内容等价（如语言版本），不构成 cloaking
- **对 ANARI 的动作**：上线任何 UA/IP 分流、A/B 隐藏内容前，检查两种视角的内容是否等价；FAQ 隐藏式折叠不算 cloaking
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### rankings_are_vanity · seo_geo
- **主张**：排名是虚荣指标；应衡量能带来转化的流量与资产价值。
- **适用条件**：所有 SEO 汇报与验收
- **反例条件**：若站点处于纯曝光铺量阶段（无转化路径），排名仍是早期代理指标
- **对 ANARI 的动作**：周报首行改为”有效流量（有询盘或工具使用的会话）“，排名降为第二屏
- **出处**：Eli Schwartz《Product-Led SEO》公开摘要 · https://www.linkedin.com/posts/ahmedtheawan_product-led-seo-by-eli-schwartz-complete-activity-7432546659059814400-LJsK（tier B）

### tech_priority_by_impact · seo_geo
- **主张**：技术 SEO 问题应按影响页面数乘以该页曝光排序，而不是按报错数量排序。
- **适用条件**：技术审计与修复排期
- **反例条件**：小站（少于 30 页）逐条修即可，排序收益不明显
- **对 ANARI 的动作**：把现有审计项按”影响页数 × 曝光“重排，取前 3 项作为 12 月唯一技术工作
- **出处**：技术 SEO 实战手册 + Google Search Central · https://developers.google.com/search/docs（tier B）

### trend_not_single_week · seo_geo
- **主张**：判断涨跌要看趋势与分组，不要用单页单周数字下结论。
- **适用条件**：周报与复盘口径
- **反例条件**：若站点流量极大（日均点击>1000），单周波动缩小，可在周级下结论
- **对 ANARI 的动作**：周报统一用 4 周移动窗口 + 分组份额，单周数字只作参考并标注样本量
- **出处**：Eric Enge《The Art of SEO》出版方简介 · https://www.managementboek.nl/boek/9781098102616（tier B）

### tech_priority_formula · seo_geo
- **主张**：技术 SEO 优先级 = 影响页数 × 这些页曝光 × 问题确定性；只做前 3 项，其余进 backlog。
- **适用条件**：技术审计与修复排期
- **反例条件**：站点少于 50 页或存在人工处置时，先修处置项与明显阻断项
- **对 ANARI 的动作**：把审计项按公式重排，12 月只做前 3 项；其余不并行
- **出处**：HTTP Archive Web Almanac 2024 SEO + Google Search Central · https://almanac.httparchive.org/en/2024/seo（tier B）

### four_jobs_of_seo · seo_geo
- **主张**：SEO 可归为四件事：页面与主题相关、可被抓取索引、内容与结构强化主题、获取外部引用；有先后顺序。
- **适用条件**：SEO 工作排序
- **反例条件**：站点被人工处置时先修处置，顺序重排
- **对 ANARI 的动作**：把现有 7 道门禁映射到这四件事，标出哪件事没有对应动作（预计“外部引用”最弱）
- **出处**：Will Coombe《3 Months to No. 1》公开摘要 · https://sobrief.com/books/3-months-to-no-1（tier B）

### seo_four_jobs_order · keyword_strategy
- **主张**：搜索增长可归为四件事且有序：页面与主题相关 → 可被抓取索引 → 内容与结构强化主题 → 获取外部引用。
- **适用条件**：工作排序与资源分配
- **反例条件**：站点被人工处置时先修处置，顺序重排
- **对 ANARI 的动作**：把四件事映射到现有门禁，标出无对应动作的一件（预计是外部引用），作为下季度唯一缺口
- **出处**：Will Coombe《3 Months to No. 1》公开摘要 · https://sobrief.com/books/3-months-to-no-1（tier B）
