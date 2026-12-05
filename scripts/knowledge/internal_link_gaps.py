#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""internal_link_gaps.py — 内链缺口与建议来源（不写文件，只出清单）

## 为什么
2026-12-05 结论：标题优化已见底（全站可解页≈20，已用 11）；位次 11–30 的页只能靠**内链**推。
但站内没有「每页入链数」的产物（`audit-inbound-links.js` 只给页面族级别）。

## 做什么
1. 扫 `site/**/*.html`，统计每个站内路径被多少页链接（inbound）
2. 与最新 GSC 文件 join：位次 11–30 且展示 ≥20 的页 = 优先目标
3. 目标页按「入链少 × 展示多」排序
4. 每个目标页给 3 个建议来源页（展示高、且当前没链到它、路径主题相近）

用法：python3 scripts/knowledge/internal_link_gaps.py [--top 12] [--json]
退出码：0
"""
import argparse, glob, json, os, re, sys
from collections import defaultdict

WS = "/Users/kerrychu/anari-charge-website"
SITE = os.path.join(WS, "06-site/anari-new-site/site")


def norm(href):
    if not href or href.startswith(("http", "#", "mailto:", "tel:", "javascript:")):
        return None
    p = href.split("#")[0].split("?")[0]
    if not p.startswith("/"):
        return None
    if p.endswith("/index.html"):
        p = p[: -len("index.html")]
    if p.endswith(".html"):
        p = p[:-5]
    return p if p != "/" else "/"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    files = glob.glob(os.path.join(SITE, "**/*.html"), recursive=True)
    inbound = defaultdict(set)      # target -> {source}
    outlinks = {}
    for f in files:
        rel = "/" + os.path.relpath(f, SITE).replace("\\", "/")
        rel = norm(rel) or "/"
        txt = open(f, encoding="utf-8", errors="ignore").read()
        hrefs = set()
        for m in re.finditer(r'href="([^"]+)"', txt):
            t = norm(m.group(1))
            if t:
                hrefs.add(t)
                inbound[t].add(rel)
        outlinks[rel] = hrefs
    print(f"  扫描 {len(files)} 页 · 站内目标 {len(inbound)} 个")

    fs = [f for f in glob.glob(os.path.join(WS, "08-execution/daily/gsc-*.json"))
          if os.path.basename(f)[4:12].isdigit()]
    latest = max(fs, key=os.path.getmtime) if fs else None
    if not latest:
        print("  ❌ 无 GSC 文件"); return 1
    d = json.load(open(latest, encoding="utf-8"))
    print(f"  GSC：{os.path.basename(latest)} · 窗口 {(d.get('window') or {}).get('start')}~{(d.get('window') or {}).get('end')}")

    all_pages = []
    for r in d.get("pages") or []:
        u = (r.get("page") or "").replace("https://www.anaricharge.com", "")
        all_pages.append({"url": u, "impressions": r.get("impressions") or 0,
                          "clicks": r.get("clicks") or 0})

    targets = []
    for r in d.get("pages") or []:
        u = (r.get("page") or "").replace("https://www.anaricharge.com", "")
        pos, imp = r.get("position") or 99, r.get("impressions") or 0
        if not (11 <= pos <= 30) or imp < 20:
            continue
        if u not in outlinks and u not in inbound:
            continue
        targets.append({"url": u, "position": round(pos, 1), "impressions": imp,
                        "clicks": r.get("clicks") or 0, "inbound": len(inbound.get(u, ()))})
    targets.sort(key=lambda x: (x["inbound"], -x["impressions"]))
    print(f"  位次 11–30 且展示 ≥20 的页：{len(targets)} 个（按入链少→多排序）\n")

    rows = []
    for t in targets[: a.top]:
        # 建议来源：**全站高流量页**（展示≥100 或有点击），未链到目标，同族优先。
        # 修正 2026-12-05：原来只在 targets（位次 11–30）里找来源 —— 那些页本身也需要被加权。
        seg = t["url"].split("/")[1] if len(t["url"].split("/")) > 1 else ""
        cands = [x for x in all_pages
                 if x["url"] != t["url"] and (x["impressions"] >= 100 or x["clicks"] > 0)]
        scored = []
        for c in cands:
            if t["url"] in outlinks.get(c["url"], set()):
                continue
            same = c["url"].split("/")[1] == seg
            scored.append((same, c["clicks"], c["impressions"], c["url"]))
        scored.sort(key=lambda z: (not z[0], -z[1], -z[2]))
        srcs = [(s[3], s[0]) for s in scored[:3]]
        rows.append({**t, "suggested_sources": [s for s, _ in srcs]})
        print(f"  入链 {t['inbound']:>3} · 展示 {t['impressions']:>4} · pos {t['position']:>5} · {t['url'][:52]}")
        for s, same in srcs:
            print(f"        ← 建议从 {s[:60]}{'（同族）' if same else ''}")
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
    print(f"\n  说明：『建议来源』只是候选（展示高 + 未链接到目标 + 同族优先），"
          f"锚文本仍需人工写；内链改动属站点内容，需解冻后走 publish 流程。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
