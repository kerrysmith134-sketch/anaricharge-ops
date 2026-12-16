# 知识系统操作手册（2026-12-03）

> 一页纸回答：**今天/本周/本月分别该跑什么，出问题查哪里。**
> 制度细节见 `INDEX.md`；质量与局限见 `MECHANISM-LIMITS.md`。

## 每天（1–2 分钟）
```bash
python3 scripts/knowledge/site_repo_guard.py        # 站点仓库是否被误改（冻结期必须干净）
python3 scripts/knowledge/date_consistency.py       # 判定日期有没有漂
```

## 每周（10 分钟）
```bash
bash scripts/knowledge/weekly_checks.sh            # 23 项；网络检查若超 7 天未跑则自动补跑
```
| # | 检查 | 失败含义 |
|---|---|---|
| 1 | audit | 卡片/技能/台账不一致 |
| 2 | selftest（17 例） | 护栏本身坏了 |
| 3 | conflict_scan | 又在教已推翻的做法 |
| 4 | freshness | 复核逾期 |
| 5 | kpi_preflight | 报数口径有坑 |
| 6 | cohort_verify | 判定窗口守卫 |
| 7 | date_consistency | 日期漂移 |
| 8 | feedback 未关闭项 | 有人提了反馈没处理 |
| 9 | doc_counts | 交接单数字过期 |
| 10 | verify_coverage | 来源核对覆盖率 |
| 11 | status_freshness | 状态文件过期 |
| 12 | site_repo_guard | 站点仓库脏 |
| 13 | geo_ledger_check | GEO 台账缺 per_query |
| 14 | skill_numbers_audit（粗筛）| 技能正文数字无限定词 |
| 15 | funnel_baseline | D1 漏斗样本不足（会拒绝算比率）|
| 16 | consent_rate | 询盘同意率（改版后）|
| 17 | sources_consistency | 两个来源文件不一致 |
| 18 | skill_binding_check | 绑定的卡没写进技能文件 |
| 19 | 队列数字一致性 | 文档里的页数/阈值与 cohort JSON 不符 |
| 20 | 队列补丁可应用性 | 队列页被第三方改过（旧标题不再匹配）|
| 21 | 文档链接存在性 | PLAYBOOK/INDEX 里写的脚本或链接失效 |
| 22 | 排期 tier 台账完整性 | 新建排期没登记 tier（违反 R14）|
| 23 | 规则→实现覆盖 | 文档里写了、代码没实现的「规则幽灵」|
| 22 | **守卫反例自测** | 冻结闸 / 演练开关 / 索引口径 / GEO 节奏 四道是否真会拦 |
| 23 | **判定链反向自测** | 6 道闸（日期/覆盖/执行/数据覆盖/位次/正常）是否真的会拦 |
| 24 | 索引审计口径 | 最新审计是 partial 却被当全量报 |
| 25 | 来源链接（--all 时）| 死链 |

## 想知道「三条目标到哪了」
```bash
python3 scripts/knowledge/objective_status.py
```
一段输出给出：① 卡片/领域覆盖 · ② 闭环次数与提案 · ③ 队列/阈值/判定日/询盘/SAQO/GSC 最新窗口。
**不要凭记忆叙述进度**——这个脚本就是答案。

## 每月（30 分钟）
0. `python3 scripts/knowledge/next_domain.py` → 看这个月该做透哪个领域（读台账，不靠记）
1. **来源校准**（人工）：把 `sources.json` 里 1–3 个首页 URL 换成具体文章
2. `python3 scripts/knowledge/distill_queue.py` → 确认「可蒸馏待办 ≥1」
   - **cycle.py 自带守卫**：若本轮「可蒸馏待办 = 0」，会在 ingest 步打印
     「摄取质量差 … 本轮不应写卡」并把 `ingest_quality=poor` 写进台账
     （防被「≥10 张卡」指标逼着硬造卡）
3. `python3 scripts/knowledge/cycle.py --month YYYY-MM` → 摄取→校验→索引→提案→审计→台账
4. 蒸馏：从新文章提炼 1–3 张卡（**必须能逐句引用原文**）
5. `python3 scripts/knowledge/cycle.py --month YYYY-MM --verify` 看到期

## GEO 归因决策树（按顺序问）
见 [`geo-attribution-decision-tree.md`](geo-attribution-decision-tree.md)：需求 → 查询级位次 → 零点击吸收 → 技术 → 概率化被引。

## GEO 前置检查（做任何 GEO 优化前先跑）
```bash
python3 scripts/knowledge/geo_page_precheck.py --page /cost/60-kw-dc-fast-charging-station
```
输出：GSC 28 天/周窗口展示、sitemap/线上状态、canonical/robots、字数/表/FAQ、已有被引 k/n。
**零展示 → 先解决「有没有需求」，不要改页面或加内链。**

## GEO 逐页面测量（重复采样）
```bash
python3 scripts/knowledge/geo_repeat_sample.py --page /cost/30-kw-dc-fast-charging-station \
    --query "30 kW DC fast charger cost" --times 8 --cooldown 360
```
**单次结果只作线索**：同一查询重复 ≥8 次，报「被引 k/n」；限流会记 rate_limited 并加长冷却。

## 月度事项（容易忘的）
```bash
python3 scripts/knowledge/monthly_due.py     # 目标校准 / 知识循环 / GSC AI 报告 / 实验复测 / 第二批窗口
```

## 月度目标校准
每月按 `knowledge/calibration-2026-12.md` 的方法（**实测单位经济反算**）写 `knowledge/targets-YYYY-MM.json`。
`north_star.py` 优先读它；周检「本月目标校准」会在缺失时报红（回落到旧目标 = 拿过期周期算落后项）。

## 内链缺口（解冻后执行）
```bash
python3 scripts/knowledge/internal_link_gaps.py --top 12
```
输出「位次 11–30、入链少、展示多」的目标页 + 每个页 3 个建议来源（全站高流量、未链、同族优先）。
12-05 实测：36 个目标页；改动属站点内容，需解冻后走 publish 流程。

## 实验基线/复测（内链加权）
```bash
python3 scripts/knowledge/experiments.py baseline   # 执行前存基线（现在就可以存）
python3 scripts/knowledge/experiments.py compare    # 28 天后复测出判定
```
同一份数据不会出结论（会提示「等 28 天后」）。

## 第二批队列（12-27 之后）
```bash
python3 scripts/knowledge/cohort_batch2_candidates.py --top 12
```
规则写死在代码里（位次 4–15 · 展示 ≥50 · 非第一批 · 排除问句型 · 排除他方品牌/机构名）。
**候选 <10 → 按预注册本批作废**，改走内链/正文，不硬凑。

## 关键日期（今年 12 月）

> 四步的完整操作+验收标准在 [`HANDOFF-DATES.md`](HANDOFF-DATES.md)——**任何会话都能照做**，不依赖当前会话还在跑。
| 日期 | 动作 | 入口 |
|---|---|---|
| ~~12-08~~ | ~~GEO 第 8 次采样~~ **已完成（12-05，8/8）** | 见 `reports/2026-12-05-geo-8th-sample.md` ｜6-12-08.md` |
| **12-13** | 执行 11 页补丁并发布（已授权）| `bash scripts/knowledge/execute_cohort.sh --apply --yes` |
| 12-20 | 7 天方向（不判定）| `cohort_verdict.py --directional` |
| **12-28** | 14 天机械判定 | `cohort_verdict.py --gsc <file>` |

## 需要用户拍板的事
一页清单在 [`decisions/DECISION-SHEET.md`](decisions/DECISION-SHEET.md)：
12 项决策、每项写明「建议 / 不定的默认后果 / 最晚时间」。
**只有 3 项真会卡**（知识循环提示词 · 判读窗口 · Novekta SAQO），其余都有安全默认。

## 下结论前（必读）
[`METHOD-MEASUREMENT.md`](METHOD-MEASUREMENT.md)：**10 条实测测量陷阱**（空样本/渲染失败/累计值/mtime 选错/读写不同文件/阈值两处/静态 HTML/非随机对照/同数据比/查询匿名化）。
每条都给了本月真实误判与对应护栏。

## 出问题时先查哪里
| 现象 | 先看 |
|---|---|
| 数字与网页不一致 | `reports/2026-12-execution-runbook.md`（口径）+ `kpi_preflight` |
| 脚本说 ✅ 但文件没变 | 用 `scripts/knowledge/safe_edit.py`（替换后回读）|
| 判定日期不对 | `cohorts/2026-12.json` 的 `verdict_schedule` 是唯一真源 |
| 不知道改哪个文件 | `scripts/knowledge/sources_consistency.py`（会打印 ingest 读哪个）|
| 怀疑知识没生效 | `skill_binding_check.py`（绑定是否真写进技能）|
| 判断"有效/无效" | **先看 `execution_audit.py`**；没执行就不能判失败 |

## 三条铁律
1. **空样本 ≠ 0**：无数据时说"未知"，不说"没有"（工具已内置守卫）
2. **规则落在最近处**：写在文档里的规则=假设没人读；写进输出行/退出码才算数
3. **改数据前先 grep 谁在读这个路径**（`sources.json` vs `sources_110.json` 的血泪）


## 2026-12-16：Google Search AI 测量和技能采用度

- scripts/gsc_pull.py 默认追加 scope=generativeAi, type=web，分别保存无维度 property 总量、page 和 date 维度；记录属性时区、pull time、dataState 和 first_incomplete_date。
- scripts/metrics/north_star.py 在 sections.google_search_generative_ai 独立呈现 clicks / impressions / CTR，不与普通 Web 总量混加。
- 该 API 不返回 AI 平均排名和单条 query；no rows 记为 unknown，不当作零。Search Analytics 有 top-row 限制，property totals 使用无维度响应。
- Search Console Insights AI query groups 是独立 UI；只有 anaricharge.com 属性实际可见时才记录 query-group、impressions 和 impression-share range。
- Bing Webmaster Tools AI Performance 记录导出日期、引用 URL、grounding query phrases 和 citation totals；它是引用活动样本，不是排名或完整答案日志。预览版 Intents/Topics/Citation Share/Compare 应标为 preview。
- Claude / ChatGPT / Perplexity / Gemini 是不同搜索体验；官方文档不公开统一 GEO ranking factor。记录平台和样本，不拼成虚构总分。
- run_log.py append 新增 --skills / --methods；逐次记录声明读取的技能名、SKILL.md 文件存在情况、方法论 ID 与 --cards。该字段是自报采用度，不等于质量证据。
- skill_adoption.py 分别报告文本提及代理和 run-log 结构化记录，不能混为实际使用率。
- runtime .agents/skills 更新、snapshot 和 skill_binding_check --strict 仍须在真实运行目录完成，方案见 knowledge/proposals/2026-12-16-generative-ai-measurement-skill-delta.md。
