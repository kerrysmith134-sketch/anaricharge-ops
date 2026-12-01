<!-- 提案：paid-ads-ops · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ad_rank_components, ad_rank_quality_levers -->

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
