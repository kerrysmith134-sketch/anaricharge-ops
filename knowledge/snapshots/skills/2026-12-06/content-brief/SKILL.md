---
name: content-brief
description: 内容 brief 与写作契约：一句话核心观点、答案先行段、反对意见字段、FAQ 与 schema 同源、内链 2–3 条。触发词: 内容brief, 写作规范, 答案先行, 反对意见, FAQ schema, content brief。
---

# 内容 brief

## 何时用
任何新页或大改前的 brief；内容主编与 pSEO 族共用。

## brief 必填六项（缺一不许开工）
1. **一句话核心观点**（写不出=还没想清）
2. **目标读者 + 他带着什么问题来 + 读完能做什么**
3. **答案先行段**：H1 后 200 字内给结论，3–5 句可独立摘取
4. **反对意见字段**：这页要打消哪个具体疑虑（价格/交期/并网/售后）
5. **独有可核对事实**：至少 1 个别处没有的数据/实测（没有就不写这页）
6. **内链**：2–3 条真实存在的站内页 + 描述性锚文本

## 验收
- 门禁：`node --test tests/site.test.js`、`node validate.js`、`check-facts`
- 14 天后看：CTR / 被引 / 是否产生询盘

> 方法论：`knowledge/methods/geo-ai-citation.md`、`knowledge/methods/keyword-strategy.md`

## 写作契约（站点强制）
- title 47–60 字符、≠H1、不带 `| Anari` 尾缀
- meta 140–160 · 单 h1 · FAQ 与 JSON-LD 逐字一致
- 内链 2–3 条真实页，锚文本描述目标页主题
- 每页至少 1 个独有可核对事实

## 结构模板
`H1 → 答案先行段（3–5 句）→ 决策表 → 分节（H2 用客户问句）→ FAQ 4 条 → 主 CTA + 过渡 CTA`

## 反例
铺垫式开头 / 只讲功能不讲决策 / 塞关键词密度

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **ai_mode_long_queries**：重点页 H2/FAQ 改为客户真实问句（从询盘 payload 与论坛提问抓原话），答案段控制在 3–5 句、可独立摘取
- **queries_matched_by_meaning**：写作按「客户完整问句」组织 H2 与答案段，不追求关键词密度；同一概念可用自然同义表述，不为凑词重复
- **keyword_stuffing**：内容门禁增加”关键词密度与重复检查“：同一主词在一页出现次数超过合理问答需要即报警
- 其余：**people_first_content** / **question_title_match** / **answer_first_brief** / **one_guiding_sentence** / **smallest_viable_audience**
