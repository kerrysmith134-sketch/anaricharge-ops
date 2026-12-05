# GSC 生成式 AI 性能报告（月记） · 模板

> 人工从 GSC 后台抄数（API 取不到，见卡 `gsc_ai_report_no_individual_queries`）。
> **没有该报告 = 写 `unavailable`，不要留空、不要编数。**

```
month: 2026-12
property: sc-domain:anaricharge.com
captured_at: 2026-12-31
availability: available | unavailable
ai_impressions:
ai_clicks:
ai_ctr_pct:
top_pages:            # 页面级前 3（路径 + 点击）
  - /cost/120-kw-dc-fast-charging-station | 3
query_groups:         # GSC 只给查询组，不给单条查询
  - cost
  - how-to
note:
```

抄数方法：GSC → Search Console → （若已推送）生成式 AI 性能报告 → 选 property → 时间范围「上个月」→
记 AI 展示 / AI 点击 / AI CTR / 页面表；Queries 区只记**查询组名**，不要试图记单条查询。
