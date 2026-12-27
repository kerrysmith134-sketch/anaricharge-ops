#!/usr/bin/env python3
"""GSC / GA4 只读数据拉取器（接管后执行用）。

凭证只读引用 ANARICHARGE_GSC_OAUTH_FILE；未设置时使用仓库根目录 .secrets/gsc-oauth.json。不复制、不回写、不打印密钥。
用法:
  python3 scripts/gsc_pull.py --start 2026-10-10 --end 2026-11-06 --out 08-execution/gsc-20261107.json
  python3 scripts/gsc_pull.py --start 2026-11-01 --end 2026-11-30 --scope generativeAi --search-type web --out 08-execution/gsc-ai-202611.json

generativeAi scope 只返回 AI 功能的 clicks / impressions / CTR，不提供 query 维度或平均排名；
无匹配展示时 API 可合法返回空 rows。overall 已包含生成式 AI，不得把两者相加。
"""
import argparse
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

def gsc_secret_path(environ=None):
    environ = os.environ if environ is None else environ
    configured = (environ.get("ANARICHARGE_GSC_OAUTH_FILE") or "").strip()
    if configured:
        return os.path.abspath(os.path.expanduser(configured))
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(repo_root, ".secrets", "gsc-oauth.json")


SECRETS = gsc_secret_path()
GSC_SITE = "sc-domain%3Aanaricharge.com"
GA4_PROPERTY = "553998974"  # G-MT63H5Q8EV
# GSC 的日期边界用属性时区（不是本地/北京时区）。2026-11-24 查证：
# 线上 Performance 页默认区间是"最近 3 个月"，且包含未定稿的 fresh 数据；
# API 不传 dataState 时默认只返回 final（比网页少最近 2-3 天）。
PROPERTY_TZ = "America/Los_Angeles"
GSC_MAX_ROW_LIMIT = 25000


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


def build_gsc_request_body(dimensions, start, end, row_limit=1000, filters=None,
                             data_state="all", search_type=None, scope=None):
    """Build a Search Analytics request without changing legacy overall defaults."""
    body = {"startDate": start, "endDate": end,
            "dimensions": dimensions, "rowLimit": row_limit}
    if search_type:
        body["type"] = search_type
    if scope:
        body["scope"] = scope
    if data_state:
        body["dataState"] = data_state
    if filters:
        body["dimensionFilterGroups"] = [{"filters": filters}]
    return body


def validate_gsc_scope(scope, search_type):
    """Reject Search Console scope/type combinations this CLI does not implement."""
    if scope == "generativeAi" and search_type not in {"web", "webMultimodal", "discover"}:
        raise ValueError(
            "scope=generativeAi supports only type=web, webMultimodal, or discover"
        )
    if scope == "overall" and search_type != "web":
        raise ValueError("--search-type is only supported with --scope generativeAi")



def classify_window_completeness(data_state, end_date, first_incomplete_date):
    """Fail closed when an all-data window may include unfinalized GSC dates."""
    if data_state == "final":
        return {"status": "final_only", "kpi_eligible": True}
    if not first_incomplete_date:
        return {"status": "metadata_not_reported", "kpi_eligible": False}
    if first_incomplete_date <= end_date:
        return {
            "status": "incomplete_on_or_before_window_end",
            "kpi_eligible": False,
        }
    return {"status": "complete_through_window_end", "kpi_eligible": True}


def gsc(dimensions, start, end, row_limit=1000, at=None, filters=None, data_state="all",
        search_type=None, scope=None, return_response=False):
    at = at or access_token()
    body = build_gsc_request_body(
        dimensions, start, end, row_limit=row_limit, filters=filters,
        data_state=data_state, search_type=search_type, scope=scope)
    req = urllib.request.Request(
        "https://www.googleapis.com/webmasters/v3/sites/" + GSC_SITE + "/searchAnalytics/query",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + at, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as r:
        payload = json.load(r)
    return payload if return_response else payload.get("rows") or []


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
                    ctr=round(r.get("ctr", 0) * 100, 2))
        # Generative-AI scope does not return average position. Do not fabricate 0.
        if "position" in r:
            item["position"] = round(r["position"], 1)
        out.append(item)
    return out


def totals(rows):
    c = sum(r.get("clicks", 0) for r in rows)
    i = sum(r.get("impressions", 0) for r in rows)
    result = {"clicks": c, "impressions": i,
              "ctr": round(c / i * 100, 2) if i else 0.0}
    # Only report weighted position when every returned row actually has it.
    if rows and all("position" in row for row in rows):
        w = sum(row["position"] * row.get("impressions", 0) for row in rows)
        result["avg_position_weighted"] = round(w / i, 2) if i else 0.0
    return result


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
    ap.add_argument("--scope", choices=["overall", "generativeAi"], default="overall",
                    help="overall=普通搜索整体；generativeAi=AI 概览/AI 模式等生成式 AI 表现")
    ap.add_argument("--search-type", choices=["web", "webMultimodal", "discover"], default="web",
                    help="仅用于 --scope generativeAi；默认 web")
    a = ap.parse_args()
    try:
        validate_gsc_scope(a.scope, a.search_type)
    except ValueError as e:
        ap.error(str(e))

    result = {"generated_at": dt.datetime.now().astimezone().isoformat(),
              "window": {"start": a.start, "end": a.end},
              "property": "sc-domain:anaricharge.com", "ga4": "G-MT63H5Q8EV",
              "scope": a.scope, "search_type": a.search_type if a.scope == "generativeAi" else "web"}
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
        is_ai = a.scope == "generativeAi"
        request_type = a.search_type if is_ai else None
        request_scope = a.scope if is_ai else None

        if is_ai:
            # Google's generative-AI report supports page/date (plus country/device
            # where appropriate), but never query or average-position dimensions.
            page_response = gsc(["page"], a.start, a.end, GSC_MAX_ROW_LIMIT, at,
                                data_state=ds, search_type=request_type,
                                scope=request_scope, return_response=True)
            date_response = gsc(["date"], a.start, a.end, 1000, at,
                                data_state=ds, search_type=request_type,
                                scope=request_scope, return_response=True)
            rp = page_response.get("rows") or []
            rd = date_response.get("rows") or []
            result["pages"] = shape(rp, ["page"])
            result["daily"] = shape(rd, ["date"])
            result["page_totals"] = totals(rp) if rp else None
            result["pages_with_impressions"] = sum(
                1 for page in result["pages"] if page["impressions"] > 0
            )
            result["generative_ai"] = {
                "status": "rows_returned" if rp else "no_rows_returned",
                "page_row_count": len(rp),
                "historical_data_start": "2026-05-18",
                "page_row_limit": GSC_MAX_ROW_LIMIT,
                "page_row_limit_reached": len(rp) >= GSC_MAX_ROW_LIMIT,
                "page_totals_scope": "returned_page_rows_only",
                "query_level_available": False,
                "average_position_available": False,
                "note": (
                    "Google returns no rows when there are no matching generative-AI "
                    "impressions for the requested period; this is a valid empty response, "
                    "not an API failure. Query-level breakdown and average position are unavailable. "
                    "Page totals sum returned rows only; Search Analytics does not guarantee all rows. "
                    "The overall scope already includes generative-AI performance, so do not add "
                    "this subset to overall totals."
                ),
            }
            result["gsc_response"] = {
                "page_aggregation_type": page_response.get("responseAggregationType"),
                "date_aggregation_type": date_response.get("responseAggregationType"),
            }
            if a.compare_start and a.compare_end:
                compare_response = gsc(
                    ["page"], a.compare_start, a.compare_end, GSC_MAX_ROW_LIMIT, at,
                    data_state=ds, search_type=request_type,
                    scope=request_scope, return_response=True,
                )
                compare_rows = compare_response.get("rows") or []
                result["compare"] = {
                    "window": {"start": a.compare_start, "end": a.compare_end},
                    "page_totals": totals(compare_rows) if compare_rows else None,
                    "page_row_count": len(compare_rows),
                }
        else:
            rq = gsc(["query"], a.start, a.end, 1000, at, data_state=ds)
            rp = gsc(["page"], a.start, a.end, 1000, at, data_state=ds)
            date_response = gsc(["date"], a.start, a.end, 1000, at,
                                data_state=ds, return_response=True)
            rd = date_response.get("rows") or []
            rq7 = gsc(["query"], a.end, a.end, 1000, at, data_state=ds)
            result["queries"] = shape(rq, ["query"])
            result["pages"] = shape(rp, ["page"])
            result["daily"] = shape(rd, ["date"])
            result["query_totals"] = totals(rq)
            result["page_totals"] = totals(rp)
            result["pages_with_impressions"] = sum(
                1 for page in result["pages"] if page["impressions"] > 0
            )
            result["last_day_queries"] = shape(rq7, ["query"])
            result["last_day_totals"] = totals(rq7)
            if a.compare_start and a.compare_end:
                cq = gsc(["query"], a.compare_start, a.compare_end, 1000, at,
                         data_state=ds)
                result["compare"] = {
                    "window": {"start": a.compare_start, "end": a.compare_end},
                    "query_totals": totals(cq),
                }
            result["gsc_response"] = {
                "date_aggregation_type": date_response.get("responseAggregationType"),
            }

        from zoneinfo import ZoneInfo
        import datetime as _dt
        pt_today = _dt.datetime.now(ZoneInfo(a.tz)).date().isoformat()
        first_incomplete_date = (date_response.get("metadata") or {}).get("first_incomplete_date")
        result["method"] = {
            "data_state": ds,
            "window_completeness": classify_window_completeness(
                ds, a.end, first_incomplete_date
            ),
            "property_tz": a.tz,
            "pulled_at_property_tz": _dt.datetime.now(ZoneInfo(a.tz)).isoformat(timespec="seconds"),
            "property_today": pt_today,
            "search_type": a.search_type if is_ai else "web",
            "scope": a.scope,
            "overall_scope_includes_generative_ai": True,
            "generative_ai_historical_data_start": "2026-05-18",
            "query_level_available": not is_ai,
            "average_position_available": not is_ai,
            "first_incomplete_date": first_incomplete_date,
            "note": (
                "GSC 日期边界按属性时区；网页默认区间是最近 3 个月且含 fresh 数据，"
                "与任意自定义区间不可直接对比；同一区间隔几天再拉会因回溯定稿而变大。"
            ),
        }
        if a.end >= pt_today:
            result["method"]["warning"] = (
                "end=%s 已达到/超过属性时区今天(%s)：最后 1-2 天是未定稿数据，" % (a.end, pt_today)
                + "窗口实际有效数据更短；要做 KPI 请把 end 设为属性时区前天或更早。"
            )
    except urllib.error.HTTPError as e:
        result["gsc_error"] = "HTTP %s: %s" % (e.code, e.read()[:300].decode("utf-8", "replace"))
    except Exception as e:  # noqa: BLE001
        result["gsc_error"] = "%s: %s" % (type(e).__name__, e)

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
    return 0


if __name__ == "__main__":
    sys.exit(main())
