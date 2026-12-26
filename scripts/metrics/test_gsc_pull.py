#!/usr/bin/env python3
import io
import json
import unittest
from unittest import mock

from scripts import gsc_pull as G


class GscGenerativeAiTests(unittest.TestCase):
    def test_gsc_adds_scope_type_and_start_row_without_changing_default_request(self):
        payload = {"rows": [{"keys": ["/guide"], "clicks": 2, "impressions": 10, "ctr": 0.2}]}

        def fake_urlopen(request, timeout=0):
            body = json.loads(request.data.decode("utf-8"))
            self.assertEqual(body["type"], "web")
            self.assertEqual(body["scope"], "generativeAi")
            self.assertEqual(body["dataState"], "all")
            self.assertEqual(body["startRow"], 25)
            self.assertEqual(body["aggregationType"], "byProperty")
            return io.BytesIO(json.dumps(payload).encode("utf-8"))

        with mock.patch.object(G.urllib.request, "urlopen", side_effect=fake_urlopen):
            response = G.gsc(
                ["page"], "2026-11-01", "2026-11-30", at="token",
                data_state="all", search_type="web", scope="generativeAi",
                start_row=25, return_response=True, aggregation_type="byProperty",
            )
        self.assertEqual(response, payload)

    def test_gsc_standard_request_does_not_add_generative_scope(self):
        payload = {"rows": []}

        def fake_urlopen(request, timeout=0):
            body = json.loads(request.data.decode("utf-8"))
            self.assertNotIn("scope", body)
            self.assertNotIn("type", body)
            self.assertNotIn("startRow", body)
            self.assertNotIn("aggregationType", body)
            return io.BytesIO(json.dumps(payload).encode("utf-8"))

        with mock.patch.object(G.urllib.request, "urlopen", side_effect=fake_urlopen):
            rows = G.gsc(["page"], "2026-11-01", "2026-11-30", at="token")
        self.assertEqual(rows, [])

    def test_gsc_paged_fetches_all_pages_and_preserves_date_metadata(self):
        calls = []

        def fake_gsc(dimensions, start, end, **kwargs):
            calls.append((kwargs["start_row"], kwargs.get("aggregation_type")))
            if kwargs["start_row"] == 0:
                return {
                    "rows": [
                        {"keys": ["/a"], "clicks": 1, "impressions": 10, "ctr": 0.1},
                        {"keys": ["/b"], "clicks": 2, "impressions": 20, "ctr": 0.1},
                    ],
                    "metadata": {"first_incomplete_date": "2026-11-30"},
                    "responseAggregationType": "byPage",
                }
            return {
                "rows": [{"keys": ["/c"], "clicks": 3, "impressions": 30, "ctr": 0.1}],
                "responseAggregationType": "byPage",
            }

        with mock.patch.object(G, "gsc", side_effect=fake_gsc):
            result = G.gsc_paged(
                ["page"], "2026-11-01", "2026-11-30", at="token",
                search_type="web", scope="generativeAi", row_limit=2,
                aggregation_type="byProperty",
            )
        self.assertEqual(calls, [(0, "byProperty"), (2, "byProperty")])
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["request_count"], 2)
        self.assertEqual(result["metadata"]["first_incomplete_date"], "2026-11-30")
        self.assertEqual(result["response_aggregation_type"], "byPage")

    def test_gsc_paged_rejects_invalid_page_size_and_max_pages(self):
        with self.assertRaisesRegex(ValueError, "row_limit"):
            G.gsc_paged(["page"], "2026-11-01", "2026-11-30", row_limit=25001)
        with self.assertRaisesRegex(ValueError, "max_pages"):
            G.gsc_paged(["page"], "2026-11-01", "2026-11-30", max_pages=0)

    def test_ai_shape_has_no_position_and_converts_ctr_to_percent(self):
        rows = [{"keys": ["/products/aquila"], "clicks": 2, "impressions": 40, "ctr": 0.05}]
        shaped = G.shape_generative_ai(rows, ["page"])
        self.assertEqual(shaped[0]["page"], "/products/aquila")
        self.assertEqual(shaped[0]["ctr_pct"], 5.0)
        self.assertNotIn("position", shaped[0])

    def test_no_dimension_aggregate_accepts_missing_or_empty_keys(self):
        rows = [
            {"clicks": 3, "impressions": 30, "ctr": 0.1},
            {"keys": [], "clicks": 4, "impressions": 40, "ctr": 0.1},
        ]
        shaped = G.shape_generative_ai(rows, [])
        self.assertEqual(len(shaped), 2)
        self.assertEqual(shaped[0]["clicks"], 3)
        self.assertEqual(shaped[1]["impressions"], 40)
        with self.assertRaisesRegex(ValueError, "must not contain dimension keys"):
            G.shape_generative_ai(
                [{"keys": ["/unexpected"], "clicks": 1, "impressions": 1, "ctr": 1}],
                [],
            )

    def test_ai_shape_rejects_malformed_metrics(self):
        bad_rows = [
            {"keys": ["/x"], "clicks": 2, "impressions": 1, "ctr": 0.1},
            {"keys": ["/x"], "clicks": 0, "impressions": 1, "ctr": 1.2},
            {"keys": ["/x"], "clicks": True, "impressions": 1, "ctr": 0.1},
        ]
        for row in bad_rows:
            with self.subTest(row=row), self.assertRaises(ValueError):
                G.shape_generative_ai([row], ["page"])

    def test_generative_ai_totals_are_weighted_and_position_is_explicitly_unavailable(self):
        rows = [
            {"clicks": 1, "impressions": 10},
            {"clicks": 9, "impressions": 90},
        ]
        totals = G.generative_ai_totals(rows)
        self.assertEqual(totals["clicks"], 10)
        self.assertEqual(totals["impressions"], 100)
        self.assertEqual(totals["ctr_pct"], 10.0)
        self.assertIsNone(totals["position"])
        self.assertEqual(totals["position_status"], "not_available_for_generative_ai_scope")

    def test_collect_generative_ai_queries_summary_and_supported_dimensions_by_surface(self):
        calls = []

        def fake_paged(dimensions, start, end, **kwargs):
            dimension = dimensions[0] if dimensions else "summary_aggregate"
            search_type = kwargs["search_type"]
            aggregation_type = kwargs.get("aggregation_type")
            calls.append((search_type, dimension, kwargs["scope"], aggregation_type))
            sample_rows = {
                "page": [{"keys": ["/guide"], "clicks": 2, "impressions": 20, "ctr": 0.1}],
                "date": [{"keys": ["2026-11-30"], "clicks": 2, "impressions": 20, "ctr": 0.1}],
                "country": [{"keys": ["USA"], "clicks": 2, "impressions": 20, "ctr": 0.1}],
                "device": [{"keys": ["MOBILE"], "clicks": 2, "impressions": 20, "ctr": 0.1}],
                "summary_aggregate": [{"keys": [], "clicks": 5, "impressions": 50, "ctr": 0.1}],
            }
            response_aggregation = aggregation_type or ("byPage" if dimension == "page" else None)
            return {
                "rows": sample_rows[dimension],
                "metadata": {"first_incomplete_date": "2026-11-30"} if dimension == "date" else {},
                "response_aggregation_type": response_aggregation,
                "request_count": 1,
            }

        with mock.patch.object(G, "gsc_paged", side_effect=fake_paged):
            result = G.collect_generative_ai("2026-11-01", "2026-11-30", "token")

        self.assertTrue(result["available"])
        self.assertEqual(result["status"], "available")
        self.assertEqual(len(calls), 14)
        self.assertTrue(all(scope == "generativeAi" for _, _, scope, _ in calls))
        self.assertEqual(
            set(search_type for search_type, _, _, _ in calls),
            {"web", "webMultimodal", "discover"},
        )
        summary_calls = [call for call in calls if call[1] == "summary_aggregate"]
        self.assertEqual(len(summary_calls), 3)
        self.assertEqual(
            {(call[0], call[3]) for call in summary_calls},
            {("web", "byProperty"), ("webMultimodal", "byProperty"), ("discover", "byPage")},
        )
        dimension_calls = [call for call in calls if call[1] != "summary_aggregate"]
        self.assertEqual(
            {(call[0], call[1], call[3]) for call in dimension_calls},
            {
                ("web", "page", "byPage"), ("web", "date", "byProperty"),
                ("web", "country", "byProperty"), ("web", "device", "byProperty"),
                ("webMultimodal", "page", "byPage"), ("webMultimodal", "date", "byProperty"),
                ("webMultimodal", "country", "byProperty"), ("webMultimodal", "device", "byProperty"),
                ("discover", "page", "byPage"), ("discover", "date", "byPage"),
                ("discover", "country", "byPage"),
            },
        )

        web = result["surfaces"]["web"]
        self.assertEqual(web["requested_dimensions"], ["page", "date", "country", "device"])
        self.assertEqual(web["unsupported_dimensions"], [])
        self.assertEqual(web["summary_aggregate"]["status"], "row_returned")
        self.assertEqual(web["summary_aggregate"]["requested_aggregation_type"], "byProperty")
        self.assertEqual(web["summary_aggregate"]["metrics"]["impressions"], 50)
        self.assertEqual(web["dimension_aggregation_types"]["page"], "byPage")
        self.assertEqual(web["dimension_aggregation_types"]["date"], "byProperty")
        self.assertEqual(web["page_dimension_returned_totals"]["impressions"], 20)
        self.assertIsNone(web["page_dimension_returned_totals"]["position"])
        self.assertFalse(web["query_level_available"])
        self.assertEqual(
            web["dimensions"]["date"]["metadata"]["first_incomplete_date"],
            "2026-11-30",
        )

        discover = result["surfaces"]["discover"]
        self.assertEqual(discover["requested_dimensions"], ["page", "date", "country"])
        self.assertEqual(discover["unsupported_dimensions"], ["device"])
        self.assertEqual(discover["summary_aggregate"]["requested_aggregation_type"], "byPage")
        self.assertEqual(discover["dimension_aggregation_types"]["date"], "byPage")
        self.assertEqual(discover["dimension_aggregation_types"]["country"], "byPage")
        self.assertEqual(discover["status"], "rows_returned")
        self.assertFalse(any(call[0] == "discover" and call[1] == "device" for call in calls))

    def test_empty_api_rows_are_no_rows_not_an_api_failure(self):
        def fake_paged(dimensions, start, end, **kwargs):
            return {
                "rows": [], "metadata": {}, "response_aggregation_type": None,
                "request_count": 1,
            }

        with mock.patch.object(G, "gsc_paged", side_effect=fake_paged):
            result = G.collect_generative_ai(
                "2026-11-01", "2026-11-30", "token",
                search_types=("web",), dimensions=("page", "date"),
            )
        self.assertTrue(result["available"])
        self.assertEqual(result["status"], "no_rows_returned")
        self.assertEqual(result["surfaces"]["web"]["status"], "no_rows_returned")
        self.assertEqual(result["surfaces"]["web"]["page_dimension_returned_totals"]["impressions"], 0)
        self.assertIsNone(result["surfaces"]["web"]["page_dimension_returned_totals"]["ctr_pct"])
        self.assertEqual(result["surfaces"]["web"]["summary_aggregate"]["status"], "no_rows_returned")
        self.assertIsNone(result["surfaces"]["web"]["summary_aggregate"]["metrics"])

    def test_api_errors_remain_unavailable_or_partial_not_zero(self):
        def failing(*args, **kwargs):
            raise RuntimeError("API rejected scope")

        with mock.patch.object(G, "gsc_paged", side_effect=failing):
            result = G.collect_generative_ai(
                "2026-11-01", "2026-11-30", "token",
                search_types=("web",), dimensions=("page",),
            )
        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "unavailable")
        self.assertEqual(result["surfaces"]["web"]["status"], "unavailable")
        self.assertIn("page", result["surfaces"]["web"]["errors"])
        self.assertIn("summary_aggregate", result["surfaces"]["web"]["errors"])
        self.assertIsNone(result["surfaces"]["web"]["summary_aggregate"])
        self.assertIsNone(result["surfaces"]["web"]["page_dimension_returned_totals"])

    def test_gsc_report_timezone_is_fixed_to_pacific_time(self):
        def fake_paged(*args, **kwargs):
            return {
                "rows": [], "metadata": {}, "response_aggregation_type": None,
                "request_count": 1,
            }

        with mock.patch.object(G, "gsc_paged", side_effect=fake_paged):
            result = G.collect_generative_ai(
                "2026-11-01", "2026-11-30", "token",
                search_types=("web",), dimensions=("page",),
            )
        self.assertEqual(result["report_timezone"], "America/Los_Angeles")
        self.assertEqual(result["property_tz"], "America/Los_Angeles")
        self.assertIn("legacy aliases", result["timezone_compatibility_note"])

        with self.assertRaisesRegex(ValueError, "fixed to America/Los_Angeles"):
            G.collect_generative_ai(
                "2026-11-01", "2026-11-30", "token",
                search_types=("web",), dimensions=("page",),
                report_tz="Africa/Johannesburg",
            )

    def test_summary_aggregate_failure_is_partial_when_dimensions_succeed(self):
        def fake_paged(dimensions, *args, **kwargs):
            if not dimensions:
                raise RuntimeError("aggregate denied")
            return {
                "rows": [], "metadata": {}, "response_aggregation_type": None,
                "request_count": 1,
            }

        with mock.patch.object(G, "gsc_paged", side_effect=fake_paged):
            result = G.collect_generative_ai(
                "2026-11-01", "2026-11-30", "token",
                search_types=("web",), dimensions=("page",),
            )
        self.assertTrue(result["available"])
        self.assertEqual(result["status"], "partial")
        self.assertIsNone(result["surfaces"]["web"]["summary_aggregate"])
        self.assertIn("summary_aggregate", result["surfaces"]["web"]["errors"])

    def test_missing_access_token_is_not_reported_as_zero_and_keeps_report_clock(self):
        result = G.collect_generative_ai("2026-11-01", "2026-11-30", None)
        self.assertFalse(result["available"])
        self.assertEqual(result["status"], "auth_unavailable")
        self.assertEqual(result["surfaces"], {})
        self.assertEqual(result["window"], {"start": "2026-11-01", "end": "2026-11-30"})
        self.assertEqual(result["data_state"], "all")
        self.assertEqual(result["report_timezone"], "America/Los_Angeles")
        self.assertEqual(result["property_tz"], "America/Los_Angeles")
        self.assertTrue(result["pulled_at_report_tz"].endswith("-08:00") or
                        result["pulled_at_report_tz"].endswith("-07:00"))
        self.assertEqual(result["report_today"], result["property_today"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
