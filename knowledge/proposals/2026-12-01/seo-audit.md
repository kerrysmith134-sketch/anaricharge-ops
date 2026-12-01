<!-- 提案：seo-audit · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：crawlable_anchors, cloaking_prohibition -->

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
