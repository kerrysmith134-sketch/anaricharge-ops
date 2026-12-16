#!/usr/bin/env python3
"""GSC / GA4 只读数据拉取器（接管后执行用）。

凭证只读引用源目录的 .secrets/gsc-oauth.json，不复制、不回写、不打印密钥。
用法:
  python3 scripts/gsc_pull.py --start 2026-10-10 --end 2026-11-06 --out 08-execution/gsc-20261107.json
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

SECRETS = "/Users/kerrychu/Documents/kimi/workspace/.secrets/gsc-oauth.json"
GSC_SITE = "sc-domain%3Aanaricharge.com"
GA4_PROPERTY = "553998974"  # G-MT63H5Q8EV
# GSC 的日期边界用属性时区（不是本地/北京时区）。2026-11-24 查证：
# 线上 Performance 页默认区间是"最近 3 个月"，且包含未定稿的 fresh 数据；
# API 不传 dataState 时默认只返回 final（比网页少最近 2-3 天）。
PROPERTY_TZ = "America/Los_Angeles"


def _load():
    with open(SECRETS) as f:
        return json.load(f)


def access_token(d=None):
    """用 refresh_token 换 access_token（内存态，不回写文件）。"""
    d = d or _load()
    req = urllib.request.Request(
        "https://oauth2.googleapis.com/token",
        data=urllib.parse.urlencode({
            "client_id": d["client_id"],
            "client_secret": d["client_secret"],
            "refresh_token": d["refresh_token"],
            "grant_type": "refresh_token",
        }).encode())
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["access_token"]


def gsc_response(dimensions, start, end, row_limit=1000, at=None, filters=None,
                 data_state="all", scope=None, search_type=None):
    """Return the complete Search Analytics API response, including metadata."""
    at = at or access_token()
    body = {"startDate": start, "endDate": end, "dimensions": dimensions, "rowLimit": row_limit}
    if data_state:
        body["dataState"] = data_state
    if scope:
        body["scope"] = scope
    if search_type:
        body["type"] = search_type
    if filters:
        body["dimensionFilterGroups"] = [{"filters": filters}]
    req = urllib.request.Request(
        "https://www.googleapis.com/webmasters/v3/sites/" + GSC_SITE + "/searchAnalytics/query",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return json.load(r)


def gsc(dimensions, start, end, row_limit=1000, at=None, filters=None,
        data_state="all", scope=None, search_type=None):
    """Backward-compatible rows-only wrapper used by existing callers."""
    return (gsc_response(dimensions, start, end, row_limit, at, filters,
                         data_state, scope, search_type).get("rows") or [])


def ga4(body, at=None):
    at = at or access_token()
    req = urllib.request.Request(
        "https://analyticsdata.googleapis.com/v1beta/properties/" + GA4_PROPERTY + ":runReport",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def shape(rows, dims, include_position=True):
    """Shape rows without inventing metrics unavailable for the selected scope."""
    out = []
    for r in rows:
        item = {d: r["keys"][i] for i, d in enumerate(dims)}
        item.update(clicks=r.get("clicks", 0), impressions=r.get("impressions", 0),
                    ctr=round(r.get("ctr", 0) * 100, 2))
        if include_position and "position" in r:
            item["position"] = round(r["position"], 1)
        out.append(item)
    return out


def generative_ai_totals(rows):
    """Aggregate AI-scope metrics; an empty API response remains unknown, not zero."""
    if not rows:
        return {"row_status": "no_rows_returned", "clicks": None,
                "impressions": None, "ctr_pct": None}
    clicks = sum(float(r.get("clicks") or 0) for r in rows)
    impressions = sum(float(r.get("impressions") or 0) for r in rows)
    return {
        "row_status": "rows_returned",
        "clicks": int(clicks) if clicks.is_integer() else round(clicks, 2),
        "impressions": int(impressions) if impressions.is_integer() else round(impressions, 2),
        "ctr_pct": round(clicks / impressions * 100, 2) if impressions else None,
    }


def generative_ai_data_quality(data_state, first_incomplete_date, row_status):
    """Require complete-window metadata and actual observations before KPI use."""
    if row_status != "rows_returned":
        status, eligible = "no_observations", False
    else:
        state = str(data_state or "").lower()
        if first_incomplete_date and state == "all":
            status, eligible = "incomplete", False
        elif first_incomplete_date:
            status, eligible = "inconsistent_metadata", False
        else:
            status, eligible = "complete_for_requested_state", True
    return {"status": status, "kpi_eligible": eligible,
            "first_incomplete_date": first_incomplete_date,
            "row_status": row_status}


def totals(rows):
    c = sum(r.get("clicks", 0) for r in rows)
    i = sum(r.get("impressions", 0) for r in rows)
    # 加权平均位次（按展示加权，接管前的看板曾用简单平均导致误读）
    w = sum(r.get("position", 0) * r.get("impressions", 0) for r in rows)
    return {"clicks": c, "impressions": i,
            "ctr": round(c / i * 100, 2) if i else 0.0,
            "avg_position_weighted": round(w / i, 2) if i else 0.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", required=True)
    ap.add_argument("--end", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--compare-start")
    ap.add_argument("--compare-end")
    ap.add_argument("--data-state", default="all", choices=["all", "final"],
                    help="all=含未定稿 fresh（与 GSC 网页一致，默认）；final=只取定稿")
    ap.add_argument("--tz", default=PROPERTY_TZ,
                    help="GSC 属性时区（默认 America/Los_Angeles，日期边界以此为准）")
    ap.add_argument("--skip-generative-ai", action="store_true",
                    help="仅在排查时跳过 Search generative AI scope；默认同时拉取")
    a = ap.parse_args()

    result = {"generated_at": dt.datetime.now().astimezone().isoformat(),
              "window": {"start": a.start, "end": a.end},
              "property": "sc-domain:anaricharge.com", "ga4": "G-MT63H5Q8EV"}
    try:
        at = access_token()
        result["auth"] = "ok"
    except Exception as e:  # noqa: BLE001
        result["auth"] = "failed: %s" % e
        json.dump(result, open(a.out, "w"), ensure_ascii=False, indent=2)
        print("AUTH FAILED", e)
        return 1

    try:
        ds = a.data_state
        rq = gsc(["query"], a.start, a.end, 1000, at, data_state=ds)
        rp = gsc(["page"], a.start, a.end, 1000, at, data_state=ds)
        rd = gsc(["date"], a.start, a.end, 1000, at, data_state=ds)
        rq7 = gsc(["query"], a.end, a.end, 1000, at, data_state=ds)
        result["queries"] = shape(rq, ["query"])
        result["pages"] = shape(rp, ["page"])
        result["daily"] = shape(rd, ["date"])
        from zoneinfo import ZoneInfo
        import datetime as _dt
        pt_today = _dt.datetime.now(ZoneInfo(a.tz)).date().isoformat()
        result["method"] = {
            "data_state": ds,
            "property_tz": a.tz,
            "pulled_at_property_tz": _dt.datetime.now(ZoneInfo(a.tz)).isoformat(timespec="seconds"),
            "property_today": pt_today,
            "note": "GSC 日期边界按属性时区；网页默认区间是最近 3 个月且含 fresh 数据，"
                    "与任意自定义区间不可直接对比；同一区间隔几天再拉会因回溯定稿而变大。",
        }
        if a.end >= pt_today:
            result["method"]["warning"] = (
                "end=%s 已达到/超过属性时区今天(%s)：最后 1-2 天是未定稿数据，" % (a.end, pt_today)
                + "窗口实际有效数据更短；要做 KPI 请把 end 设为属性时区前天或更早。")
        result["query_totals"] = totals(rq)
        result["page_totals"] = totals(rp)
        result["pages_with_impressions"] = sum(1 for p in result["pages"] if p["impressions"] > 0)
        result["last_day_queries"] = shape(rq7, ["query"])
        result["last_day_totals"] = totals(rq7)
        if a.compare_start and a.compare_end:
            cq = gsc(["query"], a.compare_start, a.compare_end, 1000, at)
            result["compare"] = {"window": {"start": a.compare_start, "end": a.compare_end},
                                 "query_totals": totals(cq)}
    except urllib.error.HTTPError as e:
        result["gsc_error"] = "HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        result["gsc_error"] = "%s: %s" % (type(e).__name__, e)

    # Google Search generative AI scope is isolated so its failure does not block standard GSC/GA4.
    # API scope=generativeAi + type=web returns clicks/impressions/CTR only; no position or individual query.
    if a.skip_generative_ai:
        result["generative_ai"] = {"status": "skipped", "reason": "--skip-generative-ai"}
    else:
        try:
            from zoneinfo import ZoneInfo
            pulled_ai = dt.datetime.now(ZoneInfo(a.tz)).isoformat(timespec="seconds")
            ai_total = gsc_response([], a.start, a.end, 1000, at, data_state=ds,
                                    scope="generativeAi", search_type="web")
            ai_pages = gsc_response(["page"], a.start, a.end, 25000, at, data_state=ds,
                                    scope="generativeAi", search_type="web")
            ai_dates = gsc_response(["date"], a.start, a.end, 1000, at, data_state=ds,
                                    scope="generativeAi", search_type="web")
            total_rows = ai_total.get("rows") or []
            page_rows = ai_pages.get("rows") or []
            date_rows = ai_dates.get("rows") or []
            date_metadata = ai_dates.get("metadata") or {}
            result["generative_ai"] = {
                "status": "ok", "scope": "generativeAi", "type": "web",
                "window": {"start": a.start, "end": a.end}, "data_state": ds,
                "property_tz": a.tz, "pulled_at_property_tz": pulled_ai,
                "property_totals": generative_ai_totals(total_rows),
                "pages": shape(page_rows, ["page"], include_position=False),
                "page_totals": generative_ai_totals(page_rows),
                "daily": shape(date_rows, ["date"], include_position=False),
                "daily_totals": generative_ai_totals(date_rows),
                "first_incomplete_date": date_metadata.get("first_incomplete_date"),
                "data_quality": generative_ai_data_quality(ds, date_metadata.get("first_incomplete_date"),
                                                             ai_total.get("row_status") or ("rows_returned" if total_rows else "no_rows_returned")),
                "response_metadata": date_metadata,
                "rows_returned": {"property": len(total_rows), "pages": len(page_rows), "dates": len(date_rows)},
                "page_row_limit": 25000,
                "row_coverage_note": "Search Analytics may return top rows, not all rows; use ungrouped property_totals for property totals.",
                "average_position_available": False, "query_breakdown_available": False,
                "query_privacy_note": "Individual AI queries are not returned by this API. Use Search Console Insights query groups only after UI access is confirmed; missing queries are not zero."
            }
        except urllib.error.HTTPError as e:
            result["generative_ai"] = {
                "status": "error",
                "error": "HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace")),
                "scope": "generativeAi", "type": "web",
                "window": {"start": a.start, "end": a.end}, "data_state": ds,
                "pulled_at": dt.datetime.now().astimezone().isoformat()
            }
        except Exception as e:  # noqa: BLE001
            result["generative_ai"] = {
                "status": "error", "error": "%s: %s" % (type(e).__name__, str(e)[:240]),
                "scope": "generativeAi", "type": "web",
                "window": {"start": a.start, "end": a.end}, "data_state": ds,
                "pulled_at": dt.datetime.now().astimezone().isoformat()
            }

    # GA4（走系统代理；失败不致命）
    # 2026-11-09：按 (eventName, sessionSource) 拆分后在本地聚合，把
    # **Tag Assistant / GTM 预览会话**（sessionSource 含 tagassistant）从业务口径里剔除。
    # 起因：11-09 当天 4 个转化类事件全部来自 Tag Assistant 预览（D1 一条请求都没有），
    # 裸 count 会让 north_star 报「form_submit 13 / generate_lead 11」的假转化。
    try:
        rep = ga4({
            "dateRanges": [{"startDate": a.start, "endDate": a.end}],
            "metrics": [{"name": "eventCount"}],
            "dimensions": [{"name": "eventName"}, {"name": "sessionSource"}],
            "limit": 500,
        }, at)
        raw, diag = {}, {}
        for r in rep.get("rows") or []:
            ev = r["dimensionValues"][0]["value"]
            src = (r["dimensionValues"][1]["value"] or "").lower()
            n = int(r["metricValues"][0]["value"])
            raw[ev] = raw.get(ev, 0) + n
            if "tagassistant" in src:
                diag[ev] = diag.get(ev, 0) + n
        clean = {ev: raw[ev] - diag.get(ev, 0) for ev in raw}
        # 兼容原消费方（north_star 读 ga4_events）：默认给业务口径
        result["ga4_events"] = [{ev: n} for ev, n in clean.items() if n]
        result["ga4_events_raw"] = [{ev: n} for ev, n in raw.items()]
        result["ga4_diagnostic_events"] = [{ev: n} for ev, n in diag.items() if n]
        result["ga4_diagnostic_note"] = ("ga4_events 已剔除 sessionSource 含 tagassistant "
                                         "的诊断流量；被剔除量见 ga4_diagnostic_events")
    except Exception as e:  # noqa: BLE001
        result["ga4_error"] = "%s: %s" % (type(e).__name__, str(e)[:240])

    json.dump(result, open(a.out, "w"), ensure_ascii=False, indent=2)
    print("WROTE", a.out)
    print("query_totals:", json.dumps(result.get("query_totals"), ensure_ascii=False))
    print("page_totals:", json.dumps(result.get("page_totals"), ensure_ascii=False))
    print("pages_with_impressions:", result.get("pages_with_impressions"))
    print("ga4:", "ok" if "ga4_events" in result else result.get("ga4_error"))
    ai = result.get("generative_ai") or {}
    print("generative_ai:", ai.get("status"), json.dumps(ai.get("property_totals"), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
