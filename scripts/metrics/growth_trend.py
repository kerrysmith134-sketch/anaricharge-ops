#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""growth_trend.py — GSC growth control loop (read-only).

Reads complete GSC weeks, fails closed on missing/invalid pulls, compares
organic performance with the operating targets, and separates CTR and
visibility opportunities. It never edits or publishes website pages.

Usage:
  python3 scripts/metrics/growth_trend.py --weeks 8
  python3 scripts/metrics/growth_trend.py --weeks 8 --json

Exit codes:
  0 = report generated, no threshold alerts
  2 = report generated, growth/churn threshold alerts present
  3 = report could not be generated from trustworthy inputs
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

# The growth monitor reads the AnariCharge website workspace (not this Ops
# repository). Keep the historical macOS path as a backwards-compatible default,
# but allow Linux/CI/other operators to provide the workspace explicitly.
WORKSPACE_ENV = "ANARI_WEBSITE_WORKSPACE"
DEFAULT_WORKSPACE = Path("/Users/kerrychu/anari-charge-website")


def resolve_workspace(environ=None) -> Path:
    """Resolve the website workspace from an explicit environment override."""
    environ = os.environ if environ is None else environ
    configured = (environ.get(WORKSPACE_ENV) or "").strip()
    return Path(configured).expanduser() if configured else DEFAULT_WORKSPACE


WS = resolve_workspace()
SITE = WS / "06-site/anari-new-site"
DAILY = WS / "08-execution/daily"
OUT_MD = WS / "08-execution/tech/trend/growth-trend.md"
OUT_JSON = WS / "08-execution/tech/trend/growth-trend.json"
COHORT_FILE = WS / "knowledge/cohorts/2026-12.json"
FREEZE_FILE = WS / "ops/FREEZE.json"
AGE_CACHE = WS / "ops/page-age.json"
PROPERTY_TZ = ZoneInfo("America/Los_Angeles")

# User operating targets: independent targets, not a promise of ranking outcomes.
TARGET_IMPRESSIONS_PER_DAY = 1000.0
TARGET_CTR_PCT = 5.0
TH_WOW_IMPR = -0.12
TH_WOW_CLICK = -0.30
TH_POS = 2.0
TH_CHURN_PAGES = 60
TH_CHURN_EDITS = 150
MIN_OPPORTUNITY_IMPRESSIONS = 20
LOW_CTR_PCT = 2.0


class DataQualityError(RuntimeError):
    """The requested GSC window is missing, incomplete, or untrustworthy."""


def validate_workspace() -> None:
    """Fail early when the configured website workspace is absent or incomplete."""
    required = {
        "scripts/gsc_pull.py": WS / "scripts/gsc_pull.py",
        "06-site/anari-new-site/site": SITE / "site",
        "knowledge/cohorts/2026-12.json": COHORT_FILE,
        "ops/FREEZE.json": FREEZE_FILE,
    }
    configured = os.environ.get(WORKSPACE_ENV, "").strip()
    if configured and not WS.is_absolute():
        raise DataQualityError(
            f"{WORKSPACE_ENV} must be an absolute path; received {configured!r}"
        )
    missing = [
        label for label, path in required.items()
        if not (path.is_file() if label.endswith(".py") or label.endswith(".json") else path.is_dir())
    ]
    if missing:
        configured = os.environ.get(WORKSPACE_ENV, "").strip()
        hint = (
            f" Set {WORKSPACE_ENV} to the absolute path of the AnariCharge website workspace."
            if not configured else ""
        )
        raise DataQualityError(
            f"Website workspace is incomplete at {WS}: missing {', '.join(missing)}.{hint}"
        )


def pt_today() -> dt.date:
    return dt.datetime.now(PROPERTY_TZ).date()


def week_windows(n: int, as_of: dt.date | None = None) -> list[tuple[dt.date, dt.date]]:
    """Return complete Monday-Sunday windows ending at least T+2 in the past.

    GSC's most recent 1-2 days can be provisional. The trend monitor therefore
    uses only weeks whose Sunday is no later than property-date minus two days.
    """
    if n < 2:
        raise ValueError("--weeks must be at least 2 to calculate a trend")
    day = as_of or pt_today()
    eligible_day = day - dt.timedelta(days=2)
    days_since_sunday = (eligible_day.weekday() + 1) % 7
    last_sunday = eligible_day - dt.timedelta(days=days_since_sunday)
    windows = []
    for offset in range(n - 1, -1, -1):
        end = last_sunday - dt.timedelta(days=7 * offset)
        windows.append((end - dt.timedelta(days=6), end))
    return windows


def run_checked(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        args, cwd=str(cwd), capture_output=True, text=True, timeout=300, check=False
    )


def ensure_pull(start: dt.date, end: dt.date) -> Path:
    """Fetch one GSC week if absent. A failed API pull is never a zero-traffic week."""
    DAILY.mkdir(parents=True, exist_ok=True)
    path = DAILY / f"gsc-wk-{end.isoformat()}.json"
    if not path.exists():
        command = [
            sys.executable, str(WS / "scripts/gsc_pull.py"),
            "--start", start.isoformat(), "--end", end.isoformat(),
            "--out", str(path), "--data-state", "all", "--tz", "America/Los_Angeles",
        ]
        result = run_checked(command, WS)
        if result.returncode != 0:
            detail = (result.stderr or result.stdout or "no diagnostic returned").strip()[-800:]
            raise DataQualityError(
                f"GSC pull failed for {start}..{end} (exit {result.returncode}): {detail}"
            )
    if not path.is_file():
        raise DataQualityError(f"GSC pull did not create the expected file: {path}")
    return path


def load(path: Path, expected_window: tuple[dt.date, dt.date] | None = None) -> dict[str, Any]:
    """Load only a successful, structurally complete GSC API snapshot."""
    try:
        with path.open(encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise DataQualityError(f"Cannot read GSC snapshot {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise DataQualityError(f"{path.name}: snapshot root must be a JSON object")
    if data.get("auth") != "ok":
        raise DataQualityError(f"{path.name}: GSC authentication is not confirmed")
    if data.get("gsc_error"):
        raise DataQualityError(f"{path.name}: GSC API error: {data['gsc_error']}")
    window = data.get("window")
    totals = data.get("page_totals")
    pages = data.get("pages")
    if not isinstance(window, dict) or not isinstance(totals, dict) or not isinstance(pages, list):
        raise DataQualityError(f"{path.name}: missing window, page_totals, or pages")
    if not {"start", "end"} <= set(window):
        raise DataQualityError(f"{path.name}: invalid date window")
    if expected_window:
        expected = {"start": expected_window[0].isoformat(), "end": expected_window[1].isoformat()}
        if window.get("start") != expected["start"] or window.get("end") != expected["end"]:
            raise DataQualityError(
                f"{path.name}: date window mismatch; expected {expected}, got {window}"
            )
    try:
        clicks = int(totals["clicks"])
        impressions = int(totals["impressions"])
    except (KeyError, TypeError, ValueError) as exc:
        raise DataQualityError(f"{path.name}: page_totals lacks numeric clicks/impressions") from exc
    if clicks < 0 or impressions < 0 or clicks > impressions:
        raise DataQualityError(f"{path.name}: impossible page_totals clicks/impressions")
    for index, page in enumerate(pages):
        if not isinstance(page, dict) or not isinstance(page.get("page"), str):
            raise DataQualityError(f"{path.name}: malformed page row at index {index}")
        try:
            p_clicks = int(page.get("clicks") or 0)
            p_impressions = int(page.get("impressions") or 0)
        except (TypeError, ValueError) as exc:
            raise DataQualityError(f"{path.name}: invalid metrics on page row {index}") from exc
        if p_clicks < 0 or p_impressions < 0 or p_clicks > p_impressions:
            raise DataQualityError(f"{path.name}: impossible page metrics on row {index}")
    data["page_totals"]["clicks"] = clicks
    data["page_totals"]["impressions"] = impressions
    return data


def normalize_path(url: str) -> str:
    value = url.split("#", 1)[0].split("?", 1)[0]
    for prefix in ("https://www.anaricharge.com", "https://anaricharge.com",
                   "http://www.anaricharge.com", "http://anaricharge.com"):
        if value.startswith(prefix):
            value = value[len(prefix):]
            break
    if not value.startswith("/"):
        value = "/" + value
    return value.rstrip("/") or "/"


def group_of(url: str) -> str:
    path = normalize_path(url)
    if path == "/":
        return "home"
    parts = path.strip("/").split("/")
    if parts[0] in ("es", "ru", "pt"):
        return "/".join(parts[:2]) if len(parts) > 1 else parts[0]
    return parts[0]


def page_metrics(data: dict[str, Any]) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for row in data.get("pages") or []:
        path = normalize_path(row["page"])
        item = result.setdefault(path, {
            "impressions": 0, "clicks": 0, "position_weight": 0.0,
            "position_impressions": 0,
        })
        impressions = int(row.get("impressions") or 0)
        clicks = int(row.get("clicks") or 0)
        item["impressions"] += impressions
        item["clicks"] += clicks
        position = row.get("position")
        if position is not None:
            item["position_weight"] += float(position) * impressions
            item["position_impressions"] += impressions
    for item in result.values():
        imp = item["impressions"]
        pos_imp = item["position_impressions"]
        item["ctr_pct"] = round(item["clicks"] / imp * 100, 2) if imp else None
        item["position"] = round(item["position_weight"] / pos_imp, 1) if pos_imp else None
        item.pop("position_weight", None)
        item.pop("position_impressions", None)
    return result




def page_repo_file(path: str) -> str | None:
    """Resolve a GSC path to the source file in the local website Git mirror."""
    relative = normalize_path(path).strip("/")
    base = SITE / "site"
    candidates = (
        [base / "index.html"] if not relative else [
            base / relative / "index.html",
            base / f"{relative}.html",
            base / relative,
        ]
    )
    for candidate in candidates:
        if candidate.is_file():
            try:
                return candidate.relative_to(SITE).as_posix()
            except ValueError:
                return None
    return None


def first_commit_date(path: str, cache: dict[str, str]) -> dt.date | None:
    """Read the first-added date for a page; cache it to avoid repeated Git history scans."""
    relfile = page_repo_file(path)
    if not relfile:
        return None
    if relfile not in cache:
        try:
            result = run_checked(
                ["git", "log", "--diff-filter=A", "--format=%ad", "--date=short",
                 "--reverse", "--", relfile],
                SITE,
            )
            if result.returncode != 0:
                cache[relfile] = ""
            else:
                cache[relfile] = next(
                    (line.strip() for line in result.stdout.splitlines() if line.strip()), ""
                )
        except (OSError, subprocess.TimeoutExpired):
            cache[relfile] = ""
    try:
        return dt.date.fromisoformat(cache[relfile]) if cache.get(relfile) else None
    except ValueError:
        return None


def load_age_cache() -> dict[str, str]:
    try:
        value = json.loads(AGE_CACHE.read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}


def age_cohort_metrics(
    pages: dict[str, dict[str, Any]],
    window_end: dt.date,
    age_cache: dict[str, str],
) -> dict[str, dict[str, Any]]:
    """Separate page exposure by age at the end of the measured GSC window."""
    acc = {
        "mature_ge14d": {"pages": 0, "impressions": 0, "clicks": 0, "position_weight": 0.0, "position_impressions": 0},
        "new_lt14d": {"pages": 0, "impressions": 0, "clicks": 0, "position_weight": 0.0, "position_impressions": 0},
        "unknown_age": {"pages": 0, "impressions": 0, "clicks": 0, "position_weight": 0.0, "position_impressions": 0},
    }
    for path, values in pages.items():
        created = first_commit_date(path, age_cache)
        age_days = (window_end - created).days if created else None
        bucket = (
            "unknown_age" if age_days is None or age_days < 0
            else "new_lt14d" if age_days < 14
            else "mature_ge14d"
        )
        values["age_days_at_window_end"] = age_days
        values["age_cohort"] = bucket
        item = acc[bucket]
        item["pages"] += 1
        item["impressions"] += values["impressions"]
        item["clicks"] += values["clicks"]
        if values["position"] is not None:
            item["position_weight"] += values["position"] * values["impressions"]
            item["position_impressions"] += values["impressions"]

    total_impressions = sum(item["impressions"] for item in acc.values())
    for item in acc.values():
        imp = item["impressions"]
        pos_imp = item["position_impressions"]
        item["ctr_pct"] = round(item["clicks"] / imp * 100, 2) if imp else None
        item["position"] = round(item["position_weight"] / pos_imp, 1) if pos_imp else None
        item["impression_share_pct"] = round(imp / total_impressions * 100, 1) if total_impressions else 0.0
        item.pop("position_weight", None)
        item.pop("position_impressions", None)
    return acc


def git_churn(start: dt.date, end: dt.date) -> dict[str, Any]:
    """Page changes are supplementary; an unavailable Git mirror is reported as unavailable."""
    result = run_checked(
        ["git", "log", "--name-only", "--format=",
         f"--since={start.isoformat()} 00:00", f"--until={end.isoformat()} 23:59"],
        SITE,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "git log failed").strip()[-300:]
        return {"available": False, "error": detail}
    files = [line.strip() for line in result.stdout.splitlines()
             if line.strip().startswith("site/") and line.strip().endswith(".html")]
    return {
        "available": True,
        "files_changed": len(set(files)),
        "edits": len(files),
        "home_edits": sum(1 for item in files if item == "site/index.html"),
    }


def load_cohort_holds(as_of: dt.date) -> set[str]:
    """Keep pages in the registered title-test observation window out of new edits."""
    try:
        cohort = json.loads(COHORT_FILE.read_text(encoding="utf-8"))
        window = cohort.get("window") or {}
        start = dt.date.fromisoformat(window["starts_at"])
        end = dt.date.fromisoformat(window["window_end"])
        if start <= as_of <= end:
            return {
                normalize_path(page["url"])
                for page in cohort.get("pages") or []
                if page.get("patch") and not page.get("excluded")
            }
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        # Missing/invalid experiment metadata must not cause us to release a hold.
        raise DataQualityError(
            f"Cannot verify the registered title-test hold file {COHORT_FILE}: {exc}"
        ) from exc
    return set()



def load_site_freeze(as_of: dt.date) -> dict[str, Any]:
    """Read the approved site freeze; malformed state must fail closed."""
    try:
        raw = json.loads(FREEZE_FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict) or not isinstance(raw.get("active"), bool):
            raise ValueError("freeze root or active flag is invalid")
        start = dt.date.fromisoformat(raw["start"])
        end = dt.date.fromisoformat(raw["end"])
        if end < start:
            raise ValueError("freeze end precedes start")
        measurement = raw.get("measurement")
        if not isinstance(measurement, dict):
            raise ValueError("freeze measurement must be an object")
        review_on = dt.date.fromisoformat(measurement["review_on"])
        allowed = raw.get("allow_during_freeze")
        blocked = raw.get("blocked_during_freeze")
        if not isinstance(allowed, list) or not isinstance(blocked, list):
            raise ValueError("freeze allow/blocked rules must be arrays")
        in_window = start <= as_of <= end
        active = raw["active"] and in_window
        state = "active" if active else (
            "scheduled" if raw["active"] and as_of < start else
            "expired" if raw["active"] and as_of > end else "inactive"
        )
        return {
            "active": active,
            "declared_active": raw["active"],
            "state": state,
            "start": start.isoformat(),
            "end": end.isoformat(),
            "deferred_until": (end + dt.timedelta(days=1)).isoformat(),
            "review_on": review_on.isoformat(),
            "reason": str(raw.get("reason") or ""),
            "allow_during_freeze": [str(item) for item in allowed],
            "blocked_during_freeze": [str(item) for item in blocked],
            "approved_by": str(raw.get("approved_by") or ""),
        }
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError, KeyError, TypeError) as exc:
        raise DataQualityError(
            f"Cannot verify the approved site freeze file {FREEZE_FILE}: {exc}"
        ) from exc


def build_week_record(
    start: dt.date,
    end: dt.date,
    data: dict[str, Any],
    previous: dict[str, dict[str, Any]] | None = None,
    age_cache: dict[str, str] | None = None,
) -> dict[str, Any]:
    totals = data["page_totals"]
    days = (end - start).days + 1
    clicks = totals["clicks"]
    impressions = totals["impressions"]
    ctr = round(clicks / impressions * 100, 2) if impressions else 0.0
    pages = page_metrics(data)
    age_cohorts = age_cohort_metrics(pages, end, age_cache if age_cache is not None else {})

    group_acc = collections.defaultdict(lambda: {"impressions": 0, "clicks": 0, "pages": 0})
    for path, values in pages.items():
        group = group_of(path)
        group_acc[group]["impressions"] += values["impressions"]
        group_acc[group]["clicks"] += values["clicks"]
        group_acc[group]["pages"] += 1
    groups = {}
    for name, values in group_acc.items():
        groups[name] = {
            **values,
            "share_pct": round(values["impressions"] / impressions * 100, 1) if impressions else 0.0,
            "ctr_pct": round(values["clicks"] / values["impressions"] * 100, 2)
            if values["impressions"] else None,
        }

    changed_pages = []
    if previous is not None:
        for path in set(pages) | set(previous):
            now = pages.get(path, {"impressions": 0, "clicks": 0, "position": None, "ctr_pct": None})
            before = previous.get(path, {"impressions": 0, "clicks": 0, "position": None, "ctr_pct": None})
            delta = now["impressions"] - before["impressions"]
            if delta:
                changed_pages.append({
                    "path": path,
                    "impressions": now["impressions"],
                    "previous_impressions": before["impressions"],
                    "delta_impressions": delta,
                    "clicks": now["clicks"],
                    "ctr_pct": now["ctr_pct"],
                    "position": now["position"],
                })
        changed_pages.sort(key=lambda row: row["delta_impressions"])

    return {
        "start": start.isoformat(),
        "end": end.isoformat(),
        "days": days,
        "clicks": clicks,
        "impressions": impressions,
        "ctr_pct": ctr,
        "position": totals.get("avg_position_weighted"),
        "clicks_per_day": round(clicks / days, 2),
        "impressions_per_day": round(impressions / days, 1),
        "target": {
            "impressions_per_day": TARGET_IMPRESSIONS_PER_DAY,
            "impressions_progress_pct": round(impressions / days / TARGET_IMPRESSIONS_PER_DAY * 100, 1),
            "impressions_gap_per_day": round(TARGET_IMPRESSIONS_PER_DAY - impressions / days, 1),
            "ctr_pct": TARGET_CTR_PCT,
            "ctr_gap_pp": round(TARGET_CTR_PCT - ctr, 2),
            "clicks_per_day_at_both_targets": TARGET_IMPRESSIONS_PER_DAY * TARGET_CTR_PCT / 100,
        },
        "groups": dict(sorted(groups.items(), key=lambda item: -item[1]["impressions"])),
        "age_cohorts": age_cohorts,
        "pages": pages,
        "largest_impression_losses": changed_pages[:8],
        "largest_impression_gains": list(reversed(changed_pages[-8:])),
    }


def page_opportunities(
    pages: dict[str, dict[str, Any]], held_urls: set[str], limit: int = 12
) -> list[dict[str, Any]]:
    """Prioritize high-value page diagnostics without auto-editing any page."""
    candidates = []
    for path, row in pages.items():
        imp = row["impressions"]
        pos = row["position"]
        ctr = row["ctr_pct"]
        if imp < MIN_OPPORTUNITY_IMPRESSIONS:
            continue
        if path in held_urls:
            # Held pages are reported separately; do not let them crowd out
            # actionable opportunities in the recommendation list.
            continue
        if pos is not None and pos <= 15 and (ctr is None or ctr < LOW_CTR_PCT):
            issue = "high-visibility / low-CTR: inspect page×query intent and SERP snippet"
            priority = 1
        elif pos is not None and pos > 20:
            issue = "ranking/coverage: inspect query breadth, internal links and authority"
            priority = 2
        elif pos is not None and pos <= 15 and ctr is not None and ctr < TARGET_CTR_PCT:
            issue = "CTR below site target: review query mix and SERP presentation"
            priority = 3
        else:
            continue
        candidates.append({
            "path": path, "impressions": imp, "clicks": row["clicks"],
            "ctr_pct": ctr, "position": pos, "issue": issue, "priority": priority,
            "hold": path in held_urls,
        })
    candidates.sort(key=lambda row: (row["priority"], -row["impressions"]))
    return candidates[:limit]


def make_report(
    weeks: list[dict[str, Any]],
    held_urls: set[str],
    site_freeze: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    alerts: list[str] = []
    for index, current in enumerate(weeks):
        if index:
            previous = weeks[index - 1]
            di = ((current["impressions_per_day"] - previous["impressions_per_day"])
                  / max(previous["impressions_per_day"], 1))
            dc = ((current["clicks_per_day"] - previous["clicks_per_day"])
                  / max(previous["clicks_per_day"], 0.01))
            previous_position = previous.get("position")
            current_position = current.get("position")
            dp = (current_position - previous_position
                  if current_position is not None and previous_position is not None else None)
            current["wow"] = {
                "impressions_per_day_pct": round(di * 100, 1),
                "clicks_per_day_pct": round(dc * 100, 1),
                "position_delta": round(dp, 2) if dp is not None else None,
            }
            if di < TH_WOW_IMPR:
                alerts.append(f"{current['start']}~{current['end']}: impressions/day down {di*100:.1f}% WoW")
            if dc < TH_WOW_CLICK:
                alerts.append(f"{current['start']}~{current['end']}: clicks/day down {dc*100:.1f}% WoW")
            if dp is not None and dp > TH_POS:
                alerts.append(f"{current['start']}~{current['end']}: weighted position worsened {dp:+.2f}")
            before_age = previous.get("age_cohorts") or {}
            current_age = current.get("age_cohorts") or {}
            before_mature = before_age.get("mature_ge14d") or {}
            current_mature = current_age.get("mature_ge14d") or {}
            before_mature_daily = (before_mature.get("impressions") or 0) / max(previous["days"], 1)
            current_mature_daily = (current_mature.get("impressions") or 0) / max(current["days"], 1)
            before_new_share = (before_age.get("new_lt14d") or {}).get("impression_share_pct", 0)
            current_new_share = (current_age.get("new_lt14d") or {}).get("impression_share_pct", 0)
            mature_change = (
                (current_mature_daily - before_mature_daily) / before_mature_daily
                if before_mature_daily else None
            )
            current["age_mix_wow"] = {
                "mature_impressions_per_day_pct": round(mature_change * 100, 1)
                if mature_change is not None else None,
                "new_page_impression_share_delta_pp": round(current_new_share - before_new_share, 1),
            }
            if mature_change is not None and mature_change < -0.12 and current_new_share - before_new_share >= 5:
                alerts.append(
                    f"{current['start']}~{current['end']}: mature-page impressions/day fell "
                    f"{mature_change*100:.1f}% while new-page impression share rose "
                    f"{current_new_share-before_new_share:.1f} pp (mix-shift warning)"
                )
        churn = current.get("churn") or {}
        if churn.get("available") and (
            churn.get("files_changed", 0) > TH_CHURN_PAGES or churn.get("edits", 0) > TH_CHURN_EDITS
        ):
            alerts.append(
                f"{current['start']}~{current['end']}: change churn high "
                f"({churn['files_changed']} pages / {churn['edits']} edits)"
            )

    latest = weeks[-1]
    site_freeze = site_freeze or {
        "active": False, "state": "inactive", "start": None, "end": None,
        "deferred_until": None, "review_on": None, "reason": "",
        "allow_during_freeze": [], "blocked_during_freeze": [],
    }
    opportunities = page_opportunities(latest["pages"], held_urls)
    for item in opportunities:
        item["action_allowed"] = not site_freeze["active"]
        item["action_status"] = (
            "deferred_by_site_freeze" if site_freeze["active"] else "eligible_for_human_review"
        )
        item["deferred_until"] = (
            site_freeze.get("deferred_until") if site_freeze["active"] else None
        )
    latest["opportunities"] = opportunities
    latest["held_pages"] = [
        {"path": path, **latest["pages"][path]}
        for path in sorted(held_urls) if path in latest["pages"]
    ]
    payload = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "property_timezone": "America/Los_Angeles",
        "targets": {
            "impressions_per_day": TARGET_IMPRESSIONS_PER_DAY,
            "ctr_pct": TARGET_CTR_PCT,
            "clicks_per_day_if_both_targets_met": 50,
        },
        "weeks": weeks,
        "latest_complete_week": {
            key: value for key, value in latest.items()
            if key not in ("pages", "largest_impression_losses", "largest_impression_gains")
        },
        "held_urls": sorted(held_urls),
        "site_freeze": site_freeze,
        "alerts": alerts,
    }
    return payload, alerts


def atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_path = tempfile.mkstemp(prefix=path.name + ".", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp_path, path)
    except Exception:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise


def render_markdown(payload: dict[str, Any]) -> str:
    rows = payload["weeks"]
    lines = [
        "# Organic Search Growth Control",
        "",
        f"Generated: {payload['generated_at']} · property timezone: {payload['property_timezone']}",
        "",
        "## Targets",
        "",
        "| Metric | Latest complete week | Target | Gap |",
        "|---|---:|---:|---:|",
    ]
    latest = rows[-1]
    target = latest["target"]
    lines.extend([
        f"| Impressions/day | {latest['impressions_per_day']:.1f} | {TARGET_IMPRESSIONS_PER_DAY:.0f} | {target['impressions_gap_per_day']:.1f} |",
        f"| CTR | {latest['ctr_pct']:.2f}% | {TARGET_CTR_PCT:.1f}% | {target['ctr_gap_pp']:.2f} pp |",
        f"| Clicks/day | {latest['clicks_per_day']:.2f} | 50.00* | — |",
        "",
        "*50 clicks/day is the arithmetic result of 1,000 impressions/day × 5% CTR, not a separate promise.",
        "",
        "## Complete-week trend",
        "",
        "| Week | Clicks/day | Impressions/day | CTR | Weighted position | Impressions target progress |",
        "|---|---:|---:|---:|---:|---:|",
    ])
    for row in rows:
        position = row.get("position")
        lines.append(
            f"| {row['start']}–{row['end']} | {row['clicks_per_day']:.2f} | "
            f"{row['impressions_per_day']:.1f} | {row['ctr_pct']:.2f}% | "
            f"{position if position is not None else 'n/a'} | "
            f"{row['target']['impressions_progress_pct']:.1f}% |"
        )
    lines.extend(["", "## Latest week: impression mix", "",
                  "| Page group | Pages | Impressions | Share | Clicks | CTR |",
                  "|---|---:|---:|---:|---:|---:|"])
    for name, group in latest["groups"].items():
        lines.append(
            f"| {name} | {group['pages']} | {group['impressions']} | "
            f"{group['share_pct']:.1f}% | {group['clicks']} | "
            f"{group['ctr_pct'] if group['ctr_pct'] is not None else 'n/a'}% |"
        )
    lines.extend(["", "## Active title-test holds", "",
                  "| Page | Impressions | Clicks | CTR | Position |",
                  "|---|---:|---:|---:|---:|"])
    for item in latest.get("held_pages") or []:
        lines.append(
            f"| {item['path']} | {item['impressions']} | {item['clicks']} | "
            f"{item['ctr_pct'] if item['ctr_pct'] is not None else 'n/a'}% | "
            f"{item['position'] if item['position'] is not None else 'n/a'} |"
        )
    lines.extend(["", "## Page-age exposure mix", "",
                  "| Cohort | Pages | Impressions | Share | CTR | Weighted position |",
                  "|---|---:|---:|---:|---:|---:|"])
    for name, cohort in latest["age_cohorts"].items():
        position = cohort["position"] if cohort["position"] is not None else "n/a"
        ctr = cohort["ctr_pct"] if cohort["ctr_pct"] is not None else "n/a"
        lines.append(
            f"| {name} | {cohort['pages']} | {cohort['impressions']} | "
            f"{cohort['impression_share_pct']:.1f}% | {ctr}% | {position} |"
        )
    freeze = payload.get("site_freeze") or {"active": False}
    lines.extend(["", "## Approved site freeze", ""])
    if freeze.get("active"):
        lines.extend([
            f"**ACTIVE: {freeze.get('start')} through {freeze.get('end')}** · review {freeze.get('review_on')}.",
            f"Content and SEO edits are deferred until **{freeze.get('deferred_until')}**. Pages below are diagnostic opportunities only.",
            "",
            "Permitted maintenance:",
            *[f"- {item}" for item in freeze.get("allow_during_freeze") or []],
            "",
            "Blocked during freeze:",
            *[f"- {item}" for item in freeze.get("blocked_during_freeze") or []],
        ])
    else:
        lines.append(f"Freeze state: {freeze.get('state', 'inactive')}. Page changes still require human review and change control.")
    lines.extend(["", "## Priority page diagnostics (diagnostic only; no automatic edits)", "",
                  "| Page | Impressions | Clicks | CTR | Position | Diagnosis |",
                  "|---|---:|---:|---:|---:|---|"])
    for item in latest.get("opportunities") or []:
        hold = " [HOLD]" if item["hold"] else ""
        status = (
            f"DEFERRED until {item.get('deferred_until')}"
            if item.get("action_status") == "deferred_by_site_freeze"
            else "human review"
        )
        lines.append(
            f"| {item['path']}{hold} | {item['impressions']} | {item['clicks']} | "
            f"{item['ctr_pct'] if item['ctr_pct'] is not None else 'n/a'}% | "
            f"{item['position'] if item['position'] is not None else 'n/a'} | {item['issue']} · {status} |"
        )
    lines.extend(["", "## Largest week-over-week impression changes", "",
                  "| Page | Previous | Current | Δ impressions |",
                  "|---|---:|---:|---:|"])
    for item in latest.get("largest_impression_losses") or []:
        if item["delta_impressions"] < 0:
            lines.append(
                f"| {item['path']} | {item['previous_impressions']} | {item['impressions']} | "
                f"{item['delta_impressions']} |"
            )
    lines.extend(["", "## Alerts", ""])
    lines.extend([f"- {alert}" for alert in payload["alerts"]] or ["- No threshold alerts."])
    lines.extend([
        "",
        "## Guardrails",
        "",
        "- Missing, unauthenticated, malformed or wrong-window GSC snapshots fail the run; they are never represented as zero traffic.",
        "- Pages in the registered Dec 13–26 title-test window are marked HOLD and excluded from the opportunity shortlist.",
        "- The approved ops/FREEZE.json is enforced. While active, opportunities are diagnosis-only and content edits are deferred until the day after the freeze ends.",
        "- Page-level CTR is a diagnostic signal, not proof of a title problem. Inspect page×query mix before changing snippets.",
        "- Page-age cohorts use first Git-added date as a proxy, not Google first-crawl or first-index date; unknown ages remain a separate cohort.",
        "- This job is read-only: it does not edit pages, submit URLs, publish content or build backlinks.",
        "",
    ])
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weeks", type=int, default=8)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        validate_workspace()
        windows = week_windows(args.weeks)
        weeks = []
        previous_pages = None
        age_cache = load_age_cache()
        for start, end in windows:
            snapshot_path = ensure_pull(start, end)
            data = load(snapshot_path, (start, end))
            record = build_week_record(start, end, data, previous_pages, age_cache)
            record["churn"] = git_churn(start, end)
            weeks.append(record)
            previous_pages = record["pages"]
        atomic_write(AGE_CACHE, json.dumps(age_cache, ensure_ascii=False, indent=2) + "\n")
        holds = load_cohort_holds(pt_today())
        site_freeze = load_site_freeze(pt_today())
        payload, _alerts = make_report(weeks, holds, site_freeze)
        atomic_write(OUT_JSON, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
        markdown = render_markdown(payload)
        atomic_write(OUT_MD, markdown)
        print(json.dumps(payload, ensure_ascii=False, indent=2) if args.json else markdown)
        return 2 if payload["alerts"] else 0
    except (DataQualityError, OSError, ValueError, subprocess.TimeoutExpired) as exc:
        message = f"GROWTH_TREND_FAILED: {exc}"
        print(message, file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
