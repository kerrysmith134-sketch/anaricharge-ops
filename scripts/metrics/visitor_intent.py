#!/usr/bin/env python3
"""visitor_intent.py — 访客意图/爬虫可见度（借 Letter Visitors 思路的第一方版）

Letter Visitors 卖的是"看见谁在访问（人/公司/AI agent）"。我们没有反向 IP 库，
也不做去匿名化（隐私），能诚实做的是：
  1) 人类访客的**页面意图**：哪些路径被真人看、哪些是深层页、有没有接近询盘/工具
  2) **AI/搜索爬虫可见度**：GPTBot / PerplexityBot / ClaudeBot / OAI-SearchBot 等是否来抓、抓了哪些页
  3) 两者对比：AI 抓的页 vs 真人看的页（GEO 观测的补充，不是 KPI）

数据源：D1 site_events（第一方，无 cookie、无 IP 明文）。
用法：python3 scripts/metrics/visitor_intent.py --days 14 [--json out.json]
"""
import argparse
import json
import os
import subprocess
import sys
from collections import Counter, defaultdict
import datetime as dt

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AI_BOTS = {"GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Anthropic-AI", "Claude-Web", "PerplexityBot", "CCBot"}


def d1(sql):
    r = subprocess.run([sys.executable, os.path.join(WS, "scripts/metrics/d1_query.py"), "sql", sql],
                       capture_output=True, text=True, timeout=120)
    rows = []
    for line in (r.stdout or "").splitlines():
        line = line.strip()
        if line.startswith("{"):
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--json", default="")
    a = ap.parse_args()
    since = (dt.date.today() - dt.timedelta(days=a.days)).isoformat()

    humans = d1(f"SELECT path, COUNT(*) c FROM site_events WHERE is_bot=0 AND created_at >= '{since}T00:00:00' GROUP BY path ORDER BY c DESC LIMIT 30")
    bots = d1(f"SELECT detail, path, COUNT(*) c FROM site_events WHERE is_bot=1 AND created_at >= '{since}T00:00:00' GROUP BY detail, path")
    daily = d1(f"SELECT substr(created_at,1,10) d, is_bot, COUNT(*) c FROM site_events WHERE created_at >= '{since}T00:00:00' GROUP BY d, is_bot")

    bot_by_name = Counter()
    bot_pages = defaultdict(Counter)
    for r in bots:
        detail = r.get("detail") or ""
        try:
            nm = (json.loads(detail) or {}).get("bot") or "(unclassified)"
        except Exception:
            nm = "(unclassified)"
        bot_by_name[nm] += int(r.get("c") or 0)
        bot_pages[nm][r.get("path") or "/"] += int(r.get("c") or 0)

    human_total = sum(int(r.get("c") or 0) for r in humans)
    bot_total = sum(bot_by_name.values())
    ai_total = sum(v for k, v in bot_by_name.items() if k in AI_BOTS)
    conv_paths = [r for r in humans if (r.get("path") or "").startswith(("/inquiry", "/tools", "/apps", "/cost"))]

    out = {"window_days": a.days, "since": since,
           "human_page_views": human_total, "bot_page_views": bot_total, "ai_bot_page_views": ai_total,
           "human_top_paths": humans[:15],
           "conversion_proximate_paths": conv_paths[:10],
           "bots": [{"name": k, "hits": v, "top_pages": bot_pages[k].most_common(3)} for k, v in bot_by_name.most_common(12)],
           "daily": daily}

    print(f"访客意图/爬虫可见度（近 {a.days} 天，since {since}）")
    print(f"  人类 page_view: {human_total} · 爬虫: {bot_total} · 其中 AI 引擎爬虫: {ai_total}")
    print("  人类最常看：")
    for r in humans[:8]:
        print(f"    {r.get('c'):>4}  {r.get('path')}")
    print("  接近询盘/工具的真人路径：")
    for r in conv_paths[:6]:
        print(f"    {r.get('c'):>4}  {r.get('path')}")
    print("  爬虫（按 UA 分类）：")
    if bot_by_name:
        for k, v in bot_by_name.most_common(8):
            print(f"    {v:>5}  {k}   top={bot_pages[k].most_common(2)}")
    else:
        print("    （本窗口无已分类爬虫；worker 2026-12-06 才加 bot 分类）")
    if out["bots"]:
        ai = [b for b in out["bots"] if b["name"] in AI_BOTS]
        print("  AI 引擎：", ", ".join(f"{b['name']}×{b['hits']}" for b in ai) if ai else "本窗口未见")

    path = a.json or os.path.join(WS, "08-execution", "dashboard", f"visitor-intent-{dt.date.today().isoformat()}.json")
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("→", path)


if __name__ == "__main__":
    main()
