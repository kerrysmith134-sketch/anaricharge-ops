<!-- 提案：internal-linking · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：crawlable_anchors -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### crawlable_anchors · link_building
- **主张**：Google 只能抓取带 href 的 <a> 元素；锚文本应让读者与搜索引擎都能理解目标页内容。
- **适用条件**：内链建设与模板改动
- **反例条件**：若链接由 JS 事件驱动且无 href，则不被视为可抓取链接（这是常见事故，不构成例外）
- **对 ANARI 的动作**：内链审计增加一条：所有内链必须是 <a href>；锚文本禁用“click here/了解更多”这类无描述文本
- **出处**：Google Search Central · https://developers.google.com/search/docs/crawling-indexing/links-crawlable（tier A）
