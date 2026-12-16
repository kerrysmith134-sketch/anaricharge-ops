# ANARI 知识与进化机制 · 入口（后续会话从这里开始）

> **先读 [`PLAYBOOK.md`](PLAYBOOK.md)**：每天/每周/每月该跑什么、出问题查哪里。

## 当前入口（2026-12-14）

- **增长北极星与日常运营章程**：[`GROWTH-OPERATING-CHARTER.md`](GROWTH-OPERATING-CHARTER.md)
- **最新状态附录**：[`STATUS.md`](STATUS.md) 顶部 2026-12-14 附录；下面旧数据仅为历史记录。

## 一分钟理解这套东西
```
书（L1 框架）  +  论文/博客/官方（L2 操作）  +  自有数据（L3 判定）  →  原理卡  →  skill 变更  →  14 天 KPI 验证
```
**反例**：只堆 L2 资料不写 L1 框架 = 资料汇编，不是方法论（见 `methods/_LAYERS.md` 里我 12-01 犯的错）。

## 目录导航
| 路径 | 是什么 | 什么时候看 |
|---|---|---|
| `knowledge/methods/` | **8 份方法论**（L1/L2/L3 分层） | 做任何域的工作前先读对应一份 |
| `knowledge/cards/2026-12.json` | **131 张原理卡**（以 `cards/2026-12.json` 实际文件为准）（claim + falsifier + 出处 + 动作 + KPI） | 需要"这条结论凭什么"时 |
| `knowledge/books/` | 43 本书的公开摘要提炼 + 12 本跳过理由 | 想知道某条框架来自哪本书 |
| `knowledge/books.json` | 55 本书单（core/extended/skip + 接哪个 skill） | 安排阅读顺序 |
| `knowledge/sources_110.json` | 114 个来源（A/B/C 分级） | 找某个领域的权威源 |
| `knowledge/high_frequency.json` | 9 个可用 RSS（高频源） | 每周轻量收集 |
| `knowledge/inbox/` | 每周 inbox + 候选清单 | 每周蒸馏 |
| `knowledge/proposals/` | skill 变更提案（未应用） | 审提案 |
| `knowledge/applied.json` | 台账：哪个技能被塞了哪些卡 | 查改动来源 |
| `knowledge/baselines/` | KPI 基线快照 | 验证对比 |
| `knowledge/LEDGER.jsonl` | 每轮循环记录 + 验证状态 | 查"改了什么、验证结果" |
| `ops/FREEZE.json` | 冻结期状态与预算 | 任何改动前先看 |

## 脚本（都在 `scripts/knowledge/`）
| 脚本 | 何时跑 |
|---|---|
| `weekly_ingest.py` → `weekly_distill.py` | 每周：收 9 个 RSS → 出候选清单 → 深读写卡 |
| `cycle.py --month YYYY-MM` | 每月 1 日：基线 → 摄取 → 校验 → 提案 → 台账 |
| `cards.py validate` / `propose.py --apply` | 改卡后校验 / 审完提案后应用 |
| `baseline.py [--compare <基线>]` | 拍基线 / 对比基线 |
| `verify.py [--selftest\|--rollback]` | 14 天到期判定 / 自检 / 生成回滚清单 |
| `audit.py` | **每轮收尾必跑**：六项一致性审计 |
| `scorecard.py` | 看哪个技能卡太少、验证是否到期 |
| `conflict_scan.py` | 扫技能里是否还在教 `invalidated.json` 里的旧做法（cycle 收尾必跑） |
| `feedback.py` | **卡片反馈通道**：`add --card <id> --note "..."` 登记外部反馈并标 needs_review；`list` / `close` |
| `reports/2026-12-card-quality-ledger.csv` | **98 张卡的质量台账**（id/域/tier/role/quality/是否核对/来源）|
| `verify_coverage.py` | 来源核对覆盖率（A/B 级已核对 vs 未核对清单；避免重复核对）|
| `skill_binding_check.py` | 每张绑定卡是否真出现在技能文件（正反双向；防知识丢失）|
| `sources_consistency.py` | 两个来源文件是否一致；**月度循环前置步骤**：先把首页 URL 换成具体文章 |
| `distill_queue.py` | 可蒸馏待办（区分索引页与真文章）|
| `geo_ledger_check.py` | 两个来源文件是否一致（`sources.json` 才是摄取源，`sources_110.json` 是登记册）|
| `geo_manual_ingest.py` | 人工 GEO 结果入库（读 answers 表格 → 含 per_query 的采样记录）|
| `consent_rate.py` | 询盘同意率（只看 11-13 改版后的询盘；无样本时明确说「未知」）|
| `funnel_baseline.py` | D1 第一方漏斗基线（入口 <20 拒绝算比率，防假基线）|
| `geo_ledger_check.py` | GEO 采样台账完整性（时间/per_query/cited 一致性/引擎登记）|
| `status_freshness.py` | 两个 STATUS 文件的过期检查（mtime 主判据；>3 天提示）|
| `safe_edit.py` | **替换后回读校验**的编辑器（原文不匹配即失败，防「假 ✅」）|
| `site_repo_guard.py` | 冻结期内站点仓库必须干净（防「沙箱演练改生产」事故复现）|
| `doc_counts_check.py` | 交接单/状态文档的卡数与绑定数是否与仓库一致（防交接单过期）|
| `date_consistency.py` | 判定日期一致性（唯一真源 = cohort verdict_schedule；扫出过期字面量）|
| `weekly_checks.sh` | **周检一条命令**：审计/自检/冲突/时效/口径/判定窗口/GEO 节奏/来源链接 八项（`--quick` 跳过网络）|
| `source_links_check.py` | 卡片来源链接可达性（A 级默认 / `--all` 全量）|
| `kpi_preflight.py` | 报数前 6 项口径体检 |
| `geo_cadence.py` | GEO 8 周采样协议检查器：该不该采、剩几次、有效样本量提醒（见 `knowledge/geo-8week-protocol.md`） |
| `freshness.py` | 时效审计：年龄（fresh/aging/stale）+ 复核状态（reviewed/scheduled/overdue）双维度 |
| `rebuild_sections.py` | **改完卡片后必跑**：以卡片库为准重建技能索引（幂等，防台账漂移） |
| `compact_sections.py` | 技能被知识淹没时（占比 >40%）：压缩为一行动作 + id |
| `consolidate.py` | 同一能力在团队/遗留两库都有时：收敛到团队库，删除双写 |
| `signal.py` | 验证到期前的**方向读数**（明确非判定） |


## 每月必须做的一件小事
**至少读 1 篇一手论文（arXiv / 官方研究），不只看综述。**
起因：2026-12-01 我们依据二手综述以为「FAQ/schema 能提升 AI 引用」，
读了 Chen & Koudas 2026 原文才发现站内对比中它是伪信号（页面属性只解释 2.8% 引用差异）。

## 知识时效规则（2026-12 起）
- 每张卡必须有 `review_due`；`durability` 二选一：
  - `time_sensitive`（算法行为/基准数字）：12 个月复核、24 个月视为 stale
  - `foundational`（思想框架/因果原理）：36 个月复核、60 个月视为 stale
- **复核逾期（overdue）的卡不得继续指导动作**，必须先复核并写 `review_note` + `review_support`
- 复核不等于改主张：确认有效就延后 `review_due`，无效才升级来源或作废

## 知识落点规则（2026-12-02）
- 知识只能写进 **团队库 `.agents/skills/`** —— 运行时只加载这里的技能；`02-skills/` 是遗留库，**不再承载新知识**
- 2026-12-02 已把 40 张卡从遗留库迁到团队库，新建 3 个团队技能承载：
  `search-keywords`（关键词）/ `technical-seo-audit`（技术审计）/ `content-brief`（内容 brief）
- 遗留库现仅作历史参考，若需要在遗留库里找知识，先确认它已迁移

## 硬规则（违反就别提交）
1. 卡片必须有 `falsifier`（写不出反例 = 没读懂）
2. 每个域必须同时有 `core_frame`（书）与 `tactical_supplement/own_data`（`cards.py` 已强制）
3. 每份方法论必须有 L1/L2/L3 三段
4. skill 变更只允许**追加**，不允许重写原有段落（重构需用户批准）
5. 每次变更挂 KPI + 14 天验证；无改善 → 回滚并记 `failed`
6. 事件名 ≠ 原因：任何"失败率"判断必须先看事件 `detail`（12-01 踩过）

## 当前状态（2026-12-01）
- 卡片 65（core 29 / tactical 31 / own 5）· 技能 32 · 绑定 107
- 方法论 8 份 · 书 43 提炼 / 12 跳过 · 源 114（9 个 RSS 可用）
- 验证状态 **pending**，到期 **2026-12-15**
- 最近一轮：`knowledge/reports/2026-12-cycle-3.md`



## 2026-12-16：Google Search AI 指标与团队采用度
- Skill 修订提案：knowledge/proposals/2026-12-16-generative-ai-measurement-skill-delta.md（marketing-measurement / geo-ai-visibility，append-only；runtime 应用前必须快照）。
- 团队升级报告：knowledge/reports/2026-12-16-team-upgrade.md。
- 官方 Search AI 指标：scripts/gsc_pull.py 的 generative_ai 字段；North Star 独立 section：google_search_generative_ai。
- 结构化采用度：run_log.py append --skills ... --methods ... --cards ...；自报读取、技能文件存在、方法论和卡片引用分别统计。
