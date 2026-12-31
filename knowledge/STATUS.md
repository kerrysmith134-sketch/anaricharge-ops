# 2026-12-27 当前状态覆盖（优先于下方历史附录）

> 本节只记录截至 2026-12-27 从 GitHub、Actions、PR 记录和自动化回执核实的状态。下方 2026-12-14 及更早附录保留为历史记录；若与本节冲突，以本节为准。

## 仓库与发布状态

- **Ops main HEAD**：`145c89c670769e6c2d83ad5810da849128748540`（12-27 团队看板/历史记录更新；不是生产代码发布）。
- **Website main HEAD**：`8fde47d0dd628c90fcc3020d2450d61ff309177b`。
- **Website PR #63**：Draft，head `7ef5a7d4f82131b8ebd07aeb35d4cd8331e17f36`，未合并、未部署。用户报告该 head 的 Ubuntu/macOS Worker 专项测试 43/43 通过；GitHub Site Gates / Browser Audit 仍因 runner 未分配、日志 BlobNotFound 而没有真实运行；Cloudflare 对应 head 的构建证据仍未核实。
- **Ops PR #21**：Draft，塞内加尔 28 个候选 / 31 个来源 / 8 个 dossier；0 人工核验、0 Mission。来源档案为 excerpt-only SHA-256，不能替代完整页面存档或独立核验。
- **Ops PR #22**：本增长恢复任务报告与算法研究，Draft。
- **Ops PR #31**：growth trend workspace portability，head `87b2bd52a4c44bdf1437f5940b8d71cef777b779`，已 retarget 到 main；Python 3.12/3.13 Actions run `52069723381` 通过。
- **Ops PR #32**：GSC generative-AI scope 报告，head `ff71b1355e25c0334dc8564c44816b89fb506c34`，已 retarget 到 main；Python 3.12/3.13 Actions run `52069727639` 通过；尚未执行认证 GSC API 拉取。
- **Ops PR #33**：已关闭，未合并；其 workspace portability / fail-closed 改动已纳入 PR #35。
- **Ops PR #34**：Google AI Search 方法/知识卡校准，head `1868d4551ae028f39f04f77032773da1c1f217b0`，已 retarget 到 main；Python 3.12/3.13 Actions run `52069909312` 通过。
- **Ops PR #35**：增长诊断工作区可移植性 + 实验污染检查远端 HEAD 新鲜度校验，并将 `--ignore-execution` / `--ignore-contamination` 测试绕过参数改为默认禁用，只有显式 `ANARI_ENABLE_TEST_VERDICT_BYPASSES=1` 才能用于合成测试；head `2679ded9286ceca9e5ef0687e7fa4c13c2a73413`，Python 3.12/3.13 完整 Ops CI run `52101898805` 通过；新增逐项测试确认两个 bypass flag 默认均被拒绝。
- **Ops PR #36/#37**：已关闭，未合并；均由 PR #39 取代。
- **Ops PR #39**：GSC sitemap 重提脚本默认只读、显式 `--submit`，按精确 URL token 核验目标 sitemap 的 Last read，避免 sitemap.xml / sitemap.xml.gz 前缀误匹配；head `6ef592956b11f6a2b4a3fa067f10a92f4445780f`，最新 head CI 待完成。前一版本 #37 的 Python 3.12/3.13 完整 Ops CI 已通过 run `52100609763`；没有实际提交 sitemap。
- **Ops PR #38**：修正 GA4 诊断任务截止日期和 consent 验收标准，Draft。
- PR #31/#32/#34/#35/#37/#38 均未合并；未执行网站部署、发布、D1/CRM 写入、外联或广告支出。

## 网站技术源代码审计

- Website main `8fde47d0dd628c90fcc3020d2450d61ff309177b` 的只读源代码审计见 `knowledge/reports/2026-12-27-site-technical-source-audit.md`：313/313 sitemap URL 对应源码文件，861 条 hreflang 均有目标且互相返回；主要商业页 self-canonical/index-follow；未发现明显源码级 sitemap/hreflang/robots 阻塞。
- 该结论不等于生产部署一致或 Google 已索引；仍需 GSC URL Inspection 和生产响应核验。

## 增长与数据真值

- **当前增长恢复状态：未验证恢复。** 2026-12-27 每日自动化 run `b9c2c6f2-285c-8326-95da-bb9264514573` 已完成，状态 `OBSERVATION_ONLY`；本次无 GSC API receipt、无 D1/Lifecycle 读取、无 CRM 对账。
- 最近可引用的官方仓库 GSC 基线仍是 2026-11-05 至 2026-12-02：69 clicks / 10,076 impressions / CTR 0.68% / weighted position 20.16。它不是今天的数据。
- 12-14 至 12-20 的下降对比记录在 `knowledge/reports/2026-12-26-growth-recovery-mission.md`；原始新鲜 GSC 导出尚未归档，不可据此声称已经恢复。
- `ops/board-history.jsonl` 的 12-27 行是看板记录，不是本轮独立 D1 读取回执；询盘数不得仅凭该行升级为已验证的当前 D1 真值。
- D1 `submissions` 与 lifecycle 是询盘真值；GA4 consent 受限数据不能代替询盘或计算可信转化率。无 D1/CRM 回执时，新增 SAL/SAQO/Pipeline 必须标 UNKNOWN，不得写成 0 或推算。
- 2026-12-27 自动化回执明确说明当前运行环境没有挂载仓库或 GSC OAuth、Cloudflare D1、Brevo CRM 凭证；本轮没有执行这些生产数据读取。
- 直接读取的 live `Anari 每日增长运营` 自动化仍为 Active，默认时区 `Africa/Johannesburg`，下一次运行 `2026-12-28 08:00 +02:00`，换算为 `2026-12-28 00:00 America/Los_Angeles` / `16:00 中国时间`；最近一次 12-27 运行仍为 `OBSERVATION_ONLY`。
- 仓库 `ops/schedule-ids.json` 中的 12-28 一次性判定 ID `schedule-9125b72a-7d51-4a93-a9f1-f114fde4acb5` 在当前可访问的 live automation lookup 中未找到，不能据此声称一次性判定任务仍 Active。未修改任何自动化 ID、时区、频率、目标会话或排期。
- 12-26 结束的 GSC 实验窗口只有在 `America/Los_Angeles` 日期达到 12-28 且 `first_incomplete_date` 通过完整性检查后才能判读；中国时间 12-28 上午仍是洛杉矶 12-27，不能作为 T+2。

## 实验与网站冻结

- 第一批 11 页预注册窗口为 2026-12-13 至 2026-12-26，计划 2026-12-28 判读。最终判读必须使用精确窗口、T+2 GSC 数据、执行证据和污染核验；不能用方向读数代替正式判定。
- R16 网站内容冻结仍有效，**至 2027-01-05**：不新增页面、不批量改 title/meta、不改模板、不迁移、不发布 SEO 实验；只允许符合既定范围的关键可靠性/安全修复和只读诊断。
- PR #35 将污染检查扩展为远端 HEAD 新鲜度校验；如果远端不可访问、对象缺失或本地 checkout 落后，必须返回 UNKNOWN，不得声称“无污染”。
- Google December 2026 core update 已于 2026-12-18 完成 rollout；12-14 至 12-20 的下降与其时间重叠，但因果关系未证实。January 2027 core update 是预告将在 2027 年 1 月发布，不能说已经完成 rollout。详见 `knowledge/reports/2026-12-27-google-search-update-context.md`。

## 技能运行状态

- 归档的 `geo-ai-visibility` snapshot 不等于 runtime skill。当前 GitHub main tree 未包含 `.agents/skills/`；运行时路径、SHA-256、loader receipt 与 active cards 为 `not_verified`。
- Google AI Search 官方指引校准见 PR #34；PR #34 未合并，不能声称 runtime skill 已更新。
- 对技能状态统一使用 `skill_unavailable / not_verified`，直到有实际 runtime path/hash/load receipt。


---

# 2026-12-14 最新状态附录（覆盖旧状态叙述）

> 本文件主体最初更新于 2026-12-06。以下附录按 2026-12-14 当前仓库证据追加；与下方旧计划/旧状态矛盾时，以本附录和具体实验登记表为准。

## 2026-12-14 当前已核实状态
- **网站 main HEAD**：`1d03ca1fe214b72e9d3dbaa2efb6eaf3f186dc70`。12-14 仍有 SEO title、内容和 IndexNow 提交。
- **第一批 11 页实验**：已在 2026-12-13 执行并上线，commit `4cbdc89a5eef0eae6b805c0b33b6b3a3fc91b9d7`；现有执行记录报告 11/11 页面核验、IndexNow 13/13 接受。观察窗口 12-13 至 12-26；12-20 只作方向读数，12-28 才按预注册规则判定。
- **第二批 6 页实验**：登记仍为 `planned`。执行前必须重新核对操作卡、草案门禁、页面污染、网站仓库状态及发布门禁；不可因日期已到而视为自动获准。
- **首页产品事实修正 PR #56**：当前 Draft/open，head `a26e55d42c55d93ac3cfda198533200ed86f3bd8`，未合并。PR 中的修正不在 main，首页相关旧文案不能记为已修复。
- **PR #56 CI/部署**：Site Gates、Browser Audit 均失败；PR Gatekeeper skipped；Cloudflare Workers bot 报该提交部署失败。当前审计接口没有提供失败作业步骤/日志，根因未知。不可猜测为代码错/Runner 故障，不可绕过门禁合并。
- **最近可明确引用的 GSC 基线**：2026-12-04 基线文件所记录窗口 2026-11-05~12-02：69 clicks / 10,076 impressions / CTR 0.68% / weighted position 20.16。该值不是 12-14 实时数据，更新数据要重新拉取并写明时区、dataState 和窗口。
- **询盘基线**：同一 2026-12-04 基线记录 2 条 D1 询盘。D1 `submissions` 是询盘真值；GA4 `generate_lead` 不能代替 D1。Consent Mode 默认 denied 后 GA4 外部会话不可完整观测，不能计算可信网站转化率。
- **知识库数量**：当前 `knowledge/cards/2026-12.json` 经直接读取含 131 张卡；原 `knowledge/INDEX.md` 的 65 张数字已过期，已在本轮同步修正。

## 当前运营入口
请以 [GROWTH-OPERATING-CHARTER.md](GROWTH-OPERATING-CHARTER.md) 作为 SAQO/Pipeline 北极星、数据真值、技能加载、每日/每周优先级和发布边界；以本文件记录的实验窗口作为保护条件。旧状态表格保留为历史背景，不得覆盖本附录。

---
# 知识与团队进化机制 · 当前状态（2026-12-06 更新）

> **操作入口**：先读 [`PLAYBOOK.md`](PLAYBOOK.md)（每天/每周/每月跑什么）。

## 一句话
机制**已建成并验收**；③ 只差时间（**12-13 执行 → 12-28 判定**；GEO 8 周采样已于 12-05 完成 8/8）。
北极星 **SAQO 1 / Pipeline $80,000**（Novekta，来自销售跟进，**不是机制验证结果**）；询盘 2（consent 全 0）。与**四项用户决策**。

## ① 知识沉淀：完成
| 项 | 值 |
|---|---|
| 原理卡 | **131**（A 级 **52**），7/7 领域覆盖 |
| 方法论 | 8 份（全部含 L1 书框架 / L2 论文博客 / L3 自有数据）|
| 书本 | 55 本（43 本公开摘要提炼，12 本弃读附重读条件）|
| 来源 | **128** 个（登记册；摄取清单 40 条）|
| 时效 | overdue **0** |
| 落点 | **21** 个团队技能，**200 卡绑定**，遗留库残留 **0** |

## 知识质量（2026-12-02 全量核对完成）
| 状态 | 张数 | 含义 |
|---|---|---|
| ✅ 来源与主张一致 | **119** | 可引用 |
| 📚 书本层/弱支持（含书店页、聚合站）| **10** | 只能标「框架用」|
| ⚠️ partial（部分可核对）| **2** | 部分可引用 |
| 🔒 blocked | **0**（已全部换源或改标 own_data）| — |
| ⛔ dead-link | **0**（2026-12-04 全量链接检查）| — |


**A 级 41 张：与原文核对一致。** 技能段里非 ok 卡已带标注（〔书本层/聚合源·按框架用〕等），且**按来源可信度排序**：
2026-12-03 实测，20 个技能**首条均非弱来源**；仅 4 个技能（case-study-builder / icp-persona /
product-messaging / copy-anatomy）在后排保留 1 条带标注卡（它们各自只有 2-3 张卡，无法全避开）。 可核对来源覆盖 **83/84 = 99%**。
核对工具：`source_links_check.py`（可达性）· `verify_coverage.py`（覆盖率）
· 逐条内容核对记录在 `reports/2026-12-source-verification-sample.md`。

## ② 闭环：完成并验收
```
基线 → 摄取 → 卡片校验 → 索引重建 → 提案 → 时效 → 故障自检 → 冲突扫描 → 审计 → 台账
```
21 个脚本；`audit` 七项 · `selftest` **19/19** · `conflict_scan` 0 残留（7 条被推翻信念）· `rebuild` 幂等。

**判定前三步**：`kpi_preflight.py`（口径体检）→ `cohort_verdict.py`（机械判定）→ `execution_audit.py`（执行证据）。

**12-28 判定用机械脚本**：`python3 scripts/knowledge/cohort_verdict.py --gsc <新数据>`（规则读 cohort JSON，不临场改口径）。

## ③ 真实数据验证：已完成（2026-12-28 判定 → **未测出（统计力 55%）**）

- 2026-12-28 14 天判定（窗口 12-13~12-26）：主判 6 页 / 211 展示 / **1 点击** / CTR 0.47% < 6 点击阈值 → **未测出**；2/7 页位次恶化>3 位；可见查询以 intent_or_question 为主（AI 概览点击天花板）；补丁执行 11/11。报告 `knowledge/reports/2026-12-28-verdict.md`。
- 下一步：延长到 21 天（~01-04 数据）二次确认；若仍 ≤4 → 停该假设、转内链/参数页，不回滚。

| 时间 | 动作 | 判定性 |
|---|---|---|
| ~~12-08~~ | ~~GEO 第 8 次采样~~ **已完成（12-05，8/8；累计被引 4 次）** | 数据点 |
| **12-13** | 执行 11 页零点击补丁（`execute_cohort.sh --apply`）| 产生执行证据 |
| **12-28** | 队列判定 + 全站 verify | **可判 PASS/FAIL**（12-13 执行 + 14 天窗口 + T+2）|

**判据（2026-12-04 重算，写死在 cohort JSON 与预注册）**
- 主判 **7 页**（原 8，12-04 排除 `/blog/transformer-upgrade-ev-charging`）· 可执行 **11 页**（原 14）
- **≥6 点击 → PASS**（假阳 **2%**）· **5 点击 → 数据不足**（脚本自动判 INSUFFICIENT）· **≤4 → 未测出（统计力 55%）**
- **禁止把 FAIL 写成「公式无效」**——主判只有 7 页，假阴 45%
- 窗口内被第三方改过 title/meta 的页 → 从主判剔除；剔除后 <5 页只能写「数据不足」
- 若某页零点击但 top 查询是问句型 → 注明「点击天花板受外部限制」（`cohort_query_mix.py`）

**已排期（用户 2026-12-04 批准）**
- 12-13 10:00 `schedule-e25cf318`（执行，9 项核对）
- 12-28 10:00 `schedule-9125b72a`（判定，三档 + 查询分层）
- **12-08 GEO 采样仍需人工**（登录态浏览器跑 20 条，见 `HANDOFF-DATES.md` 第一节）

GEO 判定用二值（≥2 次被引），**禁说"GEO 无效"**。

## 字段卫生结论（2026-12-02 收口）
- D1 原始 payload 的国家/公司字段**可能带尾空格**（实测 `'Sénégal '`）
- 但台账 `lead_lifecycle.py` 的 `pick_ci()` 已 `.strip()` → **已存数据是干净的**（Uruguay / Sénégal 无空格）
- 风险只在临时分析：读原始 payload 时必须自己 strip（已写成卡）


## ⚠️ 测量现状：GA4 会话不可用（根因已查清，非 bug）
11-11 上线 CMP（`analytics_storage` 默认 denied）→ 11-12 起 GA4 外部会话 0（GSC 同期 48 点击）。
这是 Consent Mode 的预期行为（denied 只发 cookieless ping，不产生会话），**不是采集故障**。
**报数用 GSC（搜索）+ D1（询盘）**；GA4 会话/渠道/转化率暂不可用。
待用户决策：A 接受现状 / B 优化同意文案提高接受率。详见 `2026-12-ga4-consent-gating-rootcause.md`。

## 四项待用户决策（不决策就一直等）
| # | 事项 | 不做的后果 |
|---|---|---|
| 1 | 8 个档位补丁（title 30–60→47–60 ×7 + 知识循环验证口径 ×1）| 档位写 40 字符标题会被门禁拒 |
| 2 | 12 个档位加一行「先读 skill X」 | 129 张卡多数不会被加载 |
| 3 | 首页标题改不改（+8.8 点击/28 天，品牌门面）| 池内最大单项机会闲置 |
| 4 | 冻结 vs 内容生产 A/B | 内容档与 `FREEZE.json` 继续冲突 |

## 稳定状态（别再动）
- 已验收的 14 个脚本：**无具体缺陷不要重构**。12-02 一天内我在 `rebuild_sections` 上
  连造三个缺陷（丢内容、累积膨胀、路径错），全部是自己引入的。
- 改生成器后必须：连跑两次看改动数（幂等）+ **对比体积**（防膨胀）。
- 技能里只放 3 条动作 + id 列表；全文在 `knowledge/cards/`。

## 今天推翻的三条自己的结论
1. 回测 DiD +0.51pp → 处理组仅 2 次点击，**在噪声内**
2. `submit_failure` ≠ 放弃率（代码里有挽回逻辑，invalid 也计数）
3. GEO 61 个观察 → 有效样本量 **≈7**（同批观察不独立）

## 关键文档
`knowledge/geo-8week-protocol.md`（GEO 协议）· `knowledge/reports/2026-12-*`
`knowledge/reports/2026-12-execution-runbook.md`（12-13 执行）· `knowledge/invalidated.json`（6 条被推翻信念）

## 2026-12-04 最终完整性扫描（全绿，可交接）
```
audit 六项通过 · cohort 一致性 · tier 登记完整（无 target.kind=new）
docs_links 全存在 · date_consistency 52 文件 0 漂移 · 周检 **45 项**全过
生产仓库 dirty=0 / ahead=0 · ops 仓库 ahead=0
```
交接三件套：`PLAYBOOK.md`（怎么跑）· `HANDOFF-DATES.md`（四个日期怎么做）·
`reports/2026-12-round250-milestone.md`（到哪了 + 事故复盘）。

## 2026-12-05 三条新结论（都有数据）
1. **标题优化见底**：全站零点击 70 页中「长尾意图+位次9-15」仅 12 个可解；第二批筛选只得 5 个（<10）→ 按预注册作废。
   可解页上界≈20，第一批已用 11。**产能应转向内链/参数页。**
   → `reports/2026-12-05-title-path-exhausted.md`
2. **GEO 引用是引擎依赖的**：同一条身份型查询 Perplexity 层被引（anariev 产品页），内置 web_search 层 0/4。
   **不得写「AI 引用/不引用我们」**，只能写「哪个引擎、哪条查询」。
   → `data/geo-retrieval-2026-12-05.md`
3. **内链实验已预注册**：38 页卡在位次 11–30；Egypt/Morocco 入链为 0；干预 10 页 vs 对照 28 页，
   主指标位次中位数，执行不早于 12-27。→ `preregistration-2026-12-internal-links.md`

## 当前唯一红项（已知，非我方）
周检「站点仓库干净」报红 = **并行团队正在写** `deploy-site.sh` / `workers/*` / newsletter 迁移。
已核对：迁移已应用、不动询盘链路、部署脚本改动向后兼容（`reports/2026-12-05-parallel-newsletter-risk-check.md`）。
**不要替他们 commit**；等其提交后周检自然转绿。

## 2026-12-05 判定链加固（306–310 轮）
| 项 | 之前 | 现在 |
|---|---|---|
| 执行证据闸 | 0/11 也报「有执行证据」（把卡片引用算进证据）| 按队列三态：已执行 / 部分(x/11) / **未执行→拒绝出 PASS/FAIL** |
| 主判 <5 页闸 | 数「队列定义」7 页，数据缺页时不变 → 2/7 仍判 FAIL | 数「数据文件里覆盖到的主判页」，<5 拒绝 |
| 位次恶化闸 | **只在注释里，从未实现** → 位次 +20 仍判 PASS | 超 3 位即不判 PASS（读 cohort 的 position_degrade_max）|
| 反向自测 | 无 | **`cohort_gate_selftest.py` 6 条反例断言，6/6 通过**，已接周检 |
| 12-28 报告 | 手工拼 | `verdict_report.py` 一条命令出骨架（结论仍人写）|

规则登记 **15 条（implemented 14 · manual 1 · missing 0）**；周检 **45 项**。

## 2026-12-05 北极星首次 ≥1
**Novekta（`ad436b61`，Sénégal，公共直流快充）六条件 6/6 → SAQO，估值 $80,000。**
漏斗：SAQO 0→1 · Pipeline $0→$80,000；Brevo 两侧一致（2 vs 2）。
边界：consent 仍 0（不可发培育）· 未签合同 · n=1，不足以证明机制有效。
→ `reports/2026-12-05-first-saqo.md`

## 2026-12-05 闭环加固（343–348 轮）
| 能力 | 落地 |
|---|---|
| 规则验证写回 | `rule_verification.py`（confirmed/refuted/inconclusive/**tested**），15 条规则已验证 3 条（tested）|
| 月度目标校准 | `calibration-2026-12.md` + `targets-2026-12.json`；`targets_check.py` 进周检 |
| 判定后动作树 | runbook P 节（PASS/INSUFFICIENT/FAIL 各自动作 + 回滚判据写死）|
| 询盘两态验证 | 卡 `no_false_success_on_form_pages` + `inquiry_banner_selftest.py`（脚本级 2/2，进周检）|
| 同查询跨引擎实测 | Perplexity 引我们 / web_search 不含我们 → 不得用 web_search 代理 GEO |
| 周检 | **30 项** |

## 2026-12-06 新增（GEO 度量与限流）
| 项 | 落地 |
|---|---|
| **GSC 生成式 AI 报告可量 GEO** | 官方确认 AI 点击/CTR 已在报告里；**API 取不到** → 人工月记流程（模板 + `gsc_ai_report_ingest.py`，按月幂等、缺数拒绝、unavailable≠0）|
| **GSC 不暴露单条 AI 查询** | AI 查询更长更口语、每人不同 → 只给「查询组 + 曝光份额」；逐条证据仍需自建采样 |
| **GEO 抓取修复** | `READ_JS` 收紧到 `<main>` + `generating` 标志 + 等待 180s；单条实测 2,230 字/5 来源 |
| **限流可识别** | 生成卡在「进行中 55秒」且 main 仅 69 字 → probe 记 `rate_limited`（不记 unknown/not_cited）|
| **v4 干预页改为 /cost/30-kw** | 90 kW 基线已被引；30 kW 未引且入链仅 5；20 条内链来源已列 |

## 2026-12-06 下午新增（度量能力 + 两个自造 bug 的修复）
| 项 | 落地 |
|---|---|
| **GEO 前置检查** | `geo_page_precheck.py`：GSC 需求（28 天/周窗口）、sitemap、线上、canonical/robots、被引 k/n 一屏看；**零展示先解决需求** |
| **页面×查询维度** | `gsc_page_queries.py`：GSC `dimensions=['page','query']`；**只覆盖全站展示 43%**，低流量页会低估 |
| **零点击吸收** | 案例：位次 1.7 / 35 展示 / 0 点击 → 判「被 AI 概览吸收」，改标题无效 |
| **被引率工具** | `geo_repeat_sample.py`（重复采样）+ `geo_citation_rates.py`（k/n + Wilson CI，**n<8 不下结论**）|
| **第二批规则** | 加查询级标注（近位查询数/吸收数）；**只标注不硬排除**（硬规则曾误杀 13 个候选）|
| **周检 **45 项** | 新增「第二批判定逻辑反例自测」4/4；并修好 `--quick`/全量项数抖动 |

## 2026-12-06 晚间新增（实验设计修正 + 门禁体系）
| 项 | 内容 |
|---|---|
| **12-13 补丁修正 1** | 5 页 h1 与 new_title 重合 <34% → 补丁加 `old_h1/new_h1` 对齐（Google 可能忽略 `<title>`）|
| **12-13 补丁修正 2** | `/turnkey/anari-os` 的 title/meta/h1 含「**18 AI agents**」（2026-11-07 已判不可用）→ 全部改为站内既有口径 |
| **新增门禁 4 道** | `cohort_patch_check`（队列补丁）· `draft_check`（草案，含 `--selftest`）· `title_consistency_check`（h1/title/og）· 禁忌说法黑名单 |
| **周检 **45 项** | 新增：队列补丁门禁、草案门禁自测、第二批草案实检 |
| **第二批就绪** | 6 页改写草案（title 47–60 / meta 140–146 / 无查重 / 4 页含 h1 或 og 对齐）· 一页操作卡 · 预注册 |
| **实验登记表** | `registry.json`：4 个实验的状态/窗口/阈值/判定日一屏；周检校验 |
| **统计尺子** | `experiment_stats.py`：两组比例检验（z + Fisher），p<0.05 才算显著 |

## 2026-12-15 晚 · 团队 v8 重启（数据全面下滑 → 结果目标激活）
| 项 | 内容 |
|---|---|
| **周数据** | 周点击 **23→11（−52%）** · 展示 3910→3199 · CTR 0.59%→0.34% · 位次 22.12→23.19；**12-11 起连续 3 天 0 点击**，位次 25.8→33.1 |
| **归因** | 11-10~24 November core update（scaled content 靶心）+ 12-8~9 December spam update；暴露面=30 天 250 新 HTML（145 翻译）。**不能证明全因**；12 月 core update 待发 |
| **最大问题** | 7 条 weekly_goals 全 on_track，但结果 −52% → **目标量了活动没量结果**（绿灯往下掉） |
| **v8 激活** | `ops/goal-activation.json`：O1 周曝光 ≥3199→3800 · O2 周点击 ≥11→23 · O3 CTR ≥0.34→0.59 · O4 位次 ≤23.19→22.12 · O5 冻结合规=0（`scripts/team/goal_activation.py`） |
| **文档** | `knowledge/reports/2026-12-15-search-decline-diagnosis.md` · `knowledge/SEO-ART-PLAYBOOK.md`（The Art of SEO 4th ed）· `knowledge/ALGORITHM-WATCH-2026-12.md` |
| **R18** | 结果目标优先；活动指标只作辅证；数据连续两周下滑必须复盘；解冻后内容必过 Q1–Q5 质量门 |
| **FREEZE baseline** | 前移至 `bc0560d3`（并入 PR #56 首页事实修正等『修复类』改动）；`freeze_check` exit 0 |

## 2026-12-15 深夜 · 受阻目标重新激活（用户：『受阻的目标重新激活』）
| 决定 | 任务 |
|---|---|
| **reactivate（3）** | P2-3 旧模板迁移（收录 94.4% → 旧 blocker 解除，但 R16 冻结 → 只做只读评估）· P2-8 hreflang 软门禁（可立即做）· D-20261203-3 NEUTRAL 16 条 unknown 页只读分析 |
| keep_blocked_freeze（1） | P2-10 pSEO 301 合并（blocked_by → R16-FREEZE-2027-01-05，resume 2027-01-06） |
| await_user（3） | P1-4 外联发信 · P2-6 A33 广告 · D-20261203-1 GEO 停项（R6，不擅自解除） |
| close_superseded（3） | P1-8 W49 编排 · M-20261201-1 11 月归因 · D-20261201-1 Gmail 清理（已有产出覆盖） |
| 仍未解 | geo-inbound-links-30kw（blocked_by→R16，resume 2027-01-06；队列已 12-13 执行）· 24 条 deferred_by_site_freeze 机会（growth-trend 已重跑：state active, deferred 24） |
| 脚本 | `scripts/team/goal_reactivation.py` · 机器可读 `ops/goal-reactivation.json` |

## 2026-12-17 · 数据仍在跌 → 官方确认 December core update 12-02 起 rollout（最长 3 周）
- 7d vs 7d：点击 21→**8**（−62%）· 曝光 4,008→**2,887**（−28%）· 位次 21.06→26.07；/blog −756 占 63%
- **Google Status Dashboard 12-16 08:35 PST**：December 2026 core update **12-02 开始**，rollout up to 3 weeks（→约 12-23）；12-22 裁决点在 rollout 中间 → 建议顺延到 12-24~26
- 不新改站（R16）；准备「质量冲刺包」：7d 跌幅 Top10 页 + Q1–Q6；内链泄漏 1,346 条待 12-22 后
- 报告 `knowledge/reports/2026-12-17-decline-core-update-response.md`；watch 更新 `knowledge/ALGORITHM-WATCH-2026-12.md`

## 2026-12-18 · ChatGPT PR #9 真实 D1/GSC 回放（商业转化优先）
- ChatGPT 最新提交：PR #9 `feat(metrics): surface unmapped commercial page feedback`（head 7444a936，18 commits，+662/−3）→ 已评论回放结果、ready、合并 `d03e86a`
- 回放（gsc-20261218 窗口 11-19~12-16，queue 12-14，D1 ledger 2 条，alignment=aligned）：
  P1_COMMERCIAL_PROOF 0 · P2_COMMERCIAL_SIGNAL 9 · P2_SEARCH_OPPORTUNITY 3 · P3_WEAK 1 · HOLD 2
  attribution_coverage=unmapped_paths（mapped 0 / attributed 1 / unknown 1）
  **唯一直接路径：/products/aquila（product）→ 1 SAL（qualification 2/6）**；**SAQO $80k 路径 unknown**；solution/cost/partner = 0
- 结论：无任何页面有 SAQO 级路径证据（P1=0 如实）；`aquila dc` 查询 5 展示 位次 5.8 0 点击 → 产品页内容/CTA 复盘候选
- 报告 `knowledge/reports/2026-12-18-commercial-feedback-replay.md`；下一步：unmapped path 人工映射 + 修 D1 content_path 采集

## 2026-12-19 · PR #14 验收通过并合并（本地 CI + 生产 D1 只读回放）
- PR #14（ChatGPT）`backfill missing D1 attribution into lifecycle ledger`：原 head 78967a62 → 同步 main 055bb03 → **merged 6e63b60**
- 本地 CI：PR worktree `--ops-only` 全绿；main 全量 `local_ci.sh` 全绿（site verify-gates + lead-capture 也过）；本地 python3.12 LeadPriority 141 / Brevo 18 + lifecycle 31
- D1 只读回放：`lead_lifecycle.py sync` → D1 2 条 · 回填 **attr_last 2 项** · 冲突 0；**SAQO 的 content_path/attr_first 仍空 → 无页面路径可回填**
- 回填后 lead_priority：`/products/aquila` 1 SAL · (unknown) 1 SAQO · **P1_COMMERCIAL_PROOF 仍 0**
- 报告 `knowledge/reports/2026-12-19-pr14-d1-replay-acceptance.md`

## 2026-12-19 · Mission v1 实现包应用 + 验证（PR #20 Draft）
- ZIP 6 文件应用到 `feat/mission-schema-validator-2026-12-19`（base c327cb4）→ commit `3e167c3` → push → **Draft PR #20**
- 本地：43/43 tests OK · json.tool OK · bash -n OK · `local_ci.sh --ops-only` **全绿**（20261219-160219）· checksums OK · diff --check clean
- GitHub Actions（PR #20）：Python 3.12 / 3.13 均 pass（run 50475370274）
- 未合并（等独立 review）

## 2026-12-19 · PR #20 独立评审通过 → 全仓 local CI 全绿 → 合并 b77a066
- 评审：Lead 会话（非 PR 作者）对 head 6b00d72 评审 APPROVE，无 blocking findings；GitHub 同一账号不能 self-approve → 评审以 PR comment 存档
- 全仓 `bash scripts/tools/local_ci.sh`：**全绿**（ops py_compile+unittest / site verify-gates / lead-capture tests）→ 20261219-172910
- 56/56 mission tests OK（py3.9 + py3.12）· 合并后 main 复跑 56/56 OK
- PR #20 **merged b77a066**；下一阶段：**Account Intelligence Engine**

## 2026-12-19 · Account Intelligence Engine v1 kickoff（提案）
- Mission v1 已合并（b77a066）→ 下一阶段 AIE：`knowledge/proposals/2026-12-19-account-intelligence-engine-v1.md`
- 提案：信号 → 证据账户档案 → Mission draft 校验 → 人审 → 才执行；v1 只读
- 试点建议 A：Sénégal public DC fast charging（唯一 SAQO $80k）；备选 B：Uruguay fleet（1 SAL via /products/aquila）
- 待用户确认：试点 A/B、手动 vs 脚本、公开来源范围、verified_by 人选

## 2026-12-25 · rollout 后复核（21:00）
- Google Status Dashboard：December 2026 core update **ended 2026-12-18 02:10 PST**（rollout 已结束）。
- 7d vs 7d（12-09~15 → 12-16~22）：点击 8→**10** · 展示 2,887→**2,528（−12.4%）** · CTR 0.28→**0.40%** · 位次 26.07→**17.51**（改善）
- post-rollout 5 天（12-19~23）：11 点击 / 1,888 展示 / 0.58% / 16.54 → 7 天化曝光 ≈2,643（中间区）
- v8：12-14~12-20 周 1,999 展示 <2,500 止损线 → O1/O2/O4 breached（但该周跨 rollout）
- **结论：止跌未确认（数据不足）→ 继续观察 01-05；暂不执行 quality sprint；暂不按止损线转渠道**；/blog 回升（点击 2→9，位次 22.5→17.1）。
- 报告：`08-execution/growth/2026-12-25-post-rollout-review.md`

## 2026-12-26 · P0–P2 代码线合并 + 真实数据回放（Lead）
- **PR #23–#28 全部验收合并**（另 #29 测试时钟修复）：#29 (test clock) → #24 (preflight portable) → #23 (run_log QA) → #25 (P0 lead chain audit) → #27 (P1 skill hash) → #26 (P2 keyword bridge) → #28 (P0 human first response)。main `081f213`。
- **PR #28 CI 失败根因**：非功能回归 — 3 个测试模块用 12-16 的 GSC fixture 但 build_report/latest_gsc/load_gsc 未传 as_of/now，12-26 被判 stale。已 pin 时钟（#29）+ 修 #28 的 LEADS.load 缩进（3 errors）。CI 3.12/3.13 全绿，145 tests OK。
- **P0 对账（30d）**：D1 1 · lifecycle 缺漏 0 · outbox notify:sent 3/brevo:sent 1 · notify_dead 2=测试（test+cro1224*，turnstile_rejected，不在 D1）· 唯一真实询盘 a65affb2 无 outbox notify（turnstile_failed）、**无首响证据（coverage 0%）**。
- **P2 回放（2026-11-01~11-30）**：894 行 page×query → 848 机会；仅 `/inquiry` 有页面商业证据（2 询盘 / sal 1 / saqo 1 / $80k）；其余 847 行 0 → 搜索→页面→询盘归因仍断链（首触 content_path 空）。
- ⚠️ 发现口径 bug：`gsc_page_queries.py` 覆盖率警告分母窗口不一致 → 报 177%（不采信）。
- **P1 接线**：run_log 已含 `skill_file_evidence` 2 条 verified + `method_file_evidence` 3 条 verified（sha256）。
- 报告：`08-execution/reports/2026-12-26-p0-p2-replay.md`

## 2026-12-28 · P1 source-capture 栈合并（Lead 验收）
- 发现 #40→#41→#42 栈 base 是 12-23 `bd71000`（behind main 103）→ 合并 main 进 #42 head，解决 `.github/workflows/ops-seo-tests.yml` 冲突，本地 ops CI 全绿（含 supplemental tests）。
- #42 重定向到 main、CI 4/4 pass → 合并 `b1e2631`（含 #40/#41/#42 全部改动）；#40/#41 以 superseded 关闭；#43 ADR retarget main（1 file, draft）。
- 合并事故与修复：首次冲突“并集”把 workflow steps 拼坏 → main run workflow file issue；已用 PR #44 重建 workflow（main 结构 + source_capture 路径/编译/测试），并补 `lead_chain_audit.py` 后的续行符 → main push CI **success**（`fabc031`）。

## 2026-12-28 · a65affb2 漏通知：Worker 部署核实 + 补发
- 线上 Worker（最新部署 12-24T03:03Z，version 2a93df8b）**已含** `turnstile_failed → enqueueOutbox(notify)` 修复（wrangler OAuth 拉线上脚本确认）。
- D1 漏通知审计：唯一缺 notify outbox 的 submission = a65affb2；已补 outbox id 21 → cron sent @ 09:40:08Z，audit `lead_notified`。现在 **missing-notify = 0**。
- 注：admin tick token 与线上不一致（403）；靠 cron 排空。建议 lead_chain_audit 加 missing-notify 字段。
