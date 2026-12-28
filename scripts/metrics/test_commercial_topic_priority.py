#!/usr/bin/env python3
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics import commercial_topic_priority as C

AS_OF = dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)


class CommercialTopicPriorityTests(unittest.TestCase):
    def setUp(self):
        self.demand = {"generated_at": "2026-12-16T10:00:00+00:00",
                       "window": {"start": "2026-12-01", "end": "2026-12-14"},
                       "source_quality": {"auth": "ok", "property": "sc-domain:anaricharge.com",
                                          "data_state": "final", "property_tz": "America/Los_Angeles",
                                          "property_today": "2026-12-16", "warning": None}, "rows": [
            {"slug": "cpo-dc-fast-charging", "primary": "CPO DC fast charging network", "features": ["cpo", "fast"],
             "focused_impressions": 18, "broad_impressions": 42, "coverage_impressions": 60,
             "top_queries": [], "coverage": [{"url": "https://www.anaricharge.com/solutions/cpo/", "impressions": 60}], "verdict": "PASS"},
            {"slug": "cold-climate-bess", "primary": "Cold climate battery storage", "features": ["cold", "climate", "battery"],
             "focused_impressions": 0, "broad_impressions": 2, "coverage_impressions": 0,
             "top_queries": [], "coverage": [], "verdict": "FAIL"},
        ]}
        self.opportunity = {"generated_at": "2026-12-16T10:00:00+00:00",
                            "window": {"start": "2026-12-01", "end": "2026-12-14"},
                            "source_quality": {"auth": "ok", "property": "sc-domain:anaricharge.com",
                                               "data_state": "final", "property_tz": "America/Los_Angeles",
                                               "property_today": "2026-12-16", "warning": None}, "rows": [
            {"page": "https://www.anaricharge.com/solutions/cpo", "opportunity_clicks": 3.5},
        ]}
        self.leads = {
            "generated_at": "2026-12-16T10:00:00+00:00", "window_days": 90,
            "records": 4, "sales_eligible_records": 3,
            "content_path_feedback": [{"path": "/solutions/cpo", "records": 2, "saqo_current": 1, "won": 1, "lost": 0, "pipeline_usd_confirmed": 80000}],
            "project_feedback": [{"product_category": "dc_ev_charging", "records": 2, "saqo_current": 1, "won": 1, "lost": 0, "pipeline_usd_confirmed": 80000}],
            "segment_feedback": {"cpo": {"records": 2, "saqo_current": 1, "won": 1, "lost": 0, "pipeline_usd_confirmed": 80000}},
        }
        self.policy = {"freeze_active": True, "freeze_state": "active", "freeze_end": "2027-01-05",
                       "cohort_active": True, "cohort_state": "active", "protected_paths": {"/solutions/cpo"}}
        self.page_registry = C.load_json(C.ROOT / "knowledge/attribution/commercial-page-family-registry.json")

    def test_direct_content_path_proof_is_top_priority_and_freeze_defers_execution(self):
        out = C.build_report(self.demand, self.opportunity, self.leads, self.policy, as_of=AS_OF)
        row = out["topics"][0]
        self.assertEqual(row["priority"], "P1_COMMERCIAL_PROOF")
        self.assertEqual(row["commercial_evidence"]["direct_content_totals"]["won"], 1)
        self.assertEqual(row["site_action_status"], "deferred_by_site_freeze")
        self.assertFalse(out["site_policy"]["publication_authorized"])

    def test_fail_demand_never_recommends_new_url_even_with_no_other_evidence(self):
        demand = {"generated_at": self.demand["generated_at"],
                  "window": self.demand["window"], "source_quality": self.demand["source_quality"],
                  "rows": [self.demand["rows"][1]]}
        out = C.build_report(demand, None, None, self.policy, as_of=AS_OF)
        row = out["topics"][0]
        self.assertEqual(row["priority"], "HOLD_INSUFFICIENT_EVIDENCE")
        self.assertIn("Do not create a new URL", row["recommended_action"])

    def test_fail_demand_with_commercial_proof_stays_existing_page_only(self):
        row = dict(self.demand["rows"][0], verdict="FAIL")
        demand = dict(self.demand, rows=[row])
        out = C.build_report(demand, None, self.leads, self.policy, as_of=AS_OF)
        result = out["topics"][0]
        self.assertEqual(result["priority"], "P1_COMMERCIAL_PROOF")
        self.assertIn("Do not create a new URL", result["recommended_action"])

    def test_window_mismatch_suppresses_opportunity_value(self):
        opportunity = dict(self.opportunity, window={"start": "2026-11-01", "end": "2026-11-30"})
        out = C.build_report(self.demand, opportunity, None, self.policy, as_of=AS_OF)
        row = out["topics"][0]
        self.assertEqual(row["search_opportunity"]["window_alignment"], "mismatch")
        self.assertFalse(row["search_opportunity"]["usable"])
        self.assertIsNone(row["search_opportunity"]["opportunity_clicks_estimate"])

    def test_missing_opportunity_window_does_not_claim_alignment_or_use_opportunity(self):
        opportunity = dict(self.opportunity, window=None)
        out = C.build_report(self.demand, opportunity, None, self.policy, as_of=AS_OF)
        row = out["topics"][0]
        self.assertEqual(row["search_opportunity"]["window_alignment"], "unknown")
        self.assertFalse(row["search_opportunity"]["usable"])
        self.assertIsNone(row["search_opportunity"]["opportunity_clicks_estimate"])

    def test_product_and_segment_matches_are_separate_not_added_to_direct_leads(self):
        out = C.build_report(self.demand, None, self.leads, self.policy, as_of=AS_OF)
        commercial = out["topics"][0]["commercial_evidence"]
        self.assertEqual(commercial["direct_content_totals"]["records"], 2)
        self.assertEqual(commercial["matched_product_categories"][0]["records"], 2)
        self.assertEqual(commercial["matched_segments"][0]["records"], 2)
        self.assertTrue(commercial["matched_product_and_segment_records_overlap_possible"])

    def test_aggregate_product_or_segment_outcomes_are_not_topic_attribution(self):
        leads = dict(self.leads, content_path_feedback=[])
        out = C.build_report(self.demand, None, leads, self.policy, as_of=AS_OF)
        row = out["topics"][0]
        evidence = row["commercial_evidence"]
        self.assertEqual(row["priority"], "P2_COMMERCIAL_SIGNAL")
        self.assertFalse(evidence["has_commercial_proof"])
        self.assertTrue(evidence["related_product_segment_outcomes_exist"])
        self.assertIn("not attributed to this topic", row["recommended_action"])

    def test_experiment_page_is_protected_after_freeze(self):
        policy = dict(self.policy, freeze_active=False, freeze_state="inactive")
        out = C.build_report(self.demand, None, None, policy, as_of=AS_OF)
        row = out["topics"][0]
        self.assertTrue(row["experiment_protected"])
        self.assertEqual(row["site_action_status"], "deferred_by_active_experiment")

    def test_unmatched_external_url_does_not_join_internal_content_path(self):
        leads = dict(self.leads, content_path_feedback=[{"path": "https://example.com/solutions/cpo", "records": 99}])
        out = C.build_report(self.demand, None, leads, self.policy, as_of=AS_OF)
        self.assertEqual(out["topics"][0]["commercial_evidence"]["direct_content_totals"]["records"], 0)

    def test_duplicate_normalized_content_path_fails_closed(self):
        leads = dict(self.leads, content_path_feedback=[{"path": "/solutions/cpo", "records": 1},
                                                        {"path": "https://www.anaricharge.com/solutions/cpo/", "records": 1}])
        with self.assertRaisesRegex(ValueError, "duplicate normalized"):
            C.build_report(self.demand, None, leads, self.policy, as_of=AS_OF)

    def test_commercial_count_fields_reject_fractional_and_non_finite_values(self):
        for bad in (True, 1.5, -1, float("nan"), float("inf")):
            with self.subTest(value=bad):
                demand = dict(self.demand, rows=[dict(self.demand["rows"][0],
                                                      focused_impressions=bad)])
                with self.assertRaisesRegex(ValueError, "non-negative integer"):
                    C.build_report(demand, None, None, self.policy, as_of=AS_OF)

    def test_opportunity_click_estimate_rejects_non_finite_values(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=bad):
                opportunity = dict(self.opportunity, rows=[
                    {"page": "https://www.anaricharge.com/solutions/cpo",
                     "opportunity_clicks": bad}
                ])
                with self.assertRaisesRegex(ValueError, "must be finite"):
                    C.build_report(self.demand, opportunity, None, self.policy, as_of=AS_OF)

    def test_missing_reports_remain_explicit(self):
        out = C.build_report(self.demand, None, None, self.policy, as_of=AS_OF)
        row = out["topics"][0]
        self.assertEqual(row["commercial_evidence"]["direct_content_totals"]["records"], 0)
        self.assertIsNone(row["search_opportunity"]["opportunity_clicks_estimate"])
        self.assertIsNone(out["sources"]["lead_report_generated_at"])

    def test_stale_lead_feedback_is_not_joined_into_topic_priority(self):
        stale = dict(self.leads, generated_at="2026-12-01T10:00:00+00:00")
        out = C.build_report(
            self.demand, None, stale, self.policy,
            max_lead_report_age_days=7,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
        )
        row = out["topics"][0]
        self.assertEqual(out["sources"]["lead_feedback_freshness"]["status"], "stale")
        self.assertFalse(out["sources"]["lead_feedback_usable"])
        self.assertEqual(row["priority"], "P3_DEMAND_VALIDATED")
        self.assertEqual(row["commercial_evidence"]["direct_content_totals"]["records"], 0)

    def test_fresh_lead_feedback_is_joined(self):
        out = C.build_report(
            self.demand, None, self.leads, self.policy,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
        )
        self.assertEqual(out["sources"]["lead_feedback_freshness"]["status"], "fresh")
        self.assertTrue(out["sources"]["lead_feedback_usable"])
        self.assertEqual(out["topics"][0]["priority"], "P1_COMMERCIAL_PROOF")

    def test_missing_invalid_and_future_lead_timestamps_fail_closed(self):
        for timestamp, expected in [
            (None, "unknown_timestamp"),
            ("not-a-date", "invalid_timestamp"),
            ("2026-12-17T00:00:00+00:00", "future_timestamp"),
        ]:
            payload = dict(self.leads, generated_at=timestamp)
            out = C.build_report(
                self.demand, None, payload, self.policy,
                as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
            )
            self.assertEqual(out["sources"]["lead_feedback_freshness"]["status"], expected)
            self.assertFalse(out["sources"]["lead_feedback_usable"])
            self.assertFalse(out["topics"][0]["commercial_evidence"]["has_commercial_proof"])

    def test_invalid_freshness_limit_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "non-negative integer"):
            C.build_report(self.demand, None, self.leads, self.policy, max_lead_report_age_days=-1, as_of=AS_OF)

    def test_freeze_and_cohort_policy_are_loaded_from_config(self):
        with tempfile.TemporaryDirectory() as td:
            freeze = Path(td) / "FREEZE.json"
            cohort = Path(td) / "cohort.json"
            freeze.write_text(json.dumps({"active": True, "start": "2026-12-15", "end": "2027-01-05"}))
            cohort.write_text(json.dumps({"window": {"starts_at": "2026-12-13", "window_end": "2026-12-26"},
                                         "pages": [{"url": "/solutions/cpo"}]}))
            policy = C._freeze_context(freeze, cohort, dt.date(2026, 12, 16))
            self.assertTrue(policy["freeze_active"])
            self.assertTrue(policy["cohort_active"])
            self.assertIn("/solutions/cpo", policy["protected_paths"])

    def test_duplicate_demand_slug_fails_closed(self):
        demand = dict(self.demand, rows=[self.demand["rows"][0], self.demand["rows"][0]])
        with self.assertRaisesRegex(ValueError, "duplicate demand slug"):
            C.build_report(demand, None, None, self.policy, as_of=AS_OF)

    def test_demand_source_rejects_wrong_property_stale_window_and_old_snapshot(self):
        for quality in [
            dict(self.demand["source_quality"], property="sc-domain:other.example"),
            dict(self.demand["source_quality"], property_today="2026-12-30"),
        ]:
            demand = dict(self.demand, source_quality=quality)
            with self.assertRaisesRegex(ValueError, "not usable"):
                C.build_report(demand, None, None, self.policy,
                               as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc))
        stale = dict(self.demand, generated_at="2026-12-01T00:00:00+00:00")
        with self.assertRaisesRegex(ValueError, "not usable"):
            C.build_report(stale, None, None, self.policy,
                           as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc))

    def test_demand_source_without_auth_metadata_is_rejected(self):
        demand = dict(self.demand)
        demand.pop("source_quality")
        with self.assertRaisesRegex(ValueError, "source_quality is required"):
            C.build_report(demand, None, None, self.policy, as_of=AS_OF)

    def test_demand_auth_failure_or_incomplete_window_is_rejected(self):
        for quality in [
            {"auth": "failed", "data_state": "final"},
            {"auth": "ok", "data_state": "all", "warning": "incomplete"},
            {"auth": "ok", "data_state": "unknown"},
        ]:
            demand = dict(self.demand, source_quality=quality)
            with self.assertRaises(ValueError):
                C.build_report(demand, None, None, self.policy, as_of=AS_OF)

    def test_demand_report_requires_a_valid_gsc_window(self):
        demand = dict(self.demand, window=None)
        with self.assertRaisesRegex(ValueError, "not usable"):
            C.build_report(demand, None, None, self.policy, as_of=AS_OF)

    def test_opportunity_wrong_property_and_stale_window_are_not_used(self):
        wrong = dict(self.opportunity,
                     source_quality=dict(self.opportunity["source_quality"], property="sc-domain:other.example"))
        out = C.build_report(self.demand, wrong, None, self.policy,
                             as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc))
        self.assertFalse(out["topics"][0]["search_opportunity"]["usable"])
        self.assertEqual(out["sources"]["opportunity_source_quality"]["status"], "wrong_property")

        stale = dict(self.opportunity, window={"start": "2026-11-01", "end": "2026-11-30"})
        out = C.build_report(self.demand, stale, None, self.policy,
                             as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc))
        self.assertFalse(out["topics"][0]["search_opportunity"]["usable"])
        self.assertEqual(out["sources"]["opportunity_source_quality"]["status"], "stale_window")

    def test_unverified_opportunity_report_is_not_used(self):
        unverified = dict(self.opportunity)
        unverified.pop("source_quality")
        out = C.build_report(self.demand, unverified, None, self.policy, as_of=AS_OF)
        row = out["topics"][0]
        self.assertEqual(row["search_opportunity"]["window_alignment"], "aligned")
        self.assertFalse(row["search_opportunity"]["usable"])
        self.assertEqual(out["sources"]["opportunity_source_quality"]["status"], "unknown")


    def test_cli_loads_page_registry_and_writes_page_family_feedback(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            demand_path = root / "demand.json"
            leads_path = root / "leads.json"
            registry_path = root / "page-registry.json"
            output_path = root / "report.json"
            demand_path.write_text(json.dumps(self.demand), encoding="utf-8")
            leads = dict(
                self.leads,
                content_path_feedback=[{
                    "path": "/products/aquila", "records": 1, "saqo_current": 1,
                    "won": 0, "lost": 0, "pipeline_usd_confirmed": 80000,
                }],
                project_feedback=[],
                segment_feedback={},
            )
            leads_path.write_text(json.dumps(leads), encoding="utf-8")
            registry_path.write_text(json.dumps(self.page_registry), encoding="utf-8")
            rc = C.main([
                "--demand", str(demand_path),
                "--leads", str(leads_path),
                "--page-registry", str(registry_path),
                "--freeze", str(root / "missing-freeze.json"),
                "--cohort", str(root / "missing-cohort.json"),
                "--as-of", "2026-12-16",
                "--out", str(output_path),
            ])
            self.assertEqual(rc, 0)
            report = json.loads(output_path.read_text(encoding="utf-8"))
            self.assertEqual(report["commercial_page_feedback"]["path_count"], 1)
            self.assertEqual(report["commercial_page_feedback"]["paths"][0]["page_family"], "product")
            self.assertEqual(report["commercial_page_feedback"]["paths"][0]["topic_mapping_status"],
                             "unmapped_to_topic_coverage")

    def test_product_path_is_classified_without_becoming_topic_attribution(self):
        leads = dict(
            self.leads,
            content_path_feedback=[{
                "path": "/products/aquila", "records": 1, "saqo_current": 1,
                "won": 0, "lost": 0, "pipeline_usd_confirmed": 80000,
            }],
            project_feedback=[],
            segment_feedback={},
        )
        out = C.build_report(
            self.demand, None, leads, self.policy,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
            page_registry=self.page_registry,
        )
        feedback = out["commercial_page_feedback"]
        self.assertEqual(feedback["status"], "valid")
        self.assertEqual(feedback["path_count"], 1)
        self.assertEqual(feedback["paths"][0]["path"], "/products/aquila")
        self.assertEqual(feedback["paths"][0]["page_family"], "product")
        self.assertEqual(feedback["paths"][0]["topic_mapping_status"], "unmapped_to_topic_coverage")
        self.assertEqual(feedback["paths"][0]["topic_slugs"], [])
        # Classification must not silently upgrade an unrelated topic to P1.
        self.assertNotEqual(out["topics"][0]["priority"], "P1_COMMERCIAL_PROOF")
        self.assertFalse(feedback["indexability_inferred"])
        self.assertFalse(feedback["topic_mapping_inferred"])

    def test_localized_product_tools_and_partner_inquiry_routes_are_classified(self):
        cases = {
            "/pt/products/aquila": "product",
            "/ru/tools/": "tool",
            "/es/partners": "partner",
            "/ru/inquiry": "inquiry",
            "/depot": "depot",
            "/es/cost/cargador-20-40-kw": "cost",
            "/ru/markets/armenia": "market",
            "/cases/bus-depot-czechia": "case",
            "/regulations/ethiopia": "regulation",
            "/turnkey/anari-os": "turnkey",
            "/who-we-serve/fleet-operators": "buyer_role",
            "/pt/who-we-serve": "buyer_role",
            "/maintenance": "maintenance_service",
            "/data/hot-climate-charging": "technical_data",
        }
        validated = C._validate_page_family_registry(self.page_registry)
        for raw, expected in cases.items():
            with self.subTest(path=raw):
                normalized = C.normalize_site_path(raw)
                self.assertEqual(C._classify_page_family(normalized, validated), expected)

    def test_page_family_registry_rejects_duplicate_path_assignment(self):
        invalid = {
            "schema_version": "commercial-page-family-registry-v1",
            "families": [
                {"family": "a", "exact_paths": ["/products"], "path_prefixes": []},
                {"family": "b", "exact_paths": ["/products/"], "path_prefixes": []},
            ],
        }
        with self.assertRaisesRegex(ValueError, "assigned more than once"):
            C._validate_page_family_registry(invalid)

    def test_unclassified_path_does_not_get_guessed_from_product_category(self):
        leads = dict(
            self.leads,
            content_path_feedback=[{
                "path": "/about", "records": 1, "saqo_current": 1,
                "won": 0, "lost": 0, "pipeline_usd_confirmed": 80000,
            }],
            project_feedback=[{
                "product_category": "dc_ev_charging", "records": 1,
                "saqo_current": 1, "won": 0, "lost": 0,
                "pipeline_usd_confirmed": 80000,
            }],
            segment_feedback={},
        )
        out = C.build_report(
            self.demand, None, leads, self.policy,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
            page_registry=self.page_registry,
        )
        feedback = out["commercial_page_feedback"]
        self.assertEqual(feedback["paths"][0]["page_family"], None)
        self.assertEqual(feedback["unclassified_paths"], ["/about"])
        self.assertFalse(feedback["indexability_inferred"])

    def test_unmapped_first_party_feedback_is_visible_but_not_assigned_to_a_topic(self):
        leads = dict(
            self.leads,
            content_path_feedback=[{
                "path": "/products/aquila", "records": 1, "saqo_current": 0,
                "won": 0, "lost": 0, "pipeline_usd_confirmed": 0,
            }],
            project_feedback=[],
            segment_feedback={},
        )
        out = C.build_report(
            self.demand, None, leads, self.policy,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
        )
        topic = out["topics"][0]
        coverage = out["attribution_coverage"]
        self.assertEqual(topic["commercial_evidence"]["direct_content_paths"], [])
        self.assertNotEqual(topic["priority"], "P1_COMMERCIAL_PROOF")
        self.assertEqual(coverage["status"], "unmapped_paths")
        self.assertEqual(coverage["attributed_feedback_path_count"], 1)
        self.assertEqual(coverage["mapped_feedback_path_count"], 0)
        self.assertEqual(
            coverage["unmapped_direct_content_paths"][0]["path"],
            "/products/aquila",
        )
        self.assertEqual(
            coverage["unmapped_direct_content_paths"][0]["records"], 1
        )

    def test_unknown_path_feedback_is_not_normalized_into_a_site_url(self):
        demand = dict(self.demand, rows=[dict(
            self.demand["rows"][0],
            coverage=[{"url": "https://www.anaricharge.com/(unknown)", "impressions": 1}],
        )])
        leads = dict(
            self.leads,
            content_path_feedback=[{
                "path": "(unknown)", "records": 1, "saqo_current": 1,
                "won": 0, "lost": 0, "pipeline_usd_confirmed": 80000,
            }],
            project_feedback=[],
            segment_feedback={},
        )
        out = C.build_report(
            demand, None, leads, self.policy,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
        )
        topic = out["topics"][0]
        coverage = out["attribution_coverage"]
        self.assertIsNone(C.normalize_site_path("(unknown)"))
        self.assertEqual(topic["commercial_evidence"]["direct_content_paths"], [])
        self.assertFalse(topic["commercial_evidence"]["has_commercial_proof"])
        self.assertNotEqual(topic["priority"], "P1_COMMERCIAL_PROOF")
        self.assertEqual(coverage["status"], "unknown_path_attribution")
        self.assertEqual(coverage["unmapped_direct_content_paths"], [])
        self.assertEqual(coverage["unknown_path_feedback"]["records"], 1)
        self.assertEqual(coverage["unknown_path_feedback"]["saqo_current"], 1)

    def test_unusable_lead_report_does_not_report_missing_paths_as_zero(self):
        stale = dict(self.leads, generated_at="2026-12-01T10:00:00+00:00")
        out = C.build_report(
            self.demand, None, stale, self.policy,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
        )
        coverage = out["attribution_coverage"]
        self.assertEqual(coverage["status"], "lead_report_unusable")
        self.assertIsNone(coverage["attributed_feedback_path_count"])
        self.assertIsNone(coverage["unmapped_direct_content_paths"])
        self.assertIsNone(coverage["unknown_path_feedback"])
        self.assertEqual(out["commercial_page_feedback"]["status"], "lead_report_unusable")
        self.assertIsNone(out["commercial_page_feedback"]["path_count"])
        self.assertIsNone(out["commercial_page_feedback"]["paths"])

    def test_mapped_page_feedback_does_not_appear_as_unmapped(self):
        out = C.build_report(
            self.demand, None, self.leads, self.policy,
            as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc),
        )
        coverage = out["attribution_coverage"]
        self.assertEqual(coverage["status"], "all_known_paths_mapped")
        self.assertEqual(coverage["attributed_feedback_path_count"], 1)
        self.assertEqual(coverage["mapped_feedback_path_count"], 1)
        self.assertEqual(coverage["unmapped_direct_content_paths"], [])

if __name__ == "__main__":
    unittest.main(verbosity=2)
