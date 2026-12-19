#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read-only Lead Fit / Intent triage and D1-to-content feedback.

Never changes lifecycle status, qualification flags, D1, Brevo, consent or outbound.
Lead Fit / Intent are not Deal Probability. SAQO remains human-confirmed.
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
from decimal import Decimal, InvalidOperation
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
WS = os.path.dirname(os.path.dirname(HERE))
DEFAULT_LEDGER = os.path.join(WS, "08-execution", "inquiry", "lifecycle.jsonl")
QUAL_KEYS = ("real_contact", "icp", "market", "need", "trigger", "accepted")
VALID_LIFECYCLE_STATUSES = {"new", "mql", "sal", "saqo", "won", "lost", "disqualified"}
CLOSED = {"won", "lost", "disqualified"}

SEGMENTS = {
    "cpo": re.compile(r"\bCPO\b|charge point operator|charging network operator|charging operator", re.I),
    "epc_integrator": re.compile(r"\bEPC\b|engineering procurement construction|system integrator|electrical contractor|turnkey integrator|installer", re.I),
    "fleet_operator": re.compile(r"\bfleet\b|bus depot|bus operator|logistics operator|truck depot|commercial vehicle operator", re.I),
    "distributor": re.compile(r"\bdistributor\b|reseller|dealer|wholesaler|channel partner", re.I),
    "energy_project_owner": re.compile(r"\butility\b|energy company|renewable energy|solar developer|\bIPP\b|power producer|project owner|property developer|real estate|parking operator|municipality", re.I),
}
PRODUCTS = {
    "dc_ev_charging": re.compile(r"DC fast charger|DC charger|EV charging|charging station|charging infrastructure|EVSE", re.I),
    "bess_energy_storage": re.compile(r"\bBESS\b|battery energy storage|energy storage system|battery storage", re.I),
    "integrated_solar_storage_charging": re.compile(r"solar[- ]?(PV|storage)|photovoltaic|solar + storage|solar,? storage", re.I),
}
SCOPE = re.compile(r"\b\d+(?:[.,]\d+)?\s*(?:kW|MW|kWh|MWh|chargers?|guns?|stations?|sites?|depots?|units?|locations?)\b|\b\d+\s*[x×]\s*\d+\b", re.I)
PROCUREMENT = re.compile(r"\b(RFP|RFQ|tender|request for quotation|request for proposal|quotation request|purchase order|procurement|contract award|budget approved|site secured|project approved|selected site|commissioning date|installation start)\b", re.I)
TIMELINE = re.compile(r"\b(within \d+ months?|next \d+ months?|Q[1-4]\s*20\d{2}|by end of (?:Q[1-4]|20\d{2}))\b", re.I)
NEGATIVE = re.compile(r"\b(no budget|not approved|no site|not selected|just researching|student project)\b", re.I)


def _txt(v):
    if v is None:
        return ""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False, sort_keys=True)
    return str(v).strip()


def parse_lifecycle_timestamp(value):
    """Parse lifecycle timestamps consistently; naive values are interpreted as UTC."""
    raw = _txt(value)
    if not raw:
        return None
    try:
        stamp = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except (TypeError, ValueError, OverflowError):
        return None
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=dt.timezone.utc)
    return stamp.astimezone(dt.timezone.utc)


def pipeline_value_usd(value):
    """Return an exact non-negative whole-USD amount or reject the record."""
    if value is None or value == "":
        value = 0
    if isinstance(value, bool):
        raise ValueError("pipeline_value must be a non-negative whole-USD amount")
    try:
        amount = Decimal(str(value).strip())
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("pipeline_value must be a non-negative whole-USD amount") from None
    if not amount.is_finite() or amount < 0 or amount != amount.to_integral_value():
        raise ValueError("pipeline_value must be a non-negative whole-USD amount")
    return int(amount)


def validate_feedback_records(records, reference=None):
    """Reject malformed/future ledger rows before cohort filtering or commercial aggregation."""
    reference = reference or dt.datetime.now(dt.timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=dt.timezone.utc)
    else:
        reference = reference.astimezone(dt.timezone.utc)
    invalid_rows = 0
    invalid_timestamps = 0
    future_timestamps = 0
    invalid_pipeline_values = 0
    unknown_statuses = 0
    for row in records:
        if not isinstance(row, dict):
            invalid_rows += 1
            continue
        stamp = parse_lifecycle_timestamp(row.get("created_at"))
        if stamp is None:
            invalid_timestamps += 1
        elif stamp > reference + dt.timedelta(minutes=5):
            future_timestamps += 1
        status = str(row.get("status") or "new")
        if status not in VALID_LIFECYCLE_STATUSES:
            unknown_statuses += 1
        try:
            pipeline_value_usd(row.get("pipeline_value", 0))
        except ValueError:
            invalid_pipeline_values += 1
    if invalid_rows or invalid_timestamps or future_timestamps or invalid_pipeline_values or unknown_statuses:
        raise ValueError(
            "lifecycle integrity failure (counts only): "
            "invalid_rows=%d; invalid_created_at=%d; future_created_at=%d; "
            "invalid_pipeline_value=%d; unknown_status=%d"
            % (invalid_rows, invalid_timestamps, future_timestamps, invalid_pipeline_values, unknown_statuses)
        )


def _all_text(row, fields):
    return " ".join(_txt(row.get(k)) for k in fields if _txt(row.get(k)))


def detect_segments(row):
    text = _all_text(row, ("company", "project_type", "project_note", "form_type"))
    return sorted(k for k, pat in SEGMENTS.items() if pat.search(text))


def detect_products(row):
    text = _all_text(row, ("project_type", "project_note"))
    return sorted(k for k, pat in PRODUCTS.items() if pat.search(text))


def intake_review_state(row):
    """Missing field is legacy-compatible; an explicit blank/unknown value is not."""
    value = row.get("intake_review")
    return "not_required" if value is None else value


def intake_review_eligible(row):
    return intake_review_state(row) in ("not_required", "approved")


def qualification_integrity_issues(row):
    """SAQO/Won statuses require all six qualification flags to be explicit True."""
    if row.get("status") not in ("saqo", "won"):
        return []
    qualification = row.get("qualification")
    if not isinstance(qualification, dict):
        qualification = {}
    return [key for key in QUAL_KEYS if qualification.get(key) is not True]


def assess_lead(row):
    """Score explicit fit and intent separately; unknown fields remain unknown."""
    q = row.get("qualification") or {}
    if not isinstance(q, dict):
        q = {}
    segments, products = detect_segments(row), detect_products(row)
    text = _all_text(row, ("company", "project_type", "project_note", "form_type"))
    scope = SCOPE.search(text)
    procurement = PROCUREMENT.search(text)
    timeline = TIMELINE.search(text)
    negative_context = bool(NEGATIVE.search(text))

    fit = {
        "verified_icp": 35 if q.get("icp") is True else 0,
        "verified_market": 20 if q.get("market") is True else 0,
        "verified_real_contact": 20 if q.get("real_contact") is True else 0,
        "target_segment_text_evidence": 15 if segments else 0,
        "product_line_text_evidence": 10 if products else 0,
    }
    intent = {
        "verified_need": 30 if q.get("need") is True else 0,
        "verified_trigger": 40 if q.get("trigger") is True else 0,
        "quantified_project_scope": 15 if scope else 0,
        "procurement_or_timeline_signal": 15 if (procurement or timeline) and not negative_context else 0,
    }
    known = [k for k in QUAL_KEYS if isinstance(q.get(k), bool)]
    missing = [k for k in QUAL_KEYS if not isinstance(q.get(k), bool)]
    coverage = round(100 * len(known) / len(QUAL_KEYS))
    intake = intake_review_state(row)
    status = row.get("status") or "new"
    eligible = intake_review_eligible(row)
    fit_score, intent_score = sum(fit.values()), sum(intent.values())
    integrity_issues = qualification_integrity_issues(row)

    if not eligible:
        priority, action = "HOLD_INTAKE_REVIEW", "先完成人工 intake 复核；不得进入销售处理或 CRM 同步。"
    elif integrity_issues:
        priority, action = "HOLD_QUALIFICATION_INTEGRITY", "SAQO/Won 记录缺少六条件完整证据；先修复账本并保留审计记录，不得进入商业反馈统计。"
    elif status in CLOSED:
        priority, action = "CLOSED_NO_AUTO_ACTION", "已结案；仅将核实过的丢失/成交原因用于反馈，不自动重开。"
    elif fit_score >= 60 and intent_score >= 60:
        priority, action = "P1_SALES_REVIEW", "优先由销售核实联系人、项目范围、触发事件和下一步；评分不代表 SAQO。"
    elif fit_score >= 40 and intent_score >= 30:
        priority, action = "P2_QUALIFICATION", "一次性补充确认项目规模、采购时间、预算/招标/选址触发点。"
    elif coverage < 34 and not segments and not products:
        priority, action = "INSUFFICIENT_EVIDENCE", "先补充公司/角色、国家、项目场景与需求；当前证据不足。"
    else:
        priority, action = "P3_MANUAL_REVIEW", "人工判断是否属于目标客户及当前产品范围；低分不能自动 disqualify。"

    negative = [k + "_explicitly_false" for k in QUAL_KEYS if q.get(k) is False]
    if negative_context:
        negative.append("captured_text_contains_negative_context")
    return {
        "submission_id": _txt(row.get("submission_id")),
        "status": status, "intake_review": intake, "intake_eligible": eligible,
        "lead_fit_score": fit_score, "lead_intent_score": intent_score,
        "score_version": "lead-priority-v1",
        "fit_components": fit, "intent_components": intent,
        "evidence_coverage_pct": coverage,
        "known_qualification_fields": known, "missing_qualification_fields": missing,
        "detected_segment_candidates": segments, "detected_product_categories": products,
        "text_evidence": {
            "quantified_scope": scope.group(0) if scope else None,
            "procurement_signal": procurement.group(0) if procurement else None,
            "timeline_signal": timeline.group(0) if timeline else None,
            "negative_context_present": negative_context,
        },
        "negative_signals": negative, "qualification_integrity_issues": integrity_issues,
        "priority": priority,
        "recommended_next_action": action,
        "sales_acceptance_confirmed": q.get("accepted") is True,
        "saqo_gate_passed": all(q.get(k) is True for k in QUAL_KEYS) and eligible,
        "not_a_deal_probability": True,
    }


def load_ledger(path):
    """Fail closed on malformed/duplicate records; never silently return a partial ledger."""
    out = {}
    if not os.path.isfile(path):
        raise FileNotFoundError("lifecycle ledger file does not exist or is not a regular file")
    with open(path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"ledger invalid at line {line_no}: {exc}") from exc
            if not isinstance(row, dict) or not isinstance(row.get("submission_id"), str) or not row["submission_id"].strip():
                raise ValueError(f"ledger line {line_no} has invalid submission_id")
            sid = row["submission_id"]
            if sid in out:
                raise ValueError(f"duplicate submission_id at line {line_no}: {sid}")
            out[sid] = row
    return out


INQUIRY_PATH_SET = {"/inquiry", "/inquiry.html", "/ru/inquiry", "/es/inquiry", "/pt/inquiry"}


def _path_key(value):
    """Normalize first-party content paths; never collapse external hosts into our site path.

    2026-12-16 real-data fix: the ledger's ``content_path`` is a JSON array of
    session page views (``[{"p": "/inquiry", "t": 1794...}]``, chronological),
    written by track.js. The original code treated the raw JSON string as one
    path and emitted a garbage key. For a content-path array we use its entry
    page (first element), which is the page that brought the visitor in.
    """
    raw = _txt(value)
    if not raw:
        return "(unknown)"
    if raw.startswith("["):
        try:
            items = json.loads(raw)
        except (TypeError, ValueError):
            items = None
        if isinstance(items, list) and items:
            first = items[0]
            if isinstance(first, dict):
                cand = first.get("p")
            elif isinstance(first, str):
                cand = first
            else:
                cand = None
            if isinstance(cand, str) and cand.strip():
                raw = cand.strip()
    is_absolute_url = "://" in raw or raw.startswith("//")
    if raw.startswith("//"):
        parsed = urlsplit("https:" + raw)
    elif "://" in raw:
        parsed = urlsplit(raw)
    else:
        parsed = urlsplit("https://placeholder.invalid/" + raw.lstrip("/"))
    host = (parsed.hostname or "").lower()
    if is_absolute_url:
        if host and host != "anaricharge.com" and not host.endswith(".anaricharge.com"):
            return "(external:%s)" % host
        if parsed.scheme.lower() not in ("http", "https") or not host:
            return "(invalid_source)"
    return (parsed.path or "/").rstrip("/") or "/"


def _same_site_path(value):
    """First-party path for an absolute URL / relative path; empty for external or invalid."""
    raw = _txt(value)
    if not raw:
        return ""
    key = _path_key(raw)
    if not key or key.startswith("(") or key.startswith("//"):
        return ""
    return key


def _content_key(row):
    """Content page for feedback: session entry page, else the same-site referrer.

    Why: the 2026-12-16 real ledger has content_path = [{"p":"/inquiry",...}]
    (the visitor landed on the form) while attr_first.referrer holds the actual
    content page (/products/aquila). Fall back only to same-site referrers and
    never to external hosts; the external-host key stays explicit.
    """
    row = row or {}
    key = _path_key(row.get("content_path"))
    if key in INQUIRY_PATH_SET or key == "(unknown)":
        first = row.get("attr_first")
        if isinstance(first, str):
            try:
                first = json.loads(first) if first.strip() else {}
            except (TypeError, ValueError):
                first = {}
        if isinstance(first, dict):
            ref_key = _same_site_path(first.get("referrer"))
            if ref_key and ref_key not in INQUIRY_PATH_SET:
                return ref_key
    return key


def _last_touch_referrer_key(row):
    """Return a normalized last-touch referrer signal, separate from page-path evidence.

    This field is useful for source diagnostics, but it is not a session content
    path and must never be used to create page-family/topic attribution.
    """
    row = row or {}
    last = row.get("attr_last")
    if isinstance(last, str):
        try:
            last = json.loads(last) if last.strip() else {}
        except (TypeError, ValueError):
            last = {}
    if not isinstance(last, dict):
        return "(unknown)"
    referrer = _txt(last.get("referrer"))
    if not referrer:
        return "(unknown)"
    try:
        return _path_key(referrer)
    except ValueError:
        # Malformed absolute URLs (for example, an invalid IPv6 authority)
        # must not make the read-only feedback report fail for the whole ledger.
        return "(invalid_source)"


def _terminal_reason(row):
    if row.get("status") not in ("lost", "disqualified"):
        return ""
    for event in reversed(row.get("events") or []):
        if isinstance(event, dict) and event.get("to") == row.get("status") and event.get("reason"):
            return _txt(event.get("note") or event.get("reason"))
    return ""


def _group(rows, key_fn):
    result = {}
    for row in rows:
        key = key_fn(row) or "(unknown)"
        g = result.setdefault(key, {"records": 0, "status_counts": {}, "saqo_current": 0, "won": 0, "lost": 0, "pipeline_usd_confirmed": 0})
        g["records"] += 1
        status = row.get("status") or "unknown"
        g["status_counts"][status] = g["status_counts"].get(status, 0) + 1
        if status in ("saqo", "won"):
            g["saqo_current"] += 1
            g["pipeline_usd_confirmed"] += pipeline_value_usd(row.get("pipeline_value", 0))
        if status == "won":
            g["won"] += 1
        if status in ("lost", "disqualified"):
            g["lost"] += 1
    return dict(sorted(result.items(), key=lambda item: (-item[1]["saqo_current"], -item[1]["records"], item[0])))


def build_feedback_report(records, days=90, as_of=None):
    """Aggregate lifecycle and content-source evidence; intentionally computes no rates."""
    if isinstance(days, bool) or not isinstance(days, int) or days < 1:
        raise ValueError("days must be a positive integer")
    rows = list(records)
    as_of = as_of or dt.datetime.now(dt.timezone.utc)
    if isinstance(as_of, dt.date) and not isinstance(as_of, dt.datetime):
        as_of = dt.datetime.combine(as_of, dt.time.min, tzinfo=dt.timezone.utc)
    if not isinstance(as_of, dt.datetime):
        raise ValueError("as_of must be a date or datetime")
    if as_of.tzinfo is None:
        as_of = as_of.replace(tzinfo=dt.timezone.utc)
    else:
        as_of = as_of.astimezone(dt.timezone.utc)
    validate_feedback_records(rows, reference=as_of)
    cutoff = as_of - dt.timedelta(days=days)
    recent = []
    for row in rows:
        stamp = parse_lifecycle_timestamp(row.get("created_at"))
        if stamp >= cutoff:
            recent.append(row)

    eligible = [r for r in recent if intake_review_eligible(r)]
    held = [r for r in recent if not intake_review_eligible(r)]
    qualification_held = [r for r in eligible if qualification_integrity_issues(r)]
    feedback_eligible = [r for r in eligible if not qualification_integrity_issues(r)]
    intake_hold_reasons = {}
    for row in held:
        raw_state = row.get("intake_review")
        reason = "empty_explicit_value" if raw_state == "" else str(raw_state or "unknown_explicit_value")
        intake_hold_reasons[reason] = intake_hold_reasons.get(reason, 0) + 1
    segments = {}
    for row in feedback_eligible:
        for name in detect_segments(row):
            g = segments.setdefault(name, {"records": 0, "saqo_current": 0, "won": 0, "lost": 0, "pipeline_usd_confirmed": 0})
            g["records"] += 1
            status = row.get("status")
            if status in ("saqo", "won"):
                g["saqo_current"] += 1
                g["pipeline_usd_confirmed"] += pipeline_value_usd(row.get("pipeline_value", 0))
            if status == "won":
                g["won"] += 1
            if status in ("lost", "disqualified"):
                g["lost"] += 1

    by_project = _group(feedback_eligible, lambda r: "|".join(detect_products(r)) or "unclassified")
    by_content = _group(feedback_eligible, lambda r: _content_key(r))
    by_last_touch_referrer = _group(
        feedback_eligible, lambda r: _last_touch_referrer_key(r)
    )
    losses = {}
    for row in feedback_eligible:
        reason = _terminal_reason(row)
        if reason:
            losses[reason] = losses.get(reason, 0) + 1
    gaps = {k: 0 for k in QUAL_KEYS}
    for row in eligible:
        q = row.get("qualification") or {}
        if not isinstance(q, dict):
            q = {}
        for k in QUAL_KEYS:
            if not isinstance(q.get(k), bool):
                gaps[k] += 1

    content_feedback = [
        {"path": key, **value,
         "sample_status": "descriptive_only" if value["records"] < 5 else "counts_only_no_conversion_rate"}
        for key, value in by_content.items()
    ]
    project_feedback = [
        {"product_category": key, **value,
         "sample_status": "descriptive_only" if value["records"] < 5 else "counts_only_no_conversion_rate"}
        for key, value in by_project.items()
    ]
    last_touch_referrer_feedback = [
        {
            "referrer_key": key,
            **value,
            "signal_type": (
                "unknown" if key == "(unknown)" else
                "external_host" if key.startswith("(external:") else
                "invalid" if key == "(invalid_source)" else
                "referrer_path"
            ),
            "evidence_class": "last_touch_referrer_only",
            "sample_status": "descriptive_only" if value["records"] < 5 else "counts_only_no_conversion_rate",
        }
        for key, value in by_last_touch_referrer.items()
    ]
    scored = [assess_lead(r) for r in recent]
    queue = [a for a in scored if a["priority"] not in (
        "HOLD_INTAKE_REVIEW", "HOLD_QUALIFICATION_INTEGRITY", "CLOSED_NO_AUTO_ACTION"
    )]
    queue.sort(key=lambda a: (-a["lead_fit_score"], -a["lead_intent_score"], a["submission_id"]))

    return {
        "generated_at": as_of.isoformat(timespec="seconds"),
        "window_days": days, "cohort_since": cutoff.isoformat(timespec="seconds"),
        "ledger_records_total": len(rows),
        "ledger_status": "empty" if not rows else "populated",
        "records_outside_window": len(rows) - len(recent),
        "cohort_status": "no_records_in_window" if not recent else "observations_present",
        "records": len(recent), "sales_eligible_records": len(eligible),
        "held_for_intake_review": len(held),
        "held_for_qualification_integrity": len(qualification_held),
        "feedback_eligible_records": len(feedback_eligible),
        "intake_review_hold_reasons": dict(sorted(intake_hold_reasons.items())),
        "status_counts_all_records": {s: sum(1 for r in recent if r.get("status") == s)
                                      for s in sorted({r.get("status") or "unknown" for r in recent})},
        "current_saqo": sum(1 for r in feedback_eligible if r.get("status") in ("saqo", "won")),
        "won": sum(1 for r in feedback_eligible if r.get("status") == "won"),
        "confirmed_pipeline_usd": sum(pipeline_value_usd(r.get("pipeline_value", 0))
                                      for r in feedback_eligible if r.get("status") in ("saqo", "won")),
        "qualification_unknown_counts": gaps,
        "segment_feedback": dict(sorted(segments.items(), key=lambda item: (-item[1]["saqo_current"], -item[1]["records"], item[0]))),
        "segment_counts_may_overlap": True,
        "project_feedback": project_feedback,
        "content_path_feedback": content_feedback,
        "last_touch_referrer_feedback": last_touch_referrer_feedback,
        "last_touch_interpretation": (
            "Last-touch referrer is a separate source-context signal. It does not prove "
            "a page was viewed, does not replace content_path/first-touch evidence, and "
            "must not be mapped to commercial page families or GSC topic coverage."
        ),
        "lost_reasons": dict(sorted(losses.items(), key=lambda item: (-item[1], item[0]))),
        "priority_review_queue": queue[:20],
        "sample_policy": {"minimum_n_for_rate": 5, "conversion_rates": "not_computed",
                          "reason": "Low or immature cohorts are descriptive; use counts and lifecycle outcomes first.",
                           "qualification_integrity": "SAQO/Won records missing any of six explicit True flags are held out of all commercial feedback."},
        "interpretation": "Lead Fit and Intent are triage scores, not Deal Probability or SAQO. Text-matched segments are candidates, not verified classifications. D1 intake and human lifecycle decisions remain authoritative."
    }


def main():
    parser = argparse.ArgumentParser(description="Read-only lead triage and content feedback.")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("score")
    p.add_argument("submission_id")
    p.add_argument("--ledger", default=DEFAULT_LEDGER)
    p.add_argument("--json", dest="json_out", default="")
    p = sub.add_parser("report")
    p.add_argument("--ledger", default=DEFAULT_LEDGER)
    p.add_argument("--days", type=int, default=90)
    p.add_argument("--json", dest="json_out", default="")
    args = parser.parse_args()
    try:
        records = load_ledger(args.ledger)
    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    if args.command == "score":
        row = records.get(args.submission_id)
        if not row:
            print("submission_id not found")
            return 1
        result = assess_lead(row)
    else:
        if args.days < 1:
            parser.error("--days must be >= 1")
        result = build_feedback_report(list(records.values()), days=args.days)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.json_out:
        os.makedirs(os.path.dirname(os.path.abspath(args.json_out)), exist_ok=True)
        with open(args.json_out, "w", encoding="utf-8") as f:
            f.write(rendered + "\n")
        print(f"wrote {args.json_out}")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
