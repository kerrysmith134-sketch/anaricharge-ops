#!/usr/bin/env python3
"""ai_visibility.py — AI 可见度统计（三层，能测的都测，不能测的写清楚为什么）。

背景（2026-12-05）：Google 在 2026-06 上线了 Search Console 的「Generative AI」表现报告，
2026-12 又给它加了 clicks/CTR 与 property group 视图。但**Search Analytics API 至今没有
AI 类型**：实测 `type=aiOverview` / `type=generativeAI` 一律 HTTP 400
（SearchType 枚举只有 web / webMultimodal / image / video / news / discover / googleNews），
而且该属性（sc-domain:anaricharge.com）的 Performance 页里也没有 Generative AI 报告入口。
→ GSC 侧目前**无法自动取数**，只能人工在 UI 导出，或等 API 支持。

所以本脚本统计三层「可自动取数」的 AI 可见度，并把缺口如实标注：

  1. ga4_ai_referrals   —— AI 助手带来的会话（chatgpt.com / perplexity.ai / gemini / copilot / claude …）
                           GA4 Data API，真实、可复现。
  2. geo_citations      —— 工作区 GEO 抽样的引用率（Perplexity 等引擎，按 query 抽查）
                           读 08-execution/geo/geo-citations-ai.json + history.jsonl，**样本小，只作趋势**。
  3. gsc_generative_ai  —— 状态：unavailable（附原因与人工导出路径）。**不拿别的数冒充。**

用法：
  python3 scripts/metrics/ai_visibility.py [--start YYYY-MM-DD] [--end YYYY-MM-DD] [--out PATH]
  python3 scripts/metrics/ai_visibility.py --json        # 只打印，不落盘
默认窗口：结束 = 属性时区（America/Los_Angeles）今天 − 2 天，往前 28 天。
退出码：0 = 已产出（含 unavailable 标注）；1 = GA4 授权失败（其余层仍会写）。
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from zoneinfo import ZoneInfo

WS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(WS, "scripts", "metrics"))

PROPERTY_TZ = "America/Los_Angeles"
GEO_AI_FILE = os.path.join(WS, "08-execution", "geo", "geo-citations-ai.json")
GEO_HISTORY = os.path.join(WS, "08-execution", "geo", "geo-citations-ai-history.jsonl")

# 只认「AI 助手」来源；搜索引擎（google/bing organic）不算 AI 可见度。
AI_SOURCE_RE = re.compile(
    r"(chatgpt|chat\.openai|openai|perplexity|gemini|bard|copilot|claude|you\.com|phind|poe\.com)",
    re.I,
)


def _pt_today():
    return dt.datetime.now(ZoneInfo(PROPERTY_TZ)).date()


def ga4_ai_referrals(start, end):
    """GA4：按 sessionSource 拆，筛出 AI 助手来源。返回 {available, rows, sessions, users}。"""
    import ga4_query as gq
    body = {
        "dateRanges": [{"startDate": start.isoformat(), "endDate": end.isoformat()}],
        "dimensions": [{"name": "sessionSource"}, {"name": "sessionMedium"}],
        "metrics": [{"name": "sessions"}, {"name": "totalUsers"}],
        "limit": 500,
    }
    try:
        rep = gq.post("runReport", body)
    except Exception as e:  # noqa: BLE001
        return {"available": False, "error": "%s: %s" % (type(e).__name__, str(e)[:200])}
    if "error" in rep:
        return {"available": False, "error": json.dumps(rep.get("error"), ensure_ascii=False)[:200]}
    rows, sessions, users = [], 0, 0
    for r in rep.get("rows") or []:
        src = r["dimensionValues"][0]["value"] or ""
        med = r["dimensionValues"][1]["value"] or ""
        if not AI_SOURCE_RE.search(src):
            continue
        s = int(float(r["metricValues"][0]["value"]))
        u = int(float(r["metricValues"][1]["value"]))
        rows.append({"source": src, "medium": med, "sessions": s, "users": u})
        sessions += s
        users += u
    rows.sort(key=lambda x: -x["sessions"])
    return {"available": True, "rows": rows, "sessions": sessions, "users": users}


def geo_citations():
    """GEO 抽样：读最近一次 AI 引擎抽样 + 最近 5 条历史。"""
    out = {"available": False}
    try:
        d = json.load(open(GEO_AI_FILE, encoding="utf-8"))
        rows = d.get("rows") or []
        checked = len(rows)
        cited = sum(1 for r in rows if r.get("cited"))
        out = {
            "available": True,
            "engine": d.get("engine"),
            "checked_at": d.get("checked_at"),
            "checked": checked,
            "cited": cited,
            "citation_rate_pct": round(cited / checked * 100, 1) if checked else None,
            "queries": [{"q": r.get("q"), "cited": bool(r.get("cited"))} for r in rows],
        }
    except Exception as e:  # noqa: BLE001
        out["error"] = "%s: %s" % (type(e).__name__, str(e)[:160])
    try:
        hist = []
        for line in open(GEO_HISTORY, encoding="utf-8"):
            line = line.strip()
            if not line:
                continue
            try:
                h = json.loads(line)
            except Exception:  # noqa: BLE001
                continue
            hist.append({"checked_at": h.get("checked_at"), "checked": h.get("checked"),
                         "cited": h.get("cited")})
        out["history_last5"] = hist[-5:]
    except Exception:  # noqa: BLE001
        pass
    return out


def gsc_generative_ai_status():
    """GSC Generative AI 报告：API 未开放，UI 无入口。如实标注 + 人工路径。"""
    return {
        "available": False,
        "reason": ("Search Analytics API 的 SearchType 枚举没有 AI 值："
                   "实测 type=aiOverview / type=generativeAI 均返回 HTTP 400（2026-12-05 复测）；"
                   "该属性的 Performance 页也没有 Generative AI 报告入口"),
        "what_google_ships": ("2026-06 上线 Search Console 生成式 AI 表现报告，2026-12 加 clicks/CTR "
                              "与 property group 视图，但仍是 UI + 手工导出，无 API/BigQuery"),
        "manual_fallback": ("GSC → Performance → 导出 CSV（若该属性已放开 Generative AI 视图）；"
                            "或等 API 支持 type=aiOverview 后再接入"),
        "reference": "https://developers.google.com/search/blog/2026/12/search-generative-ai-insights",
    }


def collect(start=None, end=None):
    today = _pt_today()
    end = end or (today - dt.timedelta(days=2))
    start = start or (end - dt.timedelta(days=27))
    data = {
        "generated_at": dt.datetime.now(ZoneInfo(PROPERTY_TZ)).isoformat(timespec="seconds"),
        "window": {"start": start.isoformat(), "end": end.isoformat(), "days": 28},
        "method": {"property_tz": PROPERTY_TZ, "ga4": "G-MT63H5Q8EV",
                   "note": "AI 可见度三层：GA4 引荐会话（实测）/ GEO 抽样（小样本）/ GSC 生成式 AI（不可自动取数）"},
        "ga4_ai_referrals": ga4_ai_referrals(start, end),
        "geo_citations": geo_citations(),
        "gsc_generative_ai": gsc_generative_ai_status(),
    }
    # 一句话结论用的 headline：优先 AI 引荐会话数
    g = data["ga4_ai_referrals"]
    data["headline"] = {
        "ai_referral_sessions": g.get("sessions") if g.get("available") else None,
        "geo_citation_rate_pct": (data["geo_citations"].get("citation_rate_pct")
                                  if data["geo_citations"].get("available") else None),
        "gsc_generative_ai": "unavailable",
    }
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--out")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    start = dt.date.fromisoformat(a.start) if a.start else None
    end = dt.date.fromisoformat(a.end) if a.end else None
    data = collect(start, end)
    if not a.json:
        out = a.out or os.path.join(WS, "08-execution", "daily",
                                    "ai-visibility-%s.json" % _pt_today().strftime("%Y%m%d"))
        os.makedirs(os.path.dirname(out), exist_ok=True)
        json.dump(data, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("WROTE", out)
    print(json.dumps(data["headline"], ensure_ascii=False))
    print("GA4 AI 引荐：", json.dumps(data["ga4_ai_referrals"], ensure_ascii=False)[:300])
    print("GEO 抽样：", json.dumps({k: data["geo_citations"].get(k) for k in
                                     ("engine", "checked_at", "checked", "cited", "citation_rate_pct")},
                                    ensure_ascii=False))
    print("GSC 生成式 AI：unavailable —", data["gsc_generative_ai"]["reason"][:120])
    return 0 if data["ga4_ai_referrals"].get("available") else 1


if __name__ == "__main__":
    sys.exit(main())
