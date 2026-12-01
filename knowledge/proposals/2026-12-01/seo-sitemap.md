<!-- 提案：seo-sitemap · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：programmatic_index_bloat -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### programmatic_index_bloat · seo_geo
- **主张**：把大量无独立价值的归档页（标签页/薄页）主动放进 sitemap 并允许索引，会摊薄抓取预算并拉低站点平均质量判断。
- **适用条件**：站点结构审查（对照 2026-11-27 anariev 审阅结论）
- **反例条件**：若归档页确有独立搜索需求（如高流量标签），可保留但需独立内容与内链
- **对 ANARI 的动作**：每季度审 sitemap：把零点击、无独立价值的归档页移出 sitemap 或改 noindex,follow；记录移出前后的索引数
- **出处**：Google Search Central（spam policies: scaled content / thin） · https://developers.google.com/search/docs/essentials/spam-policies（tier A）
