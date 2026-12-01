<!-- 提案：internal-linking · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：crawlable_anchors, link_relevance_over_volume, anchor_text_precision, wiki_link_editorial_rules -->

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

### anchor_text_precision · link_building
- **主张**：锚文本对检索早期精确率贡献显著，且与正文检索结合可提升整体精确率；但站内链接的锚文本多为导航性（home/next/here），本身信息量低。
- **适用条件**：内链锚文本优化
- **反例条件**：若页面结构本身已高度语义化（标题/摘要清晰），锚文本的边际贡献下降
- **对 ANARI 的动作**：内链锚文本必须描述目标页主题（禁止「了解更多/点击这里」）；每页 ≥3 条入链时，锚文本各异且语义具体
- **出处**：The Importance of Anchor Text for Ad Hoc Search Revisited (2019) + Metzler et al. 2009 · https://www2.kbs.uni-hannover.de/fileadmin/institut/pdf/webscience/2019/The_Importance_of_Anchor_Text_for_Ad_Hoc_Search_Revisited.pdf（tier A）

### wiki_link_editorial_rules · link_building
- **主张**：链接既怕欠链也怕过链：维基百科的编辑规则要求只在读者理解需要时才加链接，锚文本是判断链接相关性的强信号。
- **适用条件**：站内链接密度与结构设计
- **反例条件**：商业站点的读者路径与百科不同（转化导向），可接受更高链接密度
- **对 ANARI 的动作**：内链审计增加上限：单页正文内链 >12 条即检查是否过链（稀释每条链接的价值）
- **出处**：Predicting Links on Wikipedia with Anchor Text Information (SIGIR 2021, arXiv 2105.11734) · https://arxiv.org/abs/2105.11734（tier A）
