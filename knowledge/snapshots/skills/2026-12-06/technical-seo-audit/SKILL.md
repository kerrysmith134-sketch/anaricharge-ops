---
name: technical-seo-audit
description: 技术 SEO 审计与修复排序：抓取/索引/canonical/结构化数据/性能五项，按「影响页数 × 曝光 × 问题确定性」排序，只做前 3 项。触发词: 技术SEO, 抓取, 索引覆盖, canonical, sitemap, 结构化数据, 优先级, technical SEO audit。
---

# 技术 SEO 审计

## 何时用
索引覆盖异常、收录下降、站点结构变更后、每季度例行巡检。

## 排序公式（写死）
```
优先级 = 影响页数 × 这些页的月曝光 × 问题确定性
（可抓取性/canonical/索引指令 = 1.0；内链权重类经验项 = 0.5）
```
**只做前 3 项**，其余进 backlog，不并行。

## 五步
1. 抓取预算：robots / sitemap / noindex 是否误伤
2. 索引质量：被索引但从不出现的页（薄页/归档）
3. 规范与重复：canonical 自指、301 链、参数页
4. 结构化数据：schema 与可见内容同源（我们门禁已强制 FAQ）
5. 性能：以 lab 数据为主并标注（流量小，字段数据不足）

> 方法论：`knowledge/methods/technical-seo-audit.md`

## 常见误判（我们踩过）
- **按报错数量排序**：修 30 个低影响项，位次没动
- **把 CTR 问题当排名问题**：位次 4–7 且零点击 = 摘要问题；位次 >25 的零点击改 title 无用
- **把索引覆盖当质量**：94% 收录但大量薄页被索引，反而摊薄质量信号

## 分工
内链与孤儿页 → `internal-linking`；内容 brief → `content-brief`；GEO → `geo-ai-visibility`

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **links_must_be_a_href**：内链必须写成 `<a href>`；不要用 div+onclick；图片链接必须带描述性 alt；无文字锚文本时补 title（仅作兜底）
- **title_link_sources_and_rewrites**：① 改 title 时**同时对齐 `<h1>` 与 `og:title`**，否则 Google 可能改用 h1 作为展示标题，实验等于没做；② 标题不堆词、不重复站名；③ 每次改标题实验前先记录*
- **page_experience_not_gate**：① 相关性/内容深度优先于 CWV；② CWV 只修真问题（LCP>2.5s、INP>200ms）；③ 报「CWV 全绿」时不能说成「排名该上去了」
- 其余：**inp_replaced_fid** / **cloaking_prohibition** / **crawlable_anchors** / **js_injected_ui_needs_runtime_check** / **publish_scope_needs_clean_tree** / **retrieval_favors_answer_shaped_pages** / **zero_click_triage_before_refresh** / **title_change_needs_date_bump** / **gsc_totals_depend_on_dimension** / **programmatic_index_bloat** / **tech_priority_by_impact** / **tech_priority_formula** / **four_jobs_of_seo** / **seo_four_jobs_order**
