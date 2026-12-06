---
name: email-enrichment
description: "查找外联目标（媒体编辑、投稿箱、记者、合作方）的可达邮箱与投稿入口，**优先用公开资料，找不到才调付费 API**。用于营销外联（PR/媒体/投稿/合作）建名单。触发词: 找邮箱, 补邮箱, 邮箱挖掘, email enrichment, 投稿入口, 记者邮箱, 编辑邮箱, contact page, submit a story, Apollo, Hunter, Snovio, 外联名单。"
---

# Email Enrichment — 先公开，后付费

## 为什么这个 skill 存在
外联的瓶颈不是发送工具，是**名单质量**。而公开资料能拿到的比例比想象中高——投稿页、编辑部页、
新闻稿页、`mailto:` 链接、公司 `contact-us` 表单，往往直接给出正确邮箱。
付费 API（Apollo / Hunter / Snovio）按次计费，**必须省着用**：只在公开渠道确认无果时才调用，且每次调用前先查缓存。

## 铁律（不做就是浪费钱 / 伤域名）
1. **公开优先**：任何目标先跑公开抓取（第 1 层），拿到就不再花钱。
2. **一次只查一个目标**：禁止批量刷 API。
3. **先查缓存**：`08-execution/marketing-outbound/enrichment-cache.json`，命中即复用。
4. **不做邮箱猜测**（`first.last@domain` 之类的暴力拼）——猜错就直接产生退信，退信率 >2% 会烧发件域名。
5. **不做 SMTP 探测**（会触发对方风控）。
6. **结果要标来源与置信度**：`public_contact_page` > `public_mailto` > `pubic_submit_form` > `apollo` > `hunter` > `snovio`。
7. **只用于营销外联**（媒体/PR/投稿/合作）。SDR 销售线索的邮箱由销售侧工具链负责，不要混。

## 执行流程

### 第 1 层：公开抓取（免费，先做满）
```bash
python3 scripts/outbound/email_enrichment.py public <domain>
```
会依次尝试这些路径并抽取 `mailto:` 与可见邮箱：
`/ /contact /contact-us /about /about-us /team /our-team /press /media /newsroom
 /advertise /advertising /submit /contribute /write-for-us /partners /careers`

抽取规则：
- 只取**同域名**邮箱
- 优先级：`editorial@` `editor@` `news@` `tips@` `tip@` `press@` `media@` `advertise@` `submit@` `partners@` `info@` `hello@` `contact@`
- 排除：`noreply@` `no-reply@` `donotreply@` `unsubscribe@` `abuse@` `privacy@` `jobs@` `support@`（除非别无他选）
- 记录**发现位置**（哪个页面、是 mailto 还是正文文本）

### 第 2 层：搜索引擎补（免费）
用 `web_search` 查：`site:<domain> ("editor" OR "editorial" OR "submit a story" OR "write for us") email`
或直接搜记者/编辑姓名 + 域名。**只取搜索摘要里明确出现的邮箱**，不要推断。

### 第 3 层：付费 API（省着用，按此顺序）
1. **Hunter** — `GET https://api.hunter.io/v2/domain-search?domain=X&api_key=...`
   返回该域名公开收录的邮箱 + 置信度。**一个域名一次调用**。
2. **Apollo** — `POST https://api.apollo.io/v1/mixed_people/search`
   按公司域名 + 职位关键词（editor / journalist / partnerships）找具体人；邮箱需再 `people/match`。
3. **Snovio** — 按域名搜 domain-emails 或按人搜。
每次调用前：① 查缓存；② 确认前两层已失败；③ 记录消耗（写入台账 `credits_used`）。

### 第 4 层：拿不到就走人工表单
投稿表单是**正当入口**，不是退路。若某家只有表单：
- 记录表单 URL、必填字段、是否允许正文带链接
- 进「人工提交清单」由人提交（R4 定时档产出）

## 输出格式（写回台账）
```json
{
  "name": "Electrek",
  "domain": "electrek.co",
  "email": "tip@electrek.co",
  "source": "public_submit_form",
  "confidence": "high",
  "submit_url": "https://electrek.co/submit-a-story/",
  "credits_used": 0,
  "checked_at": "2026-11-07"
}
```

## 第 0 步：先查额度，再决定要不要付费（2026-11-07 血的教训）

**动手前必须先跑余额检查**，否则会白花请求：

```bash
python3 -c "import sys;sys.path.insert(0,'scripts/outbound');import email_enrichment as e,json;print(json.dumps(e.provider_budget(),ensure_ascii=False,indent=1))"
```

2026-11-07 实测三家全部无可用额度：

| 供应商 | 状态 | 说明 |
|---|---|---|
| Hunter | **0 / 50 剩余** | Free 计划，50 次已用完，**2026-11-30 重置** |
| Snovio | **余额 0.00** | `balance: "0.00"` |
| Apollo | **不可用** | `api_key` 对 `mixed_people/search` 无 scope（403）；`masterkey` 报 `insufficient credits`（422） |

→ 所以当务之急不是「怎么调 API」，而是**先把公开层和浏览器层用尽**：
官网抓不到时，用**真实浏览器**打开联系/投稿页再抽邮箱（能过 Cloudflare 与 JS 渲染，免费）。
脚本已支持 `provider_budget()`；没额度时 `paid_lookup()` 直接返回原因、不发请求。

## 凭证
`.secrets/enrichment.json`：`{"hunter":"…","apollo":"…","snovio":"…"}`（600 权限，不进 git）。
没有 key 时脚本自动只用公开层，付费层跳过并提示。

## 验收
- 台账里每个目标都有 `source` 与 `confidence`，没有一项是猜的
- `credits_used` 合计控制在预算内（默认上限 50 次/月，脚本可配）
- 退信率保持在 2% 以下

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **bounce_rate_redline_3pct**：① 报退信率时注明「累计历史」；② 发新一批前先跑 bounce_sweep 看是否有status=-1 残留；③ 新名单用验证服务或 SMTP 探活，不要等退信后才知道
- **hygiene_checks_not_deliverability**：① 发信前用第三方验证服务（或 SMTP RCPT 探活）过名单；② DNS MX 检查只能筛掉「域名不存在」一类，不能替代账户级验证；③ 对已退信地址立即写 suppression
- **permission_three_tests**：未来任何外联/培育邮件发送前过三问；任一项否即不发（比现在的“先发再筛”更省声誉）

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/link-building.md`
