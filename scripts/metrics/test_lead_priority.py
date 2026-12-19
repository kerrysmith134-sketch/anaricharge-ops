#!/usr/bin/env python3
"""Offline tests for the read-only Lead Fit / Intent triage and feedback report."""
import datetime as dt
import json
import os
import tempfile
import unittest
from scripts.metrics import lead_priority as P


def record(sid="sid-1", **extra):
    row = {"submission_id": sid, "created_at": "2026-12-15T12:00:00+00:00",
           "status": "new", "intake_review": "not_required", "company": "",
           "project_type": "", "project_note": "", "form_type": "inquiry",
           "consent": 0, "qualification": {}, "pipeline_value": 0,
           "content_path": "", "events": []}
    row.update(extra)
    return row


class LeadPriorityTests(unittest.TestCase):
    def test_unknown_fields_are_not_false_or_auto_disqualified(self):
        out = P.assess_lead(record())
        self.assertEqual(out["lead_fit_score"], 0)
        self.assertEqual(out["lead_intent_score"], 0)
        self.assertEqual(out["evidence_coverage_pct"], 0)
        self.assertEqual(out["priority"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(out["missing_qualification_fields"], list(P.QUAL_KEYS))
        self.assertFalse(out["saqo_gate_passed"])
        self.assertTrue(out["not_a_deal_probability"])

    def test_high_fit_and_intent_reaches_sales_review_not_saqo(self):
        row = record(company="Regional CPO and charging network operator",
                     project_type="DC fast charger deployment",
                     project_note="RFP issued for 12 x 240 kW chargers; site secured; commissioning in Q2 2027",
                     qualification={"real_contact": True, "icp": True, "market": True,
                                    "need": True, "trigger": True, "accepted": False})
        out = P.assess_lead(row)
        self.assertEqual((out["lead_fit_score"], out["lead_intent_score"]), (100, 100))
        self.assertEqual(out["priority"], "P1_SALES_REVIEW")
        self.assertEqual(out["detected_segment_candidates"], ["cpo"])
        self.assertEqual(out["detected_product_categories"], ["dc_ev_charging"])
        self.assertEqual(out["text_evidence"]["quantified_scope"], "12 x 240")
        self.assertFalse(out["saqo_gate_passed"])

    def test_intake_review_blocks_even_high_scoring_record(self):
        row = record(intake_review="pending", company="CPO", project_type="BESS",
                     project_note="RFP issued for 5 MWh battery storage, commissioning Q4 2027",
                     qualification={k: True for k in P.QUAL_KEYS})
        out = P.assess_lead(row)
        self.assertEqual(out["lead_fit_score"], 100)
        self.assertEqual(out["priority"], "HOLD_INTAKE_REVIEW")
        self.assertFalse(out["intake_eligible"])
        self.assertFalse(out["saqo_gate_passed"])

    def test_explicit_negative_is_reported_but_not_auto_disqualified(self):
        row = record(company="Fleet", qualification={"real_contact": True, "icp": False,
                     "market": True, "need": True, "trigger": False})
        out = P.assess_lead(row)
        self.assertIn("icp_explicitly_false", out["negative_signals"])
        self.assertNotEqual(out["priority"], "CLOSED_NO_AUTO_ACTION")
        self.assertEqual(row["status"], "new")

    def test_marketing_consent_does_not_change_scores(self):
        a = record(company="EPC", project_type="DC charger", project_note="RFP for 20 chargers",
                   qualification={"icp": True, "market": True, "need": True, "trigger": True})
        b = dict(a, consent=1)
        self.assertEqual(P.assess_lead(a)["lead_fit_score"], P.assess_lead(b)["lead_fit_score"])
        self.assertEqual(P.assess_lead(a)["lead_intent_score"], P.assess_lead(b)["lead_intent_score"])

    def test_sales_acceptance_is_not_buyer_intent_points(self):
        a = record(project_note="RFP for 10 chargers", qualification={"need": True, "trigger": True, "accepted": False})
        b = record(project_note="RFP for 10 chargers", qualification={"need": True, "trigger": True, "accepted": True})
        self.assertEqual(P.assess_lead(a)["lead_intent_score"], P.assess_lead(b)["lead_intent_score"])

    def test_text_classification_is_a_candidate_hint_only(self):
        row = record(company="Electrical contractor / EPC",
                     project_type="Solar PV plus BESS and EV charging",
                     project_note="Depot project; 2 MW PV and 4 MWh storage")
        out = P.assess_lead(row)
        self.assertIn("epc_integrator", out["detected_segment_candidates"])
        self.assertIn("integrated_solar_storage_charging", out["detected_product_categories"])
        self.assertIn("bess_energy_storage", out["detected_product_categories"])
        self.assertIn("dc_ev_charging", out["detected_product_categories"])
        self.assertEqual(out["priority"], "P3_MANUAL_REVIEW")

    def test_closed_record_does_not_reenter_active_queue(self):
        out = P.assess_lead(record(status="lost", qualification={"icp": True}))
        self.assertEqual(out["priority"], "CLOSED_NO_AUTO_ACTION")

    def test_content_feedback_is_count_based_and_rates_are_not_computed(self):
        rows = [
            record("a", content_path="https://www.anaricharge.com/solutions/cpo", company="CPO",
                   project_type="DC fast charging", status="saqo", pipeline_value=80000,
                   qualification={"icp": True, "market": True, "real_contact": True, "need": True, "trigger": True, "accepted": True}),
            record("b", content_path="/solutions/cpo", company="CPO",
                   project_type="DC fast charging", status="lost",
                   events=[{"to": "lost", "reason": "lost", "note": "No approved budget"}],
                   qualification={"icp": True, "market": True, "real_contact": True, "need": True, "trigger": False, "accepted": False}),
            record("c", content_path="/blog/bess-project-cost", company="EPC",
                   project_type="BESS", status="sal",
                   qualification={"icp": True, "market": True, "real_contact": True, "need": True}),
        ]
        as_of = dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc)
        out = P.build_feedback_report(rows, days=90, as_of=as_of)
        self.assertEqual((out["records"], out["current_saqo"], out["confirmed_pipeline_usd"]), (3, 1, 80000))
        cpo = out["content_path_feedback"][0]
        self.assertEqual((cpo["path"], cpo["records"], cpo["saqo_current"], cpo["lost"]),
                         ("/solutions/cpo", 2, 1, 1))
        self.assertEqual(cpo["sample_status"], "descriptive_only")
        self.assertEqual(out["sample_policy"]["conversion_rates"], "not_computed")
        self.assertEqual(out["lost_reasons"], {"No approved budget": 1})

    def test_pending_intake_is_excluded_from_sales_feedback(self):
        rows = [record("a", status="saqo", intake_review="pending",
                       qualification={k: True for k in P.QUAL_KEYS}, pipeline_value=50000)]
        out = P.build_feedback_report(rows, as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        self.assertEqual((out["records"], out["sales_eligible_records"], out["held_for_intake_review"]), (1, 0, 1))
        self.assertEqual((out["current_saqo"], out["confirmed_pipeline_usd"]), (0, 0))

    def test_saqo_and_won_with_incomplete_qualification_are_held_out_of_feedback(self):
        complete = {k: True for k in P.QUAL_KEYS}
        invalid_saqo = dict(complete, accepted=False)
        rows = [
            record("invalid-saqo", status="saqo", qualification=invalid_saqo,
                   content_path="/solutions/cpo", pipeline_value=50000),
            record("valid-won", status="won", qualification=complete,
                   content_path="/solutions/cpo", pipeline_value=25000),
            record("invalid-won", status="won", qualification={k: True for k in P.QUAL_KEYS if k != "trigger"},
                   content_path="/solutions/bess", pipeline_value=90000),
        ]
        out = P.build_feedback_report(rows, as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        self.assertEqual(out["sales_eligible_records"], 3)
        self.assertEqual(out["feedback_eligible_records"], 1)
        self.assertEqual(out["held_for_qualification_integrity"], 2)
        self.assertEqual((out["current_saqo"], out["won"], out["confirmed_pipeline_usd"]), (1, 1, 25000))
        paths = {row["path"]: row for row in out["content_path_feedback"]}
        self.assertEqual(set(paths), {"/solutions/cpo"})
        self.assertEqual(paths["/solutions/cpo"]["won"], 1)
        by_id = {row["submission_id"]: row for row in out["priority_review_queue"]}
        self.assertNotIn("invalid-saqo", by_id)
        self.assertNotIn("invalid-won", by_id)

    def test_assessment_holds_saqo_status_when_six_condition_evidence_is_incomplete(self):
        row = record(status="saqo", qualification={"real_contact": True, "icp": True})
        out = P.assess_lead(row)
        self.assertEqual(out["priority"], "HOLD_QUALIFICATION_INTEGRITY")
        self.assertEqual(out["qualification_integrity_issues"],
                         ["market", "need", "trigger", "accepted"])

    def test_blank_and_unknown_intake_states_are_held_consistently(self):
        complete = {k: True for k in P.QUAL_KEYS}
        rows = [
            record("blank", status="saqo", intake_review="", qualification=complete, pipeline_value=50000),
            record("unknown", status="won", intake_review="mystery", qualification=complete, pipeline_value=90000),
            record("legacy", status="saqo", qualification=complete, pipeline_value=70000),
            record("approved", status="won", intake_review="approved", qualification=complete, pipeline_value=30000),
        ]
        out = P.build_feedback_report(rows, as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        self.assertEqual(out["sales_eligible_records"], 2)
        self.assertEqual(out["held_for_intake_review"], 2)
        self.assertEqual(out["current_saqo"], 2)
        self.assertEqual(out["won"], 1)
        self.assertEqual(out["confirmed_pipeline_usd"], 100000)
        self.assertEqual(out["intake_review_hold_reasons"],
                         {"empty_explicit_value": 1, "mystery": 1})
        by_id = {r["submission_id"]: r for r in out["priority_review_queue"]}
        self.assertNotIn("blank", by_id)
        self.assertNotIn("unknown", by_id)

    def test_assessment_and_report_share_intake_eligibility(self):
        for value in ("", "unknown", "pending", "rejected"):
            row = record(status="saqo", intake_review=value,
                         qualification={k: True for k in P.QUAL_KEYS})
            assessment = P.assess_lead(row)
            report = P.build_feedback_report(
                [row], as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc)
            )
            self.assertFalse(assessment["intake_eligible"], value)
            self.assertEqual(report["sales_eligible_records"], 0, value)
            self.assertEqual(report["current_saqo"], 0, value)

    def test_report_omits_old_records_outside_cohort_but_discloses_them(self):
        old = record(created_at="2026-01-01T00:00:00+00:00")
        out = P.build_feedback_report([old], days=30, as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        self.assertEqual(out["records"], 0)
        self.assertEqual(out["ledger_records_total"], 1)
        self.assertEqual(out["records_outside_window"], 1)
        self.assertEqual(out["cohort_status"], "no_records_in_window")

    def test_report_fails_closed_on_invalid_timestamps_instead_of_dropping_rows(self):
        for created_at in ("", None, "not-a-date"):
            with self.subTest(created_at=created_at):
                with self.assertRaisesRegex(ValueError, "invalid_created_at=1"):
                    P.build_feedback_report(
                        [record(created_at=created_at)],
                        as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc),
                    )

    def test_report_fails_closed_on_future_created_at_instead_of_counting_it_as_recent(self):
        future = record(status="won", created_at="2026-12-16T12:10:01+00:00",
                        qualification={key: True for key in P.QUAL_KEYS}, pipeline_value=100000)
        with self.assertRaisesRegex(ValueError, "future_created_at=1"):
            P.build_feedback_report(
                [future], as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)
            )

    def test_report_allows_small_future_clock_skew(self):
        row = record(created_at="2026-12-16T12:04:59+00:00")
        out = P.build_feedback_report(
            [row], as_of=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)
        )
        self.assertEqual(out["records"], 1)

    def test_report_fails_closed_on_invalid_pipeline_amounts_and_statuses(self):
        for amount in (True, -1, 10.5, "10.25", "not-a-number", float("nan"), float("inf")):
            with self.subTest(amount=amount):
                with self.assertRaisesRegex(ValueError, "invalid_pipeline_value=1"):
                    P.build_feedback_report(
                        [record(pipeline_value=amount)],
                        as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc),
                    )
        with self.assertRaisesRegex(ValueError, "unknown_status=1"):
            P.build_feedback_report(
                [record(status="mql-ish")],
                as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc),
            )

    def test_report_accepts_exact_whole_usd_numeric_strings_without_float_truncation(self):
        complete = {key: True for key in P.QUAL_KEYS}
        row = record(status="won", pipeline_value="25000.00", qualification=complete)
        out = P.build_feedback_report(
            [row], as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc)
        )
        self.assertEqual(out["confirmed_pipeline_usd"], 25000)

    def test_external_content_path_does_not_collapse_into_first_party_path(self):
        complete = {key: True for key in P.QUAL_KEYS}
        external = record("external", content_path="https://example.com/solutions/cpo",
                          status="won", pipeline_value=100000, qualification=complete)
        internal = record("internal", content_path="https://www.anaricharge.com/solutions/cpo",
                          status="saqo", pipeline_value=50000, qualification=complete)
        out = P.build_feedback_report(
            [external, internal], as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc)
        )
        by_path = {row["path"]: row for row in out["content_path_feedback"]}
        self.assertIn("(external:example.com)", by_path)
        self.assertIn("/solutions/cpo", by_path)
        self.assertEqual(by_path["(external:example.com)"]["won"], 1)
        self.assertEqual(by_path["/solutions/cpo"]["saqo_current"], 1)
        self.assertEqual(by_path["/solutions/cpo"]["won"], 0)

    def test_protocol_relative_external_content_path_is_not_first_party(self):
        self.assertEqual(P._path_key("//example.com/solutions/cpo"), "(external:example.com)")
        self.assertEqual(P._path_key("https://www.anaricharge.com/solutions/cpo/"), "/solutions/cpo")

    def test_ledger_parser_missing_file_is_not_misreported_as_zero_leads(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "missing-ledger.jsonl")
            with self.assertRaises(FileNotFoundError):
                P.load_ledger(path)

    def test_existing_empty_ledger_is_explicitly_identified(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "empty-ledger.jsonl")
            open(path, "w", encoding="utf-8").close()
            out = P.build_feedback_report(
                P.load_ledger(path).values(),
                as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc),
            )
            self.assertEqual(out["ledger_records_total"], 0)
            self.assertEqual(out["ledger_status"], "empty")
            self.assertEqual(out["cohort_status"], "no_records_in_window")

    def test_ledger_parser_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "ledger.jsonl")
            with open(path, "w", encoding="utf-8") as f:
                f.write(json.dumps(record(), ensure_ascii=False) + "\n")
                f.write(json.dumps(record(), ensure_ascii=False) + "\n")
            with self.assertRaisesRegex(ValueError, "duplicate"):
                P.load_ledger(path)
            with open(path, "w", encoding="utf-8") as f:
                f.write("{invalid\n")
            with self.assertRaisesRegex(ValueError, "line 1"):
                P.load_ledger(path)


    def test_content_path_json_array_uses_entry_page(self):
        # 2026-12-16 real-data shape: track.js writes content_path as chronological JSON array.
        self.assertEqual(P._path_key('[{"p":"/products/aquila","t":1},{"p":"/inquiry","t":2}]'),
                         "/products/aquila")
        self.assertEqual(P._path_key('[{"p":"/inquiry","t":1}]'), "/inquiry")

    def test_content_path_array_with_form_entry_falls_back_to_same_site_referrer(self):
        row = record("a", status="sal", content_path='[{"p":"/inquiry","t":1}]',
                     attr_first='{"referrer":"https://www.anaricharge.com/products/aquila"}')
        out = P.build_feedback_report([row], as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        paths = {r["path"]: r for r in out["content_path_feedback"]}
        self.assertIn("/products/aquila", paths)
        self.assertNotIn('[{"p":"/inquiry","t":1}]', paths)

    def test_content_path_external_referrer_is_not_used(self):
        row = record("a", status="sal", content_path='[{"p":"/inquiry","t":1}]',
                     attr_first='{"referrer":"https://example.com/products/aquila"}')
        out = P.build_feedback_report([row], as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        paths = {r["path"] for r in out["content_path_feedback"]}
        self.assertEqual(paths, {"/inquiry"})

    def test_empty_content_path_without_referrer_remains_unknown(self):
        row = record("a", status="sal", content_path="", attr_first="")
        out = P.build_feedback_report([row], as_of=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        paths = {r["path"] for r in out["content_path_feedback"]}
        self.assertEqual(paths, {"(unknown)"})

    def test_last_touch_referrer_is_separate_from_content_path_feedback(self):
        row = record(
            "saqo-last-touch",
            status="saqo",
            qualification={key: True for key in P.QUAL_KEYS},
            attr_first="",
            attr_last=json.dumps({
                "referrer": "https://www.anaricharge.com/about?utm_source=chatgpt.com",
                "line": "C-organic",
            }),
            content_path="",
            pipeline_value=80000,
        )
        out = P.build_feedback_report(
            [row], as_of=dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc)
        )

        refs = {item["referrer_key"]: item for item in out["last_touch_referrer_feedback"]}
        self.assertEqual(refs["/about"]["saqo_current"], 1)
        self.assertEqual(refs["/about"]["pipeline_usd_confirmed"], 80000)
        self.assertEqual(refs["/about"]["signal_type"], "referrer_path")
        self.assertEqual(refs["/about"]["evidence_class"], "last_touch_referrer_only")
        self.assertEqual(out["content_path_feedback"][0]["path"], "(unknown)")
        self.assertEqual(out["current_saqo"], 1)
        self.assertIn("must not be mapped", out["last_touch_interpretation"])

    def test_last_touch_external_referrer_is_host_only_and_not_page_evidence(self):
        row = record(
            "external-last-touch",
            attr_last='{"referrer":"https://chatgpt.com/share/private-path?token=secret"}',
            content_path="",
            attr_first="",
        )
        out = P.build_feedback_report(
            [row], as_of=dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc)
        )
        refs = {item["referrer_key"]: item for item in out["last_touch_referrer_feedback"]}
        self.assertIn("(external:chatgpt.com)", refs)
        self.assertEqual(refs["(external:chatgpt.com)"]["signal_type"], "external_host")
        self.assertNotIn("private-path", json.dumps(out["last_touch_referrer_feedback"]))
        self.assertNotIn("token=secret", json.dumps(out["last_touch_referrer_feedback"]))
        self.assertEqual(out["content_path_feedback"][0]["path"], "(unknown)")

    def test_missing_last_touch_is_counted_as_unknown_not_dropped(self):
        row = record("no-last-touch", attr_last="", content_path="", attr_first="")
        out = P.build_feedback_report(
            [row], as_of=dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc)
        )
        refs = {item["referrer_key"]: item for item in out["last_touch_referrer_feedback"]}
        self.assertEqual(refs["(unknown)"]["records"], 1)
        self.assertEqual(refs["(unknown)"]["signal_type"], "unknown")

    def test_malformed_last_touch_referrer_is_invalid_not_report_fatal(self):
        row = record(
            "malformed-last-touch",
            attr_last='{"referrer":"https://[invalid-ipv6"}',
            content_path="",
            attr_first="",
        )
        out = P.build_feedback_report(
            [row], as_of=dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc)
        )
        refs = {item["referrer_key"]: item for item in out["last_touch_referrer_feedback"]}
        self.assertEqual(refs["(invalid_source)"]["records"], 1)
        self.assertEqual(refs["(invalid_source)"]["signal_type"], "invalid")
        self.assertEqual(out["content_path_feedback"][0]["path"], "(unknown)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
