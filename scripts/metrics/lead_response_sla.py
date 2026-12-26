#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Aggregate first human-response latency from the lifecycle ledger.

This reports operator-attested response events, not provider-verified delivery
or message content. It emits no submission identifiers or personal data.
"""
import argparse
import datetime as dt
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def parse_aware(value):
    parsed = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp has no timezone")
    return parsed.astimezone(dt.timezone.utc)


def percentile(values, p):
    if not values:
        return None
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int((len(ordered) - 1) * p + 0.999999)))
    return round(ordered[index], 2)


def build_report(records, days, now=None):
    now = now or dt.datetime.now(dt.timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    cutoff = now.astimezone(dt.timezone.utc) - dt.timedelta(days=days)
    cohort = []
    for record in records:
        try:
            created = parse_aware(record.get("created_at"))
        except (TypeError, ValueError):
            continue
        if created >= cutoff:
            cohort.append((record, created))

    durations = []
    channels = {}
    invalid = 0
    for record, created in cohort:
        response = record.get("first_response")
        if not response:
            continue
        try:
            responded = parse_aware(response.get("responded_at"))
            if responded < created:
                raise ValueError("response precedes submission")
            if responded > now.astimezone(dt.timezone.utc):
                raise ValueError("response timestamp is in the future")
            hours = (responded - created).total_seconds() / 3600
        except (AttributeError, TypeError, ValueError):
            invalid += 1
            continue
        durations.append(hours)
        channel = str(response.get("channel") or "unknown")
        channels[channel] = channels.get(channel, 0) + 1

    return {
        "schema_version": "lead-first-response-sla-v1",
        "window_days": days,
        "cohort_submissions": len(cohort),
        "operator_attested_first_responses": len(durations),
        "response_coverage_pct": round(len(durations) / len(cohort) * 100, 2) if cohort else None,
        "unresponded_or_unrecorded": len(cohort) - len(durations) - invalid,
        "invalid_response_records": invalid,
        "response_latency_hours": {
            "median": round(statistics.median(durations), 2) if durations else None,
            "p90": percentile(durations, 0.90),
            "min": round(min(durations), 2) if durations else None,
            "max": round(max(durations), 2) if durations else None,
        },
        "channels": channels,
        "evidence_limit": "operator_attested_reference_hash; not provider-verified delivery or reply content",
        "sla_target": None,
    }


def main():
    parser = argparse.ArgumentParser(description="Aggregate first human-response latency")
    parser.add_argument("--days", type=int, default=30)
    args = parser.parse_args()
    if args.days < 1 or args.days > 3650:
        parser.error("--days must be between 1 and 3650")
    try:
        import lead_lifecycle
        report = build_report(list(lead_lifecycle.load().values()), args.days)
    except Exception as exc:
        print("First-response report unavailable: %s: %s" %
              (type(exc).__name__, str(exc)[:200]), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
