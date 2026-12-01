<!-- 提案：seo-audit · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：crawlable_anchors, cloaking_prohibition, tech_priority_by_impact, tech_priority_formula -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### crawlable_anchors · link_building
- **主张**：Google 只能抓取带 href 的 <a> 元素；锚文本应让读者与搜索引擎都能理解目标页内容。
- **适用条件**：内链建设与模板改动
- **反例条件**：若链接由 JS 事件驱动且无 href，则不被视为可抓取链接（这是常见事故，不构成例外）
- **对 ANARI 的动作**：内链审计增加一条：所有内链必须是 <a href>；锚文本禁用“click here/了解更多”这类无描述文本
- **出处**：Google Search Central · https://developers.google.com/search/docs/crawling-indexing/links-crawlable（tier A）

### cloaking_prohibition · seo_geo
- **主张**：对用户与搜索引擎呈现不同内容（cloaking）属于明令禁止的操纵行为，会被处置。
- **适用条件**：任何按 UA/地理位置/登录态差异化呈现内容的实现
- **反例条件**：若差异化是为合规或本地化且双方内容等价（如语言版本），不构成 cloaking
- **对 ANARI 的动作**：上线任何 UA/IP 分流、A/B 隐藏内容前，检查两种视角的内容是否等价；FAQ 隐藏式折叠不算 cloaking
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### tech_priority_by_impact · seo_geo
- **主张**：技术 SEO 问题应按影响页面数乘以该页曝光排序，而不是按报错数量排序。
- **适用条件**：技术审计与修复排期
- **反例条件**：小站（少于 30 页）逐条修即可，排序收益不明显
- **对 ANARI 的动作**：把现有审计项按”影响页数 × 曝光“重排，取前 3 项作为 12 月唯一技术工作
- **出处**：技术 SEO 实战手册 + Google Search Central · https://developers.google.com/search/docs（tier B）

### tech_priority_formula · seo_geo
- **主张**：技术 SEO 优先级 = 影响页数 × 这些页曝光 × 问题确定性；只做前 3 项，其余进 backlog。
- **适用条件**：技术审计与修复排期
- **反例条件**：站点少于 50 页或存在人工处置时，先修处置项与明显阻断项
- **对 ANARI 的动作**：把审计项按公式重排，12 月只做前 3 项；其余不并行
- **出处**：HTTP Archive Web Almanac 2024 SEO + Google Search Central · https://almanac.httparchive.org/en/2024/seo（tier B）
