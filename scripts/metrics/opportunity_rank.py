#!/usr/bin/env python3
"""Rank page-level CTR opportunities from the latest complete GSC snapshots."""
import argparse
import datetime as dt
import glob
import json
import os
from pathlib import Path

DEFAULT_WORKSPACE = os.environ.get("ANARICHARGE_SITE_WORKSPACE", "/Users/kerrychu/anari-charge-website")
GSC_PROPERTY = "sc-domain:anaricharge.com"
MAX_GSC_SOURCE_AGE_DAYS = 7

# Position-band expected CTR assumptions are intentionally conservative heuristics.
BANDS = [
    (1, 1, 0.28), (2, 2, 0.15), (3, 3, 0.11), (4, 4, 0.08), (5, 5, 0.06),
    (6, 10, 0.035), (11, 15, 0.018), (16, 20, 0.011), (21, 30, 0.007),
    (31, 50, 0.004), (51, 100, 0.002),
]


def expected_ctr(pos):
    p = pos or 100
    for lo, hi, ctr in BANDS:
        if lo <= p <= hi:
            return ctr
    return 0.001


def _parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        stamp = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except (TypeError, ValueError, OverflowError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp.astimezone(dt.timezone.utc)


def latest_gsc(workspace, max_age_days=MAX_GSC_SOURCE_AGE_DAYS, now=None):
    """Select only fresh, complete snapshots from the exact Anari Search Console property."""
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer")
    reference = now or dt.datetime.now(dt.timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=dt.timezone.utc)
    else:
        reference = reference.astimezone(dt.timezone.utc)
    root = Path(workspace)
    files = glob.glob(str(root / "08-execution" / "gsc-*.json")) + \
            glob.glob(str(root / "08-execution" / "daily" / "gsc-*.json"))
    candidates = []
    for file_path in files:
        try:
            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                continue
            window = data.get("window") or {}
            if not isinstance(window, dict) or data.get("property") != GSC_PROPERTY:
                continue
            if not isinstance(window.get("start"), str) or not isinstance(window.get("end"), str):
                continue
            start_date = dt.date.fromisoformat(window["start"])
            end_date = dt.date.fromisoformat(window["end"])
            if start_date > end_date or not isinstance(data.get("pages"), list):
                continue
            method = data.get("method") or {}
            if not isinstance(method, dict):
                continue
            # Failed API calls and incomplete property-local dates must not look like zero-demand data.
            if data.get("auth") != "ok" or method.get("data_state") not in ("all", "final"):
                continue
            if data.get("gsc_error") or method.get("warning"):
                continue
            property_today = dt.date.fromisoformat(method.get("property_today", ""))
            if end_date >= property_today or (property_today - end_date).days > max_age_days:
                continue
            generated = _parse_timestamp(data.get("generated_at"))
            if generated is None:
                continue
            snapshot_age = (reference - generated).total_seconds() / 86400
            if snapshot_age < 0 or snapshot_age > max_age_days:
                continue
            candidates.append(((window["end"], os.path.getmtime(file_path)), data, file_path))
        except (OSError, ValueError, TypeError):
            continue
    if not candidates:
        raise SystemExit("没有可用 GSC 快照（需包含 window.end 和 pages）；先运行 scripts/gsc_pull.py")
    _, data, source = max(candidates, key=lambda item: item[0])
    return data, source


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--top", type=int, default=25)
    parser.add_argument("--min-imp", type=int, default=10)
    parser.add_argument("--workspace", default=DEFAULT_WORKSPACE,
                        help="站点工作区根目录；也可设置 ANARICHARGE_SITE_WORKSPACE")
    parser.add_argument("--out", default=None)
    args = parser.parse_args()
    if args.top < 1 or args.min_imp < 0:
        parser.error("--top must be >= 1 and --min-imp must be >= 0")

    workspace = os.path.abspath(args.workspace)
    data, source = latest_gsc(workspace)
    window = data.get("window") or {}
    # Preserve the registered 11-page experiment cohort from CTR edit recommendations.
    protected = set()
    try:
        cohort_path = os.path.join(workspace, "knowledge/cohorts/2026-12.json")
        with open(cohort_path, encoding="utf-8") as f:
            cohort = json.load(f)
        cohort_window = cohort.get("window") or {}
        start, end = cohort_window.get("starts_at"), cohort_window.get("window_end")
        import datetime as dt
        today = dt.date.today().isoformat()
        if start and end and start <= today <= end:
            protected = {x["url"] for x in cohort.get("pages", [])
                         if isinstance(x, dict) and x.get("patch") and not x.get("excluded") and x.get("url")}
            print(f"  A/B 观察期（{start}~{end}）：{len(protected)} 个队列页已从建议中剔除")
    except (OSError, ValueError, TypeError, KeyError):
        pass

    rows = []
    for page in data.get("pages") or []:
        if not isinstance(page, dict) or not isinstance(page.get("page"), str):
            continue
        url = page["page"]
        path = url.replace("https://www.anaricharge.com", "")
        if protected and path in protected:
            continue
        impressions = page.get("impressions") or 0
        if impressions < args.min_imp:
            continue
        position = page.get("position") or 100
        clicks = page.get("clicks") or 0
        ctr = clicks / impressions if impressions else 0
        expected = expected_ctr(position)
        gap = expected - ctr
        rows.append({
            "page": url, "impressions": impressions, "clicks": clicks,
            "position": round(position, 1), "ctr_pct": round(ctr * 100, 2),
            "expected_ctr_pct": round(expected * 100, 2),
            "opportunity_clicks": round(impressions * gap, 1),
            "diagnosis": ("位次太远 → 要外链/内链" if position > 20
                          else "位次尚可但 CTR 低于期望 → 改 title/meta" if gap > 0.005
                          else "表现正常"),
        })
    rows.sort(key=lambda row: -row["opportunity_clicks"])
    total = sum(max(0, row["opportunity_clicks"]) for row in rows)
    method = data.get("method") or {}
    report = {"source": source, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
              "window": window,
              "source_quality": {"auth": data.get("auth") or "legacy_unknown",
                                 "property": data.get("property"),
                                 "data_state": method.get("data_state", "unknown"),
                                 "property_tz": method.get("property_tz"),
                                 "property_today": method.get("property_today"),
                                 "warning": method.get("warning")},
              "pages_considered": len(rows),
              "total_opportunity_clicks": round(total, 1), "rows": rows}
    output = args.out or os.path.join(workspace, "08-execution/dashboard/opportunity-rank.json")
    os.makedirs(os.path.dirname(os.path.abspath(output)), exist_ok=True)
    with open(output, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
        f.write("\n")

    print(f"窗口 {window.get('start')} ~ {window.get('end')} | 考量 {len(rows)} 页 | 总机会 ≈ {total:.1f} 点击")
    print(f"{'#':>2} {'展示':>5} {'点击':>4} {'位次':>5} {'CTR%':>5} {'期望%':>5} {'机会':>5}  诊断 / 页面")
    for index, row in enumerate(rows[:args.top], 1):
        path = row["page"].replace("https://www.anaricharge.com", "")
        print(f"{index:>2} {row['impressions']:>5} {row['clicks']:>4} {row['position']:>5.1f} "
              f"{row['ctr_pct']:>5.2f} {row['expected_ctr_pct']:>5.2f} {row['opportunity_clicks']:>5.1f}  "
              f"{row['diagnosis'][:22]:24s} {path}")
    print(f"\n→ {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
