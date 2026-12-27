import importlib.util
import os
import sys
import tempfile
import unittest
from unittest import mock


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "knowledge", "gsc_page_queries.py")
SPEC = importlib.util.spec_from_file_location("gsc_page_queries", SCRIPT)
GSC_PAGES = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GSC_PAGES)


def valid_cache(**overrides):
    value = {
        "start": "2026-11-01",
        "end": "2026-11-30",
        "property_tz": "America/Los_Angeles",
        "data_state": "all",
        "row_limit": 20000,
        "page_only_impressions": 100,
        "page_rows_count": 20,
        "query_rows_count": 50,
    }
    value.update(overrides)
    return value


class GscPageQueryCoverageTests(unittest.TestCase):
    def test_generative_ai_scope_is_separate_and_has_no_position_or_query(self):
        body = GSC_PAGES.gsc_pull.build_gsc_request_body(
            ["page"], "2026-11-01", "2026-11-30",
            data_state="final", search_type="web", scope="generativeAi",
        )
        self.assertEqual(body["type"], "web")
        self.assertEqual(body["scope"], "generativeAi")
        rows = [{
            "keys": ["https://www.anaricharge.com/charging"],
            "clicks": 2, "impressions": 50, "ctr": 0.04,
        }]
        self.assertNotIn("position", GSC_PAGES.gsc_pull.shape(rows, ["page"])[0])
        self.assertNotIn(
            "avg_position_weighted", GSC_PAGES.gsc_pull.totals(rows)
        )

    def test_gsc_window_finality_fails_closed_for_incomplete_or_missing_metadata(self):
        classify = GSC_PAGES.gsc_pull.classify_window_completeness
        self.assertEqual(
            classify("all", "2026-12-20", "2026-12-19")["status"],
            "incomplete_on_or_before_window_end",
        )
        self.assertEqual(
            classify("all", "2026-12-20", None)["status"],
            "metadata_not_reported",
        )
        self.assertEqual(
            classify("all", "2026-12-20", "2026-12-21")["status"],
            "complete_through_window_end",
        )
        self.assertEqual(
            classify("final", "2026-12-20", None)["status"],
            "final_only",
        )

    def test_refresh_supports_relative_output_filename(self):
        with tempfile.TemporaryDirectory() as root:
            old_cwd = os.getcwd()
            old_argv = sys.argv
            try:
                os.chdir(root)
                sys.argv = ["gsc_page_queries.py", "--refresh", "--out", "report.json", "--page", "/"]
                with mock.patch.object(GSC_PAGES, "fetch", return_value=[
                    {"page": "/", "query": "ev charger", "impressions": 4,
                     "clicks": 1, "position": 3.0}
                ]), mock.patch.object(GSC_PAGES, "fetch_page_only", return_value=[
                    {"impressions": 5}
                ]):
                    self.assertEqual(GSC_PAGES.main(), 0)
                self.assertTrue(os.path.isfile(os.path.join(root, "report.json")))
            finally:
                os.chdir(old_cwd)
                sys.argv = old_argv

    def test_both_gsc_dimensions_use_identical_window_state_and_row_limit(self):
        calls = []
        def fake_gsc(dimensions, start, end, **kwargs):
            calls.append((dimensions, start, end, kwargs))
            return []
        with mock.patch.object(GSC_PAGES.gsc_pull, "gsc", side_effect=fake_gsc):
            GSC_PAGES.fetch("2026-11-01", "2026-11-30")
            GSC_PAGES.fetch_page_only("2026-11-01", "2026-11-30")
        self.assertEqual([call[0] for call in calls], [["page", "query"], ["page"]])
        for _, start, end, kwargs in calls:
            self.assertEqual((start, end), ("2026-11-01", "2026-11-30"))
            self.assertEqual(kwargs["row_limit"], 20000)
            self.assertEqual(kwargs["data_state"], "all")

    def test_coverage_uses_page_only_denominator_from_same_refresh(self):
        result = GSC_PAGES.coverage_report(
            [{"impressions": 44}], valid_cache())
        self.assertEqual(result["status"], "matched_refresh")
        self.assertEqual(result["denominator_impressions"], 100)
        self.assertEqual(result["coverage_pct"], 44.0)
        self.assertEqual(result["row_limit"], 20000)

    def test_coverage_is_unknown_for_legacy_cache_without_same_refresh_denominator(self):
        cache = valid_cache()
        cache.pop("page_only_impressions")
        cache.pop("page_rows_count")
        result = GSC_PAGES.coverage_report([{"impressions": 44}], cache)
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["coverage_pct"])

    def test_coverage_is_unknown_when_page_or_query_row_limit_is_reached(self):
        for cache in (
            valid_cache(page_rows_count=20000),
            valid_cache(query_rows_count=20000),
        ):
            result = GSC_PAGES.coverage_report([{"impressions": 44}], cache)
            self.assertEqual(result["status"], "unknown")
            self.assertIsNone(result["coverage_pct"])
            self.assertEqual(result["reason"], "gsc_row_limit_reached_possible_truncation")

    def test_coverage_is_unknown_when_timezone_state_or_limit_differs(self):
        for cache in (
            valid_cache(property_tz="UTC"),
            valid_cache(data_state="final"),
            valid_cache(row_limit=1000),
        ):
            result = GSC_PAGES.coverage_report([{"impressions": 44}], cache)
            self.assertEqual(result["status"], "unknown")
            self.assertIsNone(result["coverage_pct"])

    def test_coverage_is_unknown_when_denominator_is_zero(self):
        result = GSC_PAGES.coverage_report(
            [{"impressions": 44}], valid_cache(page_only_impressions=0))
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["coverage_pct"])

    def test_coverage_is_unknown_when_query_total_exceeds_page_only_total(self):
        result = GSC_PAGES.coverage_report(
            [{"impressions": 101}], valid_cache(page_only_impressions=100))
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["coverage_pct"])
        self.assertEqual(result["reason"], "page_query_impressions_exceed_page_only_total")


if __name__ == "__main__":
    unittest.main()
