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



## 2026-12-17：搜索下滑根因与索引商业价值保护（强制）

**GSC 近 28 天 0 impressions 只能触发调查，不是 noindex 充分条件。** 不得仅凭零展示、低展示、深排名或单次 Indexing API 检查，将页面改成 noindex、从 sitemap/LLM/Markdown/feed 删除或执行 301。

noindex 候选逐页必须提供：
1. GSC 页面维度 28/90 天窗口、property/timezone、pull timestamp、dataState、T+2 完整性和原始输出路径；query 隐私截断下缺失查询不等于无需求。
2. 页面业务角色：产品、解决方案、国家/市场、成本/报价、经销合作、案例、Depot/Fleet、工具、询盘或支持；是否为客户任务入口、销售资料或内链枢纽。
3. 商业证据：ICP 采购意图、销售使用、D1 submissions、SAL/SAQO/Pipeline/Won；unknown 保留 unknown，不推断来源。
4. canonical、hreflang、索引历史、入链来源、重复意图/蚕食、内容独特性与第一手证据。
5. 分类 keep-indexed / improve-after-freeze / merge-candidate / noindex-candidate / unknown；说明反证与回滚方案。noindex-candidate 必须人工批准，不允许脚本自动执行。

### 搜索下滑分类而非一刀切改标题
- impressions 下降、固定成熟页队列排名稳定：先核验需求变化和时间混杂因素。
- 固定成熟页排名恶化：检查抓取/索引、页面质量、内链、SERP 竞争与算法 rollout。
- 排名约 4–20 且有足够展示，CTR 异常：以 query/page 交叉证据检查 snippet 与意图；不能用全页 CTR 推断单一 query。
- 同意图多个 URL 分流：先做 query overlap 与主承接页判断，不直接 canonical/301。
- 产品/合作/成本/案例/工具/询盘页面必须单列商业角色，不得套普通文章的零展示清理阈值。

### 发布门禁必须是真实执行（强制）
- Site Gates / Browser Audit 只有在实际分配 runner、执行必需步骤、产出可核验日志并 success 时才算通过。
- `runner_id=0`、runner name 为空、`steps=[]`、skipped/cancelled、runner setup 前失败或没有日志，一律 NOT_RUN/BLOCKED。
- Cloudflare Build success 不能替代 facts、validate、links、Site Gates 或 Browser Audit。
- 合并前核对精确 head SHA、required checks、执行步骤和完成时间；PR 已合并不能反推测试已通过。
- 当前 Ops main 未启用 branch protection 且 rulesets 为空；管理员跟踪项见 Ops Issue #10。Website 管理员跟踪项见 Website Issue #61。

### 商业反馈闭环
- D1 的精确 page path 与 SAL/SAQO/Won 对应时，才是 direct page proof；产品类别/ICP/segment 只能作为 adjacent signal。
- topic coverage 必须覆盖产品、解决方案、成本、车队/Depot、合作伙伴、案例、工具和询盘等商业路径；未映射路径列入诊断，不可自动塞进某个主题。
- D1 仅 1–2 条样本时只报原始 counts；不算转化率。SAQO path unknown 不猜测回填。
- Deal name/description 写着 SAL/SAQO 不代表 CRM stage 已推进；核对真实 stage 和 stage_updated_at，无可信 stage ID 时交销售人工核实。
- 过程 KPI（文章量、发布量、任务数、Agent runs）不能覆盖 clicks/impressions/CTR/position、SAL/SAQO 和 verified Pipeline 的结果恶化。

### 本轮时间边界
R16 冻结至 2027-01-05；第一批 11 页实验 12-13～12-26，12-20 仅方向、12-28 正式判定。冻结期不修改实验页，不扩页/翻译，不批量 title/meta，不合并/301；本节只作为未来决策护栏。
详见 `reports/2026-12-17-root-cause-growth-recovery.md`。
