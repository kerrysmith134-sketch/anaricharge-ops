# SEO 的艺术（The Art of SEO, 4th ed）→ 我们的工作映射

> 书：**The Art of SEO: Mastering Search Engine Optimization, 4th Edition**
> Eric Enge / Stephan Spencer / Jessie Stricchiola · O'Reilly 2023（**最新版就是第 4 版**；含全新 chapter：
> generative AI 如何用于 SEO）。官方站 https://www.artofseo.com/
> 读法：**不照搬"技巧清单"**，把它变成我们的**质量门 + 团队能力项**。

## 1. 书中骨架（第 4 版）
| 部分 | 核心命题 | 我们的对应 |
|---|---|---|
| Search fundamentals | ranking factors · relevance · AI/ML · **EEAT** · local/personalization | 我们的 E-E-A-T 几乎空白：只有公司事实，没有"谁写的、凭什么信" |
| SEO toolbox / research | 关键词 → 意图 → 机会排序 | opportunity_rank 有了，但"查询级证据"在 12-11 才被承认（晚了）|
| Content | 满足意图、差异化、信息增益、内容日历 | 内容档有产量（57 篇/周）**没有质量门**（logo-swap / 2-scroll 都没做）|
| Technical | 抓取/索引/canonical/结构化数据/CWV | 收录 94.4% ✔；但 105 页 0 展示仍在 sitemap（12-15 才清）|
| Links | 外链 + 内链 + 权威 | 引用域 6；内链人工补（fleet-depot 446 展示 @69.9 就是内链问题）|
| Measurement | GSC 查询报告、实验、归因 | 有实验登记，但**周目标只量活动不量结果** ← 本次最大教训 |
| Team & process | 角色、流程、技能、外包/内部 | 51 档位很全，但 **没人对"周曝光/点击"负责** |

## 2. 2026 年的现实补丁（书出版之后的变化，必须叠上去）
- **2026-11 核心更新**（11-10→11-24，业内称 Panda-style）：**惩罚 scaled / commodity content**；
  奖励 **front-loaded 答案**、**真从业者**（YMYL）、**工具/utility**、**干净 UX**、**核心服务页**。
  （Marie Haynes 30+ 站点复盘；SEJ 同题）
- **2026-12-08~09 Spam Update**（~28h）：针对违反 spam policy 的规模化内容。
- **2026-12 核心更新（已预告）**：更长/更复杂问题 + 个性化 → "Do intent"（QRG 2026-12 更新）。
- **Gemini 4 Hydrogen**（11-12 全球）：多段问题、query fan-out、实时对比 →
  **"是什么"类内容更容易被 AI 摘要截流** → 靠工具/数据/案例/判断活。
- 书里强调 "EEAT"；2026 的现实是 **"unfakeable real-world experience + information gain + verifiable specialist authority"**。

## 3. 我们的 6 条硬规则（写进团队的门禁；解冻后按此执行）

| # | 规则 | 怎么验（可执行） |
|---|---|---|
| Q1 | **先意图，后关键词**：每条选题必须写 `intent: know/do/go/buy`；"Do" 意图优先 | 队列 JSON 的 `intent` 字段必须非空；无 intent 不入队 |
| Q2 | **logo-swap test**：把 logo 换掉，读者还能不能分辨这是 ANARI 的？ | 每页必带 **≥1 条只有我们有的**：实测数据/自测结果/工厂事实/客户案例；没有 → 不立项 |
| Q3 | **2-scroll test**：答案/结论/工具必须在**前 2 屏**出现 | 首屏必须有：结论句 + 关键数字 + 1 个入口（计算器/询盘）|
| Q4 | **front-load**：首段 ≤ 80 词先答；"What is X" 背景 ≤ 2 段 | `content_quality_gate.py` 检查首段词数 / 首 H2 位置 |
| Q5 | **utility**：能做成工具/计算器/清单的，不做成 2000 词文章 | 每簇至少 1 个工具或可下载数据；工具优先于文章 |
| Q6 | **不扩页（冻结期）**：禁止新增 pSEO / 翻译 / 批量 title | `freeze_check.py` 必须 exit 0；实验页另看 hold |

## 4. 技术侧（书 + 2026 现状）
- **索引管理（规则已修订 2026-12-17）**：过去 28 天 0 展示只能触发人工诊断，不是 noindex 充分条件。任何 noindex/移出 sitemap 前必须逐页核对 28/90 日 GSC、业务角色/ICP、D1/SAL/SAQO/Pipeline、入链、hreflang、索引历史和独特证据，并取得人工批准。12-15 的 105 页批次包含商业页，不能把该批次当成功范例；详见 `reports/2026-12-17-root-cause-growth-recovery.md`。
  PR #60 的共享 parser 与 Markdown/LLM 过滤已合并，解决生成器识别问题；但 merge commit 的 Site Gates 未实际运行（runner_id=0、steps=[]），Cloudflare Build success 不是测试成功。过滤实现与页面选择策略必须分开验收。
- **canonical / hreflang / 结构化数据**：现有门禁已覆盖（validate / hreflang-audit / consolidation）
- **CWV**：未测（本次未做 → 不吹）
- **标题**：别再把"页面级 0 点击"当改标题依据；**必须看主查询级位次**（12-11 裁定已写）

## 5. 量测纪律（书里讲得最不花哨但最有用的一章）
- **两个数一起看**：展示（有没有资格） vs 点击（值不值得点）
- **周环比用同一窗口**（7 天 vs 7 天）、**不要混 PT/UTC 日界**
- **预注册实验**（我们有 registry/pre-reg）不要中途偷看改结论
- **对照**：品牌词 vs 非品牌；新页（<14d）不要混进老页判断

## 6. 团队能力项（v8 起挂在周目标上）
| 能力 | 现状 | 目标（1 月） |
|---|---|---|
| 结果目标管理 | ❌ 只有活动目标 | 周目标必须有 4 个结果数（曝光/点击/CTR/位次）+ 红线 |
| 质量门 | ❌ 只有格式门（validate） | 解冻后：Q2/Q3 质量门 100% 抽检 |
| 内容减法 | ❌ 只有加法 | 每两个月做一次 0 展示清理（可逆 noindex）|
| 算法监测 | ⚠️ 有但没行动 | 每次 Google 更新 48h 内出"是否影响我们"的一页判断 |
| 数据自愈 | ⚠️ 有的（今天修过） | 周环比脚本要能给出"红灯"而不是"on_track" |

## 7. 引用
- The Art of SEO 官方站：https://www.artofseo.com/
- Marie Haynes, *Observations from the November 2026 Core Update*：https://www.mariehaynes.com/november-2026-core-update/
- SEJ, *November Core Update Hit Scaled And Commodity Content*：https://www.searchenginejournal.com/november-core-update-hit-scaled-and-commodity-content-patterns-from-30-sites/600622/
- Google Search Status Dashboard：https://status.search.google.com/
- SEJ SEO Pulse（Dec 2026 spam update）：https://www.searchenginejournal.com/seo-pulse-googles-year-in-search-a-fast-spam-update-ai-slop-signals/601109/


### 2026-12-17 修订声明
本方法论早期将“零展示 noindex”列为技术优化步骤。12-15 批次审计证明这会把商业产品、合作、价格、工具和案例页与普通文章混为一类；旧表述已被上面的逐页商业价值规则取代。任何旧快照或卡片仍出现“零展示自动 noindex”，都视为过期规则，不可执行。
