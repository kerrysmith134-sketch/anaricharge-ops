---
name: geo-ai-visibility
description: "让 ChatGPT / Perplexity / Google AI Overviews / Claude 在回答 EV 充电站成本、充电加盟、BESS 配储这类问题时引用 anaricharge.com 并正确归因（GEO、生成式引擎优化、AI 可见度、AI Overview、ChatGPT 引用、Perplexity、llms.txt、AI 搜索、被引、AI 营销）。 触发词: GEO, AI 引用, AI 搜索, AI Overview, ChatGPT 引用, 被引, 归因, generative engine。"
---

# GEO — 让 AI 答案引用 anaricharge.com

> SEO 争的是「排名」，GEO 争的是「被整段摘走的那一句」。
> 站点已有 AI 可读层（69 个页面级 `.md` 镜像，随案例/三语扩页递增，以 `site/sitemap.md` 为准；外加 `llms.txt` + 8 个分片 + `llms-full.txt` + JSON-LD），
> 本 skill 的活是把它从「可被抓取」升级为「值得被引用，且引用得对、归因到 Anari Energy」。

## 0. 铁律（违反即返工）

1. **口径只有一个**：`22 countries` / `100+ customers`。禁止出现「30+ countries」——23 国是路线图，不是交付口径。
2. **不点名竞品**：任何发布物（页面 / `.md` 镜像 / `llms*.txt` / 外链稿）不得出现竞对品牌、排名、listicle 对比。
3. **FAQ schema 与可见文案逐字一致**：改 FAQ 必须同改可见 `<summary>`，`node validate.js` 会拦。
4. **不伪造实体信号**：不写 `Review` / `AggregateRating`，不造第三方评测，不冒充独立媒体（站点已在 `/about#how-this-site-works` 自曝厂商身份，这是资产不是负担）。
5. 改任何事实性数字后跑 `node scripts/check-facts.js`，非零不得提交。
6. **先查需求再优化**（2026-12-06 加）：GEO 动作前先跑 `python3 scripts/knowledge/geo_page_precheck.py --page <页>`。
   **GSC 展示为 0 → 停**：没有搜索需求时 AI 检索阶段进不了候选池，改标题/加内链/加厚内容都是白费。
   实证：`/cost/30-kw` 11 周累计展示 0 → 被引 1/8（12%）；`/cost/40-kw` 展示 3 → 被引 8/8（100%），两页结构几乎相同。
   完整顺序见 `knowledge/geo-attribution-decision-tree.md`（需求→查询级位次→零点击吸收→技术→概率化被引）。

---

## 1. 三种被引路径（先分清哪条可控）

| 路径 | 机制 | 可控度 | 本 skill 的杠杆 |
|---|---|---|---|
| **训练数据** | 模型预训练语料（Common Crawl 等） | 不可控、滞后 6–18 个月 | 只做「实体存在感」：让 Anari 在语料里是个有定义的公司，别指望链接 |
| **检索索引** | 引擎自建索引（Bing / Google / Perplexity 自索引 / OAI-SearchBot） | **高度可控** | `llms.txt` + 分片、可抓取 `.md`、JSON-LD、答案块 |
| **实时抓取** | 用户提问时引擎现场取页（ChatGPT-User / Perplexity-User） | **高度可控** | robots 放行、服务端可见正文、HTTP 200、无挑战页 |

**判断顺序**：先看实时抓取是否通（robots / CDN / JS 渲染）→ 再看索引（`site:` / GSC）→ 最后才谈答案质量。
抓取不通时改文案是纯浪费。带链接的引用只来自后两条路径，所以**资源全部押在检索索引 + 实时抓取**。

---

## 2. 可引用性工程（Citation Engineering）

### 2.1 答案块：每页前 200 字必须能整段摘走

验收方法：把那 200 字（英文约 60–80 词）单独复制到空白文档，**脱离上下文仍成答案**且含「定义 + 一个带口径的数字 + 结论」即合格。

```
[实体 + 类别定义句] + [一个带口径/日期的硬数字] + [结论或适用边界]
```

站内已有范式：`/products/vulco.md` 的 `In brief — What is the Vulco DC charger?` 段——定义（是什么）、数字（60–480 kW / 96% / CE+TÜV）、结论（何时升级到 Fora）。新页照抄这个骨架，不要重新发明。

- **优先级**：先改会被买家提问的高价值页（成本、加盟、BESS 配储、市场国别），不改首页。
- **禁写**：「In today's rapidly evolving landscape…」这类铺垫占掉前 200 字，等于零可引用性。
- **每个 H2 下也要有结论句**：AI 常按小节抽取，小节末尾无结论 = 抽不到。

### 2.2 事实密度与出处：数字必须带口径

| 数字类型 | 例子 | 必须怎么写 |
|---|---|---|
| 自证数字 | 22 国 / 100+ 客户 / 4h→90s / 5× | 带主体与时间：`100+ customers in 22 countries (as of 2026-10)`；同时进 `llms.txt` 的 `## Company facts (canonical)` |
| 外部数字 | NEVI FY2026 $885M、franchise fee $15k–$50k | 带来源名与年份：`per X (FY2026)`；无出处宁可不写 |
| 规格数字 | 60–480 kW、96% 效率、120/261/418 kWh | 以 anariev.com 规格站为准，页面标 `Last verified: YYYY-MM-DD` |

一个数字只允许有一个口径来源（`ops/fact-library.json`）。页面与分片各写一套 = 口径污染，AI 会引用错的那套。

### 2.3 表格 > 长段落

AI 抽表格成本低、边界清晰，能直接转成对比答案或清单。
- 3 行以上可对比数据**一律表格**，表头含单位（`Power range (kW)` 而不是 `Parameter`）。
- 段落写「为什么 / 什么时候不适用」，表格写「是多少」。
- 单表 ≤ 12 行；超了拆两张，否则模型截断。

### 2.4 明确实体：JSON-LD 要给 AI 一个「这是谁」的锚

现状：全站 `Organization` / `FAQPage` / `Product` / `Service` / `CaseStudy` / `Place` / `BreadcrumbList` 已覆盖；`Organization.sameAs` 目前 2 条（anariev.com、LinkedIn showcase）。

- `Organization` 必含：`name` `legalName` `url` `foundingDate` `address` `contactPoint` `sameAs` `logo`。改公司信息只改这一处源头，其余页面引用同一对象。
- `sameAs` 只指向**真实存在且可打开**的档案（LinkedIn、行业目录、展会名录、GitHub）。链接打不开 = 伪造实体信号，比没有更糟。
- `Product` 补 `brand` / `manufacturer` → `Organization`，功率/效率走 `additionalProperty` + `PropertyValue`；`url` 指向 anariev.com 规格页，形成双站实体互证。
- 案例页保留 `CaseStudy` + `Place`，补 `containedInPlace`（国家），否则「charging in Kenya」这类国别问题抽不到你。
- 每个页面首段出现**完整实体名** `Anari Energy`（不是「we」开头），否则引擎归因给"某中国厂商"。

---

## 3. AI 爬虫可见性清单

| Bot | 归属 | 主要用途 | 建议 | 理由 |
|---|---|---|---|---|
| `OAI-SearchBot` | OpenAI | ChatGPT 搜索索引 | **必须放行** | 唯一能带回链接的 OpenAI 通道 |
| `ChatGPT-User` | OpenAI | 用户提问时实时取页 | 放行 | 决定"当下这一刻"能否读到 |
| `GPTBot` | OpenAI | 训练语料 | 放行（低优先） | 无链接回报，只买模型先验 |
| `PerplexityBot` | Perplexity | 自建检索索引 | **必须放行** | 引用密度最高的引擎之一 |
| `Perplexity-User` | Perplexity | 实时抓取 | 放行 | 同上，实时路径 |
| `ClaudeBot` | Anthropic | 抓取（训练/语料） | 放行 | 实体存在感 |
| `Claude-SearchBot` | Anthropic | 搜索引用 | **必须放行** | 带链接通道 |
| `Claude-User` | Anthropic | 实时抓取 | 放行 | |
| `Google-Extended` | Google | Gemini/Vertex 训练与 grounding 开关 | 放行 | **不影响** Googlebot 与 AI Overviews；AIO 走 Googlebot 索引 |
| `Googlebot` / `Bingbot` | 搜索 | 索引 | 必须放行 | AIO / Copilot 的地基 |
| `CCBot` | Common Crawl | 公共语料（多家模型训练源） | 放行，最低优先 | 只买存在感，无链接 |

现状：`robots.txt` 已全放行，仅 `Disallow: /apps/`（计算器 iframe，非内容页）。**结论：不要为"保护内容"关 AI 爬虫**——B2B 获客站的曝光价值远大于文本版权。

验证（任一不通过就是抓取故障，优先于一切文案工作）：

```bash
curl -sI -A "Mozilla/5.0 (compatible; OAI-SearchBot/1.0)" https://www.anaricharge.com/products/vulco   # 期望 200
curl -sI -A "Mozilla/5.0 (compatible; PerplexityBot/1.0)" https://www.anaricharge.com/llms.txt        # 期望 200 + text/plain
curl -s https://www.anaricharge.com/products/vulco | grep -i 'text/markdown'                            # 期望 1 条 rel=alternate
curl -s https://www.anaricharge.com/products/vulco | grep -c 'In brief'                                 # 期望 ≥1（正文服务端可见，不靠 JS）
```

再看 Cloudflare Bot Analytics 按 bot 名过滤，确认没有 403 / Managed Challenge。**正文必须服务端渲染**，JS 才出现的文字对多数抓取器等于不存在。

---

## 4. llms.txt 工程

现状结构：`/llms.txt`（~8 KB，索引 + canonical facts + citation guidance）→ 8 个分片 `llms-{cases,blog,products,solutions,markets,regulations,academy,playbooks}.txt`（18–240 KB）→ `/llms-full.txt`（~780 KB 全量）。

- **`llms.txt` 只做三件事**：这是什么公司（含口径）、可引用数字清单、指针（分片 + `.md` + `sitemap.md`）。目标 ≤ 10 KB。
- **顺序即优先级**：AI 常只读前若干 KB，canonical facts 与 "Citation guidance" 必须在前 1/3。
- **拆分阈值**：单文件 > 100 KB 或 > 30 页即拆；新分片命名 `llms-<section>.txt`，并在 `## Section shards` 登记**大小 + 一句话用途**。
- **单一生成器**：只改 `scripts/build-llms-full.js` 与页面源文件，绝不手改 `llms-*.txt` / `*.md` 产物；`.md` 镜像由 `scripts/build-markdown-mirrors.js` 生成（幂等注入 `rel=alternate`）。
- **口径同步**：分片里不得另立国家/客户数字；全部回指 `## Company facts (canonical)`。

验证被正确读取（4 步，从便宜到贵）：

1. `curl -s https://www.anaricharge.com/llms.txt | head -40` → 200，首屏即有 `22 countries`。
2. `curl -sI https://www.anaricharge.com/llms-full.txt` → `content-type: text/plain`，长度符合同期规模。
3. 直接问引擎：「According to https://www.anaricharge.com/llms.txt, how many countries does Anari Energy serve?」答 **22** = 被读到；答 30+ = 口径污染，查分片与 `fact-library.json`。
4. 抽 3 个分片问对应问题（`llms-cases.txt` → "which countries have Anari case studies"），命中即证明分片被读；连续两轮不命中 → 分片要么太大（超读预算）要么太靠后（顺序问题）。

---

## 5. 监测（每周固定动作，30 分钟）

### 5.1 查询集：20–30 条买家真问题，五个桶

| 桶 | 示例 query（英文为主，RU/ES 各挑 2 条） |
|---|---|
| A 成本/ROI | EV charging station cost、DC fast charger price、charging station ROI、BESS TCO for charging |
| B 加盟/商业模式 | EV charging franchise、charging franchise fee、charging revenue share model |
| C 技术/交付 | BESS for EV charging、PV ESS charging station design、OCPP 2.0.1 charger |
| D 市场/合规 | EV charging in Kenya / Georgia / Kazakhstan、AFIR compliance、NEVI funding checklist |
| E 品牌/实体 | Anari Energy、anaricharge、who makes the Vulco charger、ANARI OS |

规则：总数 ≥ 20（目标 30），其中 ≥ 5 条带国名（AI 最常引本地化答案）；每条标注 locale。
采样纪律：同 query 固定 engine + locale + 同一登录态，**每次开新会话**（复用上下文会被个性化污染）；每周同一时段跑；记录**原样引用句**，不要转述。

### 5.2 台账 `08-execution/geo/geo-citations.json`（15 字段）

| # | 字段 | 类型 | 取值/示例 |
|---|---|---|---|
| 1 | `id` | string | `20261107-perplexity-07`（日期-engine-序号） |
| 2 | `date` | date | `2026-11-07` |
| 3 | `engine` | enum | `chatgpt` / `perplexity` / `aio` / `claude` / `copilot` / `gemini` |
| 4 | `locale` | enum | `en` / `ru` / `es` |
| 5 | `query` | string | `EV charging franchise fee` |
| 6 | `bucket` | enum | `A`–`E`（同 5.1） |
| 7 | `cited` | enum | `y` / `n` / `partial`（提到品牌但无链接 = partial） |
| 8 | `our_url` | url\|null | 被引用的具体页面，如 `/blog/ev-charging-station-franchise` |
| 9 | `snippet` | string | 引擎原样摘走的那句（★ 最有价值，可直接回填答案块） |
| 10 | `attribution` | enum | `correct` / `vague`（"某中国厂商"）/ `wrong` / `none` |
| 11 | `competitor_urls` | url[] | 仅内部诊断用，**不得出现在任何发布物** |
| 12 | `answer_shape` | enum | `table` / `list` / `paragraph` / `comparison` |
| 13 | `cause` | enum | `not_indexed` / `no_answer_block` / `competitor_owns` / `not_crawled` / `weak_entity` / `n/a` |
| 14 | `action` | string | 对应工单/页面，如 `rewrite /products/bess first 200w` |
| 15 | `batch` | string | 采样轮次 `2026-W45`，用于周与周对比 |

### 5.3 没被引用，是哪种没被引用（诊断树，按顺序走）

1. `site:anaricharge.com <query 关键词>` 查不到、GSC URL Inspection 未收录 → **`not_indexed`**：先 IndexNow / 内链 / 提交索引，别改文案。
2. 页面已收录、引擎答的是段落而页面首段是铺垫 → **`no_answer_block`**：把定义+数字提到前 200 字。
3. 页面有答案块、但引擎仍然抽了别家 → **`competitor_owns`**：看竞品被引那句的形态（表格？清单？），在同一 query 上做更窄更硬的版本（带口径数字 + 日期 + 适用边界）；不点名竞品。
4. 所有引擎一致 `cited=n` 且 robots 正常 → **`not_crawled`**：查 Cloudflare Bot Analytics 的 403/挑战、`_headers` 的 UA 规则、正文是否 JS 渲染。
5. 引擎提到产品但写"某厂商"或写错公司 → **`weak_entity`**：补 Organization `sameAs`、页面首段完整实体名、`llms.txt` canonical facts。
6. 出现 30+ 国 / 客户数不一致 → **口径污染**：定位来源页 → 改 → `check-facts.js` → 重生成镜像与 `llms-full`。
7. 以上全通过仍 `cited=n` → 记录并观察 2–4 周（索引有滞后），不要连续改同一页超过 2 次。

---

## 6. 落地动作清单（按周）

| 周 | 动作 | 产出 | 验收 |
|---|---|---|---|
| W1 | 定 30 条查询集；建台账；跑首轮基线（4 engine × 30） | `geo-citations.json` 基线 ~120 行 | 每条 query 有 `cited` + `cause`，无空字段 |
| W2 | 改 10 个最高价值页的前 200 字答案块（成本/加盟/BESS 优先） | 页面 diff + 重新生成的 `.md` 镜像 | `node validate.js && node scripts/check-facts.js` 双绿 |
| W3 | 补 schema 与实体：`Product.brand`、`CaseStudy.containedInPlace`、Organization 真实 `sameAs`；只在有可见问答的页加 FAQ | JSON-LD diff | validate 的 FAQ 逐字校验通过；rich result 无报错 |
| W4 | 扩 `llms` 分片（超阈值即拆）或新增 `llms-<section>.txt` 并在 `## Section shards` 登记；跑第二轮采样 | 分片 + 周对比 | 出现 ≥3 条 `cited: n→y`；把命中句回填为答案块（闭环） |
| 持续 | 每周 1 次采样（30 min）；每月 1 次全量复测 + 台账归档 | 趋势 | `partial` 比例下降（= 归因变好） |

命令固定：

```bash
cd 06-site/anari-new-site
node validate.js && node scripts/check-facts.js
node build-sitemap.js && node scripts/build-markdown-mirrors.js && node scripts/build-llms-full.js
```

---

## 7. 不要做的事

1. **不伪造口碑**：不写 `Review` / `AggregateRating` schema（无真实评价来源 = 结构化数据造假，可能被手工处置）。
2. **不堆关键词**：在 `llms.txt` 塞关键词列表只会稀释 canonical facts 权重；事实块的价值来自密度与可核验，不来自重复。
3. **不伪装第三方**：不写「industry reports show」而无来源，不自建"评测站"自吹——AI 会溯源，露馅比没被引更贵。
4. **不在发布物点名竞品或做排名**（R2 红线，含 `.md` 镜像与 `llms*.txt`）。
5. **不做 cloaking**：给 AI 爬虫返回与用户不同内容，一旦被发现是整站级降权。
6. **不为过校验改措辞**：FAQ schema 与可见文案必须逐字一致，要改就两边一起改。
7. **不手改生成产物**（`llms-*.txt` / `*.md` 镜像）——下次构建即覆盖，且会让口径与源码分叉。

---

## 自检清单

- [ ] 目标页前 200 字能整段摘走：含「实体 + 定义 + 一个带口径数字 + 结论」，无铺垫句
- [ ] 国家/客户口径为 `22 countries` / `100+ customers`，`node scripts/check-facts.js` 通过
- [ ] FAQ schema 与可见 `<summary>` 逐字一致，`node validate.js` 通过
- [ ] 页面 head 有 `<link rel="alternate" type="text/markdown">`，对应 `.md` 可直接 200 打开
- [ ] `llms.txt` 首屏仍含 canonical facts，新增分片已登记在 `## Section shards`
- [ ] 发布物中无竞品名、无 `Review`/`AggregateRating`、无关键词堆砌
- [ ] 本周采样已写入 `geo-citations.json`，未命中的 query 均已标 `cause` 与 `action`
- [ ] `node validate.js && node scripts/check-facts.js` 双绿后才提交

<!-- 提案：geo-ai-visibility · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ai_overviews_unique_value, search_intent_three_cs -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **genai_features_use_query_fanout**：① 内容按「一个主题回答一组相关子问题」组织（对齐 fan-out），而不是堆关键词；② 不为新标记改造站点（没必要）；③ 对第三方 GEO 服务用评估 SEO 建议的同一标准审查；④ 把「独特数据/
- **gsc_ai_report_no_individual_queries**：① 每月在 GSC 记 AI 报告的**聚合点击/CTR**与查询组（页面级）；② **不要指望 GSC 给出单条 AI 查询**——逐条查询的证据仍只能来自自建采样（Perplexity 时注意限流
- **title_link_sources_and_rewrites**：① 改 title 时**同时对齐 `<h1>` 与 `og:title`**，否则 Google 可能改用 h1 作为展示标题，实验等于没做；② 标题不堆词、不重复站名；③ 每次改标题实验前先记录*
- 其余：**gsc_generative_ai_report_measures_geo** / **ai_mode_long_queries** / **ai_overviews_unique_value** / **ai_summary_click_collapse** / **citation_absorption** / **cloaking_prohibition** / **geo_methods_domain_specific** / **geo_rewrites_can_degrade** / **question_title_match** / **retrieval_beats_schema** / **retrieval_dominates_citation** / **ai_cites_common_power_classes** / **geo_attribution_order_demand_first** / **ai_overviews_cap_clicks_on_commercial_queries** / **ai_sampling_low_confidence_split** / **citation_share_goes_to_platforms** / **identity_queries_get_cited** / **narrow_page_wins_specific_query** / **retrieval_favors_answer_shaped_pages** / **high_position_zero_clicks_serp** / **ghost_citations_61pct** / **ai_cites_extractable_values** / **ai_mode_reduces_clicks_18pp** / **ai_overview_pos1_ctr_gap** / **ai_referral_already_material** / **geo_sources_fragmented** / **ai_known_findable_trusted** / **answer_first_brief** / **citation_without_brand** / **content_chunking_for_ai** / **links_from_assets** / **long_tail_volume_threshold** / **search_intent_three_cs** / **tech_priority_by_impact** / **tech_priority_formula** / **aeo_multi_source_trust** / **four_jobs_of_seo** / **objection_mapping_content** / **rankings_are_vanity** / **seo_four_jobs_order** / **trend_not_single_week**

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/geo-ai-citation.md`
