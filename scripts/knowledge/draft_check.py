#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""draft_check.py — 应用改写草案前的门禁（title/meta/h1/og 长度、查重、与队列不重叠）

## 为什么（2026-12-06 两次踩坑）
1) 第二批草案首版 meta 只有 123–139 字符（站点要求 140–160）→ 差点带错值执行
2) 队列/第二批页面的 h1 与 title 重合度低（11%/12%/33%）→ 改了 title，Google 可能仍展示 h1

本脚本把这两类检查固化成一道**应用前门禁**：读草案 md，逐页校验。

## 草案格式（`knowledge/experiments/*-drafts.md`）
```
## 1. `/blog/xxx`
- **新 title**：`...`
- **新 h1**：`...`
- **新 og:title**：...
- **新 meta**（144 字符）：`...`
```

用法：python3 scripts/knowledge/draft_check.py --file knowledge/experiments/2026-12-batch2-drafts.md
退出码：0 通过 / 1 有问题
"""
import argparse, json, os, re, sys

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site/site")
TITLE_MIN, TITLE_MAX = 30, 60
META_MIN, META_MAX = 140, 160


def all_titles():
    out = {}
    for root, _, files in os.walk(SITE):
        for f in files:
            if not f.endswith(".html"):
                continue
            p = os.path.join(root, f)
            t = open(p, encoding="utf-8", errors="ignore").read(5000)
            m = re.search(r"<title>(.*?)</title>", t, re.S)
            if m:
                out[re.sub(r"<[^>]+>", "", m.group(1)).strip()] = p
    return out


def cohort_pages():
    d = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    s = set(d["primary_group"]["pages"])
    s |= set(d.get("brand_group", {}).get("pages", []))
    return s


def parse(path):
    t = open(path, encoding="utf-8").read()
    items, cur = [], None
    for ln in t.split("\n"):
        m = re.match(r"^## \d+\.\s+`([^`]+)`", ln)
        if m:
            cur = {"page": m.group(1), "title": "", "h1": "", "meta": "", "og": ""}
            items.append(cur)
            continue
        if cur is None:
            continue
        for key, pat in (("title", r"\*\*新 title\*\*[：:]\s*`([^`]+)`"),
                         ("h1", r"\*\*新 h1\*\*[：:]\s*`([^`]+)`"),
                         ("meta", r"\*\*新 meta\*\*[^`]*`([^`]+)`"),
                         ("og", r"\*\*新 og:title\*\*[：:]\s*`([^`]+)`")):
            mm = re.search(pat, ln)
            if mm:
                cur[key] = mm.group(1)
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", required=True)
    a = ap.parse_args()
    items = parse(os.path.join(WS, a.file) if not os.path.isabs(a.file) else a.file)
    if not items:
        print("  ❌ 没解析到条目（检查草案格式）"); return 1
    titles = all_titles()
    cohort = cohort_pages()
    bad = 0
    for it in items:
        probs = []
        p = it["page"]
        if len(it["title"]) and not (TITLE_MIN <= len(it["title"]) <= TITLE_MAX):
            probs.append(f"title {len(it['title'])} 字符（要求 {TITLE_MIN}–{TITLE_MAX}）")
        if len(it["meta"]) and not (META_MIN <= len(it["meta"]) <= META_MAX):
            probs.append(f"meta {len(it['meta'])} 字符（要求 {META_MIN}–{META_MAX}）")
        if it["title"] and it["title"] in titles:
            probs.append(f"title 与现有页面重复：{os.path.relpath(titles[it['title']], SITE)}")
        if p in cohort:
            probs.append("该页在 12-13 观察窗队列里（不该在第二批）")
        # h1 与 title 重合度（关键词口径）
        stop = set("a an the for and or of to in on with your our is are be at by from how what why 2026".split())
        tok = lambda s: {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in stop and len(w) > 2}
        if it["h1"] and it["title"]:
            ov = len(tok(it["h1"]) & tok(it["title"])) / max(1, len(tok(it["h1"])))
            if ov < 0.34:
                probs.append(f"新 h1 与 title 重合仅 {ov:.0%} → 建议对齐")
        print(f"  {'✅' if not probs else '⚠️'} {p}")
        for x in probs:
            print(f"      → {x}"); bad += 1
    print(f"\n  草案 {len(items)} 条 · 问题 {bad} 处")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
