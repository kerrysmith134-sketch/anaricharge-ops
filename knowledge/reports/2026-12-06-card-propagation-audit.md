# 卡片落地核验（2026-12-06，9 张近期新卡）

> 目的：确认 ① 不只是"卡写进 JSON"，而是**真的出现在对应技能文件里**（否则读了 skill 的人看不到）。

## 做法
对 9 张 2026-12-05 新增卡，逐张检查其 `skill_target` 指向的 SKILL.md 是否包含该卡 id。

## 结果
**缺失 0 处。** 9 张全部落到各自的技能文件：

| 卡 | 落到 |
|---|---|
| `identity_queries_get_cited` | geo-ai-visibility |
| `publish_scope_needs_clean_tree` | site-page-factory / technical-seo-audit |
| `ai_sampling_low_confidence_split` | geo-ai-visibility / marketing-measurement |
| `no_false_success_on_form_pages` | cro-inquiry / site-page-factory |
| `ai_overviews_cap_clicks_on_commercial_queries` | geo-ai-visibility / marketing-measurement |
| `gsc_generative_ai_report_measures_geo` | geo-ai-visibility / marketing-measurement |
| `citation_share_goes_to_platforms` | geo-ai-visibility / social-distribution |
| `narrow_page_wins_specific_query` | geo-ai-visibility / programmatic-seo |
| `js_injected_ui_needs_runtime_check` | technical-seo-audit / site-page-factory |

## 边界
- 只验证「id 出现在文件里」，**不验证内容是否被正确渲染成一句话**（渲染由 `rebuild_sections.py` 负责，
  weekly 的「技能绑定完整性」检查覆盖存在性）
- 渲染文本的正确性靠人读；本次未逐条读 21 个技能的全文

## 全量核验（2026-12-06 补，21 个技能一起查）
| 项 | 值 |
|---|---|
| 技能 | 21 |
| 绑定卡引用 | **196** |
| **未渲染** | **0** |

→ 不只是那 9 张新卡：**applied.json 里全部 196 条卡-技能绑定，都能在对应 SKILL.md 里找到 id**。
（方法：读 applied.json → 逐技能读 SKILL.md → 检查每张卡 id 是否为子串；纯存在性校验，不含渲染质量。）
