---
name: search-keywords
description: 搜索关键词研究与选题映射：搜索意图分层（商业/非商业）、长尾词与一词一页映射、词簇与蚕食检查、从客户原话/论坛提问挖掘需求词。触发词: 关键词, 选题队列, 搜索意图, 长尾, 词簇, 蚕食, keyword research, search intent, SERP。
---

# 搜索关键词与选题映射

## 何时用
每周选题、内容立项、pSEO 族规划、发现"有展示零点击"页需要换角度时。

## 核心步骤
1. **需求证据优先**：GSC 展示 / 论坛真实提问 / 销售原话，三者至少一条；都没有就不选题。
2. **一词一页**：维护 keyword→URL 单值映射；同一主词出现两页即视为蚕食，先合并或改角度。
3. **意图分层**：标商业/非商业；商业页配报价与交期，非商业页配教育与工具，不混写。
4. **修旧优先于增新**：先处理"有展示、零点击"的页（改标题/首段），再考虑新页。
5. **长尾三前提**：检索成本低 + 需求真实存在 + 该页有独有可核对事实；缺一不发。

## 交付
- 选题队列（含主词/意图/证据/SERP 现状/差异化角度/内链目标/撞车检查）
- keyword→URL 映射表更新

> 卡片索引与方法论见 `knowledge/INDEX.md`；方法论：`knowledge/methods/keyword-strategy.md`

## 选题四道闸（缺一不进队列）
1. **需求证据**：GSC 展示 / 论坛真实提问 / 销售原话，至少一条
2. **意图可执行**：SERP 现有内容类型/格式/角度 + 我们凭什么更好
3. **无蚕食**：keyword→URL 映射里该主词没有第二个页面
4. **可交付**：该页有独有可核对事实

## 优先级（当前阶段）
`零点击页修复 → 深页内链 → 词簇加固 → 新页`
理由：日均点击 2 的站，新页 3–6 个月起量，修标题 14 天可见。

## 常见错误
- 用单月搜索量淘汰长尾词
- 同一主词写两页（自我蚕食）
- 把工具分类当意图（多重意图要看 SERP）
- 为凑数扩页（scaled content 风险）

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **keyword_match_types_nesting**：① 关键词只建一层：先用 phrase/exact 保住意图，宽泛仅在有否定词表时开；② 每周看搜索词报告，把不相关项加否定；③ 小额验证期优先 exact，避免预算被宽泛吃掉
- **queries_matched_by_meaning**：写作按「客户完整问句」组织 H2 与答案段，不追求关键词密度；同一概念可用自然同义表述，不为凑词重复
- **gsc_topic_coverage_gap**：选题会先看「有展示零点击」清单（当前 21 页），优先修这些页的标题与首段，而不是新增内容
- 其余：**query_intent_commercial_split** / **keyword_worksheet_mapping** / **long_tail_precondition** / **long_tail_volume_threshold** / **mining_audience_conversations** / **search_intent_three_cs**
