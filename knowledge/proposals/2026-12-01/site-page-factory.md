<!-- 提案：site-page-factory · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：scaled_content_abuse, doorway_abuse, visual_hierarchy_three_levers -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### scaled_content_abuse · seo_geo
- **主张**：为操纵排名而大规模生成页面（而非为用户提供价值）属 scaled content abuse，会被人工处置。
- **适用条件**：任何 pSEO / 页面工厂 / 批量生成计划
- **反例条件**：若每页都有独立的、可核对的用户价值（数据、工具、决策依据），则不构成 scale abuse
- **对 ANARI 的动作**：页面工厂上线前必须逐页回答：这页给谁解决什么问题、有什么别处没有的可核对事实；答不出不发
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### doorway_abuse · seo_geo
- **主张**：为相似查询批量造页并把人导到中间页（doorway abuse）属垃圾策略。
- **适用条件**：程序化页面与国别页矩阵
- **反例条件**：若每页直接给出该查询的完整答案（无中间跳转），不属 doorway
- **对 ANARI 的动作**：pSEO 规则加一条：页面必须是最终答案页，禁止”先落地再跳转“的两段式设计
- **出处**：Google Search Central · https://developers.google.com/search/docs/essentials/spam-policies（tier A）

### visual_hierarchy_three_levers · site_building
- **主张**：界面层级用三个杠杆建立：尺寸、字重、颜色；标签等辅助信息不应与主数据竞争视觉权重。
- **适用条件**：官网与落地页的视觉改造
- **反例条件**：数据密集型工具界面压缩层级会降低可读性
- **对 ANARI 的动作**：对询盘页做一次层级审查：主标题/CTA/表单三段必须一眼分层；表单标签降为弱色
- **出处**：Adam Wathan & Steve Schoger《Refactoring UI》官方目录 · https://refactoringui.com/（tier B）
