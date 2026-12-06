---
name: marketing-measurement
description: "全渠道营销度量与目标校准：定义唯一口径（GSC 页面维度、D1 询盘、Brevo 联系人、AI 引用台账），用 north_star.py 产出每日看板，按月校准分阶段目标。触发词: 度量, 看板, KPI, 口径, 数据口径, dashboard, north star, 北极星, 目标校准, 归因, attribution, 报表。"
---

# 营销度量 — 一个口径，一张看板，一份目标

## 为什么先立这个
没有统一口径的团队会同时出现三种真相：GA4 说 9 个线索、Brevo 说 1 个联系人、D1 说 0 条。
然后所有人开始吵数据，没人做增长。**先把口径钉死，再谈优化。**

## 铁律

| # | 规则 | 原因 |
|---|---|---|
| 1 | **询盘数只认 D1 `submissions.status='sent'`** | 前端事件可被刷新/测试污染，Brevo 会去掉重投 |
| 2 | **GSC 的 KPI 用页面维度或无维度总量** | 查询词维度在低流量站因匿名化丢约 60% 展示（实测：948 vs 2,388） |
| 3 | **GA4 事件只用于排查链路，不用作业绩** | `generate_lead` 有测试成分（历史 9 次含测试） |
| 4 | **渠道流量必须能分**（自然/直接/社媒/推荐/付费） | 否则不知道哪个 Pod 该负责 |
| 5 | **任何数字都要能追到原始文件** | 禁止在文档里手写"我们大概有…" |
| 6 | **每月校准一次目标**，达成率 <50% 就下调并写原因 | 硬撑目标等于自欺 |

## 唯一入口：`north_star.py`

```bash
python3 scripts/metrics/north_star.py            # 用当天 GSC 缓存
python3 scripts/metrics/north_star.py --refresh  # 重新拉 GSC
python3 scripts/metrics/north_star.py --days 28
```

输出 `08-execution/dashboard/north-star-<日期>.json`，结构固定：

```json
{
  "day": "2026-11-07", "window_days": 28,
  "stage_target": {"stage":"S1","month":1,"sessions":800,"inquiries":3},
  "sections": {
    "organic": {"clicks":28,"impressions":2634,"ctr_pct":1.06,
                "avg_position_weighted":19.42,"zero_click_pages_ge40":8,
                "zero_click_list":["..."],"top_pages":["..."]},
    "ga4_events": {"form_submit":13,"generate_lead":9,"form_start":8},
    "conversion": {"note":"真实询盘以 D1 为准"},
    "marketing_outbound": {"campaigns":[...],"leads_total":11,"sent_total":0},
    "indexing": {...}, "geo": {"checked":0,"cited":0}
  },
  "gap": {"month_target":{...},"current_clicks_in_window":28,"on_track":false}
}
```

**所有 Pod 都必须读这个文件，不许自己造报表。**
新增数据源时改 `north_star.py`，不改各 Pod 的脚本。

## 每个渠道该看哪个字段

| Pod | 字段 | 验收 |
|---|---|---|
| P2 技术基建 | `sections.indexing`、`validate.js` 结果 | 收录率、断链 0 |
| P3 自然搜索 | `sections.organic.clicks/impressions/avg_position_weighted` | 展示增长、位次下降 |
| P4 GEO | `sections.geo.cited/checked` | 被引比例上升 |
| P5 转化 | `sections.conversion`、D1 询盘 | 询盘数（唯一真实口径） |
| P6 分发 | GA4 渠道会话、品牌词搜索量 | 社媒带来的会话 |
| P7 权威 | 引用域数、`marketing_outbound.replies_total` | 引用域、回复 |
| P8 广告 | CPL、CTR | 验证结论，不是规模 |

## 月度校准流程

1. 跑 `north_star.py --days 30 --refresh`，存当日文件
2. 对比 `TARGETS.md` 里的阶段目标：达成率 = 实际 / 目标
3. 判定：
   - ≥80%：下一阶段目标按原计划
   - 50–80%：目标不变，但记录瓶颈
   - <50%：**下调下一阶段目标并写清根因**（例：转化链路断 → 流量目标无意义）
4. 把结论写进 `08-execution/weekly/<日期>-monthly-review.md`，并更新 `TARGETS.md` 的阶段表
5. 如果口径本身变了（例：换了询盘系统），**先改本文档与脚本，再改报表**

## 常见错误（都是踩过的）

| 错误 | 后果 | 正确做法 |
|---|---|---|
| 用 GA4 `generate_lead` 当询盘数 | 高估（含测试与重复） | 用 D1 |
| 用 GSC 查询词维度算总展示 | 少算约 60% | 用页面维度 |
| 把 Instantly 的 SDR 活动算进营销业绩 | 混淆销售与营销 | 只统计 `MKT-OUTREACH-*` |
| 用 `/campaigns/analytics` 的 `leads_count` 判断有没有线索 | 该字段有延迟（显示 0） | 用 `/leads/list {"campaign":id}` |
| 看单日数据下结论 | 低流量站单日噪声极大 | 至少 28 天窗口 |

## 自检清单
- [ ] `north_star.py` 能在无人干预下跑通并写文件
- [ ] 询盘数来自 D1，不是 GA4
- [ ] GSC 用的是页面维度
- [ ] 外联只统计 `MKT-OUTREACH-*`
- [ ] 当月目标已按达成率校准并写原因
- [ ] 新增数据源改的是 `north_star.py`，不是各 Pod 的报表

<!-- 提案：marketing-measurement · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：consent_mode_wait -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **consent_denied_gives_cookieless_pings_not_zero**：① 本站 consent 拒绝率高 → **GA4 不能当 KPI**（我们实测 form_submit=0），KPI 以 D1 为准；② 想恢复 GA4 可用性：先上 CMP 且保证同意率，再等建模
- **gsc_ai_report_no_individual_queries**：① 每月在 GSC 记 AI 报告的**聚合点击/CTR**与查询组（页面级）；② **不要指望 GSC 给出单条 AI 查询**——逐条查询的证据仍只能来自自建采样（Perplexity 时注意限流
- **quality_score_is_diagnostic_not_kpi**：① 看 QS 只用它的三个子项做诊断：预期 CTR 低→改创意；相关性低→收窄关键词；落地页低→改对应落地页；② **不把 QS 写进周报 KPI**，也不跨账户平均；③ 小额验证期（≤$100/月）
- 其余：**gsc_generative_ai_report_measures_geo** / **correlated_observations_inflate_n** / **no_interaction_no_inp** / **platform_audience_scale** / **platform_properties_in_search** / **ai_summary_click_collapse** / **citation_absorption** / **consent_denied_default** / **consent_mode_wait** / **gsc_topic_coverage_gap** / **paid_search_causal_lift** / **query_dims_unusable** / **geo_attribution_order_demand_first** / **ai_overviews_cap_clicks_on_commercial_queries** / **ai_sampling_low_confidence_split** / **zero_click_triage_before_refresh** / **ab_window_needs_change_freeze** / **high_position_zero_clicks_serp** / **d1_pageview_includes_self** / **ai_mode_reduces_clicks_18pp** / **ai_overview_pos1_ctr_gap** / **ai_referral_already_material** / **brand_query_contamination** / **deliverability_needs_two_signals** / **free_text_country_needs_normalization** / **ga4_broken_check_against_gsc** / **ga4_internal_traffic_dominates** / **gsc_totals_depend_on_dimension** / **reply_count_needs_triage** / **wikipedia_did_5_45** / **beachhead_and_references** / **bullseye_channel_testing** / **citation_without_brand** / **north_star_quantifies_value** / **omtm_single_metric** / **rankings_are_vanity** / **trend_not_single_week**

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/measurement-zero-click.md`
