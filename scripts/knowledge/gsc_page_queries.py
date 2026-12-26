#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Export GSC page×query rows and report privacy-filtering coverage safely."""
import argparse
import glob
import json
import os
import sys

OPS_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SITE_WS_ENV = "ANARICHARGE_SITE_WORKSPACE"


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
    rows = gsc_pull.gsc(["page", "query"], start, end, row_limit=20000)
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


def _window(document):
    window = document.get("window") or {
        "start": document.get("start"), "end": document.get("end")
    }
    return (window.get("start"), window.get("end"))


def coverage_report(rows, start, end, site_workspace):
    """Only compare snapshots with identical date window, timezone and data state."""
    expected_tz = getattr(gsc_pull, "PROPERTY_TZ", "America/Los_Angeles")
    expected_state = "all"
    matches = []
    pattern = os.path.join(site_workspace, "08-execution", "daily", "gsc-2*.json")
    for candidate in glob.glob(pattern):
        try:
            with open(candidate, encoding="utf-8") as handle:
                document = json.load(handle)
        except (OSError, ValueError):
            continue
        method = document.get("method") or {}
        if (_window(document) == (start, end)
                and method.get("property_tz") == expected_tz
                and method.get("data_state") == expected_state
                and document.get("auth") == "ok"
                and not document.get("gsc_error")):
            matches.append((os.path.getmtime(candidate), candidate, document))

    numerator = sum(max(0, int(row.get("impressions") or 0)) for row in rows)
    if not matches:
        return {"status": "unknown",
                "reason": "no_site_snapshot_with_matching_window_timezone_and_data_state",
                "numerator_impressions": numerator, "denominator_impressions": None,
                "coverage_pct": None}

    _, source, document = max(matches, key=lambda item: item[0])
    denominator = (document.get("page_totals") or {}).get("impressions")
    if denominator is None:
        denominator = sum(max(0, int(page.get("impressions") or 0))
                          for page in (document.get("pages") or []))
    if not denominator:
        return {"status": "unknown", "reason": "matching_site_snapshot_has_no_page_impressions",
                "numerator_impressions": numerator, "denominator_impressions": denominator,
                "coverage_pct": None, "source": os.path.basename(source)}
    return {"status": "matched_window", "reason": None,
            "numerator_impressions": numerator, "denominator_impressions": denominator,
            "coverage_pct": round(numerator / denominator * 100, 1),
            "source": os.path.basename(source), "window": {"start": start, "end": end},
            "property_tz": expected_tz, "data_state": expected_state}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--page", default="")
    parser.add_argument("--top", type=int, default=0, help="按展示排前 N 页逐页分析")
    parser.add_argument("--start", default="")
    parser.add_argument("--end", default="")
    parser.add_argument("--refresh", action="store_true")
    parser.add_argument("--out", default="", help="输出 JSON 路径；默认写入工作区缓存")
    args = parser.parse_args()
    cache = cache_path(args.out or None)

    if args.refresh or not os.path.exists(cache):
        import datetime as dt
        end = args.end or (dt.date.today() - dt.timedelta(days=2)).isoformat()
        start = args.start or (dt.date.today() - dt.timedelta(days=30)).isoformat()
        print(f"  拉取 page×query 维度 {start} ~ {end} …")
        rows = fetch(start, end)
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        with open(cache, "w", encoding="utf-8") as handle:
            json.dump({"start": start, "end": end, "property_tz": gsc_pull.PROPERTY_TZ,
                       "data_state": "all", "rows": rows}, handle, ensure_ascii=False)
        print(f"  ✅ 缓存 {len(rows)} 行 → {cache}")
    else:
        with open(cache, encoding="utf-8") as handle:
            cached = json.load(handle)
        rows = cached["rows"]
        start, end = cached.get("start"), cached.get("end")
        print(f"  使用缓存（{len(rows)} 行）；加 --refresh 重新拉")

    coverage = coverage_report(rows, start, end, site_workspace_from_env())
    if coverage["status"] == "matched_window":
        print("  ⚠️ page×query 同窗口展示覆盖率 {coverage_pct:.1f}% "
              "（{numerator_impressions}/{denominator_impressions} impressions；"
              "GSC 隐私过滤）→ 未出现的查询仍属 unknown".format(**coverage))
    else:
        print("  ⚠️ page×query 覆盖率 unknown（未找到窗口、属性时区和 dataState 均一致的全站快照）")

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
