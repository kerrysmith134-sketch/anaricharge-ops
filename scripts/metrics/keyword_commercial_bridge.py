#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only page-level bridge from GSC page×query demand to D1/SAQO outcomes.

Important: this joins queries to pages and pages to commercial outcomes. It does
NOT prove that a particular query caused a lead. GSC privacy filtering also
means absent query rows are unknown, not zero.
"""
import argparse
import json
import os
import sys
from urllib.parse import urlsplit
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def parse_json_value(value, default):
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str) or not value.strip():
        return default
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


ALLOWED_SITE_HOSTS = {"anaricharge.com", "www.anaricharge.com"}


def normalize_path(value):
    """Return a first-party site path; reject external or ambiguous URL values."""
    if not isinstance(value, str) or not value.strip():
        return None
    value = value.strip()
    try:
        parsed = urlsplit(value)
        if parsed.scheme or parsed.netloc:
            if parsed.scheme and parsed.scheme.lower() not in ("http", "https"):
                return None
            if not parsed.netloc:
                return None
            host = parsed.hostname
            port = parsed.port
            if (host not in ALLOWED_SITE_HOSTS or parsed.username or parsed.password
                    or port not in (None, 80, 443)):
                return None
        elif not value.startswith("/"):
            return None
        path = parsed.path
    except ValueError:
        return None
    if not path:
        return "/"
    return path.rstrip("/") or "/"


def touch_paths(submission):
    paths = set()
    for field in ("attr_first", "attr_last"):
        touch = parse_json_value(submission.get(field), {})
        if isinstance(touch, dict):
            for key in ("landing", "landing_page", "landing_url"):
                path = normalize_path(touch.get(key))
                if path:
                    paths.add(path)
    content = parse_json_value(submission.get("content_path"), [])
    if isinstance(content, list):
        for item in content:
            path = normalize_path(item if isinstance(item, str) else
                                  item.get("path") if isinstance(item, dict) else None)
            if path:
                paths.add(path)
    return paths


def build_bridge(gsc_data, submissions, lifecycle):
    if not isinstance(gsc_data, dict) or not isinstance(gsc_data.get("rows"), list):
        raise ValueError("GSC input must contain a rows array")
    window = gsc_data.get("window") or {
        "start": gsc_data.get("start"), "end": gsc_data.get("end")
    }
    if not window.get("start") or not window.get("end"):
        raise ValueError("GSC input must include start/end window")

    page_commercial = {}
    d1_by_id = {}
    for submission in submissions:
        sid = str(submission.get("submission_id") or "")
        if not sid:
            continue
        if sid in d1_by_id:
            raise ValueError("D1 input contains duplicate submission_id values")
        d1_by_id[sid] = submission
        rec = lifecycle.get(sid) or {}
        status = str(rec.get("status") or "unqualified")
        value = int(rec.get("pipeline_value") or 0) if status in ("saqo", "won") else 0
        for path in touch_paths(submission):
            agg = page_commercial.setdefault(path, {
                "d1_submissions": 0, "unqualified_or_unmatched": 0,
                "mql": 0, "sal": 0, "saqo": 0, "won": 0,
                "lost_or_disqualified": 0, "other_or_unmapped": 0,
                "pipeline_value_usd": 0,
            })
            agg["d1_submissions"] += 1
            if status in ("unqualified", "new"):
                agg["unqualified_or_unmatched"] += 1
            elif status in ("mql", "sal", "saqo", "won"):
                agg[status] += 1
            elif status in ("lost", "disqualified"):
                agg["lost_or_disqualified"] += 1
            else:
                agg["other_or_unmapped"] += 1
            agg["pipeline_value_usd"] += value

    query_rows = {}
    for row in gsc_data["rows"]:
        if not isinstance(row, dict):
            continue
        page = normalize_path(row.get("page"))
        query = str(row.get("query") or "").strip()
        if not page or not query:
            continue
        key = (page, query)
        agg = query_rows.setdefault(key, {"page": page, "query": query,
                                           "clicks": 0, "impressions": 0,
                                           "weighted_position": 0.0})
        impressions = max(0, int(row.get("impressions") or 0))
        agg["clicks"] += max(0, int(row.get("clicks") or 0))
        agg["impressions"] += impressions
        agg["weighted_position"] += float(row.get("position") or 0) * impressions

    opportunities = []
    for (page, query), row in query_rows.items():
        impressions = row["impressions"]
        opportunities.append({
            "page": page,
            "query": query,
            "gsc": {
                "clicks": row["clicks"],
                "impressions": impressions,
                "ctr_pct": round(row["clicks"] / impressions * 100, 2) if impressions else None,
                "avg_position": round(row["weighted_position"] / impressions, 2) if impressions else None,
            },
            "page_commercial_evidence": page_commercial.get(page, {
                "d1_submissions": 0, "unqualified_or_unmatched": 0,
                "mql": 0, "sal": 0, "saqo": 0, "won": 0,
                "lost_or_disqualified": 0, "other_or_unmapped": 0,
                "pipeline_value_usd": 0,
            }),
            "relationship": "page_association_only_not_query_attribution",
        })
    opportunities.sort(
        key=lambda x: (
            x["page_commercial_evidence"]["saqo"] + x["page_commercial_evidence"]["won"],
            x["gsc"]["impressions"],
        ), reverse=True
    )
    return {
        "schema_version": "keyword-commercial-bridge-v1",
        "gsc_window": window,
        "gsc_rows_received": len(gsc_data["rows"]),
        "d1_submissions_received": len(d1_by_id),
        "lifecycle_records_received": len(lifecycle),
        "opportunities": opportunities,
        "limitations": [
            "A query is associated with its ranking page, not causally attributed to a lead.",
            "Page-level D1/SAQO evidence must not be presented as query-level conversion.",
            "GSC query privacy filtering means missing queries are unknown, not zero.",
            "Content-path touch means exposure/visit path evidence, not proof of the last-click cause.",
            "A submission can touch multiple pages; page-level pipeline values are non-additive and must not be summed across pages.",
            "No pages, titles, metadata, schedules, or production records are changed.",
        ],
    }


def gsc_window_utc_bounds(gsc_data, property_tz="America/Los_Angeles"):
    window = gsc_data.get("window") or {
        "start": gsc_data.get("start"), "end": gsc_data.get("end")
    }
    try:
        start = date.fromisoformat(window["start"])
        end = date.fromisoformat(window["end"])
    except (KeyError, TypeError, ValueError):
        raise ValueError("GSC window start/end must be ISO calendar dates")
    if end < start:
        raise ValueError("GSC window end must not precede start")
    tz = ZoneInfo(property_tz)
    start_utc = datetime.combine(start, time.min, tzinfo=tz).astimezone(timezone.utc)
    end_utc = datetime.combine(end + timedelta(days=1), time.min, tzinfo=tz).astimezone(timezone.utc)
    return start_utc, end_utc


def collect(gsc_data, days=None):
    import d1_query
    import lead_lifecycle

    start_utc, end_utc = gsc_window_utc_bounds(gsc_data)
    start_sql = start_utc.strftime("%Y-%m-%d %H:%M:%S")
    end_sql = end_utc.strftime("%Y-%m-%d %H:%M:%S")
    submissions = d1_query.query(
        "SELECT submission_id, created_at, attr_first, attr_last, content_path "
        "FROM submissions WHERE datetime(created_at) >= datetime('%s') "
        "AND datetime(created_at) < datetime('%s') "
        "ORDER BY created_at ASC, submission_id ASC" % (start_sql, end_sql)
    )
    if not isinstance(submissions, list):
        raise RuntimeError("D1 returned a non-list result; refusing partial bridge")
    report = build_bridge(gsc_data, submissions, lead_lifecycle.load())
    report["d1_window_utc"] = {
        "start_inclusive": start_utc.isoformat(),
        "end_exclusive": end_utc.isoformat(),
        "timezone_conversion": "GSC property calendar days converted from America/Los_Angeles to UTC",
    }
    return report


def main():
    parser = argparse.ArgumentParser(description="Read-only GSC page-query to D1/SAQO bridge")
    parser.add_argument("--gsc-file", required=True,
                        help="page×query JSON export from scripts/knowledge/gsc_page_queries.py")
    args = parser.parse_args()
    try:
        with open(args.gsc_file, encoding="utf-8") as handle:
            gsc_data = json.load(handle)
        report = collect(gsc_data)
    except Exception as exc:
        print("Keyword/commercial bridge unavailable; no partial result emitted: %s: %s" %
              (type(exc).__name__, str(exc)[:240]), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
