#!/usr/bin/env python3
"""Offline tests for Google Search generative AI Search Console reporting."""
import json
import unittest
from unittest.mock import patch
from scripts import gsc_pull
from scripts.metrics import north_star


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode("utf-8")
    def __enter__(self): return self
    def __exit__(self, exc_type, exc, tb): return False
    def read(self, *args, **kwargs): return self.payload


class GenerativeAISearchConsoleTests(unittest.TestCase):
    def test_request_contains_scope_type_and_data_state(self):
        payload = {"rows": [{"keys": ["/pricing"], "clicks": 2, "impressions": 100, "ctr": 0.02}],
                   "metadata": {"first_incomplete_date": "2026-12-14"}}
        with patch.object(gsc_pull.urllib.request, "urlopen", return_value=FakeResponse(payload)) as mocked:
            result = gsc_pull.gsc_response(["page"], "2026-12-01", "2026-12-13", 25000,
                at="test-token", data_state="all", scope="generativeAi", search_type="web")
        body = json.loads(mocked.call_args.args[0].data.decode("utf-8"))
        self.assertEqual((body["scope"], body["type"], body["dataState"]), ("generativeAi", "web", "all"))
        self.assertEqual(body["rowLimit"], 25000)
        self.assertEqual(result["metadata"]["first_incomplete_date"], "2026-12-14")

    def test_ai_shape_does_not_invent_average_position(self):
        shaped = gsc_pull.shape([{"keys": ["/pricing"], "clicks": 2, "impressions": 100, "ctr": .02}],
                                ["page"], include_position=False)
        self.assertEqual(shaped[0]["ctr"], 2.0)
        self.assertNotIn("position", shaped[0])

    def test_empty_rows_remain_unknown_not_zero(self):
        out = gsc_pull.generative_ai_totals([])
        self.assertEqual(out["row_status"], "no_rows_returned")
        self.assertIsNone(out["clicks"])
        self.assertIsNone(out["impressions"])
        self.assertIsNone(out["ctr_pct"])

    def test_incomplete_metadata_blocks_kpi_eligibility(self):
        out = gsc_pull.generative_ai_data_quality("all", "2026-12-14", "rows_returned")
        self.assertEqual(out["status"], "incomplete")
        self.assertFalse(out["kpi_eligible"])
        self.assertEqual(out["first_incomplete_date"], "2026-12-14")

    def test_final_data_state_is_kpi_eligible_with_observed_rows(self):
        out = gsc_pull.generative_ai_data_quality("final", None, "rows_returned")
        self.assertEqual(out["status"], "complete_for_requested_state")
        self.assertTrue(out["kpi_eligible"])

    def test_empty_property_rows_are_unknown_and_kpi_ineligible(self):
        out = gsc_pull.generative_ai_data_quality("final", None, "no_rows_returned")
        self.assertEqual(out["status"], "no_observations")
        self.assertFalse(out["kpi_eligible"])

    def test_ai_totals_have_no_position(self):
        out = gsc_pull.generative_ai_totals([{"clicks": 2, "impressions": 80},
                                             {"clicks": 1, "impressions": 20}])
        self.assertEqual((out["clicks"], out["impressions"], out["ctr_pct"]), (3, 100, 3.0))
        self.assertNotIn("avg_position_weighted", out)

    def test_north_star_missing_and_error_are_not_zero(self):
        self.assertFalse(north_star.generative_ai_snapshot({"auth": "ok"})["available"])
        failed = north_star.generative_ai_snapshot({"generative_ai": {"status": "error", "error": "403"}})
        self.assertEqual((failed["available"], failed["status"], failed["error"]), (False, "error", "403"))

    def test_north_star_empty_rows_are_not_kpi_eligible(self):
        out = north_star.generative_ai_snapshot({"generative_ai": {
            "status": "ok", "scope": "generativeAi", "type": "web", "data_state": "final",
            "property_totals": {"row_status": "no_rows_returned", "clicks": None, "impressions": None, "ctr_pct": None},
        }})
        self.assertFalse(out["available"])
        self.assertFalse(out["kpi_eligible"])
        self.assertEqual(out["data_quality"]["status"], "no_observations")

    def test_north_star_keeps_scope_window_and_privacy_limits(self):
        out = north_star.generative_ai_snapshot({"generative_ai": {
            "status": "ok", "scope": "generativeAi", "type": "web",
            "window": {"start": "2026-12-01", "end": "2026-12-15"}, "data_state": "all",
            "property_tz": "America/Los_Angeles", "pulled_at_property_tz": "2026-12-16T01:00:00-08:00",
            "first_incomplete_date": "2026-12-14",
            "data_quality": {"status": "incomplete", "kpi_eligible": False, "first_incomplete_date": "2026-12-14"},
            "property_totals": {"row_status": "rows_returned", "clicks": 4, "impressions": 120, "ctr_pct": 3.33},
            "rows_returned": {"pages": 3}, "query_privacy_note": "privacy"
        }})
        self.assertTrue(out["available"])
        self.assertEqual((out["clicks"], out["impressions"]), (4, 120))
        self.assertEqual(out["first_incomplete_date"], "2026-12-14")
        self.assertFalse(out["kpi_eligible"])
        self.assertEqual(out["data_quality"]["status"], "incomplete")
        self.assertFalse(out["average_position_available"])
        self.assertFalse(out["query_breakdown_available"])


if __name__ == "__main__":
    unittest.main()
