<!-- 提案：seo-content-brief · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：people_first_content, keyword_stuffing, one_guiding_sentence, answer_first_brief, question_title_match -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### people_first_content · seo_geo
- **主张**：内容应主要为读者创建，而不是为操纵排名创建；评估方法之一是自问一系列“是否为人而写”的问题。
- **适用条件**：所有内容立项与改版
- **反例条件**：若内容确有读者价值但同时优化了搜索表现，仍属 people-first（不因优化而否定）
- **对 ANARI 的动作**：每篇内容写作前在 brief 里写死：目标读者、读者带着什么问题来、读完能做什么；三者缺一不写
- **出处**：Google Search Central · https://developers.google.com/search/docs/fundamentals/creating-helpful-content（tier A）

### keyword_stuffing · seo_geo
- **主张**：为操纵排名在页面堆砌关键词（含不自然的列表/重复）属 keyword stuffing。
- **适用条件**：标题、正文、alt、内链锚文本
- **反例条件**：若关键词自然出现在解释性语境中（如术语表），不构成堆砌
- **对 ANARI 的动作**：内容门禁增加”关键词密度与重复检查“：同一主词在一页出现次数超过合理问答需要即报警
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### one_guiding_sentence · online_marketing
- **主张**：写作前先把核心观点压缩成一句指导句，再展开；写不出这一句就不要开始写。
- **适用条件**：内容 brief 与所有长文
- **反例条件**：技术规格类页面需要精确陈述，戏剧化会损害可信度
- **对 ANARI 的动作**：内容 brief 增加必填字段：一句话核心观点；空着不许开工
- **出处**：Ann Handley《Everybody Writes》公开摘要 · https://www.supersummary.com/everybody-writes/summary/（tier B）

### answer_first_brief · seo_geo
- **主张**：AEO 内容 brief 应包含逐节大纲、明确定义的实体与“答案先行”结构，而不是先写背景再给结论。
- **适用条件**：内容 brief 模板
- **反例条件**：深度技术长文（如并网计算）需要前置假设，答案先行会失真
- **对 ANARI 的动作**：内容 brief 增加三字段：逐节大纲、必须定义的实体、答案先行段（H1 后 200 字内）
- **出处**：HubSpot Marketing Blog（2026-11-30，AEO content strategy） · https://blog.hubspot.com/marketing/aeo-content-strategy（tier B）

### question_title_match · seo_geo
- **主张**：站内对比显示：标题与段落「贴近用户实际提问措辞」的页面更容易被 AI 引用；FAQ 块、结构化数据、摘要框、页面速度的效应只在跨站对比时出现，站内几乎看不出。
- **适用条件**：同一站点内的页面优化（我们 318 页的处境）
- **反例条件**：若站点很小（<10 页）或内容高度同质，站内对比样本不足，该结论无法复现
- **对 ANARI 的动作**：标题与首段改用客户原话措辞（从 Quora/Reddit/询盘 payload 抓真实提问），而不是内部术语；schema 保持门禁最小集
- **出处**：Chen & Koudas《What Drives AI Citations?》(arXiv 2610.15033)，158,099 条回答 / 468,037 次引用 · https://arxiv.org/abs/2610.15033（tier A）
