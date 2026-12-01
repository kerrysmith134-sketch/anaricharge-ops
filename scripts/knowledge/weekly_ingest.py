#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""weekly_ingest.py — 13 个高频源的每周轻量摄取（只收集，不蒸馏）

## 为什么轻量
月度循环做"读透一域"，但高频源每周都有更新。全部深读会淹没产能。
所以每周只做一件事：**把新标题+链接+摘要收进 inbox，按 URL 去重**。
真正的蒸馏留到月度循环，或当某条直接命中我们当前问题（如 Google 抓取规则变更）时才即时读。

用法：
  python3 scripts/knowledge/weekly_ingest.py            # 抓一次，写 knowledge/inbox/<YYYY-Www>.json
  python3 scripts/knowledge/weekly_ingest.py --top 5    # 每源最多收 5 条
  python3 scripts/knowledge/weekly_ingest.py --report   # 只看本周 inbox 里有什么
"""
import argparse, datetime as dt, json, os, re, subprocess, sys, html

WS = "/Users/kerrychu/anari-charge-website"
KB = os.path.join(WS, "knowledge")
HF = os.path.join(KB, "high_frequency.json")
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131.0 Safari/537.36"


def week_id(d=None):
    d = d or dt.date.today()
    y, w, _ = d.isocalendar()
    return f"{y}-W{w:02d}"


def sh(args, timeout=60):
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout).stdout
    except Exception:
        return ""


def parse_items(xml, limit):
    items = []
    for m in re.finditer(r"<item[\s\S]*?</item>", xml):
        b = m.group(0)
        t = re.search(r"<title>(?:<!\[CDATA\[)?([\s\S]*?)(?:\]\]>)?</title>", b)
        l = re.search(r"<link>([\s\S]*?)</link>", b) or re.search(r'href="([^"]+)"', b)
        d = re.search(r"<pubDate>([\s\S]*?)</pubDate>", b)
        s = re.search(r"<description>(?:<!\[CDATA\[)?([\s\S]*?)(?:\]\]>)?</description>", b)
        if not (t and l):
            continue
        clean = lambda x: html.unescape(re.sub(r"<[^>]+>", " ", x or "")).strip()
        items.append({"title": clean(t.group(1))[:160], "url": l.group(1).strip()[:300],
                      "published": clean(d.group(1))[:40] if d else "",
                      "summary": clean(s.group(1))[:400] if s else ""})
        if len(items) >= limit:
            break
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--report", action="store_true")
    a = ap.parse_args()

    wid = week_id()
    path = os.path.join(KB, "inbox", f"{wid}.json")
    if a.report:
        if not os.path.exists(path):
            print("  本周 inbox 为空"); return 0
        d = json.load(open(path, encoding="utf-8"))
        print(f"  {wid} · {d.get('count')} 条新内容")
        for it in d.get("items", [])[:15]:
            print(f"   [{it['source']}] {it['title'][:78]}")
        return 0

    hf = json.load(open(HF, encoding="utf-8"))
    old = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {"items": []}
    seen = {i["url"] for i in old.get("items", [])}
    new_items, stats = [], []
    for f in hf["feeds"]:
        xml = sh(["curl", "-sL", "-m", "25", "-A", UA, f["feed"]])
        items = parse_items(xml, a.top)
        got = 0
        for it in items:
            if it["url"] in seen:
                continue
            it.update({"source": f["name"], "domain": f["domain"], "tier": f["tier"]})
            new_items.append(it); seen.add(it["url"]); got += 1
        stats.append((f["name"], len(items), got))
        print(f"  {f['name'][:36]:38s} 抓到 {len(items):2d} · 新增 {got:2d}")
    merged = old.get("items", []) + new_items
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({"week": wid, "count": len(merged), "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
               "items": merged}, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"\n  ✅ 本周新增 {len(new_items)} 条 · inbox {os.path.relpath(path, WS)}（累计 {len(merged)} 条）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
