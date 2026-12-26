import importlib.util
import os
import unittest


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
