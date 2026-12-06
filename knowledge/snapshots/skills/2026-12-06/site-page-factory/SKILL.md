---
name: site-page-factory
description: "用一份结构化 JSON 批量生成符合 anaricharge.com 站点契约的静态 HTML 页面，并自动带上 sitemap、.md 镜像、llms 收录与内链：页面工厂 / 建站 / 批量生成 / 静态页 / 模板引擎 / 数据驱动页面 / page factory / 生成器 / 建站流水线。"
---

# 页面工厂：一份 JSON → 500 个静态页

现状（2026-11-07）：站点根 `06-site/anari-new-site/`，纯静态 `site/*.html`，Cloudflare Pages 托管。已有可复制的范例：`scripts/site/build-case-page.py` + `scripts/site/cases-data.json` 生成 9 个案例页，共享片段在 `scripts/site/fragments/{nav,footer}.html`。本 skill 只讲**工程实现**；选题、词簇、变量取舍看 `programmatic-seo`。

三条铁律：生成物必须过 `node validate.js` 与 `node scripts/check-facts.js`；公司口径永远是 **22 国 100+ 客户**，出现「30+ 国」直接 FAIL；生成器与数据放**工作区** `scripts/site/`（不进站仓库），只把 `site/**` 产物提交。

## 1. 四层架构：谁改什么，谁不许改什么

| 层 | 位置 | 只负责 | 禁止 |
|---|---|---|---|
| 数据层 | `scripts/site/{family}-data.json` | 文案、事实、链接、日期 | 写 HTML 骨架、写 schema |
| 模板层 | `scripts/site/build-{family}-page.py` | 结构、转义、JSON-LD、落盘 | 内嵌具体页面的文案 |
| 片段层 | `scripts/site/fragments/{nav,footer}.html` | 全站导航/页脚，逐字复用 | 在生成器里重写导航 |
| 构建层 | 站内 `build-sitemap.js` / `build-markdown-mirrors.js` / `build-llms-full.js` | sitemap、.md 镜像、llms | 手工编辑产物 |

```bash
# 目录布局（工作区 ./ 与站镜像）
/Users/kerrychu/anari-charge-website/
├── scripts/site/build-{family}-page.py      # 模板层（一族一个生成器）
├── scripts/site/{family}-data.json          # 数据层（一族的全部页面）
├── scripts/site/fragments/nav.html          # 片段层（含 <body> 与 header）
├── scripts/site/fragments/footer.html       # 片段层（含 </body>）
└── 06-site/anari-new-site/
    ├── site/{dir}/{slug}.html               # → /{dir}/{slug}
    ├── site/{dir}/index.html                # → /{dir}/
    ├── site/ru/{dir}/…  site/es/{dir}/…     # → /ru/…  /es/…
    ├── site/{dir}/{slug}.md                 # 构建层产物
    └── site/sitemap.xml / sitemap.md / llms*.txt
```

分层判据：**改文案只动 JSON，改布局只动模板，改导航只动片段，改收录只动构建器**。一次 PR 横跨四层，说明设计错了。首个新族（F2 功率段）从 `build-case-page.py` 复制为 `build-pseo-page.py`；第二个族起把 `esc`、`same_source_faq`、`write_if_changed` 提成 `scripts/site/pfkit.py`，别复制三份。

## 2. 数据契约：页面族 JSON

族级 5 个字段 + 页级 21 个字段 = **26 个顶层字段**；`blocks`/`faq`/`internal_links`/`cta`/`stats`/`tldr`/`unique_fact` 共 18 个子字段，合计 **44**。

```json
{
  "schema_version": 1, "family": "cases", "base_path": "/cases", "locale_default": "en",
  "pages": {
    "hot-climate": {
      "slug": "hot-climate", "locale": "en",
      "title": "EV Charging Past 45°C: Hot-Climate DC Deployments | Anari",
      "meta": "How Anari 120-180kW DC chargers hold rated output past 45C in Israel and Saudi Arabia: thermal design, three-gun layouts and multi-standard outputs.",
      "h1": "Hot-climate DC charging that holds rated power past 45°C",
      "lede": "120–180 kW DC fast chargers running public networks in Israel and Saudi Arabia — engineered so the hottest hours of the year are not the slowest.",
      "og_title": "Hot-climate EV charging that holds rated power past 45°C",
      "og_desc": "120–180 kW DC deployments in Israel and Saudi Arabia.",
      "hero_image": "/assets/img/cases/israel-hot-climate.webp",
      "hero_alt": "Anari DC fast charger at a hot-climate site in Israel",
      "stats": [["120–180 kW", "DC output"], ["45°C+", "sustained ambient"]],
      "tldr": {"label": "In brief", "html": "Rated output holds above <strong>45°C</strong>."},
      "blocks": [
        {"kind": "table", "heading": "Deployment configuration", "html": "<table>…</table>"},
        {"kind": "prose", "heading": "Why heat is an engineering problem", "html": "<p>…</p>"},
        {"kind": "list", "heading": "What the Israeli network runs on", "html": "<ul>…</ul>"}
      ],
      "faq": [
        {"q": "Do DC fast chargers derate in extreme heat?", "a": "Conventional units often do. Ours hold rated output above 45°C."},
        {"q": "Which models were deployed in Israel and Saudi Arabia?", "a": "Israel: 120–180 kW multi-standard DC across batches from 2025. Saudi Arabia: 120 kW three-gun units."},
        {"q": "Why does a three-gun configuration matter in a hot climate?", "a": "It serves more vehicles per grid connection, raising revenue per available kilowatt."}
      ],
      "internal_links": [{"href": "/products/fora", "anchor": "Fora 360–960 kW split DC", "why": "机型承接"},
                         {"href": "/inquiry", "anchor": "Plan a similar project", "why": "转化出口"}],
      "schema_type": "CaseStudy",
      "breadcrumb": ["Home", "Cases", "/cases/"],
      "datePublished": "2026-11-07", "dateModified": "2026-11-07",
      "unique_fact": {"id": "case.sa.three_gun", "value": "Saudi Arabia 120 kW three-gun integrated floor-mounted unit", "source": "anariev.com/category/cases"},
      "cta": {"h3": "Building where summer is the stress test?", "p": "Tell us your design ambient and duty cycle.", "href": "/inquiry"}
    }
  }
}
```

| 字段 | 类型 | 必填 | 规则与示例值 |
|---|---|---|---|
| `schema_version` | int | 是 | `1`；契约不兼容变更时 +1 |
| `family` | string | 是 | `cases`；等于目录名，也是 `--family` |
| `base_path` | string | 是 | `"/cases"`；生成器据此拼 canonical |
| `locale_default` | string | 是 | `"en"`；RU/ES 页显式写 `locale` |
| `pages` | object | 是 | `slug → Page`，键必须等于页内 `slug` |
| `slug` | string | 是 | `^[a-z0-9]+(-[a-z0-9]+)*$`，≤60；决定文件名 |
| `locale` | string | 是 | `en`/`ru`/`es`；落到 `lang` 与 `inLanguage` |
| `title` | string | 是 | 门禁 30–60，预检 47–60，按 47–60 写；示例 57 字符 |
| `meta` | string | 是 | 140–160 字符；上面示例正好 148 |
| `h1` | string | 是 | 全站唯一，含变量值，不得与 title 逐字相同 |
| `lede` | string | 是 | 20–45 词；前两句直接回答搜索意图（答案块） |
| `og_title` | string | 否 | 缺省取 `title`；可更短更钩子 |
| `og_desc` | string | 否 | 缺省取 `meta` |
| `hero_image` | string | 否 | `/assets/img/{dir}/{name}.webp`，必须真实存在 |
| `hero_alt` | string | 否 | 描述现场，不堆关键词 |
| `stats` | array | 否 | 2–4 组 `[值, 标签]`；值必须来自事实库 |
| `tldr` | object | 否 | `{label, html}`；AEO 摘要，不与 lede 重复 |
| `blocks` | array | 是 | 3–6 块；`{kind, heading, html}`，kind ∈ prose/list/table/figure |
| `faq` | array | 是 | 3 条 `{q, a}`；q/a 纯文本，禁任何标签 |
| `internal_links` | array | 是 | ≥2 条 `{href, anchor, why}`；站内无扩展名路径 |
| `schema_type` | string | 是 | `CaseStudy`/`Article`；FAQPage 与 BreadcrumbList 由生成器附加 |
| `breadcrumb` | array | 否 | `["Home", "Cases", "/cases/"]`；末项是父级路径 |
| `datePublished` | string | 是 | `YYYY-MM-DD` |
| `dateModified` | string | 是 | `YYYY-MM-DD`；只由生成器 `--bump` 改，手改视为作弊 |
| `unique_fact` | object | 是 | `{id, value, source}`；本页独有，族内不得复用 |
| `cta` | object | 是 | `{h3, p, href}`；href 默认 `/inquiry` |

## 3. 生成器实现要点（Python）

**模板用字符串，不用 Jinja。** 仓库零 Python 依赖，CI 只装 Node；模板 200 行、一眼可审。用 `string.Template`（`$name`）而不是 `str.format`——HTML 里的内联 CSS/JS 的 `{` `}` 不会炸；若用 `%` 映射，模板中所有 `%` 也要转义。跨 3 个族且结构重合 >70% 时再考虑 Jinja，且必须 vendor 版本。

**转义分两个口子。** 文本节点用 `quote=False`，属性/`<title>`/meta 用 `quote=True`；现有 `esc(s, quote=False)` 被直接塞进 `content="{meta}"` 是隐患，新生成器不要照抄。只有 `*_html` 字段（`blocks[].html`、`tldr.html`）允许原样输出，且写入前断言不含 `<script`、不含 `<h1`。

```python
import hashlib, html, json, os, string, tempfile

def esc_text(s):  return html.escape(str(s), quote=False)   # 可见文本
def esc_attr(s):  return html.escape(str(s), quote=True)    # 属性 / title / meta

def same_source_faq(spec):
    """可见 FAQ 与 JSON-LD 的唯一来源：spec['faq']。"""
    assert len(spec["faq"]) == 3, spec["slug"]
    visible = "\n".join(
        f'<details class="faq-item"><summary>{esc_text(x["q"])}</summary><p>{esc_text(x["a"])}</p></details>'
        for x in spec["faq"])
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": x["q"],
         "acceptedAnswer": {"@type": "Answer", "text": x["a"]}} for x in spec["faq"]]}
    return visible, json.dumps(ld, ensure_ascii=False, indent=2)

def write_if_changed(path, text):
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f: old = f.read()
    if old == text: return False
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path))
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f: f.write(text)
    os.replace(tmp, path)
    return True
```

**片段注入。** 读 `fragments/nav.html`（自带 `<body>`、GTM noscript、skip-link）与 `footer.html`（自带 `</body>`），模板里只留 `$nav` 与 `$footer` 两个占位；落盘前断言输出中 `<body` 与 `</body>` 各恰好 1 个、`<h1` 恰好 1 个。不要在生成器里复写导航——导航一改，全站 500 页会漂。

**JSON-LD 与可见文案同源，这是最容易挂的点。** `validate.js` 的 `norm()` 会剥标签、解实体、转小写、非字母数字压成空格，然后逐字比对 `<summary>` 与 `Question.name`。所以：① q 里不能有 `<strong>` 或 `&nbsp;`；② 曲引号与直引号不能一边一个；③ 面包屑 JSON-LD 必须由渲染 `<ol>` 的同一个 `breadcrumb` 数组生成；④ `Article.headline` 用 `h1`、`description` 用 `meta`、`inLanguage` 用 `locale`、`dateModified` 与可见 `Last verified` 同值；⑤ 所有 schema URL 用无扩展名 canonical，绝不带 `.html`（validate 会抓）。Answer 文本 validate 不查，但仍须同源，否则富媒体答案与页面不一致。

**dateModified。** 别用 `datetime.now()`。对页面 spec 做 `sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False))[:12]`，存 `~/.cache/anari-pagefactory/{family}.json`；哈希变了且传了 `--bump`，才写今天；否则保留原值并打印 `STALE`。`build-sitemap.js` 正是从页面 `dateModified` 取 `lastmod`，乱写会污染 sitemap。

## 4. 门禁前自检：先跑生成器，再跑站点门禁

```bash
cd /Users/kerrychu/anari-charge-website
python3 scripts/site/build-case-page.py --spec scripts/site/cases-data.json --all --dry  # 只算不写
cd 06-site/anari-new-site
node scripts/meta-length-scan.js && node validate.js && node scripts/check-facts.js
```

| 检查 | 命令 | 常见 FAIL | 修法 |
|---|---|---|---|
| title 长度 | `meta-length-scan.js` | 46/61（预检 47–60）；29 字符只过 validate | 改 JSON，别在生成器里截断 |
| meta 长度 | 同上 | 139/161；中文标点算 1 字符 | 补一个具体数字或地名 |
| FAQ 不一致 | `validate.js` | summary 里有 `<strong>`；q 大小写/曲引号不同 | q/a 用纯文本，同源渲染 |
| 死链 | `validate.js` | 图片名拼错；`/product/fora` 少 s | `resolves()` 试 target、`.html`、`/index.html` 三者 |
| 多 h1 | `validate.js` | `blocks[].html` 自带 `<h1>`；片段被改 | 生成器剥离 block 内 h1 并断言 |
| canonical/语言 | 生成器 `--audit` | RU 页 canonical 指向 EN；尾斜杠不一致 | 由 `locale + base_path + slug` 计算，不手填 |
| 事实漂移 | `check-facts.js` | 写 30+ countries；把 23 国当已交付；写未入库价格 | 统一 22 国 100+ 客户；新事实先入 `ops/fact-library.json` |
| 索引漏页 | sitemap diff | 新页没进 `MIRRORS`/`PAGES`；未来日期 | 见 §5；`dateModified` 不得晚于今天 |

`validate.js` 的文档说查 canonical，实际只查 JSON-LD 里没有 `.html` 且 `inLanguage` 与 `lang` 一致——**canonical 标签本身要自己查**，这就是 `--audit` 存在的理由。

## 5. 批量与幂等：第二次跑必须零 diff

- 非确定性来源只有五个：时间戳、`uuid`/随机数、未排序的 dict、文件遍历顺序、本地化数字格式。全部消灭：模板里没有 `now()`；JSON 输出 `sort_keys=True`；数字在 JSON 里存字符串；遍历 `sorted(pages)`。
- `write_if_changed` + 原子 `os.replace`：内容没变不落盘、不更新 mtime，`git status --porcelain site/` 应为空；输出 `WROTE n / SKIP m`。
- 只给变更页 bump 日期：跑 `--bump`，哈希未变的页保持原 `dateModified`，sitemap 的 `lastmod` 才诚实。
- 每 PR ≤20 页（500 页 = 25 个 PR）。先 `--all --dry` 看字数/长度，再 `--all` 落盘，再一次跑完构建链。
- 新 URL 要进两个**显式清单**：`scripts/build-markdown-mirrors.js` 的 `MIRRORS`、`scripts/build-llms-full.js` 的 `PAGES`；分片 `site/llms-{seg}.txt` 由 `PAGES` 自动派生（chore 分支合并后），不单独维护。根治办法：在 `chore/` 分支把两份清单改成扫描 `site/**/*.html` + 排除表（`apps/`、`404`），一次改动后新页自动收录。
- CI 里加一步，防止「提交了页面但没提交构建产物」：

```bash
# CI job（Node 20）：页面契约 + 事实 + 产物是否已提交
node validate.js
node scripts/check-facts.js
node build-sitemap.js && node scripts/build-markdown-mirrors.js && node scripts/build-llms-full.js
git diff --exit-code -- site/sitemap.xml site/sitemap.md site/llms-full.txt
```

## 6. 上线流程：分支、Gatekeeper、IndexNow

```bash
cd 06-site/anari-new-site && git switch -c content/cost-pages-20261112
cd ../.. && python3 scripts/site/build-pseo-page.py --spec scripts/site/pseo/cost.json --all
cd 06-site/anari-new-site
node validate.js && node scripts/check-facts.js
node build-sitemap.js && node scripts/build-markdown-mirrors.js && node scripts/build-llms-full.js
git add site && git commit -m "content(cost): 20 power-tier pages from JSON spec"
git push -u origin content/cost-pages-20261112 && gh pr create --fill
```

- 分支前缀决定命运：`content/` 新页、`seo/` 改 title/meta、`chore/` 改生成器/构建器。Gatekeeper 只对 `seo/ content/ chore/ docs/ week` 触发。
- 纯 `site/**` 与 `ops/*.md|json` 变更 → 自动合并；动 `scripts/*`（生成器、构建器、校验器）→ 风险分级拦下，必须 `chore/` 分支人工合一次。生成器放工作区 `scripts/site/`，正是为了让内容 PR 永远只碰 `site/**`。
- Gatekeeper 会 rebase 到 main、重跑构建链并提交生成物、跑 `validate.js` + `check-facts.js`、判定 content-only，然后 squash merge；失败会在 PR 留原因。冲突只要落在 sitemap/llms 等生成物白名单内会自动解决。
- 合并后 24h 内：先 `curl -s -o /dev/null -w "%{http_code}" https://www.anaricharge.com/cost/120-kw-dc-fast-charging-station` 确认 200，再 IndexNow（key `07a4fc3586fd43710c5ea08299d05c43`，key 文件在站点根）：

```bash
KEY=07a4fc3586fd43710c5ea08299d05c43
curl -s -o /dev/null -w "indexnow=%{http_code}\n" \
  "https://api.indexnow.org/indexnow?url=https://www.anaricharge.com/cost/120-kw-dc-fast-charging-station&key=$KEY"
```

200/202 都算成功；4xx 先 `curl -I https://www.anaricharge.com/$KEY.txt` 查 key 是否在线。每批 ≤100 URL/日，500 页分 5 天提交；GSC 每批抽 3 页（`≤5/日`），口径用页面维度。

## 7. 反低质硬门槛（不过就不发，没有 author 豁免）

1. **每页 ≥1 个独有事实**：`unique_fact.value` 必须带 `source` 与 `id`，且该 `id` 在本族其他页不得出现；没有就并进父页。
2. **禁跨页重复 30 字以上句子**：去标签、去空白、转小写后按句切分，长度 ≥30 的句子在族内出现两次即 FAIL；nav/footer/CTA/表格 caption 在豁免表内。
3. **独有词数**：每页 ≥900 词，其中 ≥300 词不出现在本族任何其他页；生成器 `--audit` 输出词数与独有词数。
4. **内链 ≥2**：一条指向族 hub 或上级栏目、一条指向 `/inquiry` 或承接机型页；不得自链，anchor 必须描述目标而不是「点击这里」。
5. **近重复**：族内两页 12-gram 重合 >85%，合并进父页并 301，不留两页互相蚕食。
6. **禁写**：`30+ countries/customers`、竞品品牌、未入事实库的价格/认证/客户名、对目标国的「已交付」暗示。任一命中，整批回滚。

## 8. 目录与命名规范

- URL 一律**无扩展名、无尾斜杠**的叶子页：`site/{dir}/{slug}.html` → `/{dir}/{slug}`；hub 用 `site/{dir}/index.html` → `/{dir}/`。slug 全小写 kebab-case、≤60 字符、即主关键词。
- canonical 永远自指、绝对地址 `https://www.anaricharge.com/{path}`；RU/ES 分别为 `/ru/{path}`、`/es/{path}`，并把 `lang`/`inLanguage` 一起改。三语结构固定 EN `/`、RU `/ru/`、ES `/es/`，缺一语的页面不要伪造 hreflang。
- 图片放 `site/assets/img/{dir}/`，kebab-case，配 640w 变体与 1200×630 OG 卡；`alt` 必填，且只能引用 `ls` 得到的真实文件。
- 生成页首行写 `<!-- generated by scripts/site/build-{family}-page.py; edit {family}-data.json -->`，让后来者知道别手改。
- 片段引用只写 `scripts/site/fragments/nav.html` 与 `footer.html` 两个路径，禁止相对路径 `../../`，避免从不同 cwd 跑出两套导航。

## 自检清单

- [ ] 族级 5 + 页级 21 字段齐全，`unique_fact`、`faq`（3 条）、`internal_links`（≥2）没有缺项
- [ ] `--all --dry` 通过：title 47–60（门禁 30–60）、meta 140–160、每页 3–6 块、FAQ 恰好 3
- [ ] 连跑两次 `--all`，第二次 `WROTE 0`，`git status --porcelain site/` 为空
- [ ] `node validate.js` 与 `node scripts/check-facts.js` 均 exit 0（单 h1、无死链、FAQ 逐字一致、22 国口径）
- [ ] 新 URL 已进 `MIRRORS` 与 `PAGES`，sitemap/.md 镜像/llms 三类产物已重跑并提交
- [ ] 分支前缀为 `content/` 或 `seo/`，PR 只含 `site/**`；动 `scripts/*` 的另开 `chore/`
- [ ] 上线 24h 内 URL 返回 200，IndexNow 记录 200/202，GSC 抽查 3 页
- [ ] `--audit` 报独有词 ≥300、最长重复句 <30 字、内链 ≥2、无近重复 >85%

<!-- 提案：site-page-factory · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：scaled_content_abuse -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **doorway_abuse**：pSEO 规则加一条：页面必须是最终答案页，禁止”先落地再跳转“的两段式设计
- **scaled_content_abuse**：页面工厂上线前必须逐页回答：这页给谁解决什么问题、有什么别处没有的可核对事实；答不出不发
- **js_injected_ui_needs_runtime_check**：线上功能是否生效，三选一验证：①查被引用的 JS/CSS 包内容（curl 该文件 grep）；②浏览器渲染后看 DOM；③做一次真实交互（如提交表单看 D1）。**不要只用静态 HTML grep*
- 其余：**no_false_success_on_form_pages** / **publish_scope_needs_clean_tree** / **title_change_needs_date_bump** / **cta_param_must_match_form_options** / **visual_hierarchy_three_levers**
