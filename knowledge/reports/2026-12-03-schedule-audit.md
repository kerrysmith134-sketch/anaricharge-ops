# 排期任务与当前机制的偏差审计（2026-12-03）

## 现状
`schedule_list` 实测：**54 个任务**（active 50 / ended 4）。
- **`target.kind="new"` 数量：0** ✅（R13 要求，历史 20 个已全部改固定会话）
- 全部投递到固定会话（`session-...`）

## 发现两处偏差（**未改，需用户批准**）

### 1) 「知识循环」任务的提示词与今天查清的事实冲突
任务 `schedule-bdfef363`（每月 1 日 10:00）要求：
- 「摄取：`ingest.py --domain <本月域>`」
- 「写卡 **≥10 张**」
- 引用 `growth_trend.py` 与 `knowledge/cards/<YYYY-MM>.json`

但 2026-12-03 实测：
- `ingest --domain` 抓的是 **sources.json 里的 URL**，其中多为博客首页 → **可蒸馏待办 = 0**
  （53 个来源 md，加严判定后可蒸 0 张）
- `growth_trend.py` 已废弃，现用 `trend_classify.py`（11 月因直接改它出过两次错）
- 卡片文件现在是固定 `cards/2026-12.json`，不是按年月新建

**后果**：该任务每月会按旧流程抓一堆首页、然后为了凑「≥10 张」可能硬造卡——
正是我们这周花力气清掉的问题（24 张来源错标卡）。

### 2) 「月度策略复盘」提到 12-15
任务 `schedule-b328fdc4` 正文含「12-15」。我们的判定日是 **12-28**（cohort verdict_schedule），
若该提示词里有依赖 12-15 的假设，会与预注册冲突。需人工确认上下文（本审计未改）。

## 建议（等你点头再动）
1. 把「知识循环」提示词改为：
   - 前置：`sources_consistency.py` + `distill_queue.py`，确认「可蒸馏待办 ≥1」
   - 摄取：**先把 1–3 个首页 URL 换成具体文章**（人工），再跑 `ingest --domain`
   - 写卡：**目标 1–3 张，宁少勿凑**；每张必须逐句可引用原文
   - 验证：用 `cohort_verdict.py`/`trend_classify.py`，不再用 `growth_trend.py`
2. 「月度策略复盘」核对 12-15 的出现位置，改为指向 `verdict_schedule`

**我没有直接改排期**：修改/新建定时任务需要你明确要求（系统约束）。
