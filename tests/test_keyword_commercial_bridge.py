import importlib.util
import os
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "metrics", "keyword_commercial_bridge.py")
SPEC = importlib.util.spec_from_file_location("keyword_commercial_bridge", SCRIPT)
BRIDGE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BRIDGE)


class KeywordCommercialBridgeTests(unittest.TestCase):
    def test_joins_query_to_page_and_page_to_saqo_without_claiming_query_attribution(self):
        gsc = {
            "window": {"start": "2026-11-01", "end": "2026-11-30"},
            "rows": [
                {"page": "https://www.anaricharge.com/solutions/fleet/",
                 "query": "fleet EV charging solution", "clicks": 4,
                 "impressions": 100, "position": 8.0},
                {"page": "/solutions/fleet", "query": "fleet depot charger",
                 "clicks": 1, "impressions": 20, "position": 12.0},
            ],
        }
        submissions = [{
            "submission_id": "sid-1",
            "attr_first": '{"landing":"https://www.anaricharge.com/solutions/fleet?utm_source=google"}',
            "attr_last": None,
            "content_path": '["/products/dc-fast-charger","/solutions/fleet/"]',
        }]
        lifecycle = {
            "sid-1": {"status": "saqo", "pipeline_value": 80000},
        }
        report = BRIDGE.build_bridge(gsc, submissions, lifecycle)
        self.assertEqual(len(report["opportunities"]), 2)
        first = report["opportunities"][0]
        self.assertEqual(first["page"], "/solutions/fleet")
        self.assertEqual(first["page_commercial_evidence"]["saqo"], 1)
        self.assertEqual(first["page_commercial_evidence"]["pipeline_value_usd"], 80000)
        self.assertEqual(first["relationship"], "page_association_only_not_query_attribution")
        self.assertTrue(any("not causally attributed" in x for x in report["limitations"]))

    def test_unmapped_lifecycle_status_is_explicit_not_silently_dropped(self):
        report = BRIDGE.build_bridge(
            {"window": {"start": "2026-11-01", "end": "2026-11-30"},
             "rows": [{"page": "/solutions/fleet", "query": "fleet charging",
                       "clicks": 0, "impressions": 10, "position": 20}]},
            [{"submission_id": "sid-unknown",
              "attr_first": '{"landing":"/solutions/fleet"}'}],
            {"sid-unknown": {"status": "unexpected-stage"}},
        )
        evidence = report["opportunities"][0]["page_commercial_evidence"]
        self.assertEqual(evidence["d1_submissions"], 1)
        self.assertEqual(evidence["other_or_unmapped"], 1)

    def test_gsc_privacy_missing_queries_are_not_synthesized_as_zero(self):
        report = BRIDGE.build_bridge(
            {"window": {"start": "2026-11-01", "end": "2026-11-30"}, "rows": []},
            [], {},
        )
        self.assertEqual(report["gsc_rows_received"], 0)
        self.assertEqual(report["opportunities"], [])
        self.assertTrue(any("unknown, not zero" in x for x in report["limitations"]))

    def test_d1_window_uses_gsc_property_dates_and_dst_offset(self):
        start, end = BRIDGE.gsc_window_utc_bounds({
            "window": {"start": "2026-03-08", "end": "2026-03-08"}
        })
        self.assertEqual(start.isoformat(), "2026-03-08T08:00:00+00:00")
        self.assertEqual(end.isoformat(), "2026-03-09T07:00:00+00:00")

    def test_invalid_or_reversed_gsc_window_is_rejected(self):
        with self.assertRaises(ValueError):
            BRIDGE.gsc_window_utc_bounds({"window": {"start": "bad", "end": "2026-03-08"}})
        with self.assertRaises(ValueError):
            BRIDGE.gsc_window_utc_bounds({"window": {"start": "2026-03-09", "end": "2026-03-08"}})

    def test_external_absolute_landing_urls_do_not_join_to_anari_paths(self):
        report = BRIDGE.build_bridge(
            {"window": {"start": "2026-11-01", "end": "2026-11-30"},
             "rows": [{"page": "/solutions/fleet", "query": "fleet charging",
                       "clicks": 2, "impressions": 20, "position": 8}]},
            [{"submission_id": "sid-external",
              "attr_first": '{"landing":"https://competitor.example/solutions/fleet"}',
              "attr_last": '{"landing":"https://evil.example/solutions/fleet"}',
              "content_path": '["https://competitor.example/solutions/fleet"]'}],
            {"sid-external": {"status": "saqo", "pipeline_value": 80000}},
        )
        evidence = report["opportunities"][0]["page_commercial_evidence"]
        self.assertEqual(evidence["d1_submissions"], 0)
        self.assertEqual(evidence["saqo"], 0)
        self.assertEqual(evidence["pipeline_value_usd"], 0)

    def test_rejects_ambiguous_relative_values_without_leading_slash(self):
        self.assertIsNone(BRIDGE.normalize_path("solutions/fleet"))
        self.assertIsNone(BRIDGE.normalize_path("anaricharge.com/solutions/fleet"))
        self.assertEqual(BRIDGE.normalize_path("/solutions/fleet/"), "/solutions/fleet")

    def test_duplicate_d1_submission_ids_fail_closed_instead_of_double_counting(self):
        submissions = [
            {"submission_id": "sid-duplicate",
             "attr_first": '{"landing":"/solutions/fleet"}'},
            {"submission_id": "sid-duplicate",
             "attr_last": '{"landing":"/solutions/fleet"}'},
        ]
        with self.assertRaisesRegex(ValueError, "duplicate submission_id"):
            BRIDGE.build_bridge(
                {"window": {"start": "2026-11-01", "end": "2026-11-30"},
                 "rows": [{"page": "/solutions/fleet", "query": "fleet charging",
                           "clicks": 1, "impressions": 10, "position": 10}]},
                submissions,
                {"sid-duplicate": {"status": "saqo", "pipeline_value": 80000}},
            )

    def test_requires_explicit_gsc_window(self):
        with self.assertRaises(ValueError):
            BRIDGE.build_bridge({"rows": []}, [], {})


if __name__ == "__main__":
    unittest.main()
