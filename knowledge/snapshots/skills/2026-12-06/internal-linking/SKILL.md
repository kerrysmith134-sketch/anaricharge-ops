---
name: internal-linking
description: "站内内链网络建设与孤儿页治理：爬站内链接图、找孤儿页/浅页/锚文本过载，结合 GSC 位次 11–30 的页做内链加权，让该排上去的页排上去。触发词: 内链, internal linking, 孤儿页, orphan page, 锚文本, anchor text, 链接图, 页面深度, 内链优化, crawl depth, 词簇互链。"
---

# 内链网络 — 用已有页面互相加权

## 为什么这件事优先级高
新页不受信任时，**内链是最便宜、最快、唯一完全可控的排名杠杆**。
外链要谈、要等、要花钱；内链改 20 个链接今晚就能上线。
而且——孤儿页（没有任何入链的页）Google 几乎不会给权重，等于白写。

## 铁律
1. **先算再改**：没有链接图就别动任何链接（凭印象改 = 制造新的孤儿页）。
2. **一页至少 2 条入链**：新页上线时必须同时有 ≥2 个站内页链过去，否则不允许上线。
3. **锚文本要描述性且多样**：同一目标页不要永远用同一个锚文本（过载会被当成操纵）。
4. **不要为了内链而内链**：链接必须对读者有用（同一话题、下一步、相关案例）。
5. **不改文案事实**：只动链接与锚文本，不动数字。

## 第 1 步：构建站内链接图

```bash
cd /Users/kerrychu/anari-charge-website
python3 - <<'PY'
import re,os,json,collections
SITE="06-site/anari-new-site/site"
pages={}
for root,_,files in os.walk(SITE):
    for f in files:
        if not f.endswith(".html"): continue
        p=os.path.join(root,f)
        rel="/"+os.path.relpath(p,SITE).replace("index.html","")
        rel=rel.replace("\\","/")
        html=open(p,encoding="utf-8",errors="replace").read()
        links=[]
        for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>([\s\S]{0,200}?)</a>',html):
            href,anchor=m.group(1),re.sub(r"<[^>]+>","",m.group(2)).strip()
            if href.startswith(("http://","https://","mailto:","#","tel:")): continue
            links.append({"to":href,"anchor":anchor[:80]})
        pages[rel]={"links":links}
inbound=collections.Counter()
for src,data in pages.items():
    for l in data["links"]: inbound[l["to"]]+=1
orphans=[p for p in pages if inbound[p]==0 and p!="/"]
thin=[p for p in pages if inbound[p]==1]
print(f"页面 {len(pages)} | 孤儿 {len(orphans)} | 仅 1 入链 {len(thin)}")
print("孤儿页:", orphans[:30])
json.dump({"pages":list(pages),"inbound":dict(inbound),"orphans":orphans,"thin":thin},
          open("/tmp/linkgraph.json","w"),ensure_ascii=False,indent=1)
PY
```

## 第 2 步：找「推一把就能上去」的目标

用 GSC 找位次 11–30 的页——它们已经有排名基础，内链加权最容易跨过临界点。

```bash
python3 - <<'PY'
import json,glob
f=sorted(glob.glob("08-execution/gsc-*.json"))[-1]
d=json.load(open(f))
cand=[p for p in d.get("pages") or []
      if 11 <= (p.get("position") or 99) <= 30 and (p.get("impressions") or 0) >= 20]
cand.sort(key=lambda p:-(p.get("impressions") or 0))
for p in cand[:15]:
    print(f'{p["position"]:5.1f}  imp {p["impressions"]:4d}  {p["page"]}')
PY
```

## 第 3 步：三条内链策略（按优先级）

| 策略 | 做法 | 什么时候用 |
|---|---|---|
| **词簇互链** | 同一主题的页互链成簇：支柱页 ↔ 长尾页 | 有明确主题簇（案例、国别、功率段） |
| **上下游链** | 概览页 → 细节页；细节页 → 概览页 | 有层级结构（产品 → 规格 → 案例） |
| **上下文链** | 正文中自然出现的机会（"在约旦的 160 kW 站点里我们遇到…"） | 最容易通过编辑审阅且对读者有用 |

**每个目标页的改法必须写成三元组**：`源页 → 目标页 | 建议锚文本 | 插入位置（段落/列表项）`。

## 第 4 步：落地与验证

1. 只改 HTML 的 `<a>` 部分，分支 `seo/internal-links-<日期>`
2. 跑门禁（死链会被 `validate.js` 拦住）：
   ```bash
   cd 06-site/anari-new-site && node validate.js && node scripts/check-facts.js
   ```
3. push 后用 Gatekeeper 自动合并
4. 重跑第 1 步脚本，确认孤儿页数下降、无新增孤儿

## 度量
| 指标 | 期望变化 |
|---|---|
| 孤儿页数 | 降到 0 |
| 仅 1 入链页数 | 逐月下降 |
| 目标页平均入链数 | ≥3 |
| 目标页 GSC 位次（4 周后） | 上升（这是真正的验收） |

> **不要用「改了多少条链接」当成果**。成果是位次和点击。

## 自检清单
- [ ] 跑过链接图脚本，孤儿页清单已导出
- [ ] 每个改动都有「源页 → 目标页 + 锚文本 + 位置」三元组
- [ ] 没有同一锚文本反复指向同一页（过载）
- [ ] `node validate.js` 通过（死链 0）
- [ ] `node scripts/check-facts.js` 通过
- [ ] 改动后重跑链接图，孤儿页数未增加
- [ ] 记录了 4 周后的位次验收口径

<!-- 提案：internal-linking · 2026-12-01 · 由 knowledge/propose.py 生成 -->
<!-- 依据卡片：crawlable_anchors -->

## 2026-12 知识更新（索引，全文见 knowledge/cards/2026-12.json）

- **anchor_text_descriptive_for_internal_links**：锚文本用「30 kW vs 60 kW cost」这类具体短语，不要用「点击这里/了解更多」；同一目标页的不同内链使用**不同但相关**的锚文本（自然分布）；不要批量给外链加 nofollow
- **link_spam_boundaries**：① 外链：只做真实价值内容/资源型获取，**不买链接、不互链农场、不用自动建链服务**；② 任何付费或赞助性质的链接一律加 `rel=sponsored`；③ 投稿/合作换链要能说清「内容价值」而非「
- **links_must_be_a_href**：内链必须写成 `<a href>`；不要用 div+onclick；图片链接必须带描述性 alt；无文字锚文本时补 title（仅作兜底）
- 其余：**rel_values_sponsored_ugc_nofollow** / **anchor_text_precision** / **crawlable_anchors** / **link_spam_definition** / **nofollow_usage** / **site_reputation_abuse** / **wiki_link_editorial_rules** / **brand_query_contamination** / **digital_pr_not_link_building** / **link_relevance_over_volume**

## 方法论索引（2026-12）
- **方法论全文**：`knowledge/methods/technical-seo-audit.md`
