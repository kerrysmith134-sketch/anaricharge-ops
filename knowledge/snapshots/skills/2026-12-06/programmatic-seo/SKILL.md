---
name: programmatic-seo
description: "用一份结构化数据批量生成 N 个互不重复的落地页（程序化SEO / pSEO / programmatic / 批量生成 / 模板页 / 落地页矩阵 / 规模化页面 / 国别页 / 功率段页），把 anaricharge.com 从 ~120 个 URL 扩到 1000+，且每页过 validate.js 与 check-facts.js 门禁、互不蚕食。 触发词: 程序化SEO, pSEO, 批量页, 页面矩阵, 国别页, programmatic, template pages。"
---

# 程序化 SEO — 一份数据，N 个不重复的落地页

现状（2026-11-07）：119 URL，33 天 2,388 展示 / 27 点击。瓶颈不是「写得少」，是**可索引的主题面太窄**。
手写 1 篇/天补到 1000 页要三年。本 skill 的产出单位是**族（family）**，不是篇。

工作根 `/Users/kerrychu/anari-charge-website`；站镜像 `06-site/anari-new-site`。
生成器与数据 JSON 放**工作区**（`scripts/site/`，与 `cases-data.json` 同层，不进站仓库），只把生成的 HTML 与构建产物提交进站仓库。

## 0. 什么时候用（三条全中才建族）

| 判据 | 过线 | 不过线怎么办 |
|---|---|---|
| 同一意图的变量组合 | ≥30 组（country × standard、power × delivery model） | <30 组 → 写 1 篇支柱页，别拆 |
| 数据可结构化 | ≥80% 字段能落 JSON 且有出处（法规编号、电价、机型号、枪配置） | 只能手写，别模板化 |
| 每页有独有事实 | ≥1 条「仅对该变量成立」的可核验事实 | 无独有事实 → doorway page，禁止生成 |

附加硬条件：① head 词未被现有页面占用（见 §4）；② 能写 ≥900 词且 ≥300 词族内不复用；③ 每页有 ≥2 个已收录页可指过来。
反例：`/ev-charging-in-{city}`（无独有事实）、`/best-charger-{brand}`（R2 禁竞品）、`/{year}-ev-charging`（与现有版本自相残杀）。

## 1. 五个模板族

统一约定：文件 `site/{dir}/{slug}.html`，对外 URL **无扩展名、无尾斜杠**（`/markets/uzbekistan`）；
canonical 为同 URL 的绝对地址；`site/_redirects` 已有 `/*.html /:splat 301` 通配，新页无需手写重定向。
nav/footer 从 `scripts/site/fragments/{nav,footer}.html` 读，禁止手改；新族从既有 hub 挂链，**不动 9 项主导航**。

### F1 国别市场页 `market`
- URL：`/markets/{country}`（`site/markets/{country}.html`），hub `/markets/`。现有 4 国（kenya / kazakhstan / nepal / georgia）**改造不新建**。
- 变量：country = 22 交付国 + 8 目标国 = 30。交付国只能由事实库 `company.countries` 派生；目标国页**不得暗示已交付**。
- 每页独有块：① 该国电动化目标/补贴的文件名 + 年份；② 电价与需量费结构；③ 车种 × 连接器结构表；④ 气候设计点（极端高/低温）；⑤ 进入路径（分销 / EPC / 合作伙伴）。
- 内链：出 ≥3（该车主推功率段成本页 + 1 个场站场景页 + `/inquiry`）；入 ≥2（`/markets/` hub + 1 篇相关 blog）。hub 必须列全该族，不许只列前 5。
- schema：`Article` + `BreadcrumbList` + `FAQPage`，国家实体放 `about: {"@type":"AdministrativeArea"}`。禁止 `Service` 带 `offers`。
- 示例：`/markets/uzbekistan`、`/markets/saudi-arabia`。

### F2 功率段成本页 `cost`
- URL：`/cost/{power}-kw-dc-fast-charging-station`，如 `/cost/160-kw-dc-fast-charging-station`。
- 变量：power ∈ {20,30,40,60,80,120,160,180,240,360,480,600,960} × delivery ∈ {hardware-only, equipment-install, turnkey-grid} = 39。**排除 50 kW**（`/blog/50kw-dc-charger-installation-cost` 占该词）。
- 每页独有块：① 档位对应机型与枪配置（事实库：Castor 20–40 kW / Vulco 60–480 kW / Pales 60–240 kW / Aquila 60–240 kW / Fora 360–960 kW）；② 成本拆解表（设备 / 土建 / 变压器 / 并网 / 软性）；③ 需量电费影响；④ 回本敏感度（利用率 × 电价，须标注「模型，非报价」）。
- 内链：上下档位串链（120 → 160 → 180）+ 对应机型页 + 2 个国别页。
- schema：`Article` + `FAQPage` + `BreadcrumbList`。**不加 `Offer` / `priceSpecification`**（无核准报价，加了就是虚假结构化数据）。
- 示例：`/cost/120-kw-dc-fast-charging-station`。

### F3 场站场景页 `depot`
- URL：`/depot/{use-case}`；阶段 2 解锁 `/depot/{use-case}/{fleet}-vehicles`。
- 变量：use-case ∈ {bus, truck-logistics, highway-corridor, port-terminal, mining-haul, taxi-ridehail, municipal-fleet, airport}（8）× fleet 档 {20,50,100,200}（4）= 32。**排除通用 `fleet`**（`/solutions/fleet-depot-charging` 与 `/blog/fleet-depot-charging-ac-vs-dc` 已占）。
- 每页独有块：① 场站级算法（车数 × 单次补能 kWh × 日周转次数 → 日能耗与峰值功率）；② 桩数与变压器 kVA 配置表；③ 运行曲线（夜间集中 vs 全天分散）；④ 该场景失败模式（排队 / 需量罚款 / 并网容量不足）。
- 内链：出 ≥4（功率段 + 国别 + 案例 + 询盘）；入 ≥2（`/solutions/` hub + 对应案例页）。
- schema：`Article` + `FAQPage` + `BreadcrumbList`，`about: {"@type":"Service","serviceType":"..."}`，不带品牌对比。
- 示例：`/depot/bus`、`/depot/truck-logistics`。

### F4 接口 × 市场页 `connector`
- URL：`/connectors/{connector}-{country}`，如 `/connectors/gbt-kazakhstan`。
- 变量：connector ∈ {ccs2, gbt, type2, nacs, chademo} × country（前 12 市场）= 60，首批 5 × 6 = 30。**不做 `/compare/*`**：`/blog/ccs1-vs-ccs2-nacs-connector-guide` 占对比词。
- 每页独有块：① 该国事实标准与法条依据；② 车种插头结构（乘用车 / 公交 / 两三轮）；③ 电压电流窗口；④ 与机型枪配置映射（Vulco CCS2 200 A / GB-T 250 A；Pales 250 A 双枪；Castor 200–1000 V；Aquila 200 A / 250 A）。
- 内链：出 ≥3（机型页 + 国别页 + 场站页）；入 ≥2（`/products/` 或 `/connectors/` hub + 连接器指南 blog）。
- schema：`Article` + `FAQPage` + `BreadcrumbList`，`about: {"@type":"Thing","name":"CCS2"}`。
- 示例：`/connectors/ccs2-germany`。

### F5 法规页 `regulation`
- URL：`/regulations/{country}`（`site/regulations/{country}.html`）。
- 变量：country（同上 30）。现有 `/regulations/us-nevi`、`/regulations/eu-afir` 保留并**拥有 NEVI / AFIR 词**；国别页只做出链，不复述。
- 每页独有块：① 适用法条编号 + 生效日；② 公共桩最低功率 / 车位 / 支付 / 在线率要求表；③ 并网与计量要求；④ 复核日期（法规类 `review_by` = 30 天）。
- 内链：出 ≥3（对应国别市场页 + 功率段页 + 案例）；入 ≥2（`/regulations/` hub + 国别页）。
- schema：`Article` + `FAQPage` + `BreadcrumbList`，`about: {"@type":"Legislation","name":"..."}`。
- 示例：`/regulations/germany`。

族规模阶梯（防空灌水）：阶段 1 = F2 39 + F1 30 + F5 30 + F4 30 + F3 8 = **137**（20 页/周 ≈ 7 周）；
阶段 2 解锁 F3 车队档 32 + F4 余量 30 = 199；阶段 3 加 country × use-case（30×8）与 country × power（封顶 300）→ 累计 ≈740，加既有 119 = 860+。
**每阶段必须过 §5 观察指标才开下一阶段。**

## 2. 数据契约

生成器：`scripts/site/build-pseo-page.py`（复制 `scripts/site/build-case-page.py` 改造，保留 `--spec / --all / --dry / --audit`，保留 140–160 meta 硬校验）。
数据：`scripts/site/pseo/{family}.json`。

```json
{
  "family": "market",
  "template": "market-v1",
  "generated_for": "2026-11-07",
  "defaults": {
    "inLanguage": "en",
    "og_image": "/assets/img/og/cases-cambodia-highway.jpg",
    "cta_h3": "Planning a station in this market?",
    "last_verified": "2026-11-07"
  },
  "pages": [
    {
      "slug": "uzbekistan",
      "url": "/markets/uzbekistan",
      "title": "Uzbekistan EV Charging Market: 2026 Entry Guide | Anari",
      "meta": "…140–160 字符，含数值锚点…",
      "h1": "Uzbekistan EV charging: grid, tariffs and entry path",
      "eyebrow": "Market · Central Asia",
      "lede": "…40–60 词…",
      "breadcrumb": ["Markets", "/markets/"],
      "stats": [["…","…"],["…","…"],["…","…"],["…","…"]],
      "anchor_fact": {"id": "market.uz.target", "value": "…", "source": "…", "last_verified": "2026-11-07"},
      "tldr": {"label": "In brief — …", "html": "…"},
      "sections": [
        {"h2": "…", "html": "<p>…</p>", "table": {"caption": "…", "head": ["…"], "rows": [["…"]]}}
      ],
      "faq": [{"q": "…", "a": "…"}, {"q": "…", "a": "…"}, {"q": "…", "a": "…"}],
      "links": {"out": ["/cost/120-kw-dc-fast-charging-station", "/depot/bus", "/inquiry"],
                "in": ["/markets/", "/blog/ev-charging-station-site-selection"]},
      "schema": {"about": {"@type": "AdministrativeArea", "name": "Uzbekistan"}}
    }
  ]
}
```

字段规则（生成器逐条机检，任一不过 exit 2）：

| 字段 | 规则 |
|---|---|
| `title` | 30–60 字符；`scripts/meta-length-scan.js` 用 47–60，按更严的 47–60 写 |
| `meta` | 140–160 字符（validate 硬校验） |
| `h1` | 全站唯一、族内不重复、必须含变量值 |
| `sections` | ≥5 节，其中 ≥1 个 `table`；同一 `h2` 字符串在族内出现 >1 次即告警 |
| `faq` | 3–5 条；`q` 即 `<summary>` 文本，由同源数据渲染（validate 逐字比对） |
| `anchor_fact` | 必填；页面渲染 `Last verified: {date}`；同步写入 `ops/fact-library.json` 并加 `check.must_match` |
| `links.out` | ≥3，全部指向已存在文件（validate 查死链） |
| `links.in` | ≥2，由生成器追加到对应 hub / 来源页的「相关页面」块（不改 hub 正文） |
| 正文词数 | 剥离 nav/footer/schema 后 ≥900 词 |

渲染管道：JSON → 生成器 → `06-site/anari-new-site/site/{dir}/{slug}.html` → `inject-gtm.js` → 构建链。
新 URL 必须同时加进 `scripts/build-markdown-mirrors.js` 的 `MIRRORS` 与 `scripts/build-llms-full.js` 的 `PAGES`
（两处都是显式清单，不加 → AI 可读层与 llms 分片漏页）。

## 3. 反低质门槛（生成器 + 人工双检）

1. **最小独有词数**：每页 ≥900 词，其中 ≥300 词（约 3 句以上）在本族其他页面均不出现。
2. **禁重复句**：族内 12-gram 命中 >2 次即 FAIL；固定句只允许出现在 nav / footer / CTA / 表格 caption。
3. **≥1 个只属于该页的事实**：`anchor_fact` 必须有 `source` 与 `last_verified`，且不出现在本族其他页。
4. **FAQ ≥3 且与 schema 同源**：同一份 JSON 渲染，禁止先写 HTML 再补 schema。
5. **入链 ≥2**：只算已收录、非本族页面；hub 自链不计。
6. **禁写清单**：`30+ countries/customers`（check-facts forbidden 正则直接 FAIL）、任何竞品品牌名、未入事实库的价格 / 认证 / 客户名、对目标国的「已交付」暗示。
7. **机检**：`build-pseo-page.py --audit` 输出每页词数、独有词数、最大 12-gram 重复次数、入链数；任一红 → 不提交。

## 4. 防自相残杀

一个 head 词只允许一个 owner；新族只能做「head + 限定词」：

| head term | owner | 新族可否碰 |
|---|---|---|
| ev charging station cost | `/blog/commercial-ev-charging-station-cost` | 否（F2 只做 `{power} kW DC … cost`） |
| 50 kW DC charger installation cost | `/blog/50kw-dc-charger-installation-cost` | 否（F2 排除 50 kW） |
| fleet depot charging | `/solutions/fleet-depot-charging` | 否（F3 排除 `fleet`） |
| fleet depot charging AC vs DC | `/blog/fleet-depot-charging-ac-vs-dc` | 否 |
| CCS1 vs CCS2 vs NACS vs CHAdeMO | `/blog/ccs1-vs-ccs2-nacs-connector-guide` | 否（F4 不做 `/compare/*`） |
| AFIR / NEVI | `/regulations/eu-afir`、`/regulations/us-nevi` | 否（F5 只出链） |
| {country} EV charging market | F1 | 仅 F1 |
| {power} kW DC fast charging station cost | F2 | 仅 F2 |
| {use-case} charging depot | F3 | 仅 F3 |
| {connector} charging in {country} | F4 | 仅 F4 |
| {country} EV charging regulations | F5 | 仅 F5 |

规则：
- **canonical 永远自指**，绝不跨页 canonical——把 137 页塌成 1 页是自杀。
- **合并优先于分页**：变量页 <900 词或与近亲 shingle 重叠 >85% → 合并进父页 + 301，不留两页。
- **分页只在 hub**：某族叶子 >24 才给 hub 分页（`/markets/page/2`），叶子页永不翻页；分页页 `noindex,follow` 且不进 sitemap。
- **近重复周检**：每周对族内跑 shingle 矩阵，>85% 的成对页面进「合并候选」，2 周内处理。

## 5. 上线节奏与索引

- 每周 **2 批 × ≤20 页**（周二、周四）。先发族 hub + 2 个样板页，24h 后确认 200 与门禁通过，再发余量。
- 提交前验证：`curl -s -o /dev/null -w "%{http_code}\n" https://www.anaricharge.com/markets/uzbekistan` 必须 200。
- IndexNow（逐 URL，日上限 100）：
```bash
KEY=07a4fc3586fd43710c5ea08299d05c43
curl -s -o /dev/null -w "indexnow=%{http_code}\n" \
  "https://api.indexnow.org/indexnow?url=https://www.anaricharge.com/markets/uzbekistan&key=$KEY"
```
  200 / 202 均成功；4xx 先 `curl -I https://www.anaricharge.com/$KEY.txt` 确认 key 在线。
- GSC URL Inspection：每批抽 3 页（不同族各 1），`≤5 个/日`，凌晨跑；口径用**页面维度**，不用查询词维度（低流量站丢 60% 展示）。
- 观察指标（4 周窗口）：

| 指标 | 合格线 | 不达标动作 |
|---|---|---|
| 收录率 Indexed / 提交 | ≥60% | 停加量，做内链加固 + IndexNow 重提 |
| 展示 / 页 / 4 周 | ≥30 | 走 §7 失败判据 |
| 点击 / 页 / 8 周 | ≥1 | 只改 title / meta，不删页 |
| 0 展示页占比 | <25% | 整族停线复盘 |

## 6. 门禁集成（每次生成后必跑，顺序不可换）

```bash
cd /Users/kerrychu/anari-charge-website/06-site/anari-new-site
python3 /Users/kerrychu/anari-charge-website/scripts/site/build-pseo-page.py \
  --spec /Users/kerrychu/anari-charge-website/scripts/site/pseo/market.json --all --dry   # 只算不写
python3 /Users/kerrychu/anari-charge-website/scripts/site/build-pseo-page.py \
  --spec /Users/kerrychu/anari-charge-website/scripts/site/pseo/market.json --all          # 落盘
node scripts/inject-gtm.js              # 新页补 GTM，幂等
node scripts/meta-length-scan.js        # 预检 title 47–60 / meta 140–160
node validate.js                        # 单 h1 / 死链 / FAQ 逐字 / canonical / title / meta
node scripts/check-facts.js             # 事实库：22 国 100+ 客户；禁 30+ 国
node build-sitemap.js && node scripts/build-markdown-mirrors.js && node scripts/build-llms-full.js
```

另跑 `--audit`（§3 门槛）。分支名 `seo/pseo-{family}-{YYYYMMDD}`，PR 后 Gatekeeper 自动合并；
若产物含 `site/llms-*.txt`，按站内 `AGENTS.md` §5 走「临时应用 → 构建 → 还原脚本 → 只提交产物」。
改过任何数字 → 先更 `ops/fact-library.json` 再跑 check-facts，非零不得提交。

## 7. 失败判据（上线 4 周仍 0 展示）

按顺序判定，不许跳步：
1. **未收录**（Discovered / Crawled-not-indexed）→ 加 ≥2 条已收录入链 + IndexNow 重提，再等 2 周；仍不收录 → 进「合并候选」。
2. **已收录但 0 展示** → 查该变量有无真实需求（GSC 查询词 + 关键词工具）。无需求 → 301 合并到父 hub 或最强近亲页；有需求 → 重写 title / H1 到实际查询措辞，重发。
3. **有展示 0 点击** → 只改 title / meta，不动正文。
4. **同族 ≥30% 页面 8 周 0 展示** → 整族停线，回滚剩余批次，复盘「变量错」还是「意图错」。
5. 删除前必须先建 301，且目标页承接被删页的独有事实；**禁止无 301 直接删**。
6. 每页一行记账：`08-execution/pseo/{family}-audit-{date}.json`，`status ∈ keep | rewrite | merge | delete`。

## 自检清单

- [ ] 该意图 ≥30 个变量组合，且每页有 `anchor_fact`（无则不建族）
- [ ] head 词在 §4 词簇表里没有别的 owner，新页只做「head + 限定词」
- [ ] 数据 JSON：`title` 47–60、`meta` 140–160、`faq` ≥3、`sections` ≥5 且含表
- [ ] `--dry` 与 `--audit` 通过（词数 ≥900、独有 ≥300、12-gram ≤2、入链 ≥2）
- [ ] `node validate.js` 与 `node scripts/check-facts.js` 均 exit 0
- [ ] `build-sitemap.js` + 镜像 + `llms-full` 已重跑，新 URL 已进 `MIRRORS` / `PAGES`
- [ ] 上线 72h 内 IndexNow 200/202 已记录，GSC 已抽查 3 页
- [ ] 4 周后有收录率与展示数据，0 展示页已按 §7 裁定并落账

<!-- 提案：programmatic-seo · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：scaled_content_abuse, programmatic_index_bloat -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **anchor_text_descriptive_for_internal_links**：锚文本用「30 kW vs 60 kW cost」这类具体短语，不要用「点击这里/了解更多」；同一目标页的不同内链使用**不同但相关**的锚文本（自然分布）；不要批量给外链加 nofollow
- **genai_features_use_query_fanout**：① 内容按「一个主题回答一组相关子问题」组织（对齐 fan-out），而不是堆关键词；② 不为新标记改造站点（没必要）；③ 对第三方 GEO 服务用评估 SEO 建议的同一标准审查；④ 把「独特数据/
- **doorway_abuse**：pSEO 规则加一条：页面必须是最终答案页，禁止”先落地再跳转“的两段式设计
- 其余：**scaled_content_abuse** / **ai_cites_common_power_classes** / **narrow_page_wins_specific_query** / **keyword_worksheet_mapping** / **long_tail_precondition** / **programmatic_index_bloat**
