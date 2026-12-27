import importlib.util
import json
import os
import sys
import tempfile
import unittest
from unittest import mock


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "gsc_pull.py")
SPEC = importlib.util.spec_from_file_location("anari_gsc_pull_ai", SCRIPT)
GSC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GSC)


class GscGenerativeAiScopeTests(unittest.TestCase):
    def test_all_data_window_is_not_kpi_eligible_when_incomplete_date_reaches_end(self):
        result = GSC.classify_window_completeness(
            "all", "2026-12-20", "2026-12-19"
        )
        self.assertEqual(result["status"], "incomplete_on_or_before_window_end")
        self.assertFalse(result["kpi_eligible"])

    def test_all_data_window_is_kpi_eligible_only_when_incomplete_date_is_after_end(self):
        result = GSC.classify_window_completeness(
            "all", "2026-12-20", "2026-12-21"
        )
        self.assertEqual(result["status"], "complete_through_window_end")
        self.assertTrue(result["kpi_eligible"])

    def test_missing_incomplete_date_metadata_fails_closed(self):
        result = GSC.classify_window_completeness("all", "2026-12-20", None)
        self.assertEqual(result["status"], "metadata_not_reported")
        self.assertFalse(result["kpi_eligible"])

    def test_final_data_state_is_explicitly_final_only(self):
        result = GSC.classify_window_completeness("final", "2026-12-20", None)
        self.assertEqual(result["status"], "final_only")
        self.assertTrue(result["kpi_eligible"])

    def test_overall_request_keeps_legacy_default_type_and_scope(self):
        body = GSC.build_gsc_request_body(
            ["page"], "2026-11-01", "2026-11-30", data_state="all"
        )
        self.assertNotIn("type", body)
        self.assertNotIn("scope", body)
        self.assertEqual(body["dataState"], "all")

    def test_generative_ai_request_sets_type_scope_and_data_state(self):
        body = GSC.build_gsc_request_body(
            ["page"], "2026-11-01", "2026-11-30",
            data_state="final", search_type="web", scope="generativeAi"
        )
        self.assertEqual(body["type"], "web")
        self.assertEqual(body["scope"], "generativeAi")
        self.assertEqual(body["dataState"], "final")

    def test_generative_ai_rejects_unsupported_search_types(self):
        for search_type in ("image", "video", "news", "googleNews"):
            with self.subTest(search_type=search_type):
                with self.assertRaisesRegex(ValueError, "supports only"):
                    GSC.validate_gsc_scope("generativeAi", search_type)

    def test_non_web_search_type_is_rejected_for_overall_scope(self):
        with self.assertRaisesRegex(ValueError, "only supported with"):
            GSC.validate_gsc_scope("overall", "discover")

    def test_generative_ai_shape_and_totals_do_not_invent_average_position(self):
        rows = [{
            "keys": ["https://www.anaricharge.com/charging"],
            "clicks": 3,
            "impressions": 120,
            "ctr": 0.025,
        }]
        shaped = GSC.shape(rows, ["page"])
        self.assertNotIn("position", shaped[0])
        totals = GSC.totals(rows)
        self.assertNotIn("avg_position_weighted", totals)
        self.assertEqual(totals["clicks"], 3)
        self.assertEqual(totals["impressions"], 120)

    def test_overall_shape_and_totals_keep_weighted_position(self):
        rows = [{
            "keys": ["/"],
            "clicks": 2,
            "impressions": 10,
            "ctr": 0.2,
            "position": 4.25,
        }]
        shaped = GSC.shape(rows, ["page"])
        self.assertEqual(shaped[0]["position"], 4.2)
        self.assertEqual(GSC.totals(rows)["avg_position_weighted"], 4.25)

    def test_ai_cli_uses_page_and_date_only_and_preserves_api_metadata(self):
        with tempfile.TemporaryDirectory() as td:
            output = os.path.join(td, "gsc-ai.json")
            old_argv = sys.argv
            calls = []

            def fake_gsc(dimensions, start, end, row_limit, at, **kwargs):
                calls.append((dimensions, row_limit, kwargs))
                if dimensions == ["page"]:
                    return {
                        "rows": [{
                            "keys": ["https://www.anaricharge.com/charging"],
                            "clicks": 2,
                            "impressions": 80,
                            "ctr": 0.025,
                        }],
                        "responseAggregationType": "byPage",
                    }
                return {
                    "rows": [{
                        "keys": ["2026-12-20"],
                        "clicks": 2,
                        "impressions": 80,
                        "ctr": 0.025,
                    }],
                    "metadata": {"first_incomplete_date": "2026-12-21"},
                    "responseAggregationType": "byPage",
                }

            try:
                sys.argv = [
                    "gsc_pull.py", "--start", "2026-12-01", "--end", "2026-12-20",
                    "--out", output, "--scope", "generativeAi", "--search-type", "web",
                ]
                with (
                    mock.patch.object(GSC, "access_token", return_value="test-token"),
                    mock.patch.object(GSC, "gsc", side_effect=fake_gsc),
                    mock.patch.object(GSC, "ga4", return_value={"rows": []}),
                ):
                    self.assertEqual(GSC.main(), 0)
            finally:
                sys.argv = old_argv

            with open(output, encoding="utf-8") as handle:
                result = json.load(handle)

            self.assertEqual([call[0] for call in calls], [["page"], ["date"]])
            self.assertEqual(calls[0][1], GSC.GSC_MAX_ROW_LIMIT)
            for _, _, kwargs in calls:
                self.assertEqual(kwargs["scope"], "generativeAi")
                self.assertEqual(kwargs["search_type"], "web")
                self.assertTrue(kwargs["return_response"])
            self.assertNotIn("queries", result)
            self.assertNotIn("last_day_queries", result)
            self.assertNotIn("avg_position_weighted", result["page_totals"])
            self.assertEqual(result["method"]["first_incomplete_date"], "2026-12-21")
            self.assertEqual(result["generative_ai"]["historical_data_start"], "2026-05-18")
            self.assertTrue(result["method"]["overall_scope_includes_generative_ai"])
            self.assertFalse(result["method"]["query_level_available"])
            self.assertFalse(result["method"]["average_position_available"])
            self.assertEqual(result["generative_ai"]["status"], "rows_returned")
            self.assertEqual(result["generative_ai"]["page_totals_scope"], "returned_page_rows_only")
            self.assertFalse(result["generative_ai"]["page_row_limit_reached"])


if __name__ == "__main__":
    unittest.main()
