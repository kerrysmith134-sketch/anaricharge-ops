#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""title_consistency_check.py — 检查 title / h1 / og:title 是否一致

## 为什么（2026-12-06 新卡 title_link_sources_and_rewrites）
Google 展示的 title link 不一定是 `<title>`：它会参考首个 `<h1>`、og:title、显著文本等，
**可能自行改写**。如果标题实验只改 `<title>` 而 h1 没动，Google 可能仍展示 h1 → 实验等于没做。

## 用法
  python3 scripts/knowledge/title_consistency_check.py --pages /blog/x /cost/ ...
  python3 scripts/knowledge/title_consistency_check.py --cohort      # 12-13 队列 11 页
输出：每页 title / h1 / og:title + 是否「对齐」（h1 与 title 关键词重合度高）与风险标记
退出码：0（信息性）/ 1（--strict 且有页不一致）
"""
import argparse, html, json, os, re, sys

SCRIPT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
from workspace_config import resolve_workspace  # noqa: E402

WS = str(resolve_workspace())
SITE = os.path.join(WS, "06-site/anari-new-site/site")
STOP = set("a an the for and or of to in on with your our is are be at by from how what why 2026".split())


def toks(s):
    return {w for w in re.findall(r"[a-z0-9]+", (s or "").lower()) if w not in STOP and len(w) > 2}


def read_page(page):
    p = os.path.join(SITE, page.strip("/"))
    for cand in (p + ".html", os.path.join(p, "index.html")):
        if os.path.exists(cand):
            return open(cand, encoding="utf-8").read()
    return None


def check(page):
    t = read_page(page)
    if t is None:
        return None
    head = t[:6000]
    title = re.search(r"<title[^>]*>(.*?)</title>", t, re.S)
    h1 = re.search(r"<h1[^>]*>(.*?)</h1>", t, re.S)
    og = re.search(r'<meta property="og:title" content="([^"]*)"', head)
    clean = lambda m: html.unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip() if m else ""
    ti, h, o = clean(title), clean(h1), (og.group(1) if og else "")
    tt, ht = toks(ti), toks(h)
    overlap = len(tt & ht) / max(1, len(ht)) if ht else 0.0
    flags = []
    if not ti:
        flags.append("缺 <title>")
    if not h:
        flags.append("缺 <h1>")
    if h and overlap < 0.34:
        flags.append("h1 与 title 关键词重合低 → Google 可能改用 h1 展示")
    if o and toks(o) != tt:
        flags.append("og:title 与 <title> 不一致")
    return {"page": page, "title": ti, "h1": h, "og": o,
            "overlap": round(overlap, 2), "flags": flags}


def cohort_pages():
    d = json.load(open(os.path.join(WS, "knowledge/cohorts/2026-12.json"), encoding="utf-8"))
    pages = list(d["primary_group"]["pages"])
    try:
        pages += list(d.get("brand_group", {}).get("pages", []))
    except Exception:  # noqa: BLE001
        pass
    return pages


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", nargs="*", default=[])
    ap.add_argument("--cohort", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    if not os.path.isdir(SITE):
        print(f"  ⛔ 站点目录不存在：{SITE}；不能验证标题一致性")
        return 2
    pages = a.pages or (cohort_pages() if a.cohort else [])
    if not pages:
        print("  需要 --pages 或 --cohort"); return 2
    bad = 0
    for p in pages:
        r = check(p)
        if r is None:
            print(f"  ⛔ {p}: 本地无文件")
            bad += 1
            continue
        tag = "✅" if not r["flags"] else "⚠️"
        print(f"  {tag} {p}")
        print(f"      title : {r['title'][:78]}")
        print(f"      h1    : {r['h1'][:78]}  （与 title 重合 {r['overlap']:.0%}）")
        for f in r["flags"]:
            print(f"      → {f}")
        if r["flags"]:
            bad += 1
    print(f"\n  {len(pages)} 页 · 需注意 {bad} 页")
    return 0 if not (a.strict and bad) else 1


if __name__ == "__main__":
    sys.exit(main())
