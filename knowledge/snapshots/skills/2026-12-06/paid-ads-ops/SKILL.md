---
name: paid-ads-ops
description: "在 <$500/月 的真实预算下判断 B2B 工业品（EV 充电桩/储能）付费广告该不该投、投哪、投多少、何时必须停——含 $200/$300/$500 三档分配、Google Ads 最小结构、20 词表与 30 条负词、落地页验收、UTM/GA4 归因与止损红线。触发词: 广告, 投放, Google Ads, SEM, CPC, CPL, 预算分配, 再营销, 付费流量, 竞价, ads, PPC, 询盘成本。"
---

# Paid Ads Ops — 用 $500 买验证，不买规模

## 0. 立场（先读这段，否则后面都白做）

公司月度总预算约 **$500**，原本 100% 投有机渠道（规则 R3）。本 skill 是 R3 的**例外条款**：付费只有在「能买到可复用的决策数据」时才允许开，且必须挂止损线，否则默认回到 100% 有机。三条不可协商的口径：

1. **付费不是新预算，是从有机里切出来的**：要和 SEO/外链/社区在同一张表里算，不能另立账户。
2. **$500/月 买不到订单，只买得到数据**：90 天期望 1–3 个询盘、成交概率 10–20%，大概率 0 单；付费 KPI 是「拿到几个可被 SEO 复用的结论」。
3. **先决条件不满足就不投**：截至 2026-11-07，10-26 后 12 天零表单提交、Brevo 0 真实询盘、链路未做端到端验证 → 当前默认结论是「先修链路，付费延后」。

事实口径只能用 **22 国 100+ 客户**，不得写更大的国家数（R1）；**不点名竞品**（不买竞品品牌词、不做对比广告）。

## 1. 先决判断：够不够条件投

开投前跑这张打分表。每条 0/1/2 分，满分 14，**≥10 才允许开**。**C2、C5 是否决项**：任一为 0，不管总分多少，一律不投。

| # | 硬条件 | 怎么验 | 通过线 |
|---|---|---|---|
| C1 | 至少 1 个落地页的自然转化率已知 | GA4 该页 ≥28 天且 ≥100 sessions | form_submit ≥0.5% |
| C2 | 表单链路无故障（否决项） | 端到端测试 3 次：提交 → D1 `anari-leads` → Brevo 联系人 → 内部通知 | 3/3 通，0 丢单 |
| C3 | ≥3 个已验证高意图词 | GSC 28 天：展示 ≥100 且平均位次 5–20 的词 | ≥3 个 |
| C4 | 归因可用 | GA4 key event 可触发 + UTM 隐藏字段能落库 | `generate_lead` 可记录 |
| C5 | 有人 1 工作日内回询盘（否决项） | 值班表 + WhatsApp 响应记录 | 近 30 天 P95 ≤24h |
| C6 | 有专用落地页（不是首页） | `/lp/` 页已上线并过 §5 全部 9 项 | 9/9 |
| C7 | 可承受 90 天 0 回报 | 财务确认 $600 不动用有机预算 | 书面确认 |

- **C1 是「有机先跑通，付费才放大」的物理约束**：自然流量都转化不了，广告只是把同样的漏斗故障买得更贵。
- 没验证过落地页 → 不投；也别「小预算试一下」，$150 在工业 B2B 上买不到统计意义，只会让人误判「广告没用」。

## 2. 预算分配模型（$200 / $300 / $500 三档）

三档都是**付费金额**，不是总预算；总预算恒定 $500，差额留在有机。CPC 区间为工业 B2B 公开经验区间的**估算**，用于下判断，不用于写承诺。

| 档位 | Google 搜索 | 再营销 | LinkedIn / 行业媒体 | 有机保留 | 合计 | 适用阶段 |
|---|---|---|---|---|---|---|
| **A 试探档** | $150 | $50\* | $0 | $300 | $500 | 默认档，前 90 天 |
| **B 加码档** | $200 | $50 | $50\* | $200 | $500 | A 档 90 天验证通过后 |
| **C 冲刺档** | $300 | $100 | $100\* | $0 | $500 | 仅 1 个月，需书面批准 |

\* **首月再营销必须 $0**：站内 30 天可再营销受众 <1,000 人（Display 最低 100、建议 1,000），此阶段开等于投给空气；首月改「搜索 $150 + 有机 $350」。
\* **$50 买 LinkedIn 是无效动作**：CPC 估 $8–15，只够 3–6 次点击；要么攒 3 个月成 $150 一次性投，要么改投一次行业媒体 newsletter（$300–800/次，本周期基本不可行）。

点击量与询盘推算（同一张表，别分开看）：

| 档位 | 搜索点击（CPC $4–6） | 再营销点击（CPC $0.5–1.5） | 月询盘（搜索 1.5–3% 转化） | 单询盘成本 CPL | 占最低客单价 $6,000 |
|---|---|---|---|---|---|
| A | 25–37 | 0–33 | 0.4–1.1 | $136–375 | 2.3%–6.3% |
| B | 33–50 | 33–100 | 0.5–1.5 | $167–600 | 2.8%–10% |
| C | 50–75 | 66–200 | 0.8–2.3 | $217–625 | 3.6%–10.4% |

- **单月 <3 个询盘时 CPL 不具备判定力**：经济性判定放 D+90 用 90 天滚动 CPL，单月只看机制（CTR、搜索词、链路）。
- 主力客单价 $28,000（60–120 kW DC 估算）、最低客单价 $6,000（Castor/Gaia 入门配置估算）；合格线 **CPL ≤ 最低客单价 3%（$180）**，超 5%（$300）不是「再优化」是停。
- 本预算下**永远不投 Performance Max / 展示网络 / 搜索伙伴 / 智能出价**——没有转化数据，算法只会把钱烧在便宜的垃圾流量上。

## 3. 账户结构：Google Ads 最小可用版

| 层级 | 数量 | 命名 | 设置 |
|---|---|---|---|
| Campaign | 1 | `ANARI-Search-EN-2026Q4` | 仅搜索网络；关搜索伙伴与展示扩展；**手动 CPC**（不用 tCPA）；日预算 = 月预算 ÷ 30.4 向上取整 |
| Ad group 1 | 1 | `DC-Fast-60-180kW` | Fora / Vulco 相关，6–10 词 |
| Ad group 2 | 1 | `AC-Wallbox-7-22kW` | Gaia / Castor 相关，6–10 词 |
| Ad group 3 | 1 | `BESS-Storage` | 液冷 BESS 120/261/418 kWh，5–8 词 |
| Ad group 4 | 1 | `OEM-Wholesale-Franchise` | 代工/批发/加盟，6–10 词（意图最高，预算优先给它） |

- **每 ad group 1 条 RSA**（15 标题 / 4 描述），标题至少 3 条带功率（60kW/120kW/180kW）或场景（fleet / dealership / turnkey）；每组指向自己的 `/lp/` 页。
- 地域先投 3–5 个市场（有案例或已成交的国家），不全球撒；语言先 EN，RU/ES 本地页上线再开。
- 排期 24/7（跨时区），落地页写明 WhatsApp 响应时段；转化只导入 `generate_lead`，`form_submit` 仅诊断。
- 词表来源：① GSC 28 天展示 ≥100、位次 5–20 的词；② 询盘邮件/WhatsApp 里客户原话；③ 案例页与产品页的规格长尾。**不抄竞品文案、不买竞品品牌词**。

## 4. 关键词原则与 20 词表

只投**有采购意图**的词：cost / price / supplier / manufacturer / wholesale / oem / odm / distributor / franchise / buy / turnkey；**一律不投信息类**：how to / what is / best 2026 / review / vs / wiring / install / pdf / wiki。匹配方式：起步只投 **Exact** 与 **Phrase**，**不投 Broad**。

| # | 关键词 | 匹配 | 意图 | 落地页 |
|---|---|---|---|---|
| 1 | ev charger manufacturer | Phrase | 找工厂 | `/lp/ev-charger-manufacturer/` |
| 2 | ev charging station supplier | Phrase | 采购 | `/lp/dc-fast-charging/` |
| 3 | dc fast charger manufacturer | Phrase | 找工厂 | `/lp/dc-fast-charging/` |
| 4 | dc fast charger price | Phrase | 比价 | `/lp/dc-fast-charging/` |
| 5 | commercial ev charger cost | Phrase | 预算 | `/lp/dc-fast-charging/` |
| 6 | ev charger wholesale | Phrase | 批发 | `/lp/oem-wholesale/` |
| 7 | ev charger oem | Exact | 代工 | `/lp/oem-wholesale/` |
| 8 | odm ev charger factory | Exact | 代工 | `/lp/oem-wholesale/` |
| 9 | ev charger franchise | Phrase | 加盟 | `/lp/franchise/` |
| 10 | ev charging station franchise | Phrase | 加盟 | `/lp/franchise/` |
| 11 | ev charger distributor wanted | Exact | 招经销 | `/lp/oem-wholesale/` |
| 12 | 60 kw dc fast charger price | Phrase | 比价 | `/lp/dc-fast-charging/` |
| 13 | 120 kw dc charger supplier | Phrase | 采购 | `/lp/dc-fast-charging/` |
| 14 | 180 kw dc fast charger | Phrase | 采购 | `/lp/dc-fast-charging/` |
| 15 | ac ev charger supplier | Phrase | 采购 | `/lp/ac-wallbox/` |
| 16 | 22 kw ac charger wholesale | Phrase | 批发 | `/lp/ac-wallbox/` |
| 17 | commercial ev charging station | Phrase | 场景 | `/lp/dc-fast-charging/` |
| 18 | ev charging station for fleet | Phrase | 场景 | `/lp/fleet-charging/` |
| 19 | battery energy storage system supplier | Phrase | 采购 | `/lp/bess/` |
| 20 | commercial battery storage price | Phrase | 比价 | `/lp/bess/` |

**负词起步 30 条**（campaign 级共享列表，每周从搜索词报告追加）：

| 免费/低质 | 研究/信息 | 非采购意图 |
|---|---|---|
| free | how to | jobs |
| cheap | what is | salary |
| cheapest | meaning | career |
| diy | wiki | hiring |
| repair | pdf | internship |
| manual | ppt | course |
| schematic | review | training |
| wiring diagram | vs | near me |
| installation guide | map | toy |
| used | app | games |

运营节奏：每周一导出搜索词报告，**浪费花费 >$5 或不相关 → 立即加负词**；每加 10 条记一次台账。

## 5. 落地页验收（专用页，不是首页）

广告一律指向 `/lp/<use-case>/`，**禁止落到 `/`、`/products/` 列表页或 `/inquiry.html` 裸表单页**；`/lp/` 设 `noindex,follow`，验证通过后把结论固化进正式产品页再撤掉 LP。

- [ ] URL 与 ad group **1:1**：不是首页、不是列表页
- [ ] **单一 CTA**：全页只有一种转化动作（Request a quote），导航栏 ≤3 项
- [ ] **表单 ≤6 字段**：沿用 `site/inquiry.html` 已收口结构 name / company / email / country / project_type / message，仅 4 个必填
- [ ] **WhatsApp 首屏可见**：`wa.me/8618866205186`，带预填文案，移动端固定悬浮
- [ ] 信任信号：**22 国 100+ 客户**、≥3 个可核验案例、规格表、公司实体与地址
- [ ] 性能：移动端 4G 实测 **LCP <2.5s**、INP <200ms、CLS <0.1（本地跑分不算）
- [ ] 首屏 3 秒内说清「给谁 / 什么功率 / 什么市场」；广告文案与页面**逐句一致**（无「最低价」「7 天交付」「认证齐全」）
- [ ] 提交后同页确认 + Brevo 自动回执 + 内部通知，三步都有
- [ ] 无弹窗、无自动播放视频、无阻塞式第三方聊天件；语言/hreflang 与投放地域一致（EN 先跑，RU/ES 后补）

## 6. 归因、检查点与止损

### UTM 规范（打开 auto-tagging，gclid 与 UTM 并存）

| 参数 | 取值 | 说明 |
|---|---|---|
| `utm_source` | `google` | 固定 |
| `utm_medium` | `cpc` | 固定 |
| `utm_campaign` | `search-dcfast-202611` | 一个 campaign 一个值，带年月 |
| `utm_content` | `{adgroupid}-{creative}` | ValueTrack |
| `utm_term` | `{keyword}` | ValueTrack |

UTM 全套写进 **Final URL suffix**（不拼 tracking template）；首触 UTM 存 `sessionStorage`，提交时作隐藏字段进 D1 与 Brevo（沿用 `ops/growth-plan-2026-09.md` 口径）。

### GA4 事件

| 事件 | 触发时机 | 用途 |
|---|---|---|
| `form_submit` | 前端校验通过且 POST 成功 | 仅诊断，不作出价 |
| `generate_lead` | 服务端落库成功（D1 + Brevo 联系人创建） | **唯一主转化**，导入 Google Ads |
| `whatsapp_click` | 点击 wa.me 链接 | 辅助（大量询盘走 WhatsApp） |
| `spec_download` | 下载规格书 | 微转化，看内容意愿 |

### 检查点（排进 schedule，不靠人记）

| 检查点 | 看什么 | 通过线 | 不过的动作 |
|---|---|---|---|
| D+7 | 搜索词报告、CTR、平均 CPC | 无效词 <20%、CTR ≥1.5%（位次 1–4） | 补负词、停低质词 |
| D+14 | 累计点击 ≥25 且有无 `form_submit` | ≥1 次 | 0 → 停全部，只改落地页 |
| D+30 | `generate_lead` 数与质量 | ≥1 个有效询盘 | 0 → 缩到 1 个 ad group 再跑 30 天 |
| D+60 | 90 天滚动 CPL | ≤$180 | 超 → 停最差 ad group |
| D+90 | 经济性 + SQL | ≥1 SQL 或 CPL 明确下行 | 否则全面停，回 100% 有机 |

### 止损红线（触发即执行，当天，不商量）

| 触发条件 | 动作 |
|---|---|
| 表单提交未落库 / UTM 丢失 | 当天停全部，修链路 |
| 询盘 24h 未回 | 停，先修销售响应（否则 CPL 无意义） |
| 单关键词 CPC >$12 且 14 天 0 询盘 | 停该词 |
| 质量得分 <5 | 停该词，改广告与落地页相关性 |
| CTR <1% 且展示 ≥1,000（位次 ≤4） | 停该广告，重写标题 |
| 移动端 LCP >4s | 立即停（Google 落地页体验风险） |
| 90 天滚动 CPL >$180（= 最低客单价 3%）且 0 SQL | 停全部付费 |
| 单月花费 >预算 120% | 降手动 CPC，查无效点击 |

## 7. 合规与风险

- **不承诺交期**：不写「30 天交付」「in stock」「现货即发」，除非有可核验库存；统一 `Lead time confirmed in quote`。
- **不承诺认证**：CE / UL / TÜV 只写在证书覆盖型号上，以 `ops/fact-library.json` 现口径为准，**广告不新增认证声明**（`check-facts.js` 会拦）。
- **绝对化用语禁用**：best / No.1 / world's leading / 100% / guaranteed / cheapest / 最低价。
- **不点名竞品（R2）**：不买竞品品牌词、不做 `X vs Y` 对比广告、素材不出现第三方品牌 logo。
- **定价**：不写「$X 起」除非可核验，用 `Request pricing`；补贴 / rebate / incentive 类词不碰（政策承诺最易判不实陈述）。
- **素材与同意**：客户 logo、现场照、案例数据必须有授权（源见 `08-execution/materials/cases/SOURCES.md`）；EU 市场 `marketing_consent` 明示勾选 + 隐私政策链接。
- **数据与账户**：不上传 PII 做 Customer Match；一人一号、2FA、不共享密码；测地域用广告预览工具，不人工点击（判无效流量）。

## 8. 与自然流量的关系：付费买数据，不买规模

付费在这个预算下的**唯一产出是可复用的结论**，每 14 天必须反哺一次，否则停投：

1. **搜索词 → 内容队列**：真实成交词的搜索词直接进 W5 选题队列（有付费 CPL 证据的优先）。
2. **胜出广告文案 → title/meta**：CTR 最高的 3 条标题交 SEO 做 A/B。
3. **负词 → 内容避坑**：被大量搜索但无采购意图的词说明外面有信息类需求，商业页别写成百科。
4. **落地页结论 → 产品页改造**：带来询盘的卖点（功率/交付/案例/价格）搬到产品页首屏。
5. **自我竞争规则**：GSC 28 天该词平均位次 **≤3 → 停该词付费**（自然已占位，付费只是抢自己）。
6. **验证通过的词交回 SEO**：付费 CPL ≤$180 且自然未覆盖 → 优先排内容，排名上来后停付费，预算转下一个词；付费占比按 40% → 30% → 20% 逐季下降（回归 R3 的长期形态）。
7. **周报分渠道列**：付费与有机分开报，**禁止把付费询盘算进「自然增长」**；R3 的有机 KPI 不因付费而稀释。

## 自检清单

1. 先决打分表跑过且 ≥10/14；C2、C5 任一为 0 → 不投（当前状态：链路未验证，默认不投）。
2. 只选一档，付费 + 有机合计 = $500 且写在同一张表里；首月再营销为 $0。
3. 账户 = 1 campaign + 4 ad group；只投 Exact/Phrase；负词 ≥30 条；无 Performance Max、无智能出价。
4. 每个 ad group 指向自己的 `/lp/` 页（非首页），落地页 9 项验收全过。
5. UTM 全套 + `generate_lead` 端到端测试 3 次通过才上线；`form_submit` 不参与出价。
6. D+7 / D+14 / D+30 / D+60 / D+90 五个检查点已排进 schedule，止损红线贴在账户里。
7. 文案过合规六查：交期 / 认证 / 绝对化 / 竞品 / 定价 / 素材授权；全部不点名竞品。
8. 每 14 天有一次「付费结论 → SEO 选题」的反哺记录，没有就停投。

<!-- 提案：paid-ads-ops · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：ad_rank_components -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **keyword_match_types_nesting**：① 关键词只建一层：先用 phrase/exact 保住意图，宽泛仅在有否定词表时开；② 每周看搜索词报告，把不相关项加否定；③ 小额验证期优先 exact，避免预算被宽泛吃掉
- **quality_score_is_diagnostic_not_kpi**：① 看 QS 只用它的三个子项做诊断：预期 CTR 低→改创意；相关性低→收窄关键词；落地页低→改对应落地页；② **不把 QS 写进周报 KPI**，也不跨账户平均；③ 小额验证期（≤$100/月）
- **ad_rank_six_factors**：加价前先看质量相关项（标题/落地页/资产）；把「加价」列为最后手段，先补资产与落地页一致性
- 其余：**ad_rank_components** / **ad_rank_quality_levers** / **caples_three_headline_classes** / **paid_search_causal_lift** / **awareness_levels** / **measure_every_ad** / **permission_three_tests** / **headline_five_times**

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/paid-ads-validation.md`
