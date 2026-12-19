#!/usr/bin/env python3
"""ai_visibility.py — AI 可见度分层统计。

三类数据必须独立呈现，不能合并成一个 GEO 分数：
  1. ga4_ai_referrals：GA4 中来自 ChatGPT、Perplexity、Gemini、Copilot、Claude 等 AI 助手的会话。
  2. geo_citations：工作区固定查询集对外部 AI 引擎的引用抽样；样本量小，只作趋势。
  3. gsc_generative_ai：Google Search Console 原生生成式 AI 性能（点击、曝光、CTR），从 gsc_pull 原始快照读取。

Google Search Analytics API 的 Generative AI scope 不提供单条 query 或 average position。
该指标不代表 ChatGPT、Claude 或 Perplexity 的引用率。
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

REPORT_TZ = "America/Los_Angeles"
PROPERTY_TZ = REPORT_TZ  # legacy alias; Search Console reporting is always PT
GEO_AI_FILE = os.path.join(WS, "08-execution", "geo", "geo-citations-ai.json")
GEO_HISTORY = os.path.join(WS, "08-execution", "geo", "geo-citations-ai-history.jsonl")

# 只认「AI 助手」来源；搜索引擎（google/bing organic）不算 AI 可见度。
AI_SOURCE_RE = re.compile(
    r"(chatgpt|chat\.openai|openai|perplexity|gemini|bard|copilot|claude|you\.com|phind|poe\.com)",
    re.I,
)


def _pt_today():
    return dt.datetime.now(ZoneInfo(REPORT_TZ)).date()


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


def _ai_surface_summary(surface):
    if not isinstance(surface, dict):
        return {"status": "malformed", "available": False}
    dimensions = surface.get("dimensions") or {}
    page = dimensions.get("page") if isinstance(dimensions, dict) else None
    daily = dimensions.get("date") if isinstance(dimensions, dict) else None
    country = dimensions.get("country") if isinstance(dimensions, dict) else None
    device = dimensions.get("device") if isinstance(dimensions, dict) else None
    page_rows = (page or {}).get("rows") if isinstance(page, dict) else None
    daily_rows = (daily or {}).get("rows") if isinstance(daily, dict) else None
    top_pages = sorted(
        page_rows or [], key=lambda row: (row.get("impressions") or 0, row.get("clicks") or 0),
        reverse=True,
    )[:20]
    return {
        "available": bool(surface.get("available")),
        "status": surface.get("status", "unknown"),
        "type": surface.get("type"),
        "scope": surface.get("scope"),
        "requested_dimensions": surface.get("requested_dimensions", list(dimensions.keys())),
        "unsupported_dimensions": surface.get("unsupported_dimensions") or [],
        "summary_aggregate": surface.get("summary_aggregate"),
        "summary_aggregation_basis": surface.get("summary_aggregation_basis"),
        "dimension_aggregation_types": surface.get("dimension_aggregation_types") or {},
        "page_dimension_returned_totals": surface.get("page_dimension_returned_totals"),
        "page_dimension_row_count": surface.get("page_dimension_row_count"),
        "page_dimension_totals_basis": surface.get("page_dimension_totals_basis"),
        "top_pages": top_pages,
        "daily": daily_rows,
        "countries": (country or {}).get("rows") if isinstance(country, dict) else None,
        "devices": (device or {}).get("rows") if isinstance(device, dict) else None,
        "date_metadata": (daily or {}).get("metadata") if isinstance(daily, dict) else None,
        "errors": surface.get("errors") or {},
        "position_available": False,
        "query_level_available": False,
    }


def snapshot_freshness(snapshot, max_age_hours=36, now=None):
    """Evaluate the raw snapshot timestamp without guessing missing values."""
    if not isinstance(snapshot, dict):
        return {"status": "unknown", "age_hours": None, "reason": "snapshot_missing"}
    generated = snapshot.get("generated_at")
    if not isinstance(generated, str) or not generated.strip():
        return {"status": "unknown", "age_hours": None, "reason": "generated_at_missing"}
    try:
        stamp = dt.datetime.fromisoformat(generated.strip().replace("Z", "+00:00"))
    except ValueError:
        return {"status": "unknown", "age_hours": None, "reason": "generated_at_invalid"}
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    else:
        stamp = stamp.astimezone(dt.timezone.utc)
    reference = now or dt.datetime.now(dt.timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=dt.timezone.utc)
    else:
        reference = reference.astimezone(dt.timezone.utc)
    age_hours = (reference - stamp).total_seconds() / 3600
    if age_hours < 0:
        return {"status": "future_timestamp", "age_hours": round(age_hours, 2)}
    status = "fresh" if age_hours <= max_age_hours else "stale"
    return {"status": status, "age_hours": round(age_hours, 2),
            "max_age_hours": max_age_hours}


def gsc_generative_ai_status(snapshot_path=None, snapshot_data=None):
    """Read native GSC Generative AI metrics from a file or in-memory raw snapshot."""
    if snapshot_data is not None:
        snapshot = snapshot_data
    elif snapshot_path and os.path.isfile(snapshot_path):
        try:
            with open(snapshot_path, encoding="utf-8") as handle:
                snapshot = json.load(handle)
        except Exception as exc:  # noqa: BLE001
            return {"available": False, "status": "snapshot_unreadable",
                    "error": "%s: %s" % (type(exc).__name__, str(exc)[:200])}
    else:
        return {
            "available": False, "status": "no_snapshot",
            "reason": "No GSC raw snapshot was supplied to the AI visibility collector.",
            "manual_fallback": "Run scripts/gsc_pull.py to create a snapshot containing generative_ai.",
        }
    if not isinstance(snapshot, dict):
        return {"available": False, "status": "snapshot_malformed",
                "error": "GSC snapshot must be a JSON object."}
    freshness = snapshot_freshness(snapshot)
    payload = snapshot.get("generative_ai")
    if not isinstance(payload, dict):
        return {
            "available": False, "status": "not_collected",
            "reason": "This GSC snapshot predates native Search Console Generative AI collection or collection was skipped.",
            "snapshot_generated_at": snapshot.get("generated_at"),
            "freshness": freshness,
        }
    surfaces = payload.get("surfaces") if isinstance(payload.get("surfaces"), dict) else {}
    summaries = {name: _ai_surface_summary(value) for name, value in surfaces.items()}
    available = bool(payload.get("available"))
    return {
        "available": available,
        "status": str(payload.get("status") or "unknown"),
        "scope": payload.get("scope", "generativeAi"),
        "property": payload.get("property", snapshot.get("property")),
        "window": payload.get("window", snapshot.get("window")),
        "snapshot_generated_at": snapshot.get("generated_at"),
        "freshness": freshness,
        "collected_at": payload.get("collected_at"),
        # New report-clock fields are populated only when the raw snapshot
        # explicitly carries them. Never relabel an old configurable property
        # timezone/timestamp as Pacific Time.
        "report_timezone": payload.get("report_timezone", REPORT_TZ),
        "pulled_at_report_tz": payload.get("pulled_at_report_tz"),
        "report_today": payload.get("report_today"),
        # Legacy fields are passed through unchanged for older readers.
        "pulled_at_property_tz": payload.get("pulled_at_property_tz"),
        "property_today": payload.get("property_today"),
        "property_tz": payload.get("property_tz"),
        "data_state": payload.get("data_state", (snapshot.get("method") or {}).get("data_state")),
        "surfaces": summaries,
        "query_level_available": False,
        "position_available": False,
        "note": payload.get("note"),
        "row_completeness": payload.get("row_completeness"),
        "error": payload.get("error"),
    }

def collect(start=None, end=None, gsc_snapshot_path=None, gsc_snapshot_data=None):
    today = _pt_today()
    end = end or (today - dt.timedelta(days=2))
    start = start or (end - dt.timedelta(days=27))
    data = {
        "generated_at": dt.datetime.now(ZoneInfo(REPORT_TZ)).isoformat(timespec="seconds"),
        "window": {"start": start.isoformat(), "end": end.isoformat(), "days": 28},
        "method": {
            "report_timezone": REPORT_TZ,
            "property_tz": REPORT_TZ,  # legacy alias
            "ga4": "G-MT63H5Q8EV",
                   "note": "AI 可见度分层：GA4 AI 引荐会话、外部 GEO 引用抽样、Google 原生 Search Generative AI API。"},
        "ga4_ai_referrals": ga4_ai_referrals(start, end),
        "geo_citations": geo_citations(),
        "gsc_generative_ai": gsc_generative_ai_status(
            gsc_snapshot_path, snapshot_data=gsc_snapshot_data
        ),
    }
    # 一句话结论用的 headline：优先 AI 引荐会话数
    g = data["ga4_ai_referrals"]
    data["headline"] = {
        "ai_referral_sessions": g.get("sessions") if g.get("available") else None,
        "geo_citation_rate_pct": (data["geo_citations"].get("citation_rate_pct")
                                  if data["geo_citations"].get("available") else None),
        "gsc_generative_ai": data["gsc_generative_ai"].get("status", "unknown"),
    }
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start")
    ap.add_argument("--end")
    ap.add_argument("--out")
    ap.add_argument("--gsc-snapshot", help="Raw JSON produced by scripts/gsc_pull.py")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    start = dt.date.fromisoformat(a.start) if a.start else None
    end = dt.date.fromisoformat(a.end) if a.end else None
    data = collect(start, end, a.gsc_snapshot)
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
    gsc_ai = data["gsc_generative_ai"]
    print("GSC 生成式 AI：", gsc_ai.get("status"), "—",
          json.dumps(gsc_ai.get("surfaces") or {}, ensure_ascii=False)[:320])
    return 0 if data["ga4_ai_referrals"].get("available") else 1


if __name__ == "__main__":
    sys.exit(main())
