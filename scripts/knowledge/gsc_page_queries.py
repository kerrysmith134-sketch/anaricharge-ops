#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export GSC page×query rows and report privacy-filtering coverage safely."""
import argparse
import json
import os
import sys

OPS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE_WS_ENV = "ANARICHARGE_SITE_WORKSPACE"
ROW_LIMIT = 20000
DATA_STATE = "all"


def site_workspace_from_env(environ=None):
    environ = os.environ if environ is None else environ
    value = (environ.get(SITE_WS_ENV) or "").strip()
    return os.path.abspath(os.path.expanduser(value)) if value else OPS_ROOT


def cache_path(output=None, environ=None):
    if output:
        return os.path.abspath(os.path.expanduser(output))
    return os.path.join(site_workspace_from_env(environ), "08-execution", "daily",
                        "gsc-page-queries.json")


sys.path.insert(0, os.path.join(OPS_ROOT, "scripts"))
import gsc_pull  # noqa: E402


def fetch(start, end):
    rows = gsc_pull.gsc(["page", "query"], start, end,
                        row_limit=ROW_LIMIT, data_state=DATA_STATE)
    out = []
    for row in rows:
        keys = row.get("keys") or []
        if len(keys) < 2:
            continue
        out.append({"page": keys[0].replace("https://www.anaricharge.com", ""),
                    "query": keys[1],
                    "clicks": row.get("clicks", 0),
                    "impressions": row.get("impressions", 0),
                    "position": round(row.get("position", 0.0), 1)})
    return out


def fetch_page_only(start, end):
    return gsc_pull.gsc(["page"], start, end,
                        row_limit=ROW_LIMIT, data_state=DATA_STATE)


def coverage_report(rows, cache):
    """Compare page-only and page×query totals from the same refresh and API limits."""
    numerator = sum(max(0, int(row.get("impressions") or 0)) for row in rows)
    denominator = cache.get("page_only_impressions")
    page_count = cache.get("page_rows_count")
    query_count = cache.get("query_rows_count", len(rows))
    metadata_ok = (
        cache.get("property_tz") == gsc_pull.PROPERTY_TZ
        and cache.get("data_state") == DATA_STATE
        and cache.get("row_limit") == ROW_LIMIT
        and bool(cache.get("start")) and bool(cache.get("end"))
    )
    if not metadata_ok:
        reason = "cache_missing_or_mismatched_window_timezone_data_state_or_row_limit"
    elif denominator is None or page_count is None:
        reason = "same_refresh_page_only_denominator_missing"
    elif page_count >= ROW_LIMIT or query_count >= ROW_LIMIT:
        reason = "gsc_row_limit_reached_possible_truncation"
    elif int(denominator) <= 0:
        reason = "same_refresh_page_only_denominator_is_zero"
    elif numerator > int(denominator):
        reason = "page_query_impressions_exceed_page_only_total"
    else:
        return {
            "status": "matched_refresh",
            "reason": None,
            "numerator_impressions": numerator,
            "denominator_impressions": int(denominator),
            "coverage_pct": round(numerator / int(denominator) * 100, 1),
            "window": {"start": cache["start"], "end": cache["end"]},
            "property_tz": cache["property_tz"],
            "data_state": cache["data_state"],
            "row_limit": ROW_LIMIT,
            "page_rows_count": page_count,
            "query_rows_count": query_count,
        }
    return {
        "status": "unknown", "reason": reason,
        "numerator_impressions": numerator,
        "denominator_impressions": denominator, "coverage_pct": None,
        "window": {"start": cache.get("start"), "end": cache.get("end")},
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--page", default="")
    parser.add_argument("--top", type=int, default=0, help="按展示排前 N 页逐页分析")
    parser.add_argument("--start", default="")
    parser.add_argument("--end", default="")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--out", default="", help="输出 JSON 路径；默认写入工作区缓存")
    args = parser.parse_args()
    cache_file = cache_path(args.out or None)

    if args.refresh or not os.path.exists(cache_file):
        import datetime as dt
        end = args.end or (dt.date.today() - dt.timedelta(days=2)).isoformat()
        start = args.start or (dt.date.today() - dt.timedelta(days=30)).isoformat()
        print(f"  拉取 page×query 与 page-only 维度 {start} ~ {end} …")
        rows = fetch(start, end)
        page_rows = fetch_page_only(start, end)
        page_only_impressions = sum(max(0, int(row.get("impressions") or 0))
                                    for row in page_rows)
        cache = {
            "start": start, "end": end,
            "property_tz": gsc_pull.PROPERTY_TZ,
            "data_state": DATA_STATE, "row_limit": ROW_LIMIT,
            "page_only_impressions": page_only_impressions,
            "page_rows_count": len(page_rows),
            "query_rows_count": len(rows),
            "rows": rows,
        }
        os.makedirs(os.path.dirname(cache_file) or ".", exist_ok=True)
        with open(cache_file, "w", encoding="utf-8") as handle:
            json.dump(cache, handle, ensure_ascii=False)
        print(f"  ✅ 缓存 {len(rows)} 行 page×query、{len(page_rows)} 行 page-only → {cache_file}")
    else:
        with open(cache_file, encoding="utf-8") as handle:
            cache = json.load(handle)
        rows = cache["rows"]
        print(f"  使用缓存（{len(rows)} 行）；加 --refresh 重新拉")

    coverage = coverage_report(rows, cache)
    if coverage["status"] == "matched_refresh":
        print("  ⚠️ 同次刷新 page×query 展示覆盖率 {coverage_pct:.1f}% "
              "（{numerator_impressions}/{denominator_impressions} impressions；"
              "page rows={page_rows_count}, query rows={query_rows_count}；"
              "GSC 隐私过滤）→ 未出现的查询仍属 unknown".format(**coverage))
    else:
        print(f"  ⚠️ page×query 覆盖率 unknown（{coverage['reason']}）")

    by_page = {}
    for row in rows:
        by_page.setdefault(row["page"], []).append(row)

    if args.top:
        pages = sorted(by_page.items(),
                       key=lambda item: -sum(row["impressions"] for row in item[1]))[:args.top]
    elif args.page:
        page = args.page if args.page.startswith("/") else "/" + args.page
        pages = [(page, by_page.get(page, []))]
    else:
        print("  需要 --page 或 --top")
        return 2

    for page, queries in pages:
        if not queries:
            print(f"\n  {page}：该窗口无数据")
            continue
        queries = sorted(queries, key=lambda row: -row["impressions"])
        impressions = sum(row["impressions"] for row in queries)
        clicks = sum(row["clicks"] for row in queries)
        near = [row for row in queries if row["position"] <= 20 and row["impressions"] >= 3]
        print(f"\n  {page} · 展示 {impressions} · 点击 {clicks}")
        for row in queries[:5]:
            print(f"     {row['query'][:52]:<52} 展示 {row['impressions']:>3} 位 {row['position']:>5.1f}")
        top3 = [row for row in queries if row["position"] <= 3 and row["impressions"] >= 5]
        absorbed = [row for row in top3 if row["clicks"] == 0]
        if near:
            print(f"     → 位次 ≤20 且展示 ≥3 的查询 {len(near)} 个：**有点击机会**")
        else:
            print("     → 无「位次 ≤20 且展示 ≥3」的查询：**当前展示多来自后段位次，改标题大概率无收益**")
        if absorbed:
            print(f"     ⚠️ 其中 {len(absorbed)} 个查询位次 ≤3、展示 ≥5 却 **0 点击** → 疑似被 AI 概览/精选摘要吸收：")
            for row in absorbed[:3]:
                print(f"        · {row['query'][:50]}（位 {row['position']:.1f}，{row['impressions']} 展示，0 点击）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
