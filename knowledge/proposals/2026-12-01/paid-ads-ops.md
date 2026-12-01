<!-- 提案：paid-ads-ops · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ad_rank_components, ad_rank_quality_levers, awareness_levels, measure_every_ad, permission_three_tests, paid_search_causal_lift -->

## 2026-12 知识更新（由 knowledge/propose.py 提案）

### ad_rank_components · ads
- **主张**：Ad Rank 由出价、广告与落地页质量、广告评级阈值、竞争力等因素共同决定；质量用 Quality Score 汇总呈现。
- **适用条件**：任何 Google Ads 投放决策
- **反例条件**：若投放非 Google 平台（LinkedIn/Meta），排序机制不同，此条不适用
- **对 ANARI 的动作**：广告验证期优先修“质量”（落地页相关性与预期点击率），而不是先抬价；质量差时抬价只会更贵
- **出处**：Google Ads Help · https://support.google.com/google-ads/answer/1722122（tier A）

### ad_rank_quality_levers · ads
- **主张**：Ad Rank 每次搜索重算，质量侧含预期点击率、广告相关性、落地页体验；提升质量可等价于提价。
- **适用条件**：付费搜索投放与出价决策
- **反例条件**：若账户质量已高且预算极小，提质量边际收益下降，此时才考虑抬价
- **对 ANARI 的动作**：广告验证期先改三条：标题含主关键词（预期点击率）、广告组主题单一（相关性）、落地页首屏呼应承诺（体验）
- **出处**：Google Ads Help · https://support.google.com/google-ads/answer/1722122（tier A）

### awareness_levels · ads
- **主张**：客户认知分五级（问题未觉→问题觉→方案觉→产品觉→最觉），文案切入点必须匹配客户所处级别。
- **适用条件**：广告文案与落地页首屏
- **反例条件**：若客户已到最觉阶段（比价），再用教育式长文会流失
- **对 ANARI 的动作**：按市场分档定文案：未觉→教育内容；方案觉→对比与案例；最觉→报价与交期
- **出处**：Eugene Schwartz《Breakthrough Advertising》公开解读 · https://blog.adbeat.com/5-levels-customer-awareness/（tier B）

### measure_every_ad · ads
- **主张**：广告必须可测量：用可追踪方法判断哪条文案/标题有效，而不是凭感觉判断好坏。
- **适用条件**：任何付费投放与文案测试
- **反例条件**：低流量场景单条广告样本不足，只能做方向性比较
- **对 ANARI 的动作**：标题改动必须挂 UTM 或以 GSC 页面级对比记录 before/after；不做无追溯的批量改
- **出处**：Claude Hopkins《Scientific Advertising》Google Books 简介 · https://books.google.com.sg/books?id=BTcqkImEB-MC（tier B）

### permission_three_tests · online_marketing
- **主张**：许可式营销三条判据：被期待（anticipated）、个性化（personal）、相关（relevant）；不满足就不该发。
- **适用条件**：外联与培育邮件
- **反例条件**：极低频一次性采购，许可关系价值有限
- **对 ANARI 的动作**：未来任何外联/培育邮件发送前过三问；任一项否即不发（比现在的“先发再筛”更省声誉）
- **出处**：Seth Godin《Permission Marketing》公开解读 · https://www.mailjet.com/blog/marketing/permission-based-marketing/（tier B）

### paid_search_causal_lift · ads
- **主张**：付费搜索的因果效果远低于非实验估计：eBay 大规模田野实验发现品牌词广告没有可测的短期收益，非品牌词只有新/低频用户受正向影响，而高频用户（不受广告影响）占了大部分花费，导致平均回报为负。
- **适用条件**：任何以「归因转化」为证据的付费搜索决策
- **反例条件**：若产品处在新市场、用户全为首次触达（无既有品牌需求），品牌词/非品牌词的因果效果都会显著高于 eBay 的成熟品牌场景
- **对 ANARI 的动作**：广告验证必须做对照（不同区域/不同时段关闭），不看广告平台自报转化；以「增量询盘」而不是「归因询盘」判断
- **出处**：Blake, Nosko & Tadelis《Consumer Heterogeneity and Paid Search Effectiveness: A Large Scale Field Experiment》(NBER WP 20171) · https://www.nber.org/papers/w20171（tier A）
