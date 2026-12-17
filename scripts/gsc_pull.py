#!/usr/bin/env python3
"""GSC / GA4 只读数据拉取器（接管后执行用）。

标准 Web Search Analytics 与 Generative AI scope 分开存储；AI scope 不含 query/position。
凭证只读引用源目录的 .secrets/gsc-oauth.json，不复制、不回写、不打印密钥。
用法:
  python3 scripts/gsc_pull.py --start 2026-10-10 --end 2026-11-06 --out 08-execution/gsc-20261107.json
"""
import argparse
import datetime as dt
import json
import math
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


GENAI_DIMENSIONS_BY_TYPE = {
    "web": ("page", "date", "country", "device"),
    "webMultimodal": ("page", "date", "country", "device"),
    "discover": ("page", "date", "country"),
}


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


def gsc(dimensions, start, end, row_limit=1000, at=None, filters=None,
        data_state="all", search_type=None, scope=None, start_row=0,
        return_response=False):
    """Run one Search Analytics API request.

    Existing callers keep the original defaults. Generative AI callers pass
    search_type and scope=generativeAi explicitly.
    """
    if isinstance(row_limit, bool) or not isinstance(row_limit, int) or not 1 <= row_limit <= 25000:
        raise ValueError("row_limit must be an integer between 1 and 25000")
    if isinstance(start_row, bool) or not isinstance(start_row, int) or start_row < 0:
        raise ValueError("start_row must be a non-negative integer")
    at = at or access_token()
    body = {"startDate": start, "endDate": end,
            "dimensions": dimensions, "rowLimit": row_limit}
    if data_state:
        body["dataState"] = data_state
    if search_type:
        body["type"] = search_type
    if scope:
        body["scope"] = scope
    if start_row:
        body["startRow"] = start_row
    if filters:
        body["dimensionFilterGroups"] = [{"filters": filters}]
    req = urllib.request.Request(
        "https://www.googleapis.com/webmasters/v3/sites/" + GSC_SITE + "/searchAnalytics/query",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        payload = json.load(r)
    if not isinstance(payload, dict):
        raise ValueError("Search Analytics API response must be a JSON object")
    return payload if return_response else (payload.get("rows") or [])


def gsc_paged(dimensions, start, end, at=None, data_state="all",
              search_type=None, scope=None, row_limit=25000, filters=None,
              max_pages=1000):
    """Fetch successive API pages; lower-priority rows may still be omitted by Search Analytics."""
    if isinstance(max_pages, bool) or not isinstance(max_pages, int) or max_pages < 1:
        raise ValueError("max_pages must be a positive integer")
    rows = []
    metadata = {}
    aggregation = None
    requests = 0
    start_row = 0
    while requests < max_pages:
        response = gsc(
            dimensions, start, end, row_limit=row_limit, at=at, filters=filters,
            data_state=data_state, search_type=search_type, scope=scope,
            start_row=start_row, return_response=True,
        )
        batch = response.get("rows") or []
        if not isinstance(batch, list):
            raise ValueError("Search Analytics API rows must be an array")
        rows.extend(batch)
        if isinstance(response.get("metadata"), dict):
            metadata.update(response["metadata"])
        if response.get("responseAggregationType"):
            aggregation = response["responseAggregationType"]
        requests += 1
        if len(batch) < row_limit:
            break
        start_row += len(batch)
    else:
        raise RuntimeError("Search Analytics API pagination exceeded max_pages")
    return {
        "rows": rows,
        "metadata": metadata,
        "response_aggregation_type": aggregation,
        "request_count": requests,
        "row_count": len(rows),
        "row_limit": row_limit,
    }


def shape_generative_ai(rows, dimensions):
    """Shape AI-scope rows without inventing an average-position metric."""
    shaped = []
    for row in rows:
        if not isinstance(row, dict):
            raise ValueError("Generative AI Search Analytics rows must be objects")
        keys = row.get("keys")
        if not isinstance(keys, list) or len(keys) != len(dimensions):
            raise ValueError("Generative AI row keys do not match requested dimensions")
        item = {name: keys[index] for index, name in enumerate(dimensions)}
        metrics = {}
        for key in ("clicks", "impressions", "ctr"):
            value = row.get(key)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(float(value)):
                raise ValueError("Generative AI %s must be a finite number" % key)
            if value < 0:
                raise ValueError("Generative AI %s cannot be negative" % key)
            metrics[key] = float(value)
        if metrics["clicks"] > metrics["impressions"]:
            raise ValueError("Generative AI clicks cannot exceed impressions")
        if metrics["ctr"] > 1:
            raise ValueError("Generative AI CTR must be between 0 and 1")
        item.update(
            clicks=round(metrics["clicks"], 3),
            impressions=round(metrics["impressions"], 3),
            ctr_pct=round(metrics["ctr"] * 100, 3),
        )
        shaped.append(item)
    return shaped


def generative_ai_totals(rows):
    clicks = sum(row["clicks"] for row in rows)
    impressions = sum(row["impressions"] for row in rows)
    return {
        "clicks": round(clicks, 3),
        "impressions": round(impressions, 3),
        "ctr_pct": round(clicks / impressions * 100, 3) if impressions else None,
        "returned_page_rows_only": True,
        "position": None,
        "position_status": "not_available_for_generative_ai_scope",
    }


def collect_generative_ai(start, end, at, data_state="all",
                          search_types=("web", "webMultimodal", "discover"),
                          dimensions=("page", "date", "country", "device"),
                          row_limit=25000, property_tz=PROPERTY_TZ):
    """Collect native Search Console Generative AI performance, by surface.

    This endpoint reports clicks/impressions/CTR, but not position or
    individual queries. Empty row arrays are preserved as no_rows_returned;
    API errors are preserved as unavailable/partial, never coerced to zero.
    """
    if not isinstance(at, str) or not at.strip():
        return {"available": False, "status": "auth_unavailable",
                "scope": "generativeAi", "surfaces": {},
                "error": "A live OAuth access token is required."}
    surfaces = {}
    any_available = False
    any_error = False
    for search_type in search_types:
        supported_dimensions = GENAI_DIMENSIONS_BY_TYPE.get(search_type)
        if supported_dimensions is None:
            raise ValueError("Unsupported Generative AI search type: %s" % search_type)
        surface_dimensions = tuple(
            dimension for dimension in dimensions if dimension in supported_dimensions
        )
        unsupported_dimensions = [
            dimension for dimension in dimensions if dimension not in supported_dimensions
        ]
        dim_results = {}
        errors = {}
        for dimension in surface_dimensions:
            try:
                fetched = gsc_paged(
                    [dimension], start, end, at=at, data_state=data_state,
                    search_type=search_type, scope="generativeAi",
                    row_limit=row_limit,
                )
                shaped = shape_generative_ai(fetched["rows"], [dimension])
                dim_results[dimension] = {
                    "rows": shaped,
                    "row_count": len(shaped),
                    "response_aggregation_type": fetched["response_aggregation_type"],
                    "request_count": fetched["request_count"],
                }
                if dimension == "date" and fetched["metadata"]:
                    dim_results[dimension]["metadata"] = fetched["metadata"]
            except Exception as exc:  # noqa: BLE001
                errors[dimension] = "%s: %s" % (type(exc).__name__, str(exc)[:240])
        page_rows = (dim_results.get("page") or {}).get("rows")
        successful_dimensions = len(dim_results)
        status = ("unavailable" if successful_dimensions == 0 else
                  "partial" if errors else
                  "rows_returned" if any((entry.get("row_count") or 0) for entry in dim_results.values())
                  else "no_rows_returned")
        totals_by_page = generative_ai_totals(page_rows) if page_rows is not None else None
        surfaces[search_type] = {
            "available": successful_dimensions > 0,
            "status": status,
            "type": search_type,
            "scope": "generativeAi",
            "data_state": data_state,
            "metrics": ["clicks", "impressions", "ctr"],
            "position_available": False,
            "query_level_available": False,
            "dimensions": dim_results,
            "requested_dimensions": list(surface_dimensions),
            "unsupported_dimensions": unsupported_dimensions,
            "page_dimension_returned_totals": totals_by_page,
            "page_dimension_row_count": len(page_rows) if page_rows is not None else None,
            "page_dimension_totals_basis": "sum_of_returned_page_rows_not_authoritative_property_total",
            "errors": errors,
        }
        any_available = any_available or successful_dimensions > 0
        any_error = any_error or bool(errors)
    has_rows = any(surface.get("status") == "rows_returned" for surface in surfaces.values())
    status = ("unavailable" if not any_available else
              "partial" if any_error else
              "available" if has_rows else "no_rows_returned")
    from zoneinfo import ZoneInfo
    now_property = dt.datetime.now(ZoneInfo(property_tz))
    return {
        "available": any_available,
        "status": status,
        "scope": "generativeAi",
        "property": "sc-domain:anaricharge.com",
        "window": {"start": start, "end": end},
        "collected_at": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "pulled_at_property_tz": now_property.isoformat(timespec="seconds"),
        "property_today": now_property.date().isoformat(),
        "property_tz": property_tz,
        "data_state": data_state,
        "row_completeness": "Search Analytics API returns top rows and does not guarantee all data rows; page totals sum returned rows only.",
        "surfaces": surfaces,
        "query_level_available": False,
        "position_available": False,
        "note": ("Google Search Console Generative AI performance is separate from "
                 "third-party LLM citation sampling and GA4 AI-referral sessions. "
                 "No individual query or average-position breakdown is returned."),
    }


def ga4(body, at=None):
    at = at or access_token()
    req = urllib.request.Request(
        "https://analyticsdata.googleapis.com/v1beta/properties/" + GA4_PROPERTY + ":runReport",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def shape(rows, dims):
    out = []
    for r in rows:
        item = {d: r["keys"][i] for i, d in enumerate(dims)}
        item.update(clicks=r.get("clicks", 0),
                    impressions=r.get("impressions", 0),
                    ctr=round(r.get("ctr", 0) * 100, 2),
                    position=round(r.get("position", 0), 1))
        out.append(item)
    return out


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
                    help="Skip native Search Console Generative AI API requests")
    a = ap.parse_args()

    result = {"generated_at": dt.datetime.now().astimezone().isoformat(),
              "window": {"start": a.start, "end": a.end},
              "property": "sc-domain:anaricharge.com", "ga4": "G-MT63H5Q8EV"}
    try:
        at = access_token()
        result["auth"] = "ok"
    except Exception as e:  # noqa: BLE001
        result["auth"] = "failed: %s" % e
        result["generative_ai"] = {
            "available": False, "status": "auth_unavailable", "scope": "generativeAi",
            "surfaces": {}, "query_level_available": False, "position_available": False,
        }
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

    # Native Google Search Console Generative AI performance.
    # Failures are isolated from standard Web Search Analytics and never treated as zero.
    if a.skip_generative_ai:
        result["generative_ai"] = {
            "available": False, "status": "skipped", "scope": "generativeAi",
            "surfaces": {}, "query_level_available": False,
            "position_available": False,
        }
    elif "at" in locals():
        result["generative_ai"] = collect_generative_ai(
            a.start, a.end, at, data_state=a.data_state, property_tz=a.tz
        )
    else:
        result["generative_ai"] = {
            "available": False, "status": "auth_unavailable", "scope": "generativeAi",
            "surfaces": {}, "query_level_available": False,
            "position_available": False,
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
    print("generative_ai:", result.get("generative_ai", {}).get("status"))
    print("ga4:", "ok" if "ga4_events" in result else result.get("ga4_error"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
