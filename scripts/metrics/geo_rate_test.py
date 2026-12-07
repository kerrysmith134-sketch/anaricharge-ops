#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""geo_rate_test.py — 测“被引概率”，而不是单次 0/1。

## 为什么
同一查询在 11-26 被引、11-27/12-02 没被引。单次采样无法区分：
  (a) 真实但低概率的引用（比如 20%），还是
  (b) 一次导航/渲染造成的偶然命中。
GEO 的判据应该是**重复采样下的被引率**，不是某一天的布尔值。

## 用法
  python3 scripts/metrics/geo_rate_test.py --id Q16 --runs 10
  python3 scripts/metrics/geo_rate_test.py --id Q06 --runs 5 --out /tmp/q06.jsonl

输出：每次一行 JSONL + 末尾汇总（被引率、提及率、命中的 URL、对手域名频次）。
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time

WS = "/Users/kerrychu/anari-charge-website"
sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
sys.path.insert(0, os.path.join(WS, "scripts", "browser"))

import geo_ai_layer as g  # noqa: E402
from wb import WB, cleanup_all  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--id", required=True)
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    q = next((x for x in g.load_queries() if x.get("id") == a.id), None)
    if not q:
        print(f"未知查询 {a.id}")
        return 2
    out = a.out or os.path.join(WS, "08-execution", "geo",
                                f"rate-{a.id}-{dt.date.today():%Y%m%d}.jsonl")

    wb = WB(session="geo")
    rows = []
    try:
        for i in range(1, a.runs + 1):
            txt, links = "", []
            for attempt in range(3):
                try:
                    txt, links = g.ask(wb, q["q"])
                    break
                except Exception as e:  # noqa: BLE001
                    print(f"  run {i} attempt {attempt+1} failed: {str(e)[:120]}")
                    time.sleep(5)
            if not links and not txt:
                print(f"  run {i}: skipped (3 failures)")
                continue
            ours = [l for l in links
                    if any(o in (l or "").lower()
                           for o in ("anaricharge", "anari energy", "anariev"))]
            rivals = []
            rival_urls = []
            for l in links:
                d = (l or "").split("/")[2] if "://" in (l or "") else ""
                d = d.replace("www.", "")
                if d and not any(o in d for o in ("anaricharge", "anariev", "perplexity")):
                    rivals.append(d)
                    rival_urls.append(l)
            # 它怎么描述我们（Wellows 的 Tone/Description）：抓含 Anari 的那一句
            m = re.search(r"[^.\n]*\bAnari\b[^.\n]*", txt or "", re.I)
            desc = (m.group(0).strip()[:220] if m else "")
            row = {"id": a.id, "run": i, "checked_at": dt.datetime.now().isoformat(timespec="seconds"),
                   "chars": len(txt or ""), "ours": ours,
                   "mentioned": "anari" in (txt or "").lower(), "rivals": rivals[:8],
                   "rival_urls": list(dict.fromkeys(rival_urls))[:8],
                   "description": desc}
            rows.append(row)
            with open(out, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"  run {i}/{a.runs}: ours={'✅' if ours else '❌'} mentioned={row['mentioned']} chars={row['chars']}")
    finally:
        cleanup_all(verbose=False)

    n = len(rows)
    c = sum(1 for r in rows if r["ours"])
    m = sum(1 for r in rows if r["mentioned"])
    urls = sorted({u for r in rows for u in r["ours"]})
    from collections import Counter
    dom = Counter(d for r in rows for d in r["rivals"])
    print(f"\n=== {a.id} · {n} 次 ===")
    print(f"列入来源 {c}/{n} = {100*c/n:.0f}% · 提及 {m}/{n} = {100*m/n:.0f}%")
    print(f"命中 URL: {urls or '无'}")
    print(f"对手域名 top: {dom.most_common(5)}")
    print(f"明细: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
