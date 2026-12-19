# AnariCharge 搜索下滑根因审计与恢复护栏（2026-12-17）

> 状态：OBSERVATION_ONLY / DOCS_ONLY  
> 范围：anaricharge-website + anaricharge-ops  
> 结论约束：本报告使用当前 main 已提交的抽取报告、提交 diff 与代码；本轮没有重新调用 GSC/D1 API，也未在本地克隆环境执行脚本。凡未包含 pull timestamp、dataState 或原始输出路径者均明确标为 unknown，不补造。

## 1. 本轮输入与代码基线

| 对象 | main HEAD / 文件 | 证据 |
|---|---|---|
| Ops main | `1526638ccc3fde1cb8b66c791ea8c56e468f586d` | 2026-12-17 06:31 UTC 提交快照 |
| Website main | `35711f59a31729d77ccf404ec8db832fbf2caa4f` | 2026-12-17 02:43 UTC 提交快照 |
| 搜索下滑报告 | `knowledge/reports/2026-12-17-decline-core-update-response.md` | blob `b2ffb9baa789fd988a59dc80a1a51612db9cf00a` |
| 实验注册表 | `knowledge/experiments/registry.json` | blob `d6c818fc745dd4806dae18b3e47cfacae3ebd32f` |
| 冻结文件 | `ops/FREEZE.json` | blob `ee6badd3c4fa61a5b5291a94d21b153736c1f95f` |
| 询盘归因前端 | `site/assets/js/track.js` | website blob `8a8e34bee97449eb0b9913f35bcc864a2c6efaf2` |
| D1 Leads Worker | `workers/leads-worker.js` | website blob `c6c3b800010f278791a2e925dda0cf6898bb0b53` |
| noindex parser | `scripts/lib/noindex.js` | website blob `8450024d2bec4e7f9e9bbe47cb1286d6d0c63bd6` |

Required docs read/reconciled: Ops `AGENTS.md`, `knowledge/PLAYBOOK.md`, `knowledge/INDEX.md`, `knowledge/STATUS.md`, `knowledge/MECHANISM-LIMITS.md`, `ops/TASK-TIERS.json`, `ops/schedule-ids.json`; Website `site/AGENTS.md`, `ops/fact-library.json`, `ops/system-capabilities.json`. Important drift: STATUS/Charter still describe Website PR #56 as Draft/unmerged, whereas GitHub records PR #56 merged 2026-12-15; Website `ops/system-capabilities.json` still describes Web3Forms/HubSpot/planned worker rather than current D1-first + Brevo + Outbox. The capability file was last updated 2026-10-22 and is not an authoritative description of current production.

Canonical facts checked: 22 countries and 100+ customers. No new public facts or site copy were changed.

## 2. 搜索表现：数据下降是真实观察，但当前证据不够支持单因结论

最新已提交报告采用 GSC 页面维度、7 天对 7 天比较：

| 指标 | 2026-12-02～12-08 | 2026-12-09～12-15 | 变化 |
|---|---:|---:|---:|
| Clicks | 21 | 8 | -62% |
| Impressions | 4,008 | 2,887 | -28% |
| CTR | 0.52% | 0.28% | -0.24 percentage points |
| Impression-weighted position | 21.06 | 26.07 | 恶化约 5.01 位 |

页面族展示变化：`/blog/` -756（报告估算为总跌幅的 63%）、`/markets/` -217、`/regulations/` -167、`/academy/` -43、首页 -33。154 页下跌、114 页上涨，显示影响广泛，不是单页事故。

日级数据（报告所列）：12-11 0/351、12-12 0/262、12-13 0/460、12-14 2/366、12-15 3/337（clicks/impressions）。

**数据质量限制：** 上述报告没有保留足以审计本轮抽取的确切 GSC pull timestamp、`dataState`、API 状态和原始 JSON 输出路径；所以这不是本轮重新拉取的 T+2 数据，不能标为 fresh/fully verified。本轮未访问 GSC API，以上数字只作为最新已提交报告中的观察值。GSC 查询维度受隐私截断（机制文档估计可见查询覆盖约 40% 曝光），缺失查询不视为 0。

## 2.1 已提交 GSC 快照与主题反馈断点（引用 12-16 smoke）

12-16 的 `production-readiness-smoke` 报告引用了 `08-execution/gsc-20261216.json`：窗口 2026-11-17～12-14、`data_state=all`、837 个可见 query、332 个 page、快照在 smoke 时 age=1.02h；同一报告称 D1 live read OK，lifecycle ledger 2 records。该报告没有列出精确 `generated_at`、property timezone 与 raw JSON 路径，本轮 GitHub main 也无法读取该原始 JSON（404），因此只引用报告中记录的字段，不补造缺失元数据。

同一轮 dashboard/lead-feedback 报告提供 28 日指标：77 clicks / 11,894 impressions / CTR 0.65% / weighted position 22.57（日期口径以相应报告为准）。不得与 12-02～15 的 7d vs 7d 页面维度比较直接拼成同一个窗口。

需求证据到销售反馈的链路已在 12-16 smoke 中真实运行：
- `topic_demand_gate`：PASS 5、REVIEW 8、FAIL 2；9 条 no-slug、3 条 duplicate-slug 被跳过。
- `opportunity_rank`：152 页、模型 opportunity_clicks 合计 96.0；所有项目因 R16 记为 deferred_by_site_freeze。96.0 是机会估算，不是实际新增 clicks。
- `commercial_topic_priority`：15 个 topics，P1_COMMERCIAL_PROOF = 0；P2_COMMERCIAL_SIGNAL = 9；P2_SEARCH_OPPORTUNITY = 3；P3_WEAK_DEMAND_REVIEW = 1；HOLD_INSUFFICIENT_EVIDENCE = 2。
- Lead feedback：2 条 D1 records（SAL 1、SAQO 1）；SAL 的归因路径为 `/products/aquila`，SAQO 为 `(unknown)`。产品页路径未进入当前内容主题队列，SAQO 也没有可验证的内容路径，因此 15 个主题均没有 direct_content_paths，商业证明仍为 0。

**系统级根因：** 需求队列主要围绕博客/主题簇，未把真实成交相关的产品页、产品型号页和商业落地页纳入可归因覆盖；销售结果虽已写入 D1/ledger，却无法可靠回映到内容与商业主题。下一轮应在 Ops 分析层扩展 product/solution/cost/depot/partner page mapping，保持路径直接证据与产品/segment 邻近证据分离，不能把产品类别相关性伪装成内容归因。

Brevo 对账还发现：SAL/SAQO 两条 Deal 联系人和金额与 ledger 一致，但 `deal_stage` 是同一个默认 stage，`stage_updated_at == created_at`；生命周期状态只存在于 deal_name/deal_description 文本，CRM stage 本身未推进。该项需销售在 Brevo UI 人工确认阶段；当前没有可用 stage list API，不能猜 stage ID 或自动 PATCH。

### 2.1 外部算法 rollout 是混杂因素，不是确定因果

Ops 已保存 Google Search Status Dashboard 记录：December 2026 Core Update 于 2026-12-02 开始，公告称 rollout 可能持续最多三周（约至 12-23）。2026-12-08/09 spam update 也发生在相近时段。当前窗口落在 core update rollout 中。

因此不能把 12-02～12-15 的跌幅直接归因于我们自己的站点改动；也不能仅凭时间重叠断言全部由 Google update 导致。需要 rollout 结束后的完整 T+2 周数据、固定页面队列和页面级 query/page 证据进一步拆分需求收缩、排名变化、CTR 与页面组合影响。

## 3. 已确认的额外索引风险：105 页零展示清理缺少商业价值保护

Website commit `0e37c0d337cc42ddffd8eb4af9d86ecbdc1e5513`（PR #60 相关前置提交）将过去 28 天 GSC 0 impressions 的 105 个 HTML 页面改为 `noindex,follow` 并移出 sitemap/feed/Markdown/LLM surfaces。按目录计数：blog 2、cases 5、cost 2、depot 1、es 21、journey 3、pt 42、regulations 1、ru 27、turnkey 1。

该批次包含商业资产，而不只是低价值内容，例如：
- `/cost/ev-charger-wholesale-distributor-guide`、`/cost/bess-ev-charging-price-guide-2026`
- `/pt/products/aquila`、`/pt/products/bess`、`/pt/products/castor`、`/pt/products/fora`
- `/pt/partners`、`/ru/partners`
- `/pt/solutions/`、`/ru/solutions/`
- `/pt/tools/`、`/ru/tools/`、`/ru/inquiry`
- 多语言 bus depot / cold climate / emerging market 等案例与市场页。

其后已恢复的页面：
- commit `1b551640ad758c25acf3b0ac96773558b0c62090` 修复了 `/ru/inquiry`、`/ru/tools/`、`/pt/tools/` 的 noindex，并恢复相关 sitemap / LLM 镜像 / GEO 信号。
- 当前 main 抽查这些页面 robots 为 index；但抽样的 `/pt/products/aquila`、`/pt/products/castor`、`/pt/partners`、`/ru/partners`、`/pt/solutions/`、`/ru/solutions/`、批发/BESS 价格页面及 ES/PT 案例页仍然是 noindex。此为静态 HTML 代码状态，不等于 Google 当前索引状态。

PR #60（合并提交 `8a608189ed11ffe7928b56d607981171e630dec4`）修复的是**noindex 解析器和生成器**：页面级 robots/googlebot 解析、失败关闭、curated list 过滤、清理陈旧 markdown mirrors、LLM section hub 过滤。这解决“noindex 页重新进入生成索引”的实现缺陷；它没有改变原本的**页面选择策略**。因此 parser/build tests 正确，不代表“被选中 noindex 的页面就真的不重要”。

**时间因果必须准确：** 搜索下滑比较区间在 12-02～12-15，早于 12-15 的 105 页清理。所以该批清理不是初始下滑的原因；它构成后续的搜索覆盖和商业入口风险，可能令恢复更困难。

**核心根因（决策机制层）：** “过去 28 天 0 impressions”被用作 noindex 充分条件，没有显式要求先评估页面的商业角色、ICP、产品/合作/询盘任务、历史 90 天需求、D1/SAL/SAQO、内链枢纽、hreflang 语言覆盖、内容独特性与索引历史。这把“目前缺少搜索需求证据”错误转换为“页面没有商业价值”。

## 3.1 发布门禁的执行证据缺失（新增已核实风险）

Website PR #60 的 GitHub API 记录：
- PR #60 于 2026-12-15T07:56:02Z 合并，merge commit `8a608189ed11ffe7928b56d607981171e630dec4`。
- PR 正文明确要求 Site Gates、Browser Audit 实际执行成功后才能合并；正文仍保留不得在未通过检查前合并的发布条件。
- 合并提交上的 Site Gates run `49492489236` 在 07:56:05Z 开始、07:56:09Z 结束，结果 failure；job `152362310453` 为 `runner_id=0`、空 runner name、`steps=[]`。这证明测试步骤没有执行，不是测试断言通过。
- 同一 SHA 的 Cloudflare Workers Build check 为 success；它是构建/部署证据，不能替代 Site Gates 或 Browser Audit。
- 2026-12-17 网站 commit `1b551640ad758c25acf3b0ac96773558b0c62090` 的 Site Gates run `49956423608` 仍 failure，job 同样 `runner_id=0`、`steps=[]`；同一提交 Cloudflare Workers Build 为 success。

**判断：** 这不是已经证明的代码测试失败，而是持续的 Runner allocation/execution blocker。更严重的是，PR 正文的不得合并条件与最终 merge 状态矛盾，说明发布控制没有强制保证测试实际执行且成功这一前置条件。

**边界：** GitHub connector 无权读取 main branch protection 配置（API 403），所以不能断言 Branch Protection 当前具体设置为何；应由仓库管理员在 GitHub Settings 核实 required status checks / bypass permissions。当前不得将 `runner_id=0` 或 `steps=[]` 当作 pass，也不能通过手动标绿、只看 Cloudflare Build 或 PR 已合并来替代测试证据。

**恢复动作：** 由仓库管理员修复/确认 GitHub-hosted runner allocation 或执行配额/组织策略问题；将 Site Gates 与 Browser Audit 的真实成功结果设为 merge 必需条件；任何 runner 未分配、job 无 steps、workflow skipped/cancelled、无执行日志都必须 fail closed。若平台 runner 暂时不可用，需要在有依赖和 secret 的可信本地/独立 runner 上执行同一套命令，附原始输出与 commit SHA，再由独立 reviewer 验证。这个动作需要 GitHub Settings 管理权限，本轮没有改仓库设置。
## 4. 内链与信息架构的次级风险

已有报告记录：1,346 条站内链接、来自 170 个页面，指向 noindex 页面（需在完整站点快照上重跑，现为已提交审计数字，非本轮重算）。这会造成内部导航/爬行路径流向不可索引 URL。不能简单把所有链接机械替换或批量删除；需先区分：
- 用户仍需要的产品、报价、合作和工具入口；
- noindex 但仍可供用户使用的转化页；
- 真正过时/重复/无独特价值的页面；
- hreflang alternate 指向 noindex URL 的孤立/冲突关系。

R16 冻结期内只读分析，不对站点做链接改动。解冻后先人工审核页面角色，再按页面族修内链和 hreflang，按正式 publish 流程走。

## 5. 询盘与归因：需要补可观测性，但不能绕过 consent

已提交 D1 生命周期记录：总询盘样本仅 2 条，SAL 1、SAQO 1、已确认 Pipeline $80,000、Won 0。该样本只报告原始数量；不算转化率，也不证明归因体系/增长机制有效。

已提交 D1 原始记录审计显示，SAQO 行的 `anon_id`、`session_id`、`attr_first`、`content_path` 为 NULL。该 SAQO D1 行的 created_at 为 2026-11-11T19:12:06Z：`anon_id`/`session_id`/`attr_first`/`content_path` 均 NULL，但 `attr_last.referrer` 为 `/about?utm_source=chatgpt.com`、landing 为 `/inquiry`。12-16 smoke 将缺口定位在当时 D1 采集层（不是 ledger sync，也不是后续 _path_key 解析）。当前 `track.js` 有 consent gate，但没有该条历史记录当时的 consent snapshot，不能把缺失归因为 consent，也不能断言当前版本仍存在同样问题。准确状态是历史来源 attribution unknown；不猜测回填、不绕过 consent。

建议把两类数据分开治理：
1. **服务请求运营数据**：用户主动提交该次询盘所必需的 submission_id、form_type、提交页/语言、时间、请求内容与 D1 状态；只收完成请求与销售响应所需字段。
2. **分析归因数据**：跨页面/跨会话 ID、cookie/localStorage/sessionStorage 路径、广告点击 ID、来源跟踪等，严格服从 consent 与适用隐私规则。

SAQO 当前 Brevo Deal stage 未推进的历史问题应由销售人工更新；本轮不擅自改 CRM 状态、发邮件或重放 Outbox。

## 5.1 团队 KPI 失去报警作用

12-15 的搜索下滑诊断报告记载：当周 7 条 weekly goals 全部 on_track，但同一时期周点击 23→11（-52%）、展示 3,910→3,199（-18%）、CTR 0.59%→0.34%、加权位次 22.12→23.19。该证据说明目标看板过度奖励活动/产量而没有让自然搜索结果下滑触发红灯。根因不是简单的团队任务做少了，而是绩效评价没有对结果指标设置优先级与硬止损。

后续增长运营应以 SAQO、SAL、可核验 Pipeline 与 lead quality 为结果；GSC clicks/impressions/CTR/position 为诊断指标；内容发布、页面数、外联动作、AI agent run 数仅为投入/过程指标，不能让过程指标覆盖结果恶化。

## 6. 增长系统本身的治理缺口

- `knowledge/STATUS.md` 与 Growth Charter 中 PR #56 仍写 Draft/unmerged；GitHub 实际记录 PR #56 于 2026-12-15 已合并。必须在后续状态整理中纠正，避免 AI 运营沿用旧事实。
- Website `ops/system-capabilities.json` 仍描述旧 Web3Forms / HubSpot 与 planned Worker，当前架构已转为 D1-first + Brevo + Outbox。这是 Ops 读取到旧运行能力的风险。
- Ops `scripts/metrics/run_log.py` 当前源码只支持 append/list/summary 与 `--cards`；没有 `--skills` / `--methods`。本轮未执行 `--help`，因当前环境没有本地仓库工作树；结构化 skills/methods 日志仍待主分支 CLI 支持。
- 本轮尝试的运行时技能：`.agents/skills/marketing-measurement/SKILL.md`、`search-keywords`、`technical-seo-audit`、`geo-ai-visibility`、`icp-persona`、`cro-inquiry` 均在当前 main 路径不可访问（404）。状态为 `skill_unavailable / not_verified`；没有声称本轮加载技能，也没有声称应用卡片。
- 当前 Ahrefs API 连接套餐 `api_units=0`；本轮未执行 Ahrefs 关键词/外链研究。
- Bing AI Performance 未获得可读取数据。本轮没有新的 GEO 采样；历史 Perplexity 采样不能代表 ChatGPT、Claude、Gemini 或整体 GEO。
- 本轮未执行任何 shell 命令、网站 build/tests/check-facts/链接检查、真实浏览器提交或 D1/API 新拉取；没有原始 GSC JSON、D1 导出或本轮运行输出路径。不得将历史提交的 CI 或验证文字当成本轮重跑。

## 7. 输入事实 → 商业判断 → 决策 → 执行/不执行 → 验收 → 下一步

### 输入事实
1. GSC 报告显示点击 -62%、曝光 -28%、加权位次恶化约 5 位；/blog 展示跌幅最大。
2. December Core Update 在观测窗口内 rollout；另有 spam update 混杂因素。
3. 105 页 0 展示 noindex 批次包含多语言产品/合作/成本/案例/询盘/工具商业页面；只有部分关键入口已修复。
4. D1 询盘样本 2 条，无法做率；分析归因空值受 consent 设计约束。
5. 运行时 Skills、GSC fresh pull、D1 直连和本地测试环境当前不可用/未验证。

### 商业判断
当前不是“缺少更多文章”，而是搜索需求/排名/点击诊断不充分，页面索引决策缺少商业角色保护，且归因与增长知识存在时效漂移。若继续批量发文、删页、改标题，只会放大搜索质量风险和测量混杂。

### 本轮决策
只选一项安全且高杠杆动作：把 noindex 决策从“单一零展示阈值”改为“多维商业价值审查 + 人工审批”，并同步更新增长运行手册。该动作只写入 Ops 文档分支，不更改网站、不更改排期、不改数据。

### 执行/不执行
- 执行：Ops 文档分支新增本报告；拟更新 PLAYBOOK、MECHANISM-LIMITS、INDEX、STATUS 的根因与护栏。
- 不执行：任何 Website 页面、robots、sitemap、title/meta、正文、内链、hreflang、schema、构建产物、部署；不改 11 页 experiment；不启动第二批；不发外联/社媒；不改预算/排期/CRM。

### 验收
- 仅 GitHub 文档分支提交/PR 可验证。
- 没有本轮本地测试结果；PR 必须保持 Draft，不得合并直到有真实运行环境重跑文档/相关 checks。
- 生产状态：未改、未部署、未重新核验。

### 下一步（有顺序）
1. 每日继续只读拉取 GSC 完整 T+2 页面维度周/日序列，记录 pull time、property timezone、dataState、API status、raw JSON path；比较页面族、固定成熟页队列和新页队列，不用最近 1–2 天 provisional data。
2. 12-20 对第一批 11 页只做 directional observation，不判定、不改页面；正式 verdict 按 registry 在 12-28 执行，且需先核对 contamination。
3. 12-24～26 在 Google core rollout 结束后复核是否止跌；不能将该日期的单次波动当作确定因果。
4. R16 冻结至 2027-01-05。2027-01-06 后才对 105 页做一次受控业务价值重分层：逐页核对 28/90 日 GSC、索引历史、页面角色、ICP/购买意图、D1/SAL/SAQO、内链入口、hreflang、原创/证据、canonical 与重复意图。恢复候选先做优先级/证据表，再交人工审批和 PR；不能批量复原。
5. 解冻后先处理高价值页面的内部入口和 hreflang 关联，先做小批量、预注册测量，不把修复页数当 KPI。
6. 下次真实数据访问时分开核验 D1 新记录、consent 选择、submission_id、page/form/language 和分析轨迹；只对获 consent 的会话评估分析归因完整性。

## 7.1 已登记执行项
- Website Runner / required checks 管理员修复：GitHub Issue [#61](https://github.com/kerrysmith134-sketch/anaricharge-website/issues/61)。
- Ops 商业页面到 D1/SAL/SAQO 直接归因映射：GitHub Issue [#8](https://github.com/kerrysmith134-sketch/anaricharge-ops/issues/8)。
## 8. 本轮运行审计元数据

- 操作类型：GitHub API 只读读取 + Ops 文档分支写入。
- 本地 shell 命令：none（当前环境无本地仓库 clone）。
- GSC API / D1 API / GA4 API / Bing AI Performance：本轮未调用。
- Website 生产 HTTP/浏览器/表单：本轮未端到端重验。
- Skills 实际读取：none；路径不可访问，记 `skill_unavailable / not_verified`。
- Methods / card IDs：none；没有虚报应用。
- `run_log.py --help`：not executed；已读主分支源码确认无 `--skills` / `--methods`。
- Raw output path：本轮没有新生成原始抽取文件；引用既有仓库报告与代码/commit SHA。


## 2026-12-17 Main-branch reconciliation addendum
- This report was migrated to a clean branch based on Ops main `afbabd43349e7aa0a7e8f616e811c2ce9974f064` after the original Draft PR branch diverged. Preserve any newer daily goal/freeze/schedule records from main; this report does not replace them.
- Ops Issue #10 tracks main branch protection and required checks. Website Issue #61 tracks Site Gates runner allocation and required checks. Ops Issue #8 tracks commercial page to D1/SAL/SAQO coverage. Ops PR #9 contains the code-level attribution coverage diagnostic and has Python 3.12/3.13 CI success, but production raw-data replay is still pending.
