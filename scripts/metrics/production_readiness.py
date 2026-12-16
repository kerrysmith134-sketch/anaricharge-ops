#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only production readiness checks for the Anari marketing data pipeline.

This command never prints lead PII, never writes to D1/CRM, and never changes
the source ledger or GSC snapshot. The optional live-D1 probe executes SELECT 1.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

try:
    from scripts.metrics import lead_priority
except ModuleNotFoundError:  # direct invocation: python3 scripts/metrics/production_readiness.py
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from scripts.metrics import lead_priority

ROOT = Path(__file__).resolve().parents[2]
D1_HEALTH_SCRIPT = Path(__file__).with_name("d1_auth_health.py")
VALID_STATUSES = {"new", "mql", "sal", "saqo", "won", "lost", "disqualified"}
INTAKE_ALLOWED = {"not_required", "approved"}
INTAKE_KNOWN = {"not_required", "approved", "pending", "rejected"}


def parse_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def file_metadata(path: Path, now=None):
    try:
        stat = path.stat()
    except OSError:
        return {"exists": False, "name": path.name, "bytes": None, "age_hours": None}
    reference = now or dt.datetime.now(dt.timezone.utc)
    age = (reference.timestamp() - stat.st_mtime) / 3600
    return {"exists": True, "name": path.name, "bytes": stat.st_size,
            "age_hours": round(max(0.0, age), 2)}


def check_ledger(path: Path, now=None):
    metadata = file_metadata(path, now)
    if not metadata["exists"]:
        return {"status": "missing", "ok": False, "file": metadata,
                "records": None, "status_counts": {}, "intake_counts": {},
                "saqo_integrity_anomalies": 0, "errors": ["ledger file missing"]}
    try:
        records = lead_priority.load_ledger(str(path))
    except (OSError, ValueError) as exc:
        return {"status": "invalid", "ok": False, "file": metadata,
                "records": None, "status_counts": {}, "intake_counts": {},
                "saqo_integrity_anomalies": None,
                "errors": ["ledger parse failed: %s" % type(exc).__name__]}
    status_counts = {}
    intake_counts = {}
    errors = []
    saqo_anomalies = 0
    invalid_timestamps = 0
    future_timestamps = 0
    invalid_pipeline_values = 0
    unknown_statuses = 0
    unknown_intake_states = 0
    for record in records.values():
        status = str(record.get("status") or "new")
        status_counts[status] = status_counts.get(status, 0) + 1
        if status not in VALID_STATUSES:
            unknown_statuses += 1
        raw_intake = record.get("intake_review")
        intake = "not_required" if raw_intake is None else raw_intake
        intake_label = str(intake) if intake is not None else "null"
        intake_counts[intake_label] = intake_counts.get(intake_label, 0) + 1
        if intake not in INTAKE_KNOWN:
            unknown_intake_states += 1
        created = parse_timestamp(record.get("created_at"))
        reference = now or dt.datetime.now(dt.timezone.utc)
        if created is None:
            invalid_timestamps += 1
        elif created > reference + dt.timedelta(minutes=5):
            future_timestamps += 1
        q = record.get("qualification")
        if not isinstance(q, dict):
            q = {}
        if status in ("saqo", "won") and (
            intake not in INTAKE_ALLOWED or not all(q.get(key) is True for key in lead_priority.QUAL_KEYS)
        ):
            saqo_anomalies += 1
        try:
            lead_priority.pipeline_value_usd(record.get("pipeline_value", 0))
        except ValueError:
            invalid_pipeline_values += 1
    if unknown_statuses:
        errors.append("unknown lifecycle statuses: %d" % unknown_statuses)
    if unknown_intake_states:
        errors.append("unknown intake_review states: %d" % unknown_intake_states)
    if invalid_timestamps:
        errors.append("invalid or missing created_at values: %d" % invalid_timestamps)
    if future_timestamps:
        errors.append("future created_at values beyond 5-minute clock skew: %d" % future_timestamps)
    if invalid_pipeline_values:
        errors.append("invalid pipeline_value values; expected finite non-negative whole USD: %d" % invalid_pipeline_values)
    if saqo_anomalies:
        errors.append("SAQO/Won rows failing intake or six-condition integrity: %d" % saqo_anomalies)
    warnings = []
    if not records:
        warnings.append("lifecycle ledger is empty; no lead, SAQO or pipeline outcome sample is available")
    return {
        "status": "ok" if not errors else "integrity_failed",
        "ok": not errors,
        "file": metadata,
        "records": len(records),
        "status_counts": dict(sorted(status_counts.items())),
        "intake_counts": dict(sorted(intake_counts.items())),
        "saqo_integrity_anomalies": saqo_anomalies,
        "invalid_created_at": invalid_timestamps,
        "future_created_at": future_timestamps,
        "invalid_pipeline_values": invalid_pipeline_values,
        "unknown_statuses": unknown_statuses,
        "unknown_intake_states": unknown_intake_states,
        "warnings": warnings,
        "errors": errors,
    }


def check_gsc_snapshot(path: Path, max_age_days=7, now=None, require_genai=False):
    metadata = file_metadata(path, now)
    if not metadata["exists"]:
        return {"status": "missing", "ok": False, "file": metadata,
                "genai_status": "unknown", "genai_kpi_eligible": False,
                "errors": ["GSC snapshot missing"]}
    try:
        snapshot = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"status": "invalid", "ok": False, "file": metadata,
                "genai_status": "unknown", "genai_kpi_eligible": False,
                "errors": ["GSC snapshot JSON invalid"]}
    if not isinstance(snapshot, dict):
        return {"status": "invalid", "ok": False, "file": metadata,
                "genai_status": "unknown", "genai_kpi_eligible": False,
                "errors": ["GSC snapshot must be an object"]}
    errors = []
    warnings = []
    if snapshot.get("property") != "sc-domain:anaricharge.com":
        errors.append("GSC property is not sc-domain:anaricharge.com")
    if snapshot.get("auth") != "ok":
        errors.append("GSC authentication is not confirmed")
    if snapshot.get("gsc_error"):
        errors.append("GSC API error is present")
    method = snapshot.get("method")
    if not isinstance(method, dict):
        errors.append("GSC method metadata missing")
        method = {}
    if method.get("data_state") not in ("all", "final"):
        errors.append("GSC data_state is missing or unknown")
    if method.get("warning"):
        errors.append("GSC date window is incomplete")
    window = snapshot.get("window")
    window_age_days = None
    if not isinstance(window, dict):
        errors.append("GSC date window missing")
    else:
        try:
            start = dt.date.fromisoformat(window.get("start", ""))
            end = dt.date.fromisoformat(window.get("end", ""))
            property_today = dt.date.fromisoformat(method.get("property_today", ""))
            if start > end:
                errors.append("GSC date window start is after end")
            if end >= property_today:
                errors.append("GSC window reaches property-local today or a future date")
            else:
                window_age_days = (property_today - end).days
                if window_age_days > 7:
                    errors.append("GSC window end is stale (%d days; maximum 7)" % window_age_days)
        except (TypeError, ValueError):
            errors.append("GSC date window or method.property_today is invalid")
    if not isinstance(snapshot.get("queries"), list) or not isinstance(snapshot.get("pages"), list):
        errors.append("GSC query/page arrays missing")
    generated = parse_timestamp(snapshot.get("generated_at"))
    reference = now or dt.datetime.now(dt.timezone.utc)
    if generated is None:
        errors.append("GSC generated_at is missing or invalid")
        age_days = None
    else:
        age_days = round((reference - generated).total_seconds() / 86400, 2)
        if age_days < 0:
            errors.append("GSC snapshot timestamp is in the future")
        elif age_days > max_age_days:
            errors.append("GSC snapshot is older than %d days" % max_age_days)
    ai = snapshot.get("generative_ai")
    ai_status = "missing"
    ai_eligible = False
    if isinstance(ai, dict):
        ai_status = str(ai.get("status") or "unknown")
        quality = ai.get("data_quality")
        totals = ai.get("property_totals")
        quality = quality if isinstance(quality, dict) else {}
        totals = totals if isinstance(totals, dict) else {}
        ai_eligible = (
            ai_status == "ok"
            and ai.get("scope") == "generativeAi"
            and ai.get("type") == "web"
            and quality.get("kpi_eligible") is True
            and totals.get("row_status") == "rows_returned"
        )
        if ai_status == "ok" and not ai_eligible:
            warnings.append("GenAI Search returned no KPI-eligible observations")
        elif ai_status != "ok":
            warnings.append("GenAI Search status: %s" % ai_status)
    else:
        warnings.append("GenAI Search section missing from snapshot")
    if require_genai and not ai_eligible:
        errors.append("GenAI Search is required but has no KPI-eligible observations")
    ok = not errors
    return {
        "status": "ok" if ok else "integrity_failed",
        "ok": ok,
        "file": metadata,
        "window": window if isinstance(window, dict) else None,
        "data_state": method.get("data_state"),
        "generated_age_days": age_days,
        "window_end_age_days": window_age_days,
        "property": snapshot.get("property"),
        "query_rows": len(snapshot["queries"]) if isinstance(snapshot.get("queries"), list) else None,
        "page_rows": len(snapshot["pages"]) if isinstance(snapshot.get("pages"), list) else None,
        "genai_status": ai_status,
        "genai_kpi_eligible": ai_eligible,
        "warnings": warnings,
        "errors": errors,
    }


def check_live_d1(site_workspace: Path, timeout=120):
    if not site_workspace.is_dir():
        return {"status": "workspace_missing", "ok": False, "live_read_ok": False,
                "level": "UNKNOWN", "errors": ["site workspace directory missing"]}
    if not D1_HEALTH_SCRIPT.is_file():
        return {"status": "checker_missing", "ok": False, "live_read_ok": False,
                "level": "UNKNOWN", "errors": ["D1 health checker missing"]}
    env = dict(os.environ)
    env["ANARICHARGE_SITE_WORKSPACE"] = str(site_workspace.resolve())
    try:
        proc = subprocess.run(
            [sys.executable, str(D1_HEALTH_SCRIPT), "--workspace", str(site_workspace), "--json"],
            capture_output=True, text=True, timeout=timeout, env=env, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "probe_failed", "ok": False, "live_read_ok": False,
                "level": "UNKNOWN", "errors": ["D1 probe failed: %s" % type(exc).__name__]}
    try:
        payload = json.loads(proc.stdout)
    except (json.JSONDecodeError, TypeError):
        return {"status": "invalid_response", "ok": False, "live_read_ok": False,
                "level": "UNKNOWN", "errors": ["D1 health checker returned invalid JSON"]}
    if not isinstance(payload, dict):
        return {"status": "invalid_response", "ok": False, "live_read_ok": False,
                "level": "UNKNOWN", "errors": ["D1 health checker response must be a JSON object"]}
    level = payload.get("level")
    live_read_ok = payload.get("live_read_ok") is True
    ok = level == "OK" and live_read_ok and proc.returncode == 0
    status = "ok" if ok else "degraded" if live_read_ok else "down"
    return {
        "status": status, "ok": ok, "live_read_ok": live_read_ok,
        "level": level,
        "oauth": payload.get("oauth"),
        "token": payload.get("token"),
        "token_path": payload.get("token_path"),
        "errors": [] if ok else ["D1 live status is %s" % (level or "unknown")],
    }


def build_report(ledger_path: Path, gsc_path: Path, site_workspace: Path | None = None,
                 probe_d1=False, max_age_days=7, require_genai=False, now=None):
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_age_days must be a non-negative integer")
    ledger = check_ledger(ledger_path, now)
    gsc = check_gsc_snapshot(gsc_path, max_age_days, now, require_genai)
    d1 = check_live_d1(site_workspace) if probe_d1 and site_workspace else {
        "status": "not_requested", "ok": False, "live_read_ok": False,
        "level": "NOT_PROBED", "errors": ["live D1 probe was not requested"],
    }
    if probe_d1 and site_workspace is None:
        d1 = {"status": "workspace_missing", "ok": False, "live_read_ok": False,
              "level": "UNKNOWN", "errors": ["--site-workspace is required with --probe-d1"]}
    production_go = ledger["ok"] and gsc["ok"] and d1["ok"]
    blockers = []
    for name, check in (("ledger", ledger), ("gsc", gsc), ("d1_live", d1)):
        if not check["ok"]:
            blockers.extend("%s: %s" % (name, item) for item in check.get("errors", []))
    return {
        "schema_version": "anari-production-readiness-v1",
        "generated_at": (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds"),
        "mode": "live_smoke" if probe_d1 else "offline_preflight",
        "production_go": production_go,
        "checks": {"lifecycle_ledger": ledger, "gsc_snapshot": gsc, "d1_live_read": d1},
        "blockers": blockers,
        "safety": {
            "read_only": True,
            "lead_pii_emitted": False,
            "d1_mutations": False,
            "crm_mutations": False,
            "website_mutations": False,
            "production_go_requires_live_d1": True,
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only preflight for live GSC/D1/lead data.")
    parser.add_argument("--ledger", required=True, help="path to lifecycle.jsonl (never copied or modified)")
    parser.add_argument("--gsc-snapshot", required=True, help="path to a GSC snapshot JSON from gsc_pull.py")
    parser.add_argument("--site-workspace", help="website checkout containing .tools/.secrets for D1 live probe")
    parser.add_argument("--probe-d1", action="store_true", help="execute a read-only Cloudflare D1 SELECT 1")
    parser.add_argument("--max-gsc-age-days", type=int, default=7)
    parser.add_argument("--require-genai", action="store_true")
    parser.add_argument("--out", help="optional JSON output file")
    args = parser.parse_args(argv)
    try:
        report = build_report(
            Path(args.ledger), Path(args.gsc_snapshot),
            Path(args.site_workspace) if args.site_workspace else None,
            args.probe_d1, args.max_gsc_age_days, args.require_genai,
        )
    except (ValueError, OSError) as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        print("wrote %s" % out_path)
        print("production_go=%s blockers=%d" % (report["production_go"], len(report["blockers"])))
    else:
        print(rendered, end="")
    return 0 if report["production_go"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
