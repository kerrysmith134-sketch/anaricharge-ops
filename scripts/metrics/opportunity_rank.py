#!/usr/bin/env python3
"""Rank page-level CTR opportunities from the latest complete GSC snapshots."""
import argparse
import datetime as dt
import glob
import json
import math
import os
from pathlib import Path
from urllib.parse import urlsplit

DEFAULT_WORKSPACE = os.environ.get("ANARICHARGE_SITE_WORKSPACE", "/Users/kerrychu/anari-charge-website")
GSC_PROPERTY = "sc-domain:anaricharge.com"
MAX_GSC_SOURCE_AGE_DAYS = 7
REPO_ROOT = Path(__file__).resolve().parents[2]
FREEZE_PATH = REPO_ROOT / "ops" / "FREEZE.json"
COHORT_RELATIVE_PATH = Path("knowledge/cohorts/2026-12.json")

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


def _valid_page_rows(rows):
    if not isinstance(rows, list):
        return False
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("page"), str):
            return False
        if _site_path(row["page"]) is None:
            return False
        clicks, impressions, position = row.get("clicks"), row.get("impressions"), row.get("position")
        if (isinstance(clicks, bool) or not isinstance(clicks, int) or clicks < 0
                or isinstance(impressions, bool) or not isinstance(impressions, int) or impressions < 0
                or clicks > impressions):
            return False
        if (isinstance(position, bool) or not isinstance(position, (int, float))
                or not math.isfinite(float(position)) or position < 0):
            return False
    return True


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
            if start_date > end_date or not _valid_page_rows(data.get("pages")):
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


def _site_path(value):
    raw = str(value or "").strip()
    if not raw:
        return None
    if "://" in raw or raw.startswith("//"):
        parsed = urlsplit(raw if "://" in raw else "https:" + raw)
        host = (parsed.hostname or "").lower()
        if host and host != "anaricharge.com" and not host.endswith(".anaricharge.com"):
            return None
        if parsed.scheme.lower() not in ("http", "https"):
            return None
    else:
        parsed = urlsplit(raw)
    return (parsed.path or "/").rstrip("/") or "/"


def aggregate_page_rows(pages, protected=(), min_imp=10):
    """Aggregate GSC page rows by normalized path (anchor/fragment variants collapse).

    2026-12-16 real-data fix: GSC page rows can include #anchor variants of the
    same page. They share one normalized path; summing them avoids duplicate
    'pages' in the join with commercial_topic_priority.
    """
    grouped = {}
    for page in pages or []:
        if not isinstance(page, dict) or not isinstance(page.get("page"), str):
            continue
        url = page["page"]
        path = _site_path(url)
        if path is None:
            continue
        if protected and path in protected:
            continue
        impressions = page.get("impressions") or 0
        g = grouped.setdefault(path, {"page": url.split("#", 1)[0], "impressions": 0,
                                      "clicks": 0, "position_weighted": 0.0})
        g["impressions"] += impressions
        g["clicks"] += page.get("clicks") or 0
        g["position_weighted"] += (page.get("position") or 100) * impressions

    rows = []
    for path, g in grouped.items():
        impressions = g["impressions"]
        if impressions < min_imp:
            continue
        position = g["position_weighted"] / impressions if impressions else 100
        clicks = g["clicks"]
        ctr = clicks / impressions if impressions else 0
        expected = expected_ctr(position)
        gap = expected - ctr
        rows.append({
            "page": g["page"], "impressions": impressions, "clicks": clicks,
            "position": round(position, 1), "ctr_pct": round(ctr * 100, 2),
            "expected_ctr_pct": round(expected * 100, 2),
            "opportunity_clicks": round(impressions * gap, 1),
            "diagnosis": ("位次太远 → 要外链/内链" if position > 20
                          else "位次尚可但 CTR 低于期望 → 改 title/meta" if gap > 0.005
                          else "表现正常"),
        })
    return rows


def load_site_policy(workspace, today, freeze_path=None):
    """Fail closed unless freeze and experiment-protection configuration are readable."""
    freeze_file = Path(freeze_path) if freeze_path else FREEZE_PATH
    cohort_file = Path(workspace) / COHORT_RELATIVE_PATH
    try:
        freeze = json.loads(freeze_file.read_text(encoding="utf-8"))
        cohort = json.loads(cohort_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("freeze/cohort protection configuration is missing or invalid: %s" % type(exc).__name__) from None
    if not isinstance(freeze, dict) or not isinstance(cohort, dict):
        raise ValueError("freeze/cohort configuration must be JSON objects")
    freeze_active = freeze.get("active")
    if not isinstance(freeze_active, bool):
        raise ValueError("freeze.active must be an explicit boolean")
    try:
        freeze_start = dt.date.fromisoformat(freeze.get("start", ""))
        freeze_end = dt.date.fromisoformat(freeze.get("end", ""))
        cohort_window = cohort.get("window")
        if not isinstance(cohort_window, dict):
            raise ValueError
        cohort_start = dt.date.fromisoformat(cohort_window.get("starts_at", ""))
        cohort_end = dt.date.fromisoformat(cohort_window.get("window_end", ""))
    except (TypeError, ValueError):
        raise ValueError("freeze/cohort date windows are invalid") from None
    if freeze_start > freeze_end or cohort_start > cohort_end:
        raise ValueError("freeze/cohort date window start is after end")
    pages = cohort.get("pages")
    if not isinstance(pages, list):
        raise ValueError("cohort.pages must be an array")
    normalized_pages = set()
    for item in pages:
        if not isinstance(item, dict):
            raise ValueError("cohort page entries must be objects")
        if item.get("excluded") is True or not item.get("patch"):
            continue
        path = _site_path(item.get("url"))
        if path is None:
            raise ValueError("active cohort page has an invalid or external URL")
        normalized_pages.add(path)
    cohort_active = cohort_start <= today <= cohort_end
    if cohort_active and not normalized_pages:
        raise ValueError("active cohort has no valid protected pages")
    freeze_is_active = freeze_active and freeze_start <= today <= freeze_end
    return {
        "freeze_active": freeze_is_active,
        "freeze_start": freeze_start.isoformat(),
        "freeze_end": freeze_end.isoformat(),
        "cohort_active": cohort_active,
        "cohort_start": cohort_start.isoformat(),
        "cohort_end": cohort_end.isoformat(),
        "protected_paths": normalized_pages if cohort_active else set(),
        "protection_config_valid": True,
        "publication_authorized": False,
    }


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
    try:
        property_today = dt.date.fromisoformat((data.get("method") or {}).get("property_today", ""))
    except (TypeError, ValueError):
        raise SystemExit("GSC property_today is missing; site change-control cannot be evaluated")
    try:
        site_policy = load_site_policy(workspace, property_today)
    except ValueError as exc:
        raise SystemExit("SITE POLICY BLOCKED: %s" % exc)
    protected = site_policy["protected_paths"]
    if site_policy["cohort_active"]:
        print("  A/B 观察期（%s~%s）：%d 个队列页已从建议中剔除" %
              (site_policy["cohort_start"], site_policy["cohort_end"], len(protected)))
    if site_policy["freeze_active"]:
        print("  R16 冻结期（至 %s）：当前输出仅供诊断，不授权网站改动" % site_policy["freeze_end"])

    rows = aggregate_page_rows(data.get("pages") or [], protected, args.min_imp)
    rows.sort(key=lambda row: -row["opportunity_clicks"])
    total = sum(max(0, row["opportunity_clicks"]) for row in rows)
    method = data.get("method") or {}
    report = {"source": source, "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
              "window": window,
              "site_policy": {
                  "freeze_active": site_policy["freeze_active"],
                  "freeze_start": site_policy["freeze_start"],
                  "freeze_end": site_policy["freeze_end"],
                  "cohort_active": site_policy["cohort_active"],
                  "cohort_start": site_policy["cohort_start"],
                  "cohort_end": site_policy["cohort_end"],
                  "protected_experiment_pages": len(protected),
                  "protection_config_valid": site_policy["protection_config_valid"],
                  "publication_authorized": False,
                  "execution_status": "deferred_by_site_freeze" if site_policy["freeze_active"]
                                      else "deferred_by_active_experiment" if site_policy["cohort_active"]
                                      else "recommendation_only_no_publish",
              },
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
    print("站点策略：%s（publication_authorized=false）" % report["site_policy"]["execution_status"])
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
