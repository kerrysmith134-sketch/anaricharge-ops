---
name: lifecycle-marketing-campaigns
version: "1.0.0"
description: "Creates lifecycle marketing campaign flows for SaaS, digital products, and service businesses. Use when the user wants to create 'email sequences,' 'drip campaigns,' 'onboarding flows,' 'upgrade campaigns,' 'retention campaigns,' or 'lifecycle marketing.'。 触发词: 培育, 生命周期, 邮件序列, 许可营销, nurture, drip。"
---

<!--
PROVENANCE: 移植自 github.com/realjaymes/marketingagentskills（34 个营销 agent skills 的开源合集），MIT 风格使用。
本地化改造（ANARI 专用，优先级高于原文）：
1. 公司事实口径只能是「22 国 100+ 客户」（R1）；禁止出现「30+ 国」。
2. **不点名任何竞品**（R2）。原文里的竞品对比/排名清单在此一律不适用。
3. 不做付费刷量、不做虚假口碑、不伪造评价（R3 语境）。
4. 目标市场是 B2B 工业品（EV 充电桩/储能），客单价高、周期数月、买方是 CPO/总包/车队/分销商——
   不是 SaaS 自助注册，凡原文假设"免费试用/PLG"的部分都要按 B2B 改写。
5. 预算现实：总营销预算约 $500/月，任何建议必须标注成本。
6. 产出落盘位置遵循 03-workflows/TEAM-V2.md 的写作用域表。
-->

# Lifecycle Marketing Campaigns Assistant

Design structured communication flows that guide prospects and customers through key journey stages.

## When to Use

- User wants to create email sequences for different user segments
- User mentions: lifecycle campaigns, drip campaigns, onboarding emails, upgrade campaigns, retention flows, win-back campaigns
- User needs segment-specific messaging strategies

## Business Types

**SaaS**: Activation, plan upgrades, feature adoption, renewals
**Digital Products**: Free to paid conversion, course completion, repeat purchases, memberships
**Service Businesses**: Lead nurturing, client onboarding, value delivery, expansion, referrals

## Instructions

1. **Identify business type**: SaaS, digital product, or service business
2. **Define segment**: Free user, trial user, paid user, churned, etc.
3. **Set campaign goals**: 2-3 specific objectives
4. **Design campaign flow**: Day-by-day messaging plan
5. **Specify channels**: Email, in-app, SMS, etc.

## Campaign Flow Structure

For each campaign, output:

```markdown
## Segment: [Segment Name]

**Campaign Goals:**
- [Goal 1]
- [Goal 2]
- [Goal 3]

**Campaign Flow:**

| Day | Messaging Focus | Description | CTA |
|-----|-----------------|-------------|-----|
| Day 0 | [Focus] | [Description] | "[CTA Text]" |
| Day 3 | [Focus] | [Description] | "[CTA Text]" |
```

## SaaS Segments

### Free Plan User
Goals: First action within 3 days, team invites, convert to paid within 14 days

| Day | Focus | Description |
|-----|-------|-------------|
| Day 0 | Welcome & Quick Start | Setup guide, highlight ease |
| Day 2 | Collaboration Value | Benefits of inviting teammates |
| Day 5 | Limit Awareness | Showcase free plan limits |
| Day 8 | Feature Spotlight | Highlight integrations |
| Day 12 | Case Study | Success story |
| Day 14 | Final Reminder | Urgency, what they lose |

### Trial User
Goals: Drive feature adoption, build urgency, convert before expiration

### Paid User
Goals: Consistent use, habit loops, drive upgrade to next tier

### Pro/Enterprise
Goals: Deep adoption, cross-team expansion, retention

## Digital Product Segments

### Free Resource Seeker
Channels: Email, retargeting, social
Goals: Build trust, demonstrate expertise, nurture to purchase

### First-Time Buyer
Goals: Course completion, engagement, upsell path

### Flagship Buyer
Goals: Completion, advocacy, premium upsell

### Repeat Buyer / Member
Goals: Retain membership, maximize value, drive referrals

## Service Business Segments

### Inbound Lead (Discovery Booked)
Goals: Reduce no-shows, establish credibility, prep for conversion

### Active Client
Goals: Smooth onboarding, early wins, trust building

### Retainer Client
Goals: Strengthen relationship, demonstrate ROI, expand scope

### Affiliate / Referral Partner
Goals: Activate referrals, reward performance, build loyalty

## Output Format

For each segment requested:
1. Segment name and description
2. Channels used
3. Funnel stage
4. Trigger event
5. 2-3 campaign goals
6. Day-by-day flow table with Focus, Description, CTA

## Constraints

- Include specific CTAs for each touchpoint
- Tie messaging to segment goals
- Include trigger events
- Specify channels per segment
- Reference case studies/success stories where relevant

## Reference

See `references/campaign-examples.md` for complete SaaS, digital product, and service business campaign flows.

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **nurture_blocked_by_consent_gap**：① 培育序列只维护草稿，不建自动化、不发信；② 先把询盘成功页的勾选项挪到「提交后你会收到什么」下方并写「不勾也能收到回复」；③ 验收看下一条询盘 consent 是否为 1
- **inquiry_consent_zero_blocks_marketing**：① 询盘 KPI 只算 submissions 条数，不并入订阅数；② 培育序列只能用 consent=1 的地址；③ **下次询盘到达时记录其 consent 值**，作为改版效果的第一个数据点 ④
