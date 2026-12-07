#!/usr/bin/env python3
"""ai_crawler_line.py — 每日简报用的一行「AI/搜索爬虫可见度」

数据源：D1 site_events（worker 2026-12-06 起把 UA 分类名写进 detail={"bot": name}）。
输出示例：
  AI 爬虫（昨日 12-06）：GPTBot×4 / PerplexityBot×1；抓取页 top3：/data/×2, /blog/x×1
无数据时明确写「无 AI 爬虫来访（分类 2026-12-06 上线，历史行无法回溯）」。
"""
import datetime as dt
import json
import os
import subprocess
import sys
from collections import Counter

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
AI = {"GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Anthropic-AI", "Claude-Web", "PerplexityBot", "CCBot"}
SEARCH = {"Googlebot", "Bingbot", "Applebot", "YandexBot", "Baiduspider"}


def q(sql):
    r = subprocess.run([sys.executable, os.path.join(WS, "scripts/metrics/d1_query.py"), "sql", sql],
                       capture_output=True, text=True, timeout=120)
    return [json.loads(l) for l in (r.stdout or "").splitlines() if l.strip().startswith("{")]


def main():
    day = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    rows = q(f"SELECT detail, path, COUNT(*) c FROM site_events WHERE is_bot=1 AND created_at LIKE '{day}%' GROUP BY detail, path")
    bots, pages = Counter(), Counter()
    for r in rows:
        nm = "(未分类)"
        try:
            nm = (json.loads(r.get("detail") or "{}") or {}).get("bot") or "(未分类)"
        except Exception:
            pass
        bots[nm] += int(r.get("c") or 0)
        pages[r.get("path") or "/"] += int(r.get("c") or 0)
    ai = {k: v for k, v in bots.items() if k in AI}
    srch = {k: v for k, v in bots.items() if k in SEARCH}
    parts = []
    if ai:
        parts.append(" / ".join(f"{k}×{v}" for k, v in sorted(ai.items(), key=lambda x: -x[1])))
    if srch:
        parts.append(" 搜索爬虫 " + " / ".join(f"{k}×{v}" for k, v in sorted(srch.items(), key=lambda x: -x[1])))
    top = ", ".join(f"{p}×{c}" for p, c in pages.most_common(3)) or "—"
    if parts:
        print(f"AI 爬虫（{day}）：" + "；".join(parts) + f"；抓取页 top3：{top}")
    elif rows:
        print(f"AI 爬虫（{day}）：无 AI/搜索引擎命中；其他爬虫 {sum(bots.values())} 次（{dict(bots.most_common(3))}）")
    else:
        print(f"AI 爬虫（{day}）：无爬虫来访（分类 2026-12-06 上线，历史行无法回溯）")


if __name__ == "__main__":
    main()
