#!/usr/bin/env python3
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics import flywheel as F


class FlywheelAiVisibilityTests(unittest.TestCase):
    def _write(self, directory, name, generated_at):
        payload = {
            "generated_at": generated_at,
            "window": {"start": "2026-11-20", "end": "2026-12-17", "days": 28},
            "ga4_ai_referrals": {"available": True, "sessions": 4, "users": 3},
            "geo_citations": {
                "available": True, "engine": "Perplexity",
                "checked": 8, "cited": 2, "citation_rate_pct": 25.0,
            },
            "gsc_generative_ai": {
                "available": True, "status": "available",
                "report_timezone": "America/Los_Angeles",
                "pulled_at_report_tz": "2026-12-18T01:00:00-08:00",
                "surfaces": {
                    "web": {
                        "available": True, "status": "rows_returned",
                        "summary_aggregation_basis": "byProperty",
                        "summary_aggregate": {
                            "status": "row_returned",
                            "response_aggregation_type": "byProperty",
                            "metrics": {"clicks": 2, "impressions": 20, "ctr_pct": 10.0},
                        },
                    },
                    "discover": {
                        "available": True, "status": "rows_returned",
                        "summary_aggregation_basis": "byPage; Discover impressions are not property-aggregated",
                        "summary_aggregate": {
                            "status": "row_returned",
                            "response_aggregation_type": "byPage",
                            "metrics": {"clicks": 1, "impressions": 5, "ctr_pct": 20.0},
                        },
                    },
                },
            },
        }
        path = Path(directory) / name
        path.write_text(json.dumps(payload), encoding="utf-8")
        return path

    def test_latest_ai_visibility_is_read_as_three_independent_layers(self):
        now = dt.datetime(2026, 12, 18, 12, 0, tzinfo=dt.timezone.utc)
        with tempfile.TemporaryDirectory() as td:
            self._write(td, "ai-visibility-20261216.json", "2026-12-16T00:00:00Z")
            self._write(td, "ai-visibility-20261218.json", "2026-12-18T00:00:00Z")
            result = F.ai_visibility_latest(daily_dir=td, now=now)

        self.assertTrue(result["available"])
        self.assertTrue(result["usable"])
        self.assertEqual(result["freshness"], "fresh")
        self.assertEqual(result["source_file"], "ai-visibility-20261218.json")
        self.assertEqual(result["ga4_ai_referrals"]["sessions"], 4)
        self.assertEqual(result["external_geo_citations"]["citation_rate_pct"], 25.0)
        self.assertEqual(result["google_generative_ai"]["surfaces"]["web"]["metrics"]["impressions"], 20)
        self.assertEqual(result["google_generative_ai"]["surfaces"]["web"]["aggregation_basis"], "byProperty")
        self.assertEqual(result["google_generative_ai"]["surfaces"]["discover"]["aggregation_basis"],
                         "byPage; Discover impressions are not property-aggregated")
        self.assertTrue(result["layers_separate"])
        self.assertIn("excluded from O1-O4", result["decision_use"])

    def test_stale_ai_visibility_is_observable_but_not_usable(self):
        now = dt.datetime(2026, 12, 18, 12, 0, tzinfo=dt.timezone.utc)
        with tempfile.TemporaryDirectory() as td:
            self._write(td, "ai-visibility-20261218.json", "2026-12-16T00:00:00Z")
            result = F.ai_visibility_latest(daily_dir=td, now=now)

        self.assertTrue(result["available"])
        self.assertFalse(result["usable"])
        self.assertEqual(result["freshness"], "stale")
        self.assertEqual(result["google_generative_ai"]["surfaces"]["web"]["status"], "rows_returned")

    def test_missing_and_unreadable_observations_remain_unknown(self):
        with tempfile.TemporaryDirectory() as td:
            empty = F.ai_visibility_latest(daily_dir=td)
            Path(td, "ai-visibility-20261218.json").write_text("{", encoding="utf-8")
            unreadable = F.ai_visibility_latest(daily_dir=td)
        self.assertFalse(empty["available"])
        self.assertEqual(empty["reason"], "no_ai_visibility_snapshot")
        self.assertFalse(unreadable["available"])
        self.assertEqual(unreadable["reason"], "snapshot_unreadable")


if __name__ == "__main__":
    unittest.main(verbosity=2)
