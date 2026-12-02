#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ai_referral_kpi.py — AI 来源会话 KPI（round 92 发现后新增的主指标）

## 背景
2026-12-02 发现：GA4 近 28 天 chatgpt.com 带来 6 个会话（google 自然 16），
且唯一一个 6/6 SAL（Novekta）来自 `/about?utm_source=chatgpt.com`。
所以 GEO 的主 KPI 应从"9 查询采样被引次数"改为"AI 来源会话 + 其中的询盘"。

## 做法
按 date × sessionSource 拉 GA4，聚合 AI 类来源（chatgpt/perplexity/gemini/copilot/claude/bing-copilot），
输出每日与合计，并追加到 knowledge/data/ai-referrals-history.jsonl（按日期幂等）。

## 用法
  python3 scripts/knowledge/ai_referral_kpi.py            # 近 28 天
  python3 scripts/knowledge/ai_referral_kpi.py --days 90
"""
import argparse, datetime as dt, importlib.util, json, os, sys

WS = "/Users/kerrychu/anari-charge-website"
HIST = os.path.join(WS, "knowledge/data/ai-referrals-history.jsonl")
AI_KEYS = ("chatgpt", "openai", "perplexity", "gemini", "bard", "copilot", "claude", "you.com", "phind")


def ga4():
    spec = importlib.util.spec_from_file_location("g", os.path.join(WS, "scripts/metrics/ga4_query.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=28)
    a = ap.parse_args()
    g = ga4()
    body = {"dateRanges": [{"startDate": f"{a.days}daysAgo", "endDate": "yesterday"}],
            "dimensions": [{"name": "date"}, {"name": "sessionSource"}],
            "metrics": [{"name": "sessions"}], "limit": 2000}
    d = g.post("runReport", body)
    if "error" in d:
        print("  GA4 查询失败:", d.get("error"), str(d.get("body"))[:200])
        return 1
    rows = d.get("rows") or []
    per_day, totals = {}, {}
    for r in rows:
        day = r["dimensionValues"][0]["value"]      # YYYYMMDD
        src = r["dimensionValues"][1]["value"]
        ses = int(r["metricValues"][0]["value"])
        low = src.lower()
        if any(k in low for k in AI_KEYS):
            per_day[day] = per_day.get(day, 0) + ses
            totals[low] = totals.get(low, 0) + ses
    total = sum(per_day.values())
    print(f"  AI 来源会话（近 {a.days} 天）：合计 **{total}**")
    for src, n in sorted(totals.items(), key=lambda x: -x[1]):
        print(f"   · {src}: {n}")
    if per_day:
        print("  按日：")
        for day in sorted(per_day):
            ds = f"{day[:4]}-{day[4:6]}-{day[6:]}"
            print(f"   {ds}  {per_day[day]}")
    else:
        print("   ⚠️ 窗口内没有 AI 来源会话（可能 UTM 被剥离或确实没有）")

    # 幂等写历史（同一天覆盖）
    hist = []
    if os.path.exists(HIST):
        for line in open(HIST, encoding="utf-8"):
            line = line.strip()
            if line:
                try:
                    hist.append(json.loads(line))
                except Exception:  # noqa: BLE001
                    pass
    today = dt.date.today().isoformat()
    rec = {"checked_at": today, "window_days": a.days, "total": total,
           "by_source": totals, "by_day": per_day}
    hist = [h for h in hist if h.get("checked_at") != today] + [rec]
    os.makedirs(os.path.dirname(HIST), exist_ok=True)
    with open(HIST, "w", encoding="utf-8") as f:
        for h in hist:
            f.write(json.dumps(h, ensure_ascii=False) + "\n")
    print(f"\n  已记台账 {os.path.relpath(HIST, WS)}（{len(hist)} 条）")
    if total == 0:
        print("  提醒：AI 会话为 0 不等于 GEO 无效——UTM 可能被剥离，需结合询盘来源看")
    return 0


if __name__ == "__main__":
    sys.exit(main())
