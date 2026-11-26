#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fp_events.py — 第一方漏斗事件（D1 site_events）查询

为什么需要（2026-11-26）：
2026-11-11 的分析同意门禁默认 denied → GTM 不加载 → GA4 从 11-12 起全站静默，
而 GSC 同期仍有点击。`track.js` 现在把 page_view / form_start / submit_attempt /
submit_failure / turnstile_block / fallback_sent 直接发到 Worker `/pv`，写 D1
`site_events`（聚合、无 cookie、无标识符）。这是唯一不受 CMP/GTM/广告拦截影响的漏斗。

用法：
  python3 scripts/metrics/fp_events.py summary [--days 7]
  python3 scripts/metrics/fp_events.py daily   [--days 14]
  python3 scripts/metrics/fp_events.py pages   [--days 7]
"""
import argparse
import sys
import os

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
import d1_query  # noqa: E402


def q(sql):
    return d1_query.query(sql) or []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["summary", "daily", "pages"])
    ap.add_argument("--days", type=int, default=7)
    a = ap.parse_args()
    days = max(1, min(90, a.days))

    if a.cmd == "summary":
        rows = q("SELECT name, COUNT(*) AS n FROM site_events"
                 " WHERE created_at >= datetime('now','-%d days') GROUP BY name ORDER BY n DESC" % days)
        print("site_events · 近 %d 天" % days)
        if not rows:
            print("  （0 条 —— 检查 Worker /pv 是否已部署、track.js 是否是新哈希）")
            return 0
        for r in rows:
            print("  %-18s %s" % (r["name"], r["n"]))
        total = sum(r["n"] for r in rows)
        print("  合计 %d" % total)
        return 0

    if a.cmd == "daily":
        rows = q("SELECT substr(created_at,1,10) AS d, name, COUNT(*) AS n FROM site_events"
                 " WHERE created_at >= datetime('now','-%d days')"
                 " GROUP BY d, name ORDER BY d" % days)
        for r in rows:
            print("%s  %-18s %s" % (r["d"], r["name"], r["n"]))
        return 0

    rows = q("SELECT path, COUNT(*) AS n FROM site_events"
             " WHERE name='page_view' AND created_at >= datetime('now','-%d days')"
             " GROUP BY path ORDER BY n DESC LIMIT 20" % days)
    print("page_view · 近 %d 天 · top 路径" % days)
    for r in rows:
        print("  %-50s %s" % (r["path"], r["n"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
