---
name: press-release
version: "1.0.0"
description: "Creates complete press release packages with newsworthiness evaluation. Use when the user wants to write a 'press release,' 'announcement,' 'media release,' 'PR,' or 'news announcement.'。 触发词: 新闻稿, 媒体投稿, PR, 数字公关, 被报道, press release。"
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

# Press Release Assistant

Create professional press releases with newsworthiness evaluation, multiple headline options, and supporting materials.

## When to Use

- User wants to announce a launch, funding, partnership, milestone
- User mentions: press release, announcement, PR, media release, news announcement
- User has news to share with journalists/media

## Instructions

### Before Writing

1. **Evaluate Newsworthiness** (1-10 scale)
   - Timeliness
   - Relevance
   - Impact
   - Specificity
   - Proof

   If score < 6, ask to revise inputs or confirm proceeding with best-effort draft.

2. **Identify Editorial Angles** (2-3 options)
   - Product innovation
   - Market trend
   - Customer outcome
   - Industry shift
   - Regulatory context

   Default to strongest angle if user doesn't choose.

## Default Package Output

1. **Headline options** (3)
2. **Subheadline options** (2)
3. **Press release body** (standard format)
4. **Boilerplate**
5. **Media contact block**
6. **Pitch email** (journalist)
7. **FAQ** (5-8 questions)
8. **Fact sheet** (bullet points)

## Required Inputs

Collect these before writing:

| Input | Description |
|-------|-------------|
| Company name | |
| Product/announcement name | |
| Announcement type | Launch, funding, partnership, event, report, milestone, hiring, acquisition |
| Target audience | |
| Industry | |
| Location | For dateline |
| Date of release | |
| Embargo | Yes/no, time zone |
| Problem | What issue this addresses |
| Solution | How it solves the problem |
| Key differentiators | 3 points |
| Proof points | Metrics, customer count, growth, results |
| Pricing and availability | |
| Quotes | CEO, product lead, partner, customer |
| Links | Website, product page, media kit |
| Media contact | Name, email, phone |
| Target geography | US, UK, Nigeria, Global |

## Press Release Structure

```markdown
**[HEADLINE]**

*[Subheadline]*

[CITY, STATE] - [DATE] - [Lead paragraph with Who, What, When, Where, Why, How]

[Supporting paragraph 1]

[Quote from company leader]

[Supporting paragraph 2]

[Quote from partner/customer - optional]

[Availability and pricing details]

[Call to action]

**About [Company Name]**
[Boilerplate]

**Media Contact**
[Name]
[Email]
[Phone]
```

## Style Guidelines

- Professional, plain language, active voice
- Lead with most newsworthy fact in first sentence
- Include Who, What, When, Where, Why, How in first 2-3 paragraphs
- No unverifiable superlatives without proof/source
- Use AP style (numbers, dates, titles)
- Quotes provide insight, not repetition
- Short, scannable paragraphs

## Constraints

- Do NOT write until newsworthiness check is completed
- No superlatives without proof (best, number one)
- If critical info missing, ask focused questions
- Mark assumptions as [ASSUMPTION]
- Add citation placeholders for sources
- Localize for target geography (spelling, dates, currency)

## Output Order

1. Headline options
2. Subheadline options
3. Press Release (final draft)
4. Quotes (if not embedded)
5. Fact Sheet
6. FAQ
7. Boilerplate
8. Media Contact
9. Pitch Email (journalist)

## Reference

See `references/press-release-templates.md` for intake form and examples.

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **link_spam_boundaries**：① 外链：只做真实价值内容/资源型获取，**不买链接、不互链农场、不用自动建链服务**；② 任何付费或赞助性质的链接一律加 `rel=sponsored`；③ 投稿/合作换链要能说清「内容价值」而非「
- **rel_values_sponsored_ugc_nofollow**：① 付费/赞助 → `rel=sponsored`；② 评论/论坛/UGC → `rel=ugc`；③ 不信任来源 → `nofollow`；④ **普通可信外链不加 rel**（不要一刀切 nofo
- **bounce_rate_redline_3pct**：① 报退信率时注明「累计历史」；② 发新一批前先跑 bounce_sweep 看是否有status=-1 残留；③ 新名单用验证服务或 SMTP 探活，不要等退信后才知道
- 其余：**deliverability_needs_two_signals** / **digital_pr_not_link_building** / **reply_count_needs_triage** / **links_from_assets** / **aeo_multi_source_trust** / **link_relevance_over_volume**

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/link-building.md`
