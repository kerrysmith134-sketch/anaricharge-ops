<!-- 提案：marketing-measurement · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：consent_mode_wait, consent_denied_default, rankings_are_vanity, bullseye_channel_testing, omtm_single_metric, trend_not_single_week, north_star_quantifies_value, beachhead_and_references, ai_summary_click_collapse, query_dims_unusable, citation_without_brand, gsc_topic_coverage_gap, citation_absorption, paid_search_causal_lift -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### consent_mode_wait · online_marketing
- **主张**：同意模式（Consent Mode）应在标签触发前设置默认值；若 CMP 异步加载，可用 wait_for_update 指定等待毫秒数。
- **适用条件**：GA4/Ads 采集与隐私合规实现
- **反例条件**：若站点无 CMP 且不在需要事前同意的法域运营，可简化，但仍需保留拒绝路径
- **对 ANARI 的动作**：把 consent 实现固化为：默认全部 denied → wait_for_update → CMP 回调更新；并在 E2E 里验证事件不早发
- **出处**：Google Tag Platform · https://developers.google.com/tag-platform/security/guides/consent（tier A）

### consent_denied_default · online_marketing
- **主张**：同意模式应先设默认全部 denied（含 ad_user_data / ad_personalization），再由 CMP 按用户选择更新。
- **适用条件**：GA4 + Ads 采集实现
- **反例条件**：若在不需要事前同意的法域且无个性化广告，可简化，但需保留拒绝能力
- **对 ANARI 的动作**：我们的 consent 实现核对四个参数是否都默认 denied；E2E 验证事件不早于同意
- **出处**：Google Tag Platform · https://developers.google.com/tag-platform/security/guides/consent（tier A）

### rankings_are_vanity · seo_geo
- **主张**：排名是虚荣指标；应衡量能带来转化的流量与资产价值。
- **适用条件**：所有 SEO 汇报与验收
- **反例条件**：若站点处于纯曝光铺量阶段（无转化路径），排名仍是早期代理指标
- **对 ANARI 的动作**：周报首行改为”有效流量（有询盘或工具使用的会话）“，排名降为第二屏
- **出处**：Eli Schwartz《Product-Led SEO》公开摘要 · https://www.linkedin.com/posts/ahmedtheawan_product-led-seo-by-eli-schwartz-complete-activity-7432546659059814400-LJsK（tier B）

### bullseye_channel_testing · online_marketing
- **主张**：获客渠道中只有少数对某业务真正有效；应先用牛眼法低成本测试再集中投入，而不是全渠道铺开。
- **适用条件**：渠道取舍（我们现在什么都在做一点）
- **反例条件**：若业务已明确单一渠道且已饱和，测新渠道边际收益低
- **对 ANARI 的动作**：本季度渠道收敛到 3 个：自然搜索、直接询盘、1 个合作渠道；其余暂停并记录理由
- **出处**：Gabriel Weinberg《Traction》出版方简介 · https://echai.ventures/startingup/from/portfolio-penguin-random-house（tier B）

### omtm_single_metric · online_marketing
- **主张**：每个阶段只有一个唯一关键指标（OMTM），其余指标只做辅助；不能改变决策的数字不该进看板。
- **适用条件**：看板与周报设计
- **反例条件**：多目标并行阶段（内容+交付）需按周轮换 OMTM，而不是唯一固定
- **对 ANARI 的动作**：看板重设：本月 OMTM = SAQO；其他指标降为观察项
- **出处**：Alistair Croll《Lean Analytics》公开方法论摘要 · https://github.com/wondelai/skills/blob/c172996495bed0fcd26896a9416b2093fd7073f0/plugins/product-strategy/skills/lean-analytics/SKILL.md（tier B）

### trend_not_single_week · seo_geo
- **主张**：判断涨跌要看趋势与分组，不要用单页单周数字下结论。
- **适用条件**：周报与复盘口径
- **反例条件**：若站点流量极大（日均点击>1000），单周波动缩小，可在周级下结论
- **对 ANARI 的动作**：周报统一用 4 周移动窗口 + 分组份额，单周数字只作参考并标注样本量
- **出处**：Eric Enge《The Art of SEO》出版方简介 · https://www.managementboek.nl/boek/9781098102616（tier B）

### north_star_quantifies_value · online_marketing
- **主张**：北极星指标要能量化用户所获得的价值，且随策略变化重新审视定义。
- **适用条件**：度量体系与目标设定
- **反例条件**：若只有 1–2 人执行、无实验能力，重流程会拖慢
- **对 ANARI 的动作**：确认北极星=SAQO 是否真正量化了客户获得的价值；若是内部流程指标，需补一个客户价值指标（如项目落地数）
- **出处**：Sean Ellis《Hacking Growth》公开方法论摘要 · https://github.com/gethamster/skills/blob/main/methods/north-star-metric/METHOD.md（tier B）

### beachhead_and_references · online_marketing
- **主张**：早期尝鲜者与主流市场之间有鸿沟；跨越需要滩头阵地，而早期客户愿意做参考是最关键资产。
- **适用条件**：市场进入与案例策略
- **反例条件**：若产品已通过标准认证与招标进入主流采购（无自主选择），鸿沟模型解释力下降
- **对 ANARI 的动作**：每个首攻市场先锁定 1 个标杆客户做参考案例，再谈规模；案例页优先级高于新增长尾
- **出处**：Geoffrey Moore《Crossing the Chasm》公开摘要 · http://www.siliconvalley.um.dk/NR/rdonlyres/1CC71BB2-9E99-41B9-965E-1142A3C3907A/0/CrossingtheChasm.pdf（tier B）

### ai_summary_click_collapse · seo_geo
- **主张**：出现 AI 摘要的搜索页，用户点击结果链接的比例为 8%（无摘要时 15%，摘要内引用点击仅 1%）。
- **适用条件**：所有自然搜索 KPI 解读与 GEO 目标设定
- **反例条件**：若目标市场 AI 摘要渗透率低，点击衰减幅度会小得多
- **对 ANARI 的动作**：周报把曝光涨而点击不涨列为可解释状态而非事故；GEO 的 KPI 改为被引次数与被正确归因
- **出处**：Pew Research Center（900 人浏览数据，2025-07） · https://www.pewresearch.org/short-reads/2025/07/22/google-users-are-less-likely-to-click-on-links-when-an-ai-summary-appears-in-the-results/（tier A）

### query_dims_unusable · online_marketing
- **主张**：低流量站的 GSC 查询词维度被匿名化到不可用于 KPI（实测可见查询仅覆盖约 41% 曝光、97% 点击不可见）。
- **适用条件**：所有 KPI 口径设计
- **反例条件**：若站点日点击超过 1000，查询词可见度显著提高，可部分使用
- **对 ANARI 的动作**：KPI 只用页面维度或无维度总量；查询词仅作选题参考，报数必须写区间+拉取时点+dataState
- **出处**：我们的 GSC 实测（2026-11-24） · https://www.anaricharge.com/（tier A）

### citation_without_brand · seo_geo
- **主张**：站点可以在品牌未被点名的情况下被 AI 引用；因此“被引”与“被正确归因”是两个不同指标，必须分开测量。
- **适用条件**：GEO 度量设计
- **反例条件**：若目标是品牌认知而非流量，被引无归因的价值有限，需另设指标
- **对 ANARI 的动作**：geo_audit 增加两列：是否被引 / 是否点名 ANARI；两个数字分别汇报，不合并
- **出处**：Growth Memo（Kevin Indig，引用其 Semrush 合作研究） · https://www.growth-memo.com/p/ai-search-meta-analysis-q4-2026（tier B）

### gsc_topic_coverage_gap · keyword_strategy
- **主张**：GSC 的查询词可见度低不等于没有数据可用；页面维度能显示「哪些页面有展示但无点击」，这比查询词更能指导选题。
- **适用条件**：低流量站的选题依据
- **反例条件**：若站点日点击 >1000，查询词维度可用，应优先用查询词
- **对 ANARI 的动作**：选题会先看「有展示零点击」清单（当前 21 页），优先修这些页的标题与首段，而不是新增内容
- **出处**：我们的 GSC 实测（2026-11-24：查询词仅覆盖 41% 曝光） · https://www.anaricharge.com/（tier A）

### citation_absorption · seo_geo
- **主张**：被引不等于被采用：GEO 应分两阶段测量——引用选择（进入答案来源）与引用吸收（页面内容真正支撑答案）。高吸收页通常更长、更结构化、语义更贴合，且含定义/数字/对比/步骤等可提取证据。
- **适用条件**：GEO 度量与内容优化
- **反例条件**：若目标只是品牌曝光（不要求答案使用我们的数据），吸收层测量可省略
- **对 ANARI 的动作**：geo_audit 增加「吸收」判定：被引时答案里是否出现我们的数字/定义/步骤；只有被引但没被采用，算无效引用
- **出处**：From Citation Selection to Citation Absorption (arXiv 2604.25707)，602 prompts / 21,143 引用 · https://arxiv.org/abs/2604.25707（tier A）

### paid_search_causal_lift · ads
- **主张**：付费搜索的因果效果远低于非实验估计：eBay 大规模田野实验发现品牌词广告没有可测的短期收益，非品牌词只有新/低频用户受正向影响，而高频用户（不受广告影响）占了大部分花费，导致平均回报为负。
- **适用条件**：任何以「归因转化」为证据的付费搜索决策
- **反例条件**：若产品处在新市场、用户全为首次触达（无既有品牌需求），品牌词/非品牌词的因果效果都会显著高于 eBay 的成熟品牌场景
- **对 ANARI 的动作**：广告验证必须做对照（不同区域/不同时段关闭），不看广告平台自报转化；以「增量询盘」而不是「归因询盘」判断
- **出处**：Blake, Nosko & Tadelis《Consumer Heterogeneity and Paid Search Effectiveness: A Large Scale Field Experiment》(NBER WP 20171) · https://www.nber.org/papers/w20171（tier A）
