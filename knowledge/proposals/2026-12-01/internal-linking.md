<!-- 提案：internal-linking · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：crawlable_anchors, link_relevance_over_volume -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### crawlable_anchors · link_building
- **主张**：Google 只能抓取带 href 的 <a> 元素；锚文本应让读者与搜索引擎都能理解目标页内容。
- **适用条件**：内链建设与模板改动
- **反例条件**：若链接由 JS 事件驱动且无 href，则不被视为可抓取链接（这是常见事故，不构成例外）
- **对 ANARI 的动作**：内链审计增加一条：所有内链必须是 <a href>；锚文本禁用“click here/了解更多”这类无描述文本
- **出处**：Google Search Central · https://developers.google.com/search/docs/crawling-indexing/links-crawlable（tier A）

### link_relevance_over_volume · link_building
- **主张**：外链的价值首先取决于相关性：来自同主题站点的少量链接，优于大量无关站点的链接。
- **适用条件**：外链策略与供应商筛选
- **反例条件**：若目标市场媒体生态极小（单一行业刊物），相关链接天然有限，需转向行业组织与标准机构
- **对 ANARI 的动作**：外链 SOP 第一道筛改为「该站是否报道同主题」；不相关的投稿机会直接放弃，不追数量
- **出处**：Julien Coquet《Link Building Mastery》公开简介 · https://www.amazon.com.au/Link-Building-Mastery-Authority-Backlinks/dp/B094VR58YP（tier B）
