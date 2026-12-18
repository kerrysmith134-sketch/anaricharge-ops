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


## 2026-12-16：D1 询盘优先级与内容反馈

- 先读 ops/playbooks/qualification.md 与 scripts/metrics/lead_priority.py。该评分器只读，不改账本、销售状态或 Brevo。
- 单条评估：python3 scripts/metrics/lead_priority.py score <submission_id>。周期反馈：python3 scripts/metrics/lead_priority.py report --days 90 --json 08-execution/inquiry/lead-priority-report.json。
- 分开看 Lead Fit 与 Lead Intent；文本细分只是候选证据。未知字段不能当负面，营销 consent 不参与评分。
- SAQO 仍需六条件人工确认。Lead Fit / Intent 不能当 Deal Probability，不能自动晋级或 disqualify。
- 用 content_path / project type / ICP / lost reason 的 D1 生命周期结果反哺选题；小样本只看 counts，不计算 conversion rate。R16 冻结期只做内部诊断，不改站点。

## 三条铁律
1. **空样本 ≠ 0**：无数据时说"未知"，不说"没有"（工具已内置守卫）
2. **规则落在最近处**：写在文档里的规则=假设没人读；写进输出行/退出码才算数
3. **改数据前先 grep 谁在读这个路径**（`sources.json` vs `sources_110.json` 的血泪）



## 2026-12-17：Google 原生 AI 搜索表现测量

每日 GSC 原始数据由 `scripts/gsc_pull.py` 拉取时，会额外尝试 Search Analytics API 的 `scope=generativeAi`：
- Surface 分开记录：`type=web`、`webMultimodal`、`discover`。
- 每个 surface 先执行无维度汇总：web/webMultimodal 请求 `dimensions=[]` + `aggregationType=byProperty`，与 Search 报告属性级图表口径一致；Discover 的 API 不支持 `byProperty`，因此使用 `dimensions=[]` + `aggregationType=byPage`，并明确记录聚合口径。
- 分维度请求的聚合口径也固定：Search 的 page = `byPage`，date/country/device = `byProperty`；Discover 的 page/date/country 全部 = `byPage`。Discover 的 device 记录在 `unsupported_dimensions`，不作为 API error。所有 surface 均不请求 query，不生成 position。
- 页面维度仍可能只返回 top rows；`page_dimension_returned_totals` 只作返回行合计。全站/Surface 汇总优先使用 `summary_aggregate.metrics`，并保留 `requested_aggregation_type` 与 `response_aggregation_type`。
- 日期边界和 `first_incomplete_date` 固定按 Pacific Time (`America/Los_Angeles`)；`property_tz`、`property_today`、`pulled_at_property_tz` 是旧版兼容字段，不代表可配置的网站属性时区。
- 使用同一数据窗口与 `dataState`，date 维度的 `first_incomplete_date` 原样保留。
- 标准 `gsc_pull.py` raw snapshot 写入 `generative_ai` 节点；daily dashboard 优先复用 36 小时内、包含 GenAI 节点的窗口匹配快照。
- 如果快照缺少该节点、时间戳不可验证或超过 36 小时，daily dashboard 使用已取得的只读 token 补采 GenAI（不覆盖标准 GSC raw 文件），写入 `gsc-generative-ai-YYYYMMDD.json`，并在 dashboard 中保存相对路径、SHA-256、窗口、状态和 freshness。
- `ai_visibility.py` 接受文件或内存 snapshot；原始快照 freshness 缺失/过期不会当成新鲜。飞轮读取最新 `ai-visibility-YYYYMMDD.json`，但仅作为独立 observation，不进入 O1–O4、KPI gap 或自动动作。
- 若要临时跳过标准拉数脚本的新接口，可使用 `--skip-generative-ai`；daily dashboard 若其自身仍被执行且已授权，会在没有新鲜 GenAI 节点时单独补采。

**状态语义：**
- `available`：至少一个 surface 的汇总或维度请求成功，且至少一个请求返回行。
- `no_rows_returned`：三个 surface 的汇总和维度请求均成功，但都没有返回行；不能解释成外部 LLM 引用为零，也不能据此推断站点没有生成式 AI 曝光资格。
- `summary_aggregate.status=row_returned`：汇总行真实返回；若为 `no_rows_returned`，汇总指标保持未知，不补零。
- `partial`：部分维度/surface 成功，其他请求失败；逐项查看 errors。
- `unavailable` / `auth_unavailable`：请求失败或没有有效 OAuth；未知，不可记 0。
- `not_collected`：旧快照没有该节点；不能回填猜测。
- `skipped`：操作人显式跳过。

**严禁合并为一个 GEO 分数：** Google Generative AI Search 数据、GA4 第三方 AI referral sessions、Perplexity/ChatGPT/Claude 定期 citation sampling 必须分开汇报。API 没有 query/average position；页面求和只覆盖 API 返回行，必须保留 returned-row basis。


## 2026-12-17：Google 原生 Generative AI Search Console 只读取数验收

每日看板在生成 GSC raw snapshot 时，会并行增加 `generative_ai` 节点；不需要另开第三方 API，也不会改变原有标准 Web Search Analytics 的查询字段。

### 凭证环境中的首轮验收
1. Search Console 的日期边界固定按 Pacific Time (`America/Los_Angeles`) 计算，不是可任意配置的网站属性时区。使用已 finalized 的历史窗口先做权限/结构验收；如要观察近期数据，默认 `dataState=all` 并保存 date 维度 metadata 中的 `first_incomplete_date`。
2. 在有现成、授权的 GSC OAuth 凭证环境执行标准拉取命令，AI scope 默认随同采集：
   ```bash
   python3 scripts/gsc_pull.py --start <START_YYYY-MM-DD> --end <END_YYYY-MM-DD> --out 08-execution/daily/gsc-<PULL_DATE>.json
   ```
3. 检查输出 raw JSON 的 `generative_ai.status` 与三个 surface 的状态；保存 `generated_at`、`report_timezone`、`pulled_at_report_tz`、`report_today`、`data_state`、请求窗口和 raw JSON。旧字段 `property_tz` 等仅用于兼容。确认每个 surface 都有 `summary_aggregate`；Search web/webMultimodal 是 `byProperty`，Discover 是 `byPage`。同时确认各维度的 aggregation type 符合本节约定。
4. `available` 表示至少有一个 surface 的汇总或维度请求成功且返回行；`no_rows_returned` 表示该窗口全部汇总和维度请求成功但没有行；`partial` 要查逐 surface / dimension errors，尤其汇总请求失败；`unavailable` 或 `auth_unavailable` 是未知/权限问题，绝不转成 0。
5. 全站/Surface 指标读取 `summary_aggregate.metrics` 并检查 `summary_aggregation_basis`。Search 是 byProperty；Discover 是 byPage，必须显式标为 Discover page-aggregated，不得与 Search property-aggregated 指标混作同一口径。
6. `page_dimension_returned_totals` 只是 API 实际返回页面行的合计，不是权威总量；不要用于与 Search Console UI 的总量直接作等值断言。
7. 复核每日 dashboard 的 `ai_visibility.gsc_generative_ai`、`ai_visibility.gsc_generative_ai.freshness` 与 `ai_visibility_snapshot.path/sha256`。若快照是补采文件，确认其窗口与 dashboard 一致。飞轮 `snapshot-YYYY-MM-DD.json` 的 `ai_visibility` 仅作观测，不进入 O1–O4。GA4 AI referral sessions、外部 GEO query citation sampling 和 Google GenAI 三类数据必须保持独立。

### 安全与事实边界
- 不读取/输出 OAuth secret，不复制凭证，不修改 OAuth scopes；如 403/401，交管理员检查已有 readonly scope 与该 property 的访问权限。
- 不用 `type=aiOverview` 或 `type=generativeAI`；请求采用 `type=web|webMultimodal|discover` + `scope=generativeAi`。
- 不请求 query 维度，不生成 average position，也不将 Google 原生 GenAI impressions 解释为 ChatGPT/Claude/Perplexity 引用。
- API 的 rows 受 top-row 限制，不能保证全部数据；任何页面维度合计必须披露 returned-row basis。
- 无权限、请求失败、旧快照、跳过采集、成功但无返回行是不同状态，不能统称为零曝光。
- 这段代码与 Python 3.12/3.13 离线 CI 通过，仅证明请求/解析/状态处理契约；**只有在已授权环境完成一次真实 property read 后，才可把 API capability 标为 production-verified。**
