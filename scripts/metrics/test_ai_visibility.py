#!/usr/bin/env python3
import json
import datetime as dt
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from scripts.metrics import ai_visibility as A


class GscGenerativeAiVisibilityTests(unittest.TestCase):
    def _snapshot(self, directory, payload):
        path = Path(directory) / "gsc-snapshot.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return str(path)

    def test_snapshot_freshness_distinguishes_fresh_stale_missing_and_future(self):
        now = __import__("datetime").datetime(2026, 12, 18, 12, 0, tzinfo=__import__("datetime").timezone.utc)
        fresh = A.snapshot_freshness({"generated_at": "2026-12-18T00:00:00Z"}, now=now)
        stale = A.snapshot_freshness({"generated_at": "2026-12-16T00:00:00Z"}, now=now)
        missing = A.snapshot_freshness({}, now=now)
        future = A.snapshot_freshness({"generated_at": "2026-12-19T00:00:00Z"}, now=now)
        self.assertEqual(fresh["status"], "fresh")
        self.assertEqual(fresh["age_hours"], 12.0)
        self.assertEqual(stale["status"], "stale")
        self.assertEqual(missing["status"], "unknown")
        self.assertEqual(missing["reason"], "generated_at_missing")
        self.assertEqual(future["status"], "future_timestamp")

    def test_in_memory_snapshot_is_used_without_a_file_path(self):
        payload = {
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "property": "sc-domain:anaricharge.com",
            "window": {"start": "2026-11-01", "end": "2026-11-30"},
            "generative_ai": {
                "available": True,
                "status": "available",
                "scope": "generativeAi",
                "surfaces": {
                    "web": {
                        "available": True,
                        "status": "rows_returned",
                        "type": "web",
                        "scope": "generativeAi",
                        "dimensions": {},
                        "summary_aggregate": {
                            "status": "row_returned",
                            "metrics": {"clicks": 2, "impressions": 20, "ctr_pct": 10},
                        },
                    },
                },
            },
        }
        result = A.gsc_generative_ai_status(snapshot_data=payload)
        self.assertTrue(result["available"])
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["window"], payload["window"])
        self.assertEqual(result["surfaces"]["web"]["summary_aggregate"]["metrics"]["impressions"], 20)
        self.assertEqual(result["freshness"]["status"], "fresh")

    def test_missing_snapshot_is_not_collected_not_zero(self):
        result = A.gsc_generative_ai_status(None)
        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "no_snapshot")
        self.assertIn("No GSC raw snapshot", result["reason"])

    def test_older_snapshot_without_generative_ai_key_is_not_collected(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._snapshot(td, {
                "generated_at": "2026-12-01T00:00:00Z",
                "window": {"start": "2026-11-01", "end": "2026-11-28"},
                "queries": [], "pages": [],
            })
            result = A.gsc_generative_ai_status(path)
        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "not_collected")
        self.assertEqual(result["snapshot_generated_at"], "2026-12-01T00:00:00Z")

    def test_valid_snapshot_exposes_surface_totals_and_never_position_or_queries(self):
        payload = {
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "property": "sc-domain:anaricharge.com",
            "window": {"start": "2026-11-01", "end": "2026-11-30"},
            "generative_ai": {
                "available": True, "status": "available", "scope": "generativeAi",
                "property": "sc-domain:anaricharge.com",
                "window": {"start": "2026-11-01", "end": "2026-11-30"},
                "data_state": "all",
                "report_timezone": "America/Los_Angeles",
                "pulled_at_report_tz": "2026-12-17T01:00:00-08:00",
                "report_today": "2026-12-17",
                "pulled_at_property_tz": "2026-12-17T01:00:00-08:00",
                "property_today": "2026-12-17",
                "property_tz": "America/Los_Angeles",
                "surfaces": {
                    "web": {
                        "available": True, "status": "rows_returned", "type": "web",
                        "scope": "generativeAi", "position_available": False,
                        "query_level_available": False,
                        "summary_aggregate": {
                            "available": True, "status": "row_returned",
                            "requested_aggregation_type": "byProperty",
                            "response_aggregation_type": "byProperty",
                            "row_count": 1,
                            "metrics": {"clicks": 3, "impressions": 30, "ctr_pct": 10},
                        },
                        "summary_aggregation_basis": "byProperty",
                        "dimension_aggregation_types": {
                            "page": "byPage", "date": "byProperty",
                            "country": "byProperty", "device": "byProperty",
                        },
                        "page_dimension_returned_totals": {"clicks": 2, "impressions": 20, "ctr_pct": 10,
                                                          "position": None},
                        "page_dimension_row_count": 1,
                        "page_dimension_totals_basis": "sum_of_returned_page_rows_not_authoritative_property_total",
                        "dimensions": {
                            "page": {"rows": [
                                {"page": "https://www.anaricharge.com/products/aquila",
                                 "clicks": 2, "impressions": 20, "ctr_pct": 10}
                            ]},
                            "date": {"rows": [
                                {"date": "2026-11-30", "clicks": 2, "impressions": 20,
                                 "ctr_pct": 10}
                            ], "metadata": {"first_incomplete_date": "2026-11-30"}},
                        },
                        "errors": {},
                    },
                    "discover": {
                        "available": True, "status": "no_rows_returned", "type": "discover",
                        "scope": "generativeAi", "position_available": False,
                        "query_level_available": False,
                        "requested_dimensions": ["page", "date", "country"],
                        "unsupported_dimensions": ["device"], "dimensions": {
                            "page": {"rows": []}, "date": {"rows": []}
                        }, "page_dimension_returned_totals": {"clicks": 0, "impressions": 0,
                                                           "ctr_pct": None, "position": None},
                        "page_dimension_row_count": 0,
                        "page_dimension_totals_basis": "sum_of_returned_page_rows_not_authoritative_property_total",
                        "errors": {},
                    },
                },
            },
        }
        with tempfile.TemporaryDirectory() as td:
            path = self._snapshot(td, payload)
            result = A.gsc_generative_ai_status(path)
        self.assertTrue(result["available"])
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["report_timezone"], "America/Los_Angeles")
        self.assertEqual(result["pulled_at_report_tz"], "2026-12-17T01:00:00-08:00")
        self.assertEqual(result["report_today"], "2026-12-17")
        self.assertEqual(result["pulled_at_property_tz"], "2026-12-17T01:00:00-08:00")
        self.assertEqual(result["property_today"], "2026-12-17")
        self.assertEqual(result["property_tz"], "America/Los_Angeles")
        self.assertEqual(result["surfaces"]["web"]["summary_aggregate"]["metrics"]["clicks"], 3)
        self.assertEqual(result["surfaces"]["web"]["summary_aggregation_basis"], "byProperty")
        self.assertEqual(result["surfaces"]["web"]["dimension_aggregation_types"]["page"], "byPage")
        self.assertEqual(result["surfaces"]["web"]["dimension_aggregation_types"]["date"], "byProperty")
        self.assertEqual(result["surfaces"]["web"]["page_dimension_returned_totals"]["clicks"], 2)
        self.assertEqual(result["surfaces"]["web"]["top_pages"][0]["page"],
                         "https://www.anaricharge.com/products/aquila")
        self.assertEqual(result["surfaces"]["web"]["date_metadata"]["first_incomplete_date"],
                         "2026-11-30")
        self.assertEqual(result["surfaces"]["discover"]["status"], "no_rows_returned")
        self.assertEqual(result["surfaces"]["discover"]["requested_dimensions"],
                         ["page", "date", "country"])
        self.assertEqual(result["surfaces"]["discover"]["unsupported_dimensions"], ["device"])
        self.assertFalse(result["position_available"])
        self.assertFalse(result["query_level_available"])
        self.assertNotIn("queries", result["surfaces"]["web"])

    def test_legacy_property_clock_is_not_relabelled_as_report_pt(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._snapshot(td, {
                "generated_at": "2026-12-17T08:00:00Z",
                "generative_ai": {
                    "available": True,
                    "status": "available",
                    "property_tz": "Europe/London",
                    "pulled_at_property_tz": "2026-12-17T08:00:00+00:00",
                    "property_today": "2026-12-17",
                    "surfaces": {},
                },
            })
            result = A.gsc_generative_ai_status(path)
        self.assertEqual(result["report_timezone"], "America/Los_Angeles")
        self.assertIsNone(result["pulled_at_report_tz"])
        self.assertIsNone(result["report_today"])
        self.assertEqual(result["property_tz"], "Europe/London")
        self.assertEqual(result["pulled_at_property_tz"], "2026-12-17T08:00:00+00:00")
        self.assertEqual(result["property_today"], "2026-12-17")


    def test_api_failure_is_not_translated_into_empty_result(self):
        payload = {
            "generated_at": "2026-12-17T08:00:00+00:00",
            "generative_ai": {
                "available": False, "status": "unavailable",
                "error": "HTTPError: 403 permission denied",
                "surfaces": {
                    "web": {
                        "available": False, "status": "unavailable",
                        "errors": {"summary_aggregate": "HTTPError: 403 permission denied"},
                        "dimensions": {}, "summary_aggregate": None,
                        "page_dimension_returned_totals": None, "page_dimension_row_count": None,
                    }
                },
            },
        }
        with tempfile.TemporaryDirectory() as td:
            path = self._snapshot(td, payload)
            result = A.gsc_generative_ai_status(path)
        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "unavailable")
        self.assertIn("403", result["error"])
        self.assertIsNone(result["surfaces"]["web"]["page_dimension_returned_totals"])

    def test_collect_keeps_google_ai_metrics_separate_from_external_geo_and_ga4(self):
        with tempfile.TemporaryDirectory() as td:
            path = self._snapshot(td, {
                "generated_at": "2026-12-17T08:00:00+00:00",
                "generative_ai": {
                    "available": True, "status": "available", "surfaces": {}
                },
            })
            with mock.patch.object(A, "ga4_ai_referrals", return_value={
                "available": True, "sessions": 4, "users": 3, "rows": []
            }), mock.patch.object(A, "geo_citations", return_value={
                "available": True, "checked": 5, "cited": 2,
                "citation_rate_pct": 40.0, "engine": "Perplexity"
            }):
                result = A.collect(
                    start=__import__("datetime").date(2026, 11, 1),
                    end=__import__("datetime").date(2026, 11, 28),
                    gsc_snapshot_path=path,
                )
        self.assertEqual(result["ga4_ai_referrals"]["sessions"], 4)
        self.assertEqual(result["geo_citations"]["citation_rate_pct"], 40.0)
        self.assertEqual(result["gsc_generative_ai"]["status"], "available")
        self.assertEqual(result["gsc_generative_ai"]["freshness"]["status"], "fresh")
        self.assertEqual(result["headline"]["gsc_generative_ai"], "available")


if __name__ == "__main__":
    unittest.main(verbosity=2)
