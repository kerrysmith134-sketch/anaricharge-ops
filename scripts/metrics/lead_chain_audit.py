#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only D1 → Outbox → lifecycle evidence audit.

This command never writes to D1, the lifecycle ledger, or CRM. It emits aggregate
counts only; no email, name, payload, or raw submission identifier is printed.
A successful notification is not the same as a human sales first response.
"""
import argparse
import datetime as dt
import json
import os
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)


def build_report(submissions, outbox, audits, lifecycle, days, generated_at=None):
    d1_ids = {str(r["submission_id"]) for r in submissions if r.get("submission_id")}
    ledger_ids = set(lifecycle)
    cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).date().isoformat()

    scoped_ledger = {
        sid: rec for sid, rec in lifecycle.items()
        if str(rec.get("created_at") or "")[:10] >= cutoff
    }
    scoped_ledger_ids = set(scoped_ledger)
    status_counts = {}
    for rec in scoped_ledger.values():
        status = str(rec.get("status") or "unknown")
        status_counts[status] = status_counts.get(status, 0) + 1

    pipeline_value = sum(
        int(rec.get("pipeline_value") or 0)
        for rec in scoped_ledger.values()
        if rec.get("status") in ("saqo", "won")
    )
    human_touched = 0
    first_response_hours = []
    audit_now = dt.datetime.now(dt.timezone.utc)
    for rec in scoped_ledger.values():
        response = rec.get("first_response") or {}
        if response:
            try:
                created = dt.datetime.fromisoformat(str(rec.get("created_at")).replace("Z", "+00:00"))
                responded = dt.datetime.fromisoformat(str(response.get("responded_at")).replace("Z", "+00:00"))
                if (created.tzinfo is not None and responded.tzinfo is not None
                        and responded >= created
                        and responded <= audit_now):
                    first_response_hours.append((responded - created).total_seconds() / 3600)
            except (TypeError, ValueError):
                pass
        events = rec.get("events") or []
        if any(str(event.get("by") or "").lower() not in ("", "sync", "worker", "system")
               for event in events if isinstance(event, dict)):
            human_touched += 1

    outbox_counts = {
        "%s:%s" % (r.get("kind") or "unknown", r.get("status") or "unknown"): int(r.get("n") or 0)
        for r in outbox
    }
    audit_counts = {
        str(r.get("action") or "unknown"): int(r.get("n") or 0)
        for r in audits
    }

    return {
        "generated_at": generated_at or dt.datetime.now(dt.timezone.utc).isoformat(),
        "window_days": days,
        "source_scope": "aggregate_only_no_pii",
        "d1": {
            "submissions": len(d1_ids),
            "without_lifecycle_record": len(d1_ids - ledger_ids),
            "lifecycle_record_without_d1_row": len(scoped_ledger_ids - d1_ids),
        },
        "outbox": outbox_counts,
        "audit_log": audit_counts,
        "lifecycle": {
            "records_in_window": len(scoped_ledger),
            "status_counts": status_counts,
            "saqo_and_won_pipeline_value_usd": pipeline_value,
            "records_with_operator_event": human_touched,
            "records_with_operator_attested_first_response": len(first_response_hours),
            "median_first_response_hours": round(statistics.median(first_response_hours), 2)
                if first_response_hours else None,
            "sales_first_response_evidence": "operator_attested_reference_hash_not_provider_verified",
        },
        "interpretation": {
            "notification_sent_is_not_sales_first_response": True,
            "outbox_dead_requires_operator_review": True,
            "missing_lifecycle_record_is_a_reconciliation_gap": True,
        },
    }


def collect(days):
    sys.path.insert(0, HERE)
    import d1_query
    import lead_lifecycle

    submissions = d1_query.query(
        "SELECT submission_id, created_at, form_type, status FROM submissions "
        "WHERE datetime(created_at) >= datetime('now', '-%d days') "
        "ORDER BY created_at ASC, submission_id ASC" % days
    )
    outbox = d1_query.query(
        "SELECT kind, status, COUNT(*) AS n FROM outbox "
        "WHERE tenant='anari' AND datetime(created_at) >= datetime('now', '-%d days') "
        "GROUP BY kind, status" % days
    )
    audits = d1_query.query(
        "SELECT action, COUNT(*) AS n FROM audit_log "
        "WHERE datetime(ts) >= datetime('now', '-%d days') GROUP BY action" % days
    )
    if not all(isinstance(rows, list) for rows in (submissions, outbox, audits)):
        raise RuntimeError("D1 returned a non-list result; refusing partial audit")
    lifecycle = lead_lifecycle.load()
    return build_report(submissions, outbox, audits, lifecycle, days)


def main():
    parser = argparse.ArgumentParser(description="Read-only P0 lead-chain evidence audit")
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = parser.parse_args()
    if args.days < 1 or args.days > 3650:
        parser.error("--days must be between 1 and 3650")
    try:
        report = collect(args.days)
    except Exception as exc:
        print("D1/lifecycle audit unavailable; no partial result emitted: %s: %s" %
              (type(exc).__name__, str(exc)[:240]), file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("P0 lead-chain audit · last %d days · aggregate only" % args.days)
        print("D1 submissions: %(submissions)s · missing lifecycle: %(without_lifecycle_record)s · "
              "ledger without D1: %(lifecycle_record_without_d1_row)s" % report["d1"])
        print("Outbox: " + (", ".join("%s=%s" % item for item in sorted(report["outbox"].items())) or "no rows"))
        print("Audit events: " + (", ".join("%s=%s" % item for item in sorted(report["audit_log"].items())) or "no rows"))
        print("Lifecycle: %s · SAQO/Won pipeline USD %s · operator-touched %s" % (
            report["lifecycle"]["status_counts"],
            report["lifecycle"]["saqo_and_won_pipeline_value_usd"],
            report["lifecycle"]["records_with_operator_event"],
        ))
        print("Operator-attested first response: %s records · median %s hours; not provider-verified." % (
            report["lifecycle"]["records_with_operator_attested_first_response"],
            report["lifecycle"]["median_first_response_hours"],
        ))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
