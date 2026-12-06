# 交接索引（2026-12-05 更新）— 下一会话从这页开始

> 目标 `goal-84bc59b7`：①知识沉淀 ②闭环 ③用真实数据验证。
> 现状：**①完成 · ②完成 · ③等 12-28 判定**。

## 一、先读三份（按顺序，10 分钟）
| 文件 | 作用 |
|---|---|
| [`STATUS.md`](STATUS.md) | 当前状态 + 12-05 三结论 + 判定链加固 |
| [`HANDOFF-DATES.md`](HANDOFF-DATES.md) | 四个日期各做什么（12-08 / 12-13 / 12-20 / 12-28）|
| [`HOW-TO-EXTEND.md`](HOW-TO-EXTEND.md) | **操作手册**：加卡/加规则/加守卫/开实验/改文档的硬规矩 |
| [`geo-attribution-decision-tree.md`](geo-attribution-decision-tree.md) | **GEO 归因决策树**：需求→位次→吸收→技术→概率 |
| [`preregistration-batch2-2026-12.md`](preregistration-batch2-2026-12.md) | **第二批预注册**（6 页 CTR 修复，12-14 起，12-29 判）|
| `08-execution/knowledge/2026-12-06-day-summary.md` | **12-06 日结**（数字/新工具/修掉的问题/明日第一件事）|
| [`reports/2026-12-06-closing-statement.md`](reports/2026-12-06-closing-statement.md)（**收尾陈述**）· [`reports/2026-12-06-final-verification.md`](reports/2026-12-06-final-verification.md)（最终验证）· [`reports/2026-12-06-objective-evidence-map.md`](reports/2026-12-06-objective-evidence-map.md) | **目标证据地图**：逐条断言 + 可复跑验证命令 |
| [`reports/2026-12-06-knowledge-inventory.md`](reports/2026-12-06-knowledge-inventory.md) | **知识库清单**（130 卡按域/tier 分布）|
| [`TIMELINE.md`](TIMELINE.md) | **一页时间线**：12 月/1 月各事件 + 已知阻塞 |
| [`METHOD-MEASUREMENT.md`](METHOD-MEASUREMENT.md) | **下结论前必读**：10 条实测测量陷阱 |

## 一之二、最近一次收尾状态
[`reports/2026-12-06-final-state.md`](reports/2026-12-06-final-state.md)（最新）· [`reports/2026-12-05-closing-state.md`](reports/2026-12-05-closing-state.md)：周检 29/30、站点同步、SAQO 1/$80k、
以及「四项只能等真实事件的事」（③ 成立否 / GSC AI 报告 / 内链实验基线 / 50kW 窄页）。

## 二、随时可跑的命令
```bash
python3 scripts/knowledge/objective_status.py        # 三部分现状（卡/闭环/KPI）
bash scripts/knowledge/weekly_checks.sh --quick      # 27 项周检（唯一红项：站点仓库被并行团队占用）
python3 scripts/knowledge/audit.py                   # 六项一致性
python3 scripts/knowledge/selftest.py                # 19 例故障注入
```
守卫反向自测（异常才生效的闸）：
```bash
python3 scripts/knowledge/cohort_gate_selftest.py    # 判定链 6 道闸
python3 scripts/knowledge/guards_selftest.py         # 冻结/演练开关/索引口径/GEO 节奏 4 道
```

闭环相关（2026-12-05 新增）：
```bash
python3 scripts/knowledge/targets_check.py           # 本月目标校准是否存在（周检已含）
python3 scripts/knowledge/geo_repeat_sample.py --help   # 逐页重复采样（≥8 次才下结论）
python3 scripts/knowledge/monthly_due.py              # 月度易忘事项（校准/循环/GSC AI/复测/第二批）
python3 scripts/knowledge/rule_verification.py list  # 哪些规则被验证过（confirmed/refuted/tested）
python3 scripts/knowledge/inquiry_banner_selftest.py # 线上询盘成功页两态（脚本级双分支）
python3 scripts/knowledge/experiments.py compare     # 内链实验复测（同一份数据不出结论）
python3 scripts/knowledge/verdict_report.py --gsc <文件> --out knowledge/reports/2026-12-28-verdict.md
```

## 三、三个实验（预注册 + 工具都就绪）
| 实验 | 状态 | 何时 |
|---|---|---|
| 12-13 标题队列（11 页，主判 7 / 可判 6）【执行时看[一页操作卡](reports/2026-12-13-operator-card.md)】| 11/11 可改 · 线上 11/11 旧标题 | **12-13 10:00 北京**（`schedule-e25cf318`）· 12-28 判定（`schedule-9125b72a`）|
| 内链加权（10 干预 vs 28 对照）| 基线已存 `experiments/internal-links-2026-12-baseline.json` | 12-27 后执行 |
| GEO 答案化（`/cost/` 改答案型）| 预注册 v2（已降级为「必要非充分」检验）| 12-27 后 |

判定/复测命令：
```bash
python3 scripts/knowledge/verdict_report.py --gsc <窗口文件> --out knowledge/reports/2026-12-28-verdict.md
python3 scripts/knowledge/experiments.py compare          # 内链实验（同一份数据不出结论）
```

**GEO 8 周采样已完成（8/8，2026-12-05）**：累计被引 4 次 ≥2 → 协议判定「开始被引」，转归因。12-10 不需要再采：周二档 12-08 14:00 北京距上次仅 6.16 天 <6.5，
会被节奏守卫拒绝（见 HANDOFF-DATES 第一节的节奏预判）。

## 四、这一轮建立的"不变量"（改代码前先看）
1. 阈值单一真源 = `cohorts/2026-12.json` 的 `success_criteria`
2. 冻结期 2026-11-29~12-12；`FREEZE_TODAY + --apply` 必须被拒
3. 发布前 `site/` 必须干净（防 sweep 他人改动）
4. 自动 GEO 采样写 `history.jsonl`（否则 cadence 不计数）；低置信排除分母
5. 任何"只在异常时生效"的闸，**必须同时写反例测试**

## 五、诚实边界（别当已完成）
- **③ 至今无任何 KPI 后果数据**：询盘 2 / SAQO 0 / Pipeline $0
- GSC 28 天（11-07~12-04，最新一次拉取）：73 点击 / 11,060 展示 / CTR 0.66%
- GEO 引用**引擎依赖**：Perplexity 1 条被引 vs web_search 0/4
- 统计力 55%：FAIL 只能写"未测出"
- 11 张卡（weak/partial）无法核对原文

## 六、待用户决定（`decisions/DECISION-SHEET.md`）
1. 知识循环是否继续（#1）
2. 窗口 A/B/C（#2）
3. Novekta SAQO 是否确认（#3，唯一能立刻改变北极星的一步）
4. title→内链产能转向（#14）
5. 参数型页面立项（#15）
6. 内链加权实验执行（#16）

## 七、回合上限说明（2026-12-05，第 320/320 轮）
本会话已达回合上限，目标**未完成**——因为 ③ 只能在 12-28 判定，属时间约束不是能力约束。
接手者请：读本页 → 跑 `objective_status.py` → 按 HANDOFF-DATES 对应日期推进。
**不要**把 ①② 的完成当成 ③ 有结果；当前 ③ 的读数是 0。

## 八、GEO 的第一方度量（2026-12-05 新增，需人工看一眼）
Google 2026-12 官方说明：**GSC 的「生成式 AI 性能报告」已含点击与平均 CTR**（此前只有展示）。
- 这是 GEO 第一次能在 GSC 里直接量（卡 `gsc_generative_ai_report_measures_geo`）
- **API 目前取不到**：`gsc_pull.py` 只支持默认 web searchType，没有 AI 报告端点
**怎么记（2026-12-06 新增，已可复跑）**：
```bash
cp knowledge/data/gsc-ai-report-template.md knowledge/data/gsc-ai-report-2026-12.md
# 人工从 GSC 后台抄数（没有该报告就写 availability: unavailable）
python3 scripts/knowledge/gsc_ai_report_ingest.py --file knowledge/data/gsc-ai-report-2026-12.md --dry
python3 scripts/knowledge/gsc_ai_report_ingest.py --file knowledge/data/gsc-ai-report-2026-12.md
```
台账：`08-execution/geo/gsc-ai-history.jsonl`（按月幂等，回读校验）。
**available 但缺数字会被拒绝入库**——宁记 unavailable，不记 0。

## 九之二、第二次续期结束（2026-12-06 14:xx，第 440/440 轮）

**本轮（401–440）新增的能力与结论**
| 类别 | 内容 |
|---|---|
| **度量顺序** | `geo-attribution-decision-tree.md`：需求 → 查询级位次 → 零点击吸收 → 技术 → 概率化被引 |
| **新工具** | `geo_page_precheck.py`（一屏查需求/收录/技术/被引）、`gsc_page_queries.py`（page×query，覆盖 43%）、`geo_repeat_sample.py` + `geo_citation_rates.py`（k/n + Wilson CI）、`snapshot_skills.py`（技能快照）、`batch2_logic_selftest.py` |
| **定案结论** | 30 kW 被引 **1/8（12%，CI 2–47%）** vs 40 kW **8/8（100%，CI 68–100%）**；两页结构几乎相同，唯一差别是 **GSC 11 周展示 0 vs 3** → **搜索需求缺失是上位约束** |
| **修掉的 bug** | d1_query 的 node PATH（每档报错）、selftest 4 项假红、周检项数 33/34 抖动、第二批 position 元组丢失、`.agents` 无版本历史（→ 快照） |
| **选题队列** | `08-execution/content/content-queue-2026-12-06.json`：10 条，**完全避开 12-13 观察窗**，全部排在 12-13 之后 |
| **周检** | 35 项（新增第二批判定逻辑反例自测），**全绿** |

**下一会话第一步**：读 `reports/2026-12-06-final-state.md` → `objective_status.py` → 按 `TIMELINE.md` 推进（12-13 看一页操作卡）。

## 九、第一次续期结束（2026-12-06 01:20，第 400/400 轮）

**续期阶段（361–400）新增的关键事实**：
1. GEO 抓取修好（`<main>` + `generating` + 180s）；**会被限流**，一次只探一条
2. 基线：**30 kW 未被引；60/90/120/240 被引（90 仅 6 入链也被引）** → 内链实验降级为单点检验
3. 新卡 `ai_cites_common_power_classes`：GEO 优先常见档（150 kW 是缺口，决策 #17）
4. 内链补丁已生成并过门禁（20 页 / 入链 5→25），**解冻后应用**
5. 环境坑已记录（node PATH / WebBridge full-access / 限流 / 并行团队 / 抓错标签）

**下一会话第一步**：读 [`reports/2026-12-06-final-state.md`](reports/2026-12-06-final-state.md) →
跑 `objective_status.py` → 按 [`TIMELINE.md`](TIMELINE.md) 推进（12-13 看一页操作卡）。

## 附：第 360 轮后的续期（2026-12-05 22:44，用户要求继续 → 上限 400）
回合上限已由 360 提到 **400**，会话继续；**目标仍未完成**——③ 只能在 12-28 判定，属时间约束。
- 当前读数：① 完成（120 卡 / A 43 / 196 绑定）· ② 完成（cycle 16 / 规则 15 / 周检 30 / 6 套自测）· ③ 待判定
- 队列：11 页（主判 7 / 可判 6）· 阈值 ≥6 点击 / 14 天 · 窗口 12-13~12-26
- 北极星：SAQO 1 · Pipeline $80,000（来自销售跟进，**不是机制验证结果**）
- 下一真实事件：**12-13 10:00 执行 11 页**（排期档 `schedule-e25cf318`；操作卡 `reports/2026-12-13-operator-card.md`）
- 之后：12-20 方向读数 → **12-28 10:00 判定**（`schedule-9125b72a`）

## 十、GEO 自动化现状（2026-12-06 更新，重要）
| 事实 | 说明 |
|---|---|
| **抓取逻辑已修好** | `READ_JS` 收紧到 `<main>` + `generating` 标志 + 等待 90s；单条实测拿到 2,230 字/5 来源 |
| **会被限流** | 同一会话连续查 10+ 次后，后续查询持续 chars=0；**必须每条新会话 + `--delay 30~45`** |
| **不要用 body.innerText** | Perplexity 生成中会把扩展界面文本混进 body → 1,181 字假样本（已修） |
| **基线未取得** | 30/40/60/200 kW 均 unknown；90 kW 已 cited。**未取得基线前不加内链** |
| 重跑命令 | `python3 scripts/knowledge/geo_baseline_probe.py --delay 45`（间隔数小时/换网络后） |
