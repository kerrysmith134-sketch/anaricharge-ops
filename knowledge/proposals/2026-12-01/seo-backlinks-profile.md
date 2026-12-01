<!-- 提案：seo-backlinks-profile · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：link_spam_definition, nofollow_usage, site_reputation_abuse -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### link_spam_definition · link_building
- **主张**：以操纵排名为主要目的而创建指向或来自某站点的链接，属 Google 明令的 link spam，包括买链接与大规模交换。
- **适用条件**：任何外链获取方案在立项前均适用；尤其适用于第三方代理提出的批量外链
- **反例条件**：若外链是编辑自发引用（无付费、无交换、无模板批量），则不在此列
- **对 ANARI 的动作**：在本站与外联流程中禁止付费链接/PBN/代理跳转；对外链供应商要求逐条披露付费与否
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### nofollow_usage · link_building
- **主张**：nofollow 应只用于不信任的来源，不应给站点所有外链都加 nofollow。
- **适用条件**：外链属性策略
- **反例条件**：付费/赞助/用户生成内容链接仍须 nofollow 或 sponsored（合规优先于本条）
- **对 ANARI 的动作**：媒体投稿/合作获得的正常编辑链接保持 dofollow；只在付费与 UGC 场景使用 nofollow/sponsored
- **出处**：Google Search Central · https://developers.google.com/search/docs/crawling-indexing/links-crawlable（tier A）

### site_reputation_abuse · seo_geo
- **主张**：把第三方内容发在宿主站上、主要借用宿主的既有排名信号（site reputation abuse）属可被处置的行为。
- **适用条件**：任何 sponsored/合作内容、客座文章、代发稿
- **反例条件**：若第三方内容有独立编辑价值且宿主有实质编辑参与，风险大幅降低
- **对 ANARI 的动作**：拒绝任何”付费代发到别人站“与”收钱发到我们站“的合作；投稿只接受编辑价值明确的
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）
