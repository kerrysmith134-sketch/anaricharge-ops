#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fp_events.py — 第一方漏斗事件（D1 site_events）查询

为什么需要（2026-11-26）：
同意门禁默认 denied 时 GTM 不加载，GA4 从 11-12 起全站静默。`track.js` 把
page_view / form_start / submit_attempt / submit_failure / generate_lead /
turnstile_block / fallback_sent 直接发到 Worker `/pv`，写 D1 `site_events`。

2026-12-03 起带两个维度：
- `is_bot`：按 User-Agent 粗分类（0=人 / 1=bot / NULL=分类上线前的旧行）
- `form_name`：区分询盘表单与其它表单（避免 form_start 口径混淆）

用法：
  python3 scripts/metrics/fp_events.py summary [--days 7] [--all]
  python3 scripts/metrics/fp_events.py daily   [--days 14]
  python3 scripts/metrics/fp_events.py pages   [--days 7] [--include-bots]
  python3 scripts/metrics/fp_events.py forms   [--days 7]
"""
import argparse
import os
import sys

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))
import d1_query  # noqa: E402


def q(sql):
    return d1_query.query(sql) or []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["summary", "daily", "pages", "forms"])
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--include-bots", action="store_true")
    ap.add_argument("--all", action="store_true", help="不按 is_bot 拆分，给总数")
    a = ap.parse_args()
    days = max(1, min(90, a.days))
    since = "datetime('now','-%d days')" % days

    if a.cmd == "summary":
        if a.all:
            rows = q("SELECT name, COUNT(*) n FROM site_events"
                     " WHERE created_at >= %s GROUP BY name ORDER BY n DESC" % since)
            print("site_events · 近 %d 天（含旧行/含 bot）" % days)
            for r in rows:
                print("  %-18s %s" % (r["name"], r["n"]))
            return 0
        rows = q("SELECT name,"
                 " SUM(CASE WHEN is_bot=0 THEN 1 ELSE 0 END) AS human,"
                 " SUM(CASE WHEN is_bot=1 THEN 1 ELSE 0 END) AS bot,"
                 " SUM(CASE WHEN is_bot IS NULL THEN 1 ELSE 0 END) AS unknown"
                 " FROM site_events WHERE created_at >= %s GROUP BY name ORDER BY human DESC" % since)
        print("site_events · 近 %d 天（人 / bot / 未分类）" % days)
        if not rows:
            print("  （0 条 —— 检查 Worker /pv 与 track.js 是否是当前哈希）")
            return 0
        for r in rows:
            print("  %-18s 人 %-5s bot %-5s 未分类 %s" % (
                r["name"], r["human"] or 0, r["bot"] or 0, r["unknown"] or 0))
        return 0

    if a.cmd == "daily":
        rows = q("SELECT substr(created_at,1,10) AS d, name,"
                 " SUM(CASE WHEN is_bot=0 THEN 1 ELSE 0 END) AS human,"
                 " SUM(CASE WHEN is_bot=1 THEN 1 ELSE 0 END) AS bot"
                 " FROM site_events WHERE created_at >= %s"
                 " GROUP BY d, name ORDER BY d" % since)
        for r in rows:
            print("%s  %-16s 人 %-4s bot %s" % (r["d"], r["name"], r["human"] or 0, r["bot"] or 0))
        return 0

    if a.cmd == "forms":
        rows = q("SELECT COALESCE(NULLIF(form_name,''),'(未标注)') AS f, name, COUNT(*) n"
                 " FROM site_events WHERE name IN ('form_start','submit_attempt','submit_failure')"
                 " AND created_at >= %s GROUP BY f, name ORDER BY n DESC" % since)
        print("表单事件来源 · 近 %d 天" % days)
        for r in rows:
            print("  %-14s %-16s %s" % (r["f"], r["name"], r["n"]))
        return 0

    cond = "" if a.include_bots else " AND COALESCE(is_bot,0)=0"
    rows = q("SELECT path, COUNT(*) AS n FROM site_events"
             " WHERE name='page_view' AND created_at >= %s%s"
             " GROUP BY path ORDER BY n DESC LIMIT 20" % (since, cond))
    print("page_view · 近 %d 天 · top 路径%s" % (days, "" if a.include_bots else "（仅人）"))
    for r in rows:
        print("  %-50s %s" % (r["path"], r["n"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
