# AnariCharge 增长运营章程（North Star）

> 版本：2026-12-17（根因审计增补）。适用范围：anaricharge-website（网站）与 anaricharge-ops（SEO/GEO/内容/增长团队）。
> 本章程是当前运营决策框架；历史交接和历史 KPI 仅作审计记录，不覆盖本文最新口径。

## 1. 唯一北极星：持续产生高质量 B2B 项目机会

目标不是最大化文章数、展示量或普通询盘，而是让真正拥有商业项目的 CPO、EPC/工程承包商、车队运营商、经销商、能源企业持续进入 Anari 的销售流程。

**最终结果指标：SAQO（Sales Accepted Qualified Opportunity）与可追溯 Pipeline。**

一条询盘只有在销售核实后，至少具备以下信息，才可进入 SAQO：
- 可识别的企业/组织及联系人，或足以由销售核实其真实身份；
- 明确的业务角色（CPO、EPC、经销商、车队、能源/项目业主等）；
- 国家/项目市场与项目类型；
- 具体需求范围（设备功率、站点/枪数、BESS 容量或明确的合作需求）；
- 采购/建设时间、预算或可验证的下一步项目动作。

只提交邮箱、只勾选营销同意、使用计算器、访问多个页面或获得较高自动评分，都不能单独证明 SAQO。Lead Fit/Intent Score 与销售确认后的 Deal Probability 必须分开。

## 2. 漏斗与数据真值

访客/搜索需求 → 商业页面 → CTA/工具 → 表单/WhatsApp → D1 Submission → 人工销售核验 → SAL/SAQO → 报价 → Pipeline → Won

| 指标 | 唯一/优先真值 | 使用纪律 |
|---|---|---|
| 自然搜索点击、展示、CTR、排名 | Google Search Console | KPI 采用页面维度或无维度总量；查询维度受匿名化影响，只作诊断 |
| 真实网站询盘 | Cloudflare D1 submissions | 不以 GA4 generate_lead 替代；按 submission_id 去重并核对 fallback 状态 |
| 线索质量、SAL/SAQO、Pipeline、成交 | 销售生命周期/CRM 的人工核验记录 | 没有销售核验就标为未知，不从流量推断 |
| 页面行为、表单事件、来源辅助分析 | GA4 + 第一方 site_events | GA4 受同意门禁和内部测试流量影响；未核实会话/同意率时禁止计算转化率 |
| AI 搜索引用 | 按引擎、固定查询集、采样日期的引用记录；真实 AI referral 单独观察 | Perplexity 单引擎不能代表全部 GEO；抓取、出现、提及、引用、点击是不同事件 |
| 外链/媒体 | 已核验的活跃引用域、目标企业/媒体回信 | 不能把投稿数、发送数、目录数当成权威度或询盘成果 |

每次报数必须同时写：数据源、起止日期、拉取时间、时区、dataState、维度和样本量。数据缺失不等于 0；小样本不计算看似精确的转化率。

## 3. 运营优先级：先确保线索不丢，再扩大有效需求

### P0 — 询盘链路和销售响应
1. EN/ES/RU/PT 表单、对话式询盘、WhatsApp、邮件通道都保持可用。
2. 合法询盘先落 D1；核查主 Worker、邮件 fallback、重复提交、Turnstile、限流、Brevo 外发/抑制状态。
3. 每条 D1 submission 必须能追溯来源/落地页/语言/项目摘要；异常要产生明确告警和可恢复动作。
4. 对新询盘记录首响 SLA、联系人归属、下一步销售动作；不要为了提高营销同意率而把项目联系同意和营销订阅混为一谈。
5. 表单修改必须经过浏览器真实提交与 D1 回读验收；静态 HTML 或构建通过不能代替端到端验收。

### P1 — 商业搜索需求与高意图落地页
围绕 CPO/公共快充站、车队/公交 Depot、EPC、经销合作、DC 设备选型、BESS、场站成本、并网/变压器、合规、运维和投资回报建立意图簇。

每个新页面必须同时满足：
- 有可证明的搜索/采购问题或客户原话；
- 有独立的搜索意图，不与现有页面争同一关键词；
- 有可核实的 Anari 事实、工程经验、数据或客户案例；
- 有清晰的站内入口、下一步 CTA 和归因参数；
- 有明确的页面负责人、成功指标和复核日期。

优先改进已获商业展示、排名处于可提升区间、且点击/转化明显不足的页面。不要用新增 URL 数量代替增长。

### P2 — 可信度与差异化证据
优先补足真实部署图片、项目参数、工程约束、交付路径、认证范围、运维能力、成本假设和数据来源。案例需区分实测值、客户提供值、工程估算和假设；不得将演示功能写成生产能力。

### P3 — GEO、PR、合作与付费
GEO 以可检索、可核验、易引用的原创资料为基础；按不同引擎分别测量。PR/外联以获得有编辑价值的引用、目标客户接触或合作机会为目标，不做批量低质量投稿。广告保持关闭，任何预算和投放必须先取得用户批准，并有 UTM、CPL 上限和止损条件。

## 4. AI 团队任务必须明确加载技能

知识库存在不等于模型执行时使用。每个 L3 任务开始前，必须在任务输出中写明已读取的实际 skill 路径/名称；缺失或无法读取时标记 BLOCKED，不得声称应用了方法论。

| 任务 | 开始前必须读取的技能 |
|---|---|
| R1 增长编排 / 日报 / 周复盘 | marketing-measurement、icp-persona |
| R2 技术 SEO / 收录 | technical-seo-audit、web-perf、marketing-measurement |
| R3 内容策划与编辑 | content-brief、product-messaging、case-study-builder、ai-humanizer |
| E5 商业关键词与选题 | search-keywords、programmatic-seo、icp-persona |
| GEO / AI 可见度 | geo-ai-visibility、marketing-measurement |
| CRO / 表单 / 询盘链路 | cro-inquiry、marketing-measurement |
| 内链与页面权重 | internal-linking |
| PR / 外部引用 | press-release、email-enrichment |
| 生命周期培育 | lifecycle-marketing-campaigns |
| 付费广告验证 | paid-ads-ops、experimentation |

以上名称以 knowledge/snapshots/skills/2026-12-06/ 当前可核对快照为准；运行时应优先读取实际生效的 .agents/skills/。若快照与运行时文件不同，先记录差异，不可静默混用。

## 5. 每日、每周、每月的工作节奏

**每日：**
1. 读本章程、网站 site/AGENTS.md、最新 STATUS、实验登记表和 prior art。
2. 拉最新可用 GSC 页面维度数据；读取 D1 新询盘/生命周期数据；检查生产网站、关键页面和表单链路。
3. 选择一个对 SAQO/Pipeline 最有可能产生正向影响的最高 ROI 动作。
4. 执行后跑相应门禁、记录 commit/PR/线上验证；不能执行就清楚报告阻塞。
5. 日报只列真实变化、真实产出、证据、风险和下一步。

**每周：**
- 复核商业关键词与页面意图；检查内链/收录/内容蚕食；复盘新询盘质量、首响和销售进展。
- 独立 verifier 重跑关键门禁；检查是否真正调用技能；从失败/反例中选择一个能力点升级。
- 每周只改一个核心技能、工作流或评估集，不以新增卡片数量证明进化。

**每月：**
- 复核 ICP、市场优先级、渠道效率、Pipeline 与成交归因。
- 至少消费一手官方文档或研究资料；更新过期事实和时效型知识。
- 对照真实业务结果决定继续、停止或重做实验。

## 6. 实验与发布保护

- 所有 SEO/CRO/GEO 干预必须先登记假设、对照、主指标、观察窗、污染规则和失败/无结论条件。
- **第一批 11 页标题/摘要实验**：2026-12-13 已执行上线，窗口 2026-12-13 至 2026-12-26；12-20 只能看方向，12-28 按预注册规则判定。窗口内不得重复修改受测页面。
- **第二批 6 页 CTR 实验**：登记状态仍为 planned；按操作卡检查冻结解除、草案门禁、页面污染和发布前置条件。不得因计划日期到达就默认可以发布。页面污染必须从主判剔除。
- PR #56（网站首页 AC wallbox 事实修正）已于 2026-12-15 合并；PR #59（D1-first Lead Chat）与 PR #60（noindex generator guard）也已合并。历史 CI 失败记录不得作为当前 main 状态；生产部署 SHA 与线上抽查仍需独立核验。
- 网站发布严格遵守网站 site/AGENTS.md、scripts/tools/publish.sh、事实门禁、测试、部署同步检查和线上抽查。不得直接 push main、绕过门禁或替并行团队提交未完成改动。
- 公开发帖、外联发信、删除数据、改变排期、改营销预算/投放，都必须有明确授权。

## 7. 交付报告标准

每项工作只能处于以下一种状态：DONE_VERIFIED、IMPLEMENTED_NOT_DEPLOYED、BLOCKED、OBSERVATION_ONLY、INCONCLUSIVE。

日报/PR 描述至少包含：
- 目标客户/商业问题以及为什么可能影响 SAQO；
- 数据来源、窗口、拉取时刻、样本量；
- 修改路径、commit SHA、PR URL；
- 实际跑过的命令和原始结果；失败步骤与原因（无法取得时写 unknown）；
- 生产状态（未部署 / 已部署且 URL+状态码核验 / 未核验）；
- 是否污染现有实验、后续判定时间。

**禁止：** 虚构搜索量、排名、客户证据、AI 引用、测试结果或部署状态；将文章数、技能卡数、社媒发送数直接描述为业务成果；把低样本波动写成增长结论。


## 2026-12-17 增补：搜索与商业反馈治理
- 搜索下滑报告中 12-02～08 至 12-09～15：点击 21→8、展示 4,008→2,887、CTR 0.52%→0.28%、加权位次 21.06→26.07。历史报告缺完整 pull timestamp/dataState/raw JSON，本轮未重新拉 API，不作为 fresh T+2 声明。
- 12-15 的 105 页零展示 noindex 清理包含多语言产品、成本、经销合作、解决方案、案例、工具和询盘资产。零展示不得成为 noindex 充分条件；必须逐页审查 28/90 日 GSC、ICP/业务角色、D1/SAL/SAQO/Pipeline、内链、hreflang、索引历史和原创证据，并人工批准。
- December Core Update 于 12-02 开始、最长约 3 周 rollout；与下滑观察期重叠，不能视为已证实唯一原因。105 页清理发生在初始下滑之后，不是始发原因。
- 12-16 smoke 的 15 个商业主题 P1_COMMERCIAL_PROOF=0；SAL path /products/aquila 未进入 topic coverage，SAQO path unknown。Ops PR #9 增加 unmatched/unknown path 诊断，不能自动归因；Python 3.12/3.13 各 105 tests 通过，生产数据回放待验证。
- 结果 KPI（SAL/SAQO/verified Pipeline 与 GSC clicks/impressions/CTR/position）必须优先于文章数、Agent runs 和任务完成数。
- Site Gates/Browser Audit 必须是真实执行且 success；runner_id=0、steps=[]、skipped/cancelled 或仅 Cloudflare Build success 均不算通过。管理员事项：Ops Issue #10、Website Issue #61；商业反馈事项：Ops Issue #8。
