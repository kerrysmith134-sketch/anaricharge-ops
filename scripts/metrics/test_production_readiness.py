#!/usr/bin/env python3
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import subprocess
import os

from scripts.metrics import production_readiness as R
from scripts.metrics import d1_auth_health


NOW = dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)


def write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj), encoding="utf-8")
    return path


def ledger_record(sid="sid-1", **overrides):
    row = {
        "submission_id": sid,
        "created_at": "2026-12-16T10:00:00+00:00",
        "status": "saqo",
        "intake_review": "not_required",
        "qualification": {key: True for key in ("real_contact", "icp", "market", "need", "trigger", "accepted")},
        "pipeline_value": 50000,
        "events": [],
    }
    row.update(overrides)
    return row


def gsc_snapshot():
    return {
        "auth": "ok",
        "property": "sc-domain:anaricharge.com",
        "generated_at": "2026-12-16T10:00:00+00:00",
        "window": {"start": "2026-12-01", "end": "2026-12-14"},
        "method": {"data_state": "final", "property_tz": "America/Los_Angeles",
                   "property_today": "2026-12-16"},
        "queries": [{"query": "dc fast charger", "clicks": 1, "impressions": 5}],
        "pages": [{"page": "https://www.anaricharge.com/solutions/dc", "clicks": 1, "impressions": 5}],
        "generative_ai": {
            "status": "ok", "scope": "generativeAi", "type": "web",
            "property_totals": {"row_status": "rows_returned", "clicks": 1, "impressions": 5},
            "data_quality": {"kpi_eligible": True, "status": "complete_for_requested_state"},
        },
    }


class ProductionReadinessTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.ledger = root / "lifecycle.jsonl"
        self.gsc = root / "gsc.json"
        self.site = root / "site"
        self.site.mkdir()
        self.ledger.write_text(json.dumps(ledger_record()) + "\n", encoding="utf-8")
        write_json(self.gsc, gsc_snapshot())

    def test_valid_offline_preflight_is_never_called_production_go_without_live_d1(self):
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        self.assertFalse(report["production_go"])
        self.assertEqual(report["checks"]["lifecycle_ledger"]["records"], 1)
        self.assertEqual(report["checks"]["gsc_snapshot"]["status"], "ok")
        self.assertEqual(report["checks"]["d1_live_read"]["status"], "not_requested")

    def test_invalid_saqo_six_condition_is_reported_without_pii(self):
        self.ledger.write_text(json.dumps(ledger_record(
            qualification={"real_contact": True, "icp": True, "market": True,
                           "need": True, "trigger": False, "accepted": True}
        )) + "\n", encoding="utf-8")
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        ledger = report["checks"]["lifecycle_ledger"]
        self.assertEqual(ledger["saqo_integrity_anomalies"], 1)
        self.assertFalse(ledger["ok"])
        self.assertNotIn("email", json.dumps(report).lower())
        self.assertNotIn("sid-1", json.dumps(report))

    def test_missing_blank_or_unknown_intake_is_an_saqo_integrity_blocker(self):
        for state in ("", "mystery", "pending", "rejected"):
            self.ledger.write_text(json.dumps(ledger_record(intake_review=state)) + "\n", encoding="utf-8")
            report = R.build_report(self.ledger, self.gsc, now=NOW)
            self.assertEqual(report["checks"]["lifecycle_ledger"]["saqo_integrity_anomalies"], 1, state)

    def test_future_created_at_blocks_ledger_readiness(self):
        row = ledger_record("future", created_at="2026-12-16T12:10:01+00:00")
        self.ledger.write_text(json.dumps(row) + "\n", encoding="utf-8")
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        ledger = report["checks"]["lifecycle_ledger"]
        self.assertEqual(ledger["future_created_at"], 1)
        self.assertFalse(ledger["ok"])

    def test_bad_timestamp_and_pipeline_amount_fail_closed(self):
        rows = [
            ledger_record("bad-date", created_at="not-a-date"),
            ledger_record("bad-amount", pipeline_value=-100),
            ledger_record("fractional-amount", pipeline_value=10.5),
        ]
        self.ledger.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        self.assertEqual(report["checks"]["lifecycle_ledger"]["invalid_created_at"], 1)
        self.assertEqual(report["checks"]["lifecycle_ledger"]["invalid_pipeline_values"], 2)
        self.assertFalse(report["checks"]["lifecycle_ledger"]["ok"])

    def test_external_source_paths_do_not_expose_or_merge_customer_data(self):
        row = ledger_record(status="lost", content_path="https://external.example/solutions/dc",
                            qualification={}, pipeline_value=0)
        self.ledger.write_text(json.dumps(row) + "\n", encoding="utf-8")
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        self.assertTrue(report["checks"]["lifecycle_ledger"]["ok"])
        self.assertNotIn("external.example", json.dumps(report))

    def test_empty_ledger_is_visible_as_warning_not_a_fake_sales_observation(self):
        self.ledger.write_text("", encoding="utf-8")
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        ledger = report["checks"]["lifecycle_ledger"]
        self.assertTrue(ledger["ok"])
        self.assertEqual(ledger["records"], 0)
        self.assertEqual(len(ledger["warnings"]), 1)
        self.assertIn("no lead", ledger["warnings"][0])

    def test_malformed_genai_nested_fields_do_not_crash_preflight(self):
        snap = gsc_snapshot()
        snap["generative_ai"]["data_quality"] = []
        snap["generative_ai"]["property_totals"] = []
        write_json(self.gsc, snap)
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        self.assertTrue(report["checks"]["gsc_snapshot"]["ok"])
        self.assertFalse(report["checks"]["gsc_snapshot"]["genai_kpi_eligible"])
        self.assertTrue(report["checks"]["gsc_snapshot"]["warnings"])

    def test_wrong_property_and_stale_or_incomplete_windows_block_production(self):
        wrong = gsc_snapshot()
        wrong["property"] = "sc-domain:other.example"
        stale = gsc_snapshot()
        stale["window"]["end"] = "2026-12-01"
        future = gsc_snapshot()
        future["window"]["end"] = "2026-12-16"
        for snap in (wrong, stale, future):
            write_json(self.gsc, snap)
            report = R.build_report(self.ledger, self.gsc, now=NOW)
            self.assertFalse(report["checks"]["gsc_snapshot"]["ok"])

    def test_gsc_auth_failure_and_api_error_are_blockers(self):
        for field, value in (("auth", "failed"), ("gsc_error", "HTTP 429")):
            snap = gsc_snapshot()
            snap[field] = value
            write_json(self.gsc, snap)
            report = R.build_report(self.ledger, self.gsc, now=NOW)
            self.assertFalse(report["checks"]["gsc_snapshot"]["ok"])

    def test_gsc_old_future_and_incomplete_snapshots_are_blocked(self):
        cases = [
            ("generated_at", "2026-12-01T00:00:00+00:00", None),
            ("generated_at", "2026-12-17T00:00:00+00:00", None),
        ]
        for key, value, _ in cases:
            snap = gsc_snapshot()
            snap[key] = value
            write_json(self.gsc, snap)
            report = R.build_report(self.ledger, self.gsc, now=NOW)
            self.assertFalse(report["checks"]["gsc_snapshot"]["ok"])
        snap = gsc_snapshot()
        snap["method"]["warning"] = "window incomplete"
        write_json(self.gsc, snap)
        report = R.build_report(self.ledger, self.gsc, now=NOW)
        self.assertFalse(report["checks"]["gsc_snapshot"]["ok"])

    def test_genai_no_observations_is_warning_unless_required(self):
        snap = gsc_snapshot()
        snap["generative_ai"]["property_totals"] = {"row_status": "no_rows_returned", "clicks": None, "impressions": None}
        snap["generative_ai"]["data_quality"] = {"kpi_eligible": False, "status": "no_observations"}
        write_json(self.gsc, snap)
        optional = R.build_report(self.ledger, self.gsc, now=NOW)
        required = R.build_report(self.ledger, self.gsc, require_genai=True, now=NOW)
        self.assertTrue(optional["checks"]["gsc_snapshot"]["ok"])
        self.assertFalse(required["checks"]["gsc_snapshot"]["ok"])

    def test_d1_probe_requires_live_ok_level(self):
        checker = self.site / "d1_auth_health.py"
        checker.write_text("# test executable placeholder", encoding="utf-8")
        with patch.object(R, "D1_HEALTH_SCRIPT", checker):
            with patch.object(R.subprocess, "run", return_value=subprocess.CompletedProcess(
                args=[], returncode=0, stdout=json.dumps({"level": "OK", "live_read_ok": True}), stderr=""
            )):
                ok = R.check_live_d1(self.site)
            with patch.object(R.subprocess, "run", return_value=subprocess.CompletedProcess(
                args=[], returncode=1, stdout=json.dumps({"level": "DEGRADED", "live_read_ok": True}), stderr=""
            )):
                degraded = R.check_live_d1(self.site)
        self.assertTrue(ok["ok"])
        self.assertFalse(degraded["ok"])
        self.assertEqual(degraded["status"], "degraded")

    def test_live_probe_uses_api_fallback_only_after_wrangler_fails(self):
        calls = []
        def query(path):
            calls.append(path)
            return "wrangler unavailable" if path == "wrangler" else None

        live_path, live_error = d1_auth_health.run_live_probe("valid", "present", query)
        self.assertEqual(calls, ["wrangler", "api"])
        self.assertEqual((live_path, live_error), ("api", None))
        self.assertEqual(d1_auth_health.classify_health("valid", live_path, live_error), ("DEGRADED", 1))

    def test_live_probe_does_not_call_api_after_successful_oauth(self):
        calls = []
        def query(path):
            calls.append(path)
            return None

        live_path, live_error = d1_auth_health.run_live_probe("valid", "present", query)
        self.assertEqual(calls, ["wrangler"])
        self.assertEqual((live_path, live_error), ("wrangler", None))
        self.assertEqual(d1_auth_health.classify_health("valid", live_path, live_error), ("OK", 0))

    def test_live_probe_uses_api_only_when_oauth_is_not_usable_and_never_invents_success(self):
        calls = []
        def failed_api(path):
            calls.append(path)
            return "api unavailable"

        live_path, live_error = d1_auth_health.run_live_probe("expired", "present", failed_api)
        self.assertEqual(calls, ["api"])
        self.assertIsNone(live_path)
        self.assertEqual(live_error, "api unavailable")
        self.assertEqual(d1_auth_health.classify_health("expired", live_path, live_error), ("DOWN", 2))

        calls.clear()
        live_path, live_error = d1_auth_health.run_live_probe("missing", "missing", failed_api)
        self.assertEqual(calls, [])
        self.assertIsNone(live_path)
        self.assertEqual(live_error, "no usable D1 credential found")

    def test_live_d1_probe_rejects_valid_json_with_wrong_top_level_shape(self):
        checker = self.site / "d1_auth_health.py"
        checker.write_text("# test executable placeholder", encoding="utf-8")
        for stdout in ("[]", '"healthy"', "null"):
            with self.subTest(stdout=stdout):
                with patch.object(R, "D1_HEALTH_SCRIPT", checker):
                    with patch.object(R.subprocess, "run", return_value=subprocess.CompletedProcess(
                        args=[], returncode=0, stdout=stdout, stderr=""
                    )):
                        result = R.check_live_d1(self.site)
                self.assertFalse(result["ok"])
                self.assertEqual(result["status"], "invalid_response")

    def test_health_classifier_does_not_treat_a_present_token_as_a_live_read(self):
        self.assertEqual(d1_auth_health.classify_health("valid", "wrangler", None), ("OK", 0))
        self.assertEqual(d1_auth_health.classify_health("expired", "api", None), ("DEGRADED", 1))
        self.assertEqual(d1_auth_health.classify_health("expired", None, "API query failed"), ("DOWN", 2))
        self.assertEqual(d1_auth_health.classify_health("valid", None, "wrangler query failed"), ("DOWN", 2))

    def test_d1_workspace_and_fallback_token_paths_are_configurable(self):
        with tempfile.TemporaryDirectory() as td:
            d1_auth_health.configure_workspace(td)
            self.assertTrue(d1_auth_health.OAUTH_CFG.startswith(td))
            self.assertTrue(d1_auth_health.TOKEN_FILES[0].startswith(td))
            self.assertIn(d1_auth_health.FALLBACK_TOKEN_PATH, d1_auth_health.TOKEN_FILES)
            self.assertEqual(os.environ["ANARICHARGE_SITE_WORKSPACE"], td)
        d1_auth_health.configure_workspace(d1_auth_health.DEFAULT_WS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
