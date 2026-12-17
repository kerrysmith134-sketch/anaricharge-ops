#!/usr/bin/env python3
"""Read-only commercial topic prioritization from SEO and lead-lifecycle reports.

Inputs are exported JSON reports; this script never queries D1/CRM and never mutates
source files or the website. Counts are evidence, not conversion rates or probabilities.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import re
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
PRIORITY_ORDER = {
    "P1_COMMERCIAL_PROOF": 0,
    "P2_COMMERCIAL_SIGNAL": 1,
    "P2_SEARCH_OPPORTUNITY": 2,
    "P3_DEMAND_VALIDATED": 3,
    "P3_WEAK_DEMAND_REVIEW": 4,
    "HOLD_INSUFFICIENT_EVIDENCE": 5,
}

PRODUCT_PATTERNS = {
    "dc_ev_charging": (
        r"\bdc\b.{0,24}\bcharg(?:er|ers|ing)?\b",
        r"\bev charging\b", r"\bfast charg(?:er|ers|ing)\b", r"\bcharging station\b",
        r"\bcharge point\b",
    ),
    "bess_energy_storage": (
        r"\bbess\b", r"\bbattery storage\b", r"\benergy storage\b",
        r"\bstorage system\b",
    ),
    "integrated_solar_storage_charging": (
        r"\bintegrated solar storage charging\b",
        r"\bsolar[\s/+&-]{0,24}(?:storage|bess)[\s/+&-]{0,24}(?:charging|charger|ev)\b",
        r"\bsolar-storage-charging\b", r"\bsolar plus bess\b",
    ),
}

SEGMENT_PATTERNS = {
    "cpo": (r"\bcpo\b", r"charge point operator", r"charging network operator"),
    "epc_integrator": (r"\bepc\b", r"epc contractor", r"engineering procurement construction", r"system integrator"),
    "fleet": (r"\bfleet\b", r"\bdepot\b", r"commercial vehicle fleet", r"logistics fleet"),
    "distributor": (r"\bdistributor\b", r"\breseller\b", r"\bwholesaler\b", r"channel partner"),
    "energy_project_owner": (r"\bipp\b", r"independent power producer", r"utility project", r"energy project owner", r"renewable developer"),
}


def load_json(path: str | Path) -> dict:
    p = Path(path)
    try:
        value = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read JSON {p}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{p} must contain a JSON object")
    return value


UNKNOWN_PATH_VALUES = frozenset({"", "unknown", "(unknown)", "not set", "(not set)", "n/a", "na", "null"})


def normalize_site_path(value: object) -> str | None:
    raw = str(value or "").strip()
    if raw.casefold() in UNKNOWN_PATH_VALUES:
        return None
    parsed = urlsplit(raw if "://" in raw else "https://anaricharge.com/" + raw.lstrip("/"))
    host = (parsed.hostname or "").lower()
    if host and host != "anaricharge.com" and not host.endswith(".anaricharge.com"):
        return None
    path = re.sub(r"/{2,}", "/", parsed.path or "/")
    return (path.rstrip("/") or "/").lower()


def _nonnegative_int(row: dict, key: str) -> int:
    value = row.get(key, 0)
    if value is None:
        return 0
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise ValueError(f"{key} must be a non-negative integer")
    return value


def _stats(row: dict | None) -> dict:
    row = row or {}
    return {k: _nonnegative_int(row, k) for k in
            ("records", "saqo_current", "won", "lost", "pipeline_usd_confirmed")}


def _window(value: object) -> dict | None:
    if not isinstance(value, dict):
        return None
    start, end = value.get("start"), value.get("end")
    if not isinstance(start, str) or not isinstance(end, str) or not start or not end:
        return None
    return {"start": start, "end": end}


def _text_matches(text: str, patterns: tuple[str, ...]) -> bool:
    return any(re.search(pattern, text, re.I) for pattern in patterns)


def _validate_rows(payload: dict, key: str, source: str) -> list[dict]:
    rows = payload.get(key)
    if not isinstance(rows, list):
        raise ValueError(f"{source}.{key} must be an array")
    if any(not isinstance(row, dict) for row in rows):
        raise ValueError(f"{source}.{key} contains a non-object row")
    return rows


def _lead_report_freshness(payload: dict | None, max_age_days: int,
                           as_of: dt.datetime | None = None) -> dict:
    if isinstance(max_age_days, bool) or not isinstance(max_age_days, int) or max_age_days < 0:
        raise ValueError("max_lead_report_age_days must be a non-negative integer")
    if payload is None:
        return {"status": "not_provided", "usable": False, "age_days": None,
                "generated_at": None, "max_age_days": max_age_days}
    raw = payload.get("generated_at")
    if not isinstance(raw, str) or not raw.strip():
        return {"status": "unknown_timestamp", "usable": False, "age_days": None,
                "generated_at": raw, "max_age_days": max_age_days}
    try:
        generated = dt.datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return {"status": "invalid_timestamp", "usable": False, "age_days": None,
                "generated_at": raw, "max_age_days": max_age_days}
    if generated.tzinfo is None:
        generated = generated.replace(tzinfo=dt.timezone.utc)
    else:
        generated = generated.astimezone(dt.timezone.utc)
    reference = as_of or dt.datetime.now(dt.timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=dt.timezone.utc)
    else:
        reference = reference.astimezone(dt.timezone.utc)
    age_seconds = (reference - generated).total_seconds()
    if age_seconds < 0:
        status, usable, age_days = "future_timestamp", False, None
    else:
        age_days = round(age_seconds / 86400, 2)
        usable = age_seconds <= max_age_days * 86400
        status = "fresh" if usable else "stale"
    return {"status": status, "usable": usable, "age_days": age_days,
            "generated_at": generated.isoformat(timespec="seconds"),
            "max_age_days": max_age_days}


GSC_PROPERTY = "sc-domain:anaricharge.com"
MAX_GSC_REPORT_AGE_DAYS = 7


def _gsc_artifact_quality(payload: dict, as_of: dt.datetime | None = None) -> dict:
    quality = payload.get("source_quality")
    if not isinstance(quality, dict):
        return {"status": "unknown", "usable": False}
    if quality.get("auth") != "ok":
        return {"status": "authentication_unconfirmed", "usable": False}
    if quality.get("property") != GSC_PROPERTY:
        return {"status": "wrong_property", "usable": False}
    if quality.get("warning") or quality.get("gsc_error"):
        return {"status": "incomplete_or_error", "usable": False}
    if quality.get("data_state") not in ("all", "final"):
        return {"status": "unknown_data_state", "usable": False}
    window = _window(payload.get("window"))
    if window is None:
        return {"status": "invalid_window", "usable": False}
    try:
        start_date = dt.date.fromisoformat(window["start"])
        end_date = dt.date.fromisoformat(window["end"])
        property_today = dt.date.fromisoformat(quality.get("property_today", ""))
    except (TypeError, ValueError):
        return {"status": "invalid_window_metadata", "usable": False}
    if start_date > end_date or end_date >= property_today:
        return {"status": "incomplete_window", "usable": False}
    window_age = (property_today - end_date).days
    if window_age > MAX_GSC_REPORT_AGE_DAYS:
        return {"status": "stale_window", "usable": False, "window_end_age_days": window_age}
    raw_generated = payload.get("generated_at")
    if not isinstance(raw_generated, str) or not raw_generated.strip():
        return {"status": "unknown_timestamp", "usable": False}
    try:
        generated = dt.datetime.fromisoformat(raw_generated.strip().replace("Z", "+00:00"))
    except ValueError:
        return {"status": "invalid_timestamp", "usable": False}
    if generated.tzinfo is None:
        generated = generated.replace(tzinfo=dt.timezone.utc)
    else:
        generated = generated.astimezone(dt.timezone.utc)
    reference = as_of or dt.datetime.now(dt.timezone.utc)
    if reference.tzinfo is None:
        reference = reference.replace(tzinfo=dt.timezone.utc)
    else:
        reference = reference.astimezone(dt.timezone.utc)
    age = (reference - generated).total_seconds() / 86400
    if age < 0:
        return {"status": "future_timestamp", "usable": False}
    if age > MAX_GSC_REPORT_AGE_DAYS:
        return {"status": "stale_snapshot", "usable": False, "snapshot_age_days": round(age, 2)}
    return {"status": "valid", "usable": True, "property": GSC_PROPERTY,
            "data_state": quality.get("data_state"), "snapshot_age_days": round(age, 2),
            "window_end_age_days": window_age}


def _validate_demand_source(payload: dict, as_of: dt.datetime | None = None) -> dict:
    if not isinstance(payload.get("source_quality"), dict):
        raise ValueError("demand.source_quality is required; regenerate topic_demand_gate JSON")
    quality = _gsc_artifact_quality(payload, as_of)
    if not quality.get("usable"):
        raise ValueError("demand GSC artifact is not usable: %s" % quality.get("status"))
    return payload["source_quality"]


def _index_leads(payload: dict | None) -> tuple[dict, dict, dict]:
    by_path, by_product, by_segment = {}, {}, {}
    if payload is None:
        return by_path, by_product, by_segment
    for row in _validate_rows(payload, "content_path_feedback", "leads"):
        path = normalize_site_path(row.get("path"))
        if not path:
            continue
        if path in by_path:
            raise ValueError(f"duplicate normalized content path in leads: {path}")
        by_path[path] = _stats(row)
    for row in _validate_rows(payload, "project_feedback", "leads"):
        categories = [part.strip() for part in str(row.get("product_category") or "").split("|") if part.strip()]
        for category in categories:
            current = by_product.setdefault(category, _stats(None))
            other = _stats(row)
            for key in current:
                current[key] += other[key]
    segment_feedback = payload.get("segment_feedback", {})
    if not isinstance(segment_feedback, dict):
        raise ValueError("leads.segment_feedback must be an object")
    for segment, row in segment_feedback.items():
        if not isinstance(row, dict):
            raise ValueError(f"leads.segment_feedback[{segment!r}] must be an object")
        by_segment[str(segment)] = _stats(row)
    return by_path, by_product, by_segment


def _unknown_content_path_totals(payload: dict | None) -> dict:
    """Aggregate explicitly unknown path rows without treating them as a URL."""
    totals = _stats(None)
    if payload is None:
        return totals
    for row in _validate_rows(payload, "content_path_feedback", "leads"):
        raw_path = str(row.get("path") or "").strip().casefold()
        if raw_path not in UNKNOWN_PATH_VALUES:
            continue
        stats = _stats(row)
        for key in totals:
            totals[key] += stats[key]
    return totals


def _validate_page_family_registry(payload: dict) -> dict:
    """Validate a deterministic first-party route-family registry."""
    if not isinstance(payload, dict) or payload.get("schema_version") != "commercial-page-family-registry-v1":
        raise ValueError("page registry schema_version is unsupported")
    families = payload.get("families")
    if not isinstance(families, list):
        raise ValueError("page registry families must be an array")
    exact: dict[str, str] = {}
    prefixes: list[tuple[str, str]] = []
    seen_families = set()
    for row in families:
        if not isinstance(row, dict):
            raise ValueError("page registry family rows must be objects")
        family = str(row.get("family") or "").strip()
        if not family or family in seen_families:
            raise ValueError("page registry family names must be unique and non-empty")
        seen_families.add(family)
        exact_paths = row.get("exact_paths", [])
        path_prefixes = row.get("path_prefixes", [])
        if not isinstance(exact_paths, list) or not isinstance(path_prefixes, list):
            raise ValueError(f"page registry {family}: exact_paths and path_prefixes must be arrays")
        for raw in exact_paths:
            path = normalize_site_path(raw)
            if path is None or path == "/":
                raise ValueError(f"page registry {family}: invalid exact path {raw!r}")
            if path in exact:
                raise ValueError(f"page registry exact path is assigned more than once: {path}")
            exact[path] = family
        for raw in path_prefixes:
            if not isinstance(raw, str) or not raw.startswith("/") or not raw.endswith("/"):
                raise ValueError(f"page registry {family}: prefix must start and end with '/': {raw!r}")
            path = normalize_site_path(raw)
            if path is None or path == "/":
                raise ValueError(f"page registry {family}: invalid path prefix {raw!r}")
            prefix = path + "/"
            if any(existing == prefix for existing, _ in prefixes):
                raise ValueError(f"page registry path prefix is assigned more than once: {prefix}")
            prefixes.append((prefix, family))
    prefixes.sort(key=lambda item: (-len(item[0]), item[0], item[1]))
    source = payload.get("source") if isinstance(payload.get("source"), dict) else {}
    return {
        "status": "valid",
        "source_repository": source.get("repository"),
        "source_commit": source.get("commit"),
        "family_count": len(seen_families),
        "exact_path_count": len(exact),
        "path_prefix_count": len(prefixes),
        "exact": exact,
        "prefixes": prefixes,
    }


def _classify_page_family(path: str, registry: dict) -> str | None:
    family = registry["exact"].get(path)
    if family:
        return family
    for prefix, family in registry["prefixes"]:
        if path.startswith(prefix):
            return family
    return None


def _build_commercial_page_feedback(by_path: dict, topic_paths: dict,
                                    registry: dict | None,
                                    lead_status: str) -> dict:
    if lead_status != "valid":
        return {
            "status": "lead_report_unusable",
            "lead_feedback_status": lead_status,
            "indexability_inferred": False,
            "topic_mapping_inferred": False,
            "path_count": None,
            "paths": None,
            "family_counts": None,
            "unclassified_paths": None,
        }
    if registry is None:
        return {
            "status": "registry_not_provided",
            "lead_feedback_status": "valid",
            "indexability_inferred": False,
            "topic_mapping_inferred": False,
            "path_count": len(by_path),
            "paths": [{
                "path": path,
                "page_family": None,
                "page_family_status": "registry_not_provided",
                "topic_mapping_status": "mapped_to_topic_coverage" if topic_paths.get(path) else "unmapped_to_topic_coverage",
                "topic_slugs": sorted(topic_paths.get(path, [])),
                **stats,
            } for path, stats in sorted(by_path.items())],
            "family_counts": {},
            "unclassified_paths": sorted(by_path),
        }
    entries = []
    family_counts: dict[str, dict] = {}
    unclassified = []
    for path, stats in sorted(by_path.items()):
        family = _classify_page_family(path, registry)
        topic_slugs = sorted(topic_paths.get(path, []))
        entry = {
            "path": path,
            "page_family": family,
            "page_family_status": "classified" if family else "unknown",
            "topic_mapping_status": "mapped_to_topic_coverage" if topic_slugs else "unmapped_to_topic_coverage",
            "topic_slugs": topic_slugs,
            **stats,
        }
        entries.append(entry)
        if family is None:
            unclassified.append(path)
            continue
        bucket = family_counts.setdefault(family, {
            "paths": 0, "records": 0, "saqo_current": 0, "won": 0,
            "pipeline_usd_confirmed": 0,
        })
        bucket["paths"] += 1
        for key in ("records", "saqo_current", "won", "pipeline_usd_confirmed"):
            bucket[key] += stats[key]
    source = registry or {}
    return {
        "status": "valid",
        "lead_feedback_status": "valid",
        "source_repository": source.get("source_repository"),
        "source_commit": source.get("source_commit"),
        "indexability_inferred": False,
        "topic_mapping_inferred": False,
        "path_count": len(entries),
        "paths": entries,
        "family_counts": family_counts,
        "unclassified_paths": unclassified,
    }


def _index_opportunities(payload: dict | None, as_of: dt.datetime | None = None) -> tuple[dict, dict | None, dict]:
    if payload is None:
        return {}, None, {"status": "not_provided", "usable": False}
    freshness = _gsc_artifact_quality(payload, as_of)
    if not freshness.get("usable"):
        return {}, _window(payload.get("window")), freshness
    rows = _validate_rows(payload, "rows", "opportunity")
    out = {}
    for row in rows:
        path = normalize_site_path(row.get("page"))
        if not path:
            continue
        if path in out:
            raise ValueError(f"duplicate normalized page in opportunity report: {path}")
        value = row.get("opportunity_clicks", 0)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("opportunity_clicks must be numeric")
        numeric_value = float(value)
        if not math.isfinite(numeric_value):
            raise ValueError("opportunity_clicks must be finite")
        out[path] = max(0.0, numeric_value)
    return out, _window(payload.get("window")), freshness


def _freeze_context(freeze_path: Path, cohort_path: Path, as_of: dt.date) -> dict:
    freeze = load_json(freeze_path) if freeze_path.exists() else None
    cohort = load_json(cohort_path) if cohort_path.exists() else None
    freeze_active = False
    freeze_state = "unknown"
    freeze_end = None
    if freeze is not None:
        start, end = freeze.get("start"), freeze.get("end")
        if not isinstance(start, str) or not isinstance(end, str):
            raise ValueError("freeze policy requires start and end dates")
        freeze_end = end
        freeze_active = bool(freeze.get("active")) and start <= as_of.isoformat() <= end
        freeze_state = "active" if freeze_active else "inactive"
    cohort_active, protected = False, set()
    cohort_state = "unknown"
    if cohort is not None:
        window = cohort.get("window") or {}
        start, end = window.get("starts_at"), window.get("window_end")
        if not isinstance(start, str) or not isinstance(end, str):
            raise ValueError("cohort policy requires window.starts_at and window.window_end")
        cohort_active = start <= as_of.isoformat() <= end
        cohort_state = "active" if cohort_active else "inactive"
        if cohort_active:
            for item in cohort.get("pages", []):
                if isinstance(item, dict) and not item.get("excluded"):
                    path = normalize_site_path(item.get("url"))
                    if path:
                        protected.add(path)
    return {"freeze_active": freeze_active, "freeze_state": freeze_state,
            "freeze_end": freeze_end, "cohort_active": cohort_active,
            "cohort_state": cohort_state, "protected_paths": protected}


def build_report(demand: dict, opportunity: dict | None, leads: dict | None,
                 policy: dict, demand_source: str = "(memory)",
                 opportunity_source: str | None = None, leads_source: str | None = None,
                 max_lead_report_age_days: int = 7,
                 as_of: dt.datetime | None = None,
                 page_registry: dict | None = None) -> dict:
    demand_quality = _validate_demand_source(demand, as_of)
    demand_rows = _validate_rows(demand, "rows", "demand")
    demand_window = _window(demand.get("window"))
    opportunity_map, opportunity_window, opportunity_quality = _index_opportunities(opportunity, as_of)
    alignment = "unknown"
    if demand_window and opportunity_window:
        alignment = "aligned" if demand_window == opportunity_window else "mismatch"
    use_opportunity = opportunity is not None and alignment == "aligned" and opportunity_quality.get("usable") is True
    lead_freshness = _lead_report_freshness(leads, max_lead_report_age_days, as_of)
    usable_leads = leads if lead_freshness["usable"] else None
    by_path, by_product, by_segment = _index_leads(usable_leads)
    registry_quality = _validate_page_family_registry(page_registry) if page_registry is not None else None
    results = []
    covered_paths = set()
    topic_slugs_by_path: dict[str, list[str]] = {}
    seen_slugs = set()

    for row in demand_rows:
        slug = str(row.get("slug") or "").strip()
        if not slug:
            raise ValueError("each demand row requires a non-empty slug")
        if slug in seen_slugs:
            raise ValueError(f"duplicate demand slug: {slug}")
        seen_slugs.add(slug)
        text = " ".join([slug, str(row.get("primary") or ""),
                         " ".join(str(x) for x in row.get("features", []))]).lower()
        matched_products = [k for k, patterns in PRODUCT_PATTERNS.items() if _text_matches(text, patterns)]
        matched_segments = [k for k, patterns in SEGMENT_PATTERNS.items() if _text_matches(text, patterns)]

        coverage = row.get("coverage") or []
        if not isinstance(coverage, list):
            raise ValueError(f"demand row {slug}: coverage must be an array")
        paths = []
        for item in coverage:
            if not isinstance(item, dict):
                raise ValueError(f"demand row {slug}: coverage row must be an object")
            path = normalize_site_path(item.get("url"))
            if path and path not in paths:
                paths.append(path)
        covered_paths.update(paths)
        for path in paths:
            topic_slugs_by_path.setdefault(path, []).append(slug)
        direct = [(p, by_path[p]) for p in paths if p in by_path]
        direct_stats = {k: sum(v[k] for _, v in direct) for k in _stats(None)}
        product_rows = [{"category": k, **by_product[k]} for k in matched_products if k in by_product]
        segment_rows = [{"segment": k, **by_segment[k]} for k in matched_segments if k in by_segment]
        mapped_records = sum(x["records"] for x in product_rows) + sum(x["records"] for x in segment_rows)
        mapped_outcome_signal = any(x["saqo_current"] > 0 or x["won"] > 0 for x in product_rows + segment_rows)
        direct_proof = direct_stats["saqo_current"] > 0 or direct_stats["won"] > 0
        commercial_signal = direct_stats["records"] > 0 or mapped_records > 0
        # Only exact content_path attribution can prove this topic/page generated outcomes.
        # Product/segment aggregates are related evidence, not attribution; they can overlap.
        commercial_proof = direct_proof

        opportunity_rows = []
        if use_opportunity:
            for path in paths:
                if path in opportunity_map:
                    opportunity_rows.append({"path": path, "opportunity_clicks": round(opportunity_map[path], 2)})
        opportunity_clicks = round(sum(x["opportunity_clicks"] for x in opportunity_rows), 2)
        verdict = str(row.get("verdict") or "UNKNOWN").upper()
        if commercial_proof:
            priority = "P1_COMMERCIAL_PROOF"
        elif commercial_signal:
            priority = "P2_COMMERCIAL_SIGNAL"
        elif opportunity_clicks > 0:
            priority = "P2_SEARCH_OPPORTUNITY"
        elif verdict == "PASS":
            priority = "P3_DEMAND_VALIDATED"
        elif verdict == "REVIEW":
            priority = "P3_WEAK_DEMAND_REVIEW"
        else:
            priority = "HOLD_INSUFFICIENT_EVIDENCE"

        if verdict == "FAIL":
            action = ("Do not create a new URL; assess consolidation into the listed existing coverage page(s)."
                      if paths else "Do not create a new URL until independent demand evidence is available.")
        elif commercial_proof:
            action = "Prioritize human review of the page with directly attributed SAQO/won outcomes; verify project context with Sales."
        elif mapped_outcome_signal:
            action = "Related product/segment cohorts contain SAQO/won outcomes, but they are not attributed to this topic; use only as adjacent evidence and validate page-level demand."
        elif commercial_signal:
            action = "Use the matched product/segment/content evidence to draft a human-reviewed brief; validate buyer need."
        elif opportunity_clicks > 0:
            action = "Review the existing covered page for a reversible CTR/content improvement proposal."
        elif verdict == "PASS":
            action = "Keep as a validated search-demand candidate; require product-fact and buyer-problem review before briefing."
        elif verdict == "REVIEW":
            action = "Keep in manual review; do not commission a new page on weak demand evidence alone."
        else:
            action = "Hold: collect demand, product-fit, or lifecycle evidence before allocating content effort."

        protected_by_experiment = any(p in policy["protected_paths"] for p in paths)
        if policy["freeze_active"]:
            site_action_status = "deferred_by_site_freeze"
            action += f" Site execution is deferred by the active freeze through {policy['freeze_end']}."
        elif protected_by_experiment:
            site_action_status = "deferred_by_active_experiment"
            action += " Do not change this cohort page before its registered judgement window closes."
        else:
            site_action_status = "recommendation_only_no_publish"
            action += " This report does not authorize publication or site mutation."

        results.append({
            "slug": slug, "primary": row.get("primary") or slug,
            "demand_verdict": verdict,
            "demand_evidence": {
                "focused_impressions": _nonnegative_int(row, "focused_impressions"),
                "broad_impressions": _nonnegative_int(row, "broad_impressions"),
                "coverage_impressions": _nonnegative_int(row, "coverage_impressions"),
                "top_queries": row.get("top_queries") or [],
            },
            "matched_coverage_paths": paths,
            "search_opportunity": {
                "window_alignment": alignment,
                "usable": use_opportunity,
                "matched_pages": opportunity_rows,
                "opportunity_clicks_estimate": opportunity_clicks if use_opportunity else None,
            },
            "commercial_evidence": {
                "direct_content_paths": [{"path": p, **s} for p, s in direct],
                "direct_content_totals": direct_stats,
                "matched_product_categories": product_rows,
                "matched_segments": segment_rows,
                "matched_product_and_segment_records_overlap_possible": True,
                "has_commercial_signal": commercial_signal,
                "has_commercial_proof": commercial_proof,
                "related_product_segment_outcomes_exist": mapped_outcome_signal,
            },
            "priority": priority,
            "recommended_action": action,
            "site_action_status": site_action_status,
            "experiment_protected": protected_by_experiment,
        })

    results.sort(key=lambda r: (PRIORITY_ORDER[r["priority"]],
                               -r["commercial_evidence"]["direct_content_totals"]["won"],
                               -r["commercial_evidence"]["direct_content_totals"]["saqo_current"],
                               -r["search_opportunity"]["opportunity_clicks_estimate"] if r["search_opportunity"]["opportunity_clicks_estimate"] is not None else 0,
                               -r["demand_evidence"]["focused_impressions"], r["slug"]))
    counts = {key: sum(1 for row in results if row["priority"] == key) for key in PRIORITY_ORDER}
    commercial_page_feedback = _build_commercial_page_feedback(
        by_path, topic_slugs_by_path, registry_quality,
        "valid" if usable_leads is not None else str(lead_freshness.get("status") or "unknown"),
    )
    if usable_leads is None:
        attribution_coverage = {
            "status": "lead_report_unusable",
            "topic_covered_path_count": len(covered_paths),
            "attributed_feedback_path_count": None,
            "mapped_feedback_path_count": None,
            "unmapped_direct_content_paths": None,
            "unknown_path_feedback": None,
        }
    else:
        matched_feedback_paths = set(by_path) & covered_paths
        unmapped_paths = sorted(set(by_path) - covered_paths)
        unknown_path_stats = _unknown_content_path_totals(usable_leads)
        if unmapped_paths:
            coverage_status = "unmapped_paths"
        elif unknown_path_stats["records"] > 0:
            coverage_status = "unknown_path_attribution"
        elif by_path:
            coverage_status = "all_known_paths_mapped"
        else:
            coverage_status = "no_known_attributed_paths"
        attribution_coverage = {
            "status": coverage_status,
            "topic_covered_path_count": len(covered_paths),
            "attributed_feedback_path_count": len(by_path),
            "mapped_feedback_path_count": len(matched_feedback_paths),
            "unmapped_direct_content_paths": [
                {
                    "path": path,
                    "page_family": _classify_page_family(path, registry_quality) if registry_quality else None,
                    "topic_slugs": sorted(topic_slugs_by_path.get(path, [])),
                    **by_path[path],
                } for path in unmapped_paths
            ],
            "unknown_path_feedback": unknown_path_stats,
        }
    return {
        "schema_version": "commercial-topic-priority-v1",
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "sources": {
            "demand_report": demand_source,
            "demand_window": demand_window,
            "opportunity_report": opportunity_source,
            "opportunity_window": opportunity_window,
            "opportunity_window_alignment": alignment,
            "opportunity_source_quality": opportunity_quality,
            "opportunity_data_used": use_opportunity,
            "demand_source_quality": demand_quality,
            "lead_feedback_report": leads_source,
            "lead_report_generated_at": leads.get("generated_at") if leads else None,
            "lead_report_window_days": leads.get("window_days") if leads else None,
            "lead_records_in_report": leads.get("records") if leads else None,
            "lead_sales_eligible_records": leads.get("sales_eligible_records") if leads else None,
            "lead_feedback_freshness": lead_freshness,
            "lead_feedback_usable": lead_freshness["usable"],
        },
        "site_policy": {
            "freeze_state": policy["freeze_state"],
            "freeze_active": policy["freeze_active"],
            "freeze_end": policy["freeze_end"],
            "cohort_state": policy["cohort_state"],
            "cohort_active": policy["cohort_active"],
            "publication_authorized": False,
            "source_files_mutated": False,
        },
        "priority_counts": counts,
        "attribution_coverage": attribution_coverage,
        "commercial_page_feedback": commercial_page_feedback,
        "topics": results,
        "interpretation": [
            "Priorities are evidence classes, not a synthetic probability or conversion rate.",
            "Direct content-path outcomes are stronger than text-matched product/segment aggregates.",
            "Product and segment groups can overlap; do not sum them into a unique-lead count.",
            "Lead feedback is excluded when its timestamp is missing, invalid, future-dated, or older than the configured freshness limit.",
            "Search opportunity values are unusable when demand and opportunity windows differ.",
            "Unmapped first-party content paths are surfaced separately and are never auto-assigned to a topic.",
            "Commercial page families classify known paths only; they do not infer indexability or topic attribution.",
            "Unknown path sentinels remain unattributed and are never normalized into synthetic URLs.",
            "No D1/CRM query, outreach, publication, or website mutation is performed.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Read-only SEO + lead feedback topic prioritization.")
    parser.add_argument("--demand", required=True, help="JSON output from topic_demand_gate.py --json")
    parser.add_argument("--opportunity", help="JSON output from opportunity_rank.py --out")
    parser.add_argument("--leads", help="JSON output from lead_priority.py report --json")
    parser.add_argument("--freeze", default=str(ROOT / "ops/FREEZE.json"))
    parser.add_argument("--cohort", default=str(ROOT / "knowledge/cohorts/2026-12.json"))
    parser.add_argument("--as-of", help="Override policy date (YYYY-MM-DD), mainly for reproducible tests")
    parser.add_argument("--max-lead-report-age-days", type=int, default=7,
                        help="Do not join lead feedback older than this many days (default: 7)")
    parser.add_argument("--page-registry", default=str(ROOT / "knowledge/attribution/commercial-page-family-registry.json"),
                        help="First-party route-family registry; classification is not topic attribution")
    parser.add_argument("--out", help="Write report JSON to this path; inputs remain read-only")
    args = parser.parse_args(argv)
    try:
        as_of = dt.date.fromisoformat(args.as_of) if args.as_of else dt.date.today()
        demand = load_json(args.demand)
        opportunity = load_json(args.opportunity) if args.opportunity else None
        leads = load_json(args.leads) if args.leads else None
        page_registry = load_json(args.page_registry) if args.page_registry else None
        policy = _freeze_context(Path(args.freeze), Path(args.cohort), as_of)
        if args.max_lead_report_age_days < 0:
            raise ValueError("--max-lead-report-age-days must be >= 0")
        freshness_as_of = None
        if args.as_of:
            freshness_as_of = dt.datetime.combine(
                as_of, dt.time.max, tzinfo=dt.timezone.utc
            )
        report = build_report(demand, opportunity, leads, policy,
                              str(args.demand), args.opportunity, args.leads,
                              args.max_lead_report_age_days, freshness_as_of, page_registry)
    except (ValueError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    rendered = json.dumps(report, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
        print(f"wrote {out_path}")
    else:
        print(rendered, end="")
    if args.out:
        print("priority counts: " + json.dumps(report["priority_counts"], ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
