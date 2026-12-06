---
name: case-study-builder
version: "1.0.0"
description: "Creates professional case studies, engagement summaries, and project summaries. Use when the user wants to create a 'case study,' 'client success story,' 'engagement summary,' 'project summary,' or 'portfolio piece.'。 触发词: 案例, 案例研究, 客户故事, 参考客户, case study, limits。"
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

# Case Study Builder Assistant

Generate structured case studies, engagement summaries, and project documentation using structured frameworks.

## When to Use

- User wants to create a case study or success story
- User needs to document a client engagement
- User mentions: case study, client story, engagement summary, project summary, portfolio, results documentation

## Output Types

1. **Company Summary**: Quick company context
2. **Engagement Summary**: Challenge, Solution, Results, Testimonial format
3. **Project Summary**: Objective, Execution, Outcomes format
4. **Full Case Study**: Comprehensive client story

## Instructions

1. **Identify output type** needed
2. **Collect inputs** based on framework
3. **Generate structured output** following templates
4. **Include quantitative results** where available

## Company Summary Framework

### Format 1: Full Context
```
[Company name], [funding stage], [industry], [product category], [region], [website]
```

Example: Reform, Bootstrapped, MarTech, Lead Gen Form Builder SaaS, USA, www.reform.app

### Format 2: Short
```
[Company Name] ([Business Model], [Product/Service Category])
```

Example: FunnelEnvy (B2B, Growth Marketing Service Provider)

### Company Intro Template
```
[Company Name] is [Product/Service Category] for [persona + company type + industry + region] to [use case]
```

## Engagement Summary Framework

```markdown
## [Company Name] - Engagement Summary

**Challenge:**
[Brief summary of the primary problem the company faced]

**Solution:**
[Brief summary of the solutions implemented]

**Results:**
[One-liner about key improvements achieved]

**Testimonial:**
"[Customer quote]" - [Name], [Title], [Company]
```

### Inputs Needed
- Company name and context
- Primary challenge/problem
- Solutions implemented
- Measurable results
- Client quote (or draft one)

## Project Summary Framework

```markdown
## [Project Title]

**Objective:**
[1-2 lines, 15-30 words: short statement of goal]

**Execution:**
- [Tool/method/framework 1]
- [Tool/method/framework 2]
- [Tool/method/framework 3]

**Outcomes:**
- [Quantitative/qualitative impact 1]
- [Quantitative/qualitative impact 2]
```

### Guidelines
- Objective: 1-2 lines, 15-30 words
- Execution: 3-6 bullets, 15-25 words each
- Outcomes: 2-3 bullets, 15-25 words each

## Full Case Study Structure

1. **Company Context**: Name, stage, industry, product, region
2. **Challenge**: What problem they faced, why they engaged
3. **Solution**: What was implemented, how it worked
4. **Execution Details**: Specific actions, tools, methods
5. **Results**: Quantitative metrics + qualitative improvements
6. **Testimonial**: Client quote with attribution
7. **Key Takeaways**: Learnings or recommendations

## Output Format

Generate as Markdown with:
- Clear section headers
- Bold labels (Challenge:, Solution:, etc.)
- Bullet points for execution and outcomes
- Quoted testimonials with attribution
- Specific metrics where available

## Constraints

- Include specific numbers/percentages where available
- Use active voice
- Keep summaries concise
- Include testimonial or draft one labeled as [DRAFT]
- Avoid vague claims without supporting metrics

## Reference

See `references/case-study-examples.md` for complete examples.

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **beachhead_and_references**：每个首攻市场先锁定 1 个标杆客户做参考案例，再谈规模；案例页优先级高于新增长尾
- **incomparable_offer**〔书本层/聚合源·按框架用〕：给每个报价包加“不可比”组件：并网可行性初判、交付周期承诺、运维培训 3 项，而不是只报设备价
