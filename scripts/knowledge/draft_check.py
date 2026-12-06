#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""draft_check.py — 应用改写草案前的门禁

## 为什么（2026-12-06 两次踩坑）
1) 第二批草案首版 meta 只有 123–139 字符（站点要求 140–160）
2) 队列页 h1 与 title 重合度低（11%/12%/33%）→ 改了 title，Google 可能仍展示 h1

## 检查项
- title 30–60 字符；meta 140–160 字符
- 新 title 不与现有页面重复
- 草案页不在 12-13 观察窗队列里
- 新 h1 与 title 关键词重合 ≥34%（否则提示对齐）

## 用法
  python3 scripts/knowledge/draft_check.py --file knowledge/experiments/2026-12-batch2-drafts.md
  python3 scripts/knowledge/draft_check.py --selftest     # 内置坏草案，应被拒绝
退出码：0 通过 / 1 有问题
"""
import argparse, os, re, sys, tempfile

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site/site")
TITLE_MIN, TITLE_MAX = 47, 60   # 站点 tests/site.test.js 实际要求 47–60（不是 30–60）
META_MIN, META_MAX = 140, 160
RISKY_PHRASES = ["18 ai agents", "18 ai agent", "30+ countries", "industry-leading", "world's largest"]
STOP = set("a an the for and or of to in on with your our is are be at by from how what why 2026".split())


def tok(s):
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in STOP and len(w) > 2}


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
                out[re.sub(r"<[^>]+>", "", m.group(1)).strip()] = os.path.relpath(p, SITE)
    return out


def cohort_pages():
    import json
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


def check_file(path):
    items = parse(path if os.path.isabs(path) else os.path.join(WS, path))
    if not items:
        print("  ❌ 没解析到条目（检查草案格式）")
        return 1
    titles = all_titles()
    cohort = cohort_pages()
    bad = 0
    for it in items:
        probs = []
        p = it["page"]
        if it["title"] and not (TITLE_MIN <= len(it["title"]) <= TITLE_MAX):
            probs.append(f"title {len(it['title'])} 字符（要求 {TITLE_MIN}–{TITLE_MAX}）")
        if it["meta"] and not (META_MIN <= len(it["meta"]) <= META_MAX):
            probs.append(f"meta {len(it['meta'])} 字符（要求 {META_MIN}–{META_MAX}）")
        low = (it["title"] + " " + it["meta"] + " " + it["h1"] + " " + it["og"]).lower()
        for rp in RISKY_PHRASES:
            if rp in low:
                probs.append(f"含禁忌/被否决说法：`{rp}`")
        if it["title"] and it["title"] in titles:
            probs.append(f"title 与现有页面重复：{titles[it['title']]}")
        if p in cohort:
            probs.append("该页在 12-13 观察窗队列里（不该出现在本批）")
        if it["h1"] and it["title"]:
            ov = len(tok(it["h1"]) & tok(it["title"])) / max(1, len(tok(it["h1"])))
            if ov < 0.34:
                probs.append(f"新 h1 与 title 重合仅 {ov:.0%} → 建议对齐")
        print(f"  {'✅' if not probs else '⚠️'} {p}")
        for x in probs:
            print(f"      → {x}")
            bad += 1
    print(f"\n  草案 {len(items)} 条 · 问题 {bad} 处")
    return 0 if not bad else 1


BAD = """## 1. `/blog/ev-charging-station-maintenance`
- **新 title**：`Short`
- **新 h1**：`Totally Different Words Here`
- **新 meta**（30 字符）：`Too short meta.`
## 2. `/cost/`
- **新 title**：`EV Charging Station Cost 2026: 20–1200 kW Capex Guide`
- **新 h1**：`Cost`
- **新 meta**（150 字符）：`%s`
""" % ("A" * 150)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", default="")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as f:
            f.write(BAD)
            tmp = f.name
        try:
            rc = check_file(tmp)
        finally:
            os.unlink(tmp)
        ok = rc == 1
        print(f"  {'✅' if ok else '❌'} 自测：坏草案应被拒绝（实际 exit={rc}）")
        return 0 if ok else 1
    if not a.file:
        print("  需要 --file 或 --selftest")
        return 2
    return check_file(a.file)


if __name__ == "__main__":
    sys.exit(main())
