<!-- 提案：cro-inquiry · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：people_first_content, keyword_stuffing, objection_mapping_content, krug_cognitive_load, storybrand_two_cta, visual_hierarchy_three_levers, form_fields_over_steps, submit_failure_before_cro, query_intent_commercial_split -->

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

### objection_mapping_content · social
- **主张**：内容应先映射目标受众的疑虑与反对意见，再谈价值主张；否则信息对不上决策阶段。
- **适用条件**：B2B 长决策链（我们的 6–18 个月项目周期）
- **反例条件**：若受众尚未意识到问题（早期市场），应先做教育内容而非答疑内容
- **对 ANARI 的动作**：内容 brief 增加”反对意见“字段：这页要打消哪个具体疑虑（价格/交期/并网/售后），写不出不发
- **出处**：Social Media Examiner · https://www.socialmediaexaminer.com/social-media-marketing-strategy/（tier B）

### krug_cognitive_load · site_building
- **主张**：可用性的判据是完成目标所需的认知努力，而不是点击次数：三次低思考的点击优于一次高思考的点击。
- **适用条件**：官网导航、询盘表单、选型器的交互设计
- **反例条件**：若页面是沉浸式长文，过度简化会让内容显得碎片化
- **对 ANARI 的动作**：询盘表单做一次认知负荷审查：每个字段问”客户需要停下来想吗“，能删就删、能默认就默认
- **出处**：Steve Krug《Don't Make Me Think》公开要点 · https://ixdf.org/literature/article/don-t-make-me-think-key-learning-points-ux-design-for-the-web（tier B）

### storybrand_two_cta · online_marketing
- **主张**：客户是主角、品牌是向导；首屏要说清客户的问题、我们怎么解决、下一步动作，并提供主 CTA 与过渡 CTA。
- **适用条件**：官网首页与落地页首屏
- **反例条件**：若页面目标是纯品牌或招聘，转化导向不适用
- **对 ANARI 的动作**：解冻后重写首页首屏：一句客户问题 + 一句我们的解法 + 主 CTA（要方案）+ 过渡 CTA（下载选型清单）
- **出处**：Donald Miller《Building a StoryBrand》公开解读 · https://www.impactplus.com/learn/what-is-the-storybrand-framework（tier B）

### visual_hierarchy_three_levers · site_building
- **主张**：界面层级用三个杠杆建立：尺寸、字重、颜色；标签等辅助信息不应与主数据竞争视觉权重。
- **适用条件**：官网与落地页的视觉改造
- **反例条件**：数据密集型工具界面压缩层级会降低可读性
- **对 ANARI 的动作**：对询盘页做一次层级审查：主标题/CTA/表单三段必须一眼分层；表单标签降为弱色
- **出处**：Adam Wathan & Steve Schoger《Refactoring UI》官方目录 · https://refactoringui.com/（tier B）

### form_fields_over_steps · site_building
- **主张**：结账流程步骤数对整体表现的影响小于用户需管理的表单字段总数；平均 11.3 个字段、17% 用户因复杂而放弃。
- **适用条件**：询盘表单与选型器设计
- **反例条件**：若表单是合规要求（招标必须提交完整资质），字段无法精简，此时应改分步与暂存
- **对 ANARI 的动作**：询盘表单先减字段到 4 项（邮箱/国家/需求类型/一句话需求），而不是做分步向导
- **出处**：Baymard Institute（2024-06 结账字段研究） · https://baymard.com/blog/checkout-flow-average-form-fields（tier A）

### submit_failure_before_cro · online_marketing
- **主张**：表单的 submit_failure 事件必须拆成两类：**前端校验拦截**（用户漏填必填项，属正常防护）与**服务端拒绝/超时**（真链路故障）。只有后者才需要先修链路再做 CRO。
- **适用条件**：CRO 排期与链路健康判断
- **反例条件**：若前端没有校验拦截能力（无 JS 兜底表单），则 submit_failure 只能来自服务端，无需拆分
- **对 ANARI 的动作**：把 submit_failure 按 detail 字段分桶统计（前端校验 vs 服务端）；仅当服务端失败 >0 才排链路修复，前端校验失败改为优化提示与默认值
- **出处**：我们的 D1 site_events 实测（2026-11-28：2 条 failure 均 detail=project_type，属前端校验） · https://www.anaricharge.com/inquiry（tier A）

### query_intent_commercial_split · keyword_strategy
- **主张**：查询意图可分为商业与非商业两类，且意图层级可从查询日志中学习；把两类混在同一内容策略里会同时做不好。
- **适用条件**：选题的商业意图分层
- **反例条件**：若品类检索量极小（每词每月个位数），意图分层没有统计意义，只能靠人工判断
- **对 ANARI 的动作**：选题队列强制标注「商业/非商业」；商业页配报价与交期，非商业页配教育与工具，不混写
- **出处**：JointMap: Joint Query Intent Understanding (SIGIR 2020, arXiv 2005.13783) · https://arxiv.org/abs/2005.13783（tier A）
