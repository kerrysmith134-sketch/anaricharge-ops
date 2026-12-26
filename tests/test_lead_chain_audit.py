import datetime as dt
import importlib.util
import os
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "metrics", "lead_chain_audit.py")
SPEC = importlib.util.spec_from_file_location("lead_chain_audit", SCRIPT)
AUDIT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(AUDIT)


class LeadChainAuditTests(unittest.TestCase):
    def test_report_reconciles_d1_outbox_and_lifecycle_without_pii(self):
        today = dt.datetime.now(dt.timezone.utc).date().isoformat()
        submissions = [
            {"submission_id": "sid-1"},
            {"submission_id": "sid-2"},
        ]
        outbox = [
            {"kind": "notify", "status": "sent", "n": 1},
            {"kind": "notify", "status": "dead", "n": 1},
        ]
        audits = [{"action": "lead_notified", "n": 1}]
        lifecycle = {
            "sid-1": {
                "created_at": today + "T10:00:00+00:00",
                "status": "saqo",
                "pipeline_value": 25000,
                "events": [{"by": "sales-owner", "to": "saqo"}],
                "first_response": {
                    "responded_at": today + "T10:30:00+00:00",
                    "recorded_at": today + "T10:31:00+00:00",
                    "by": "sales-owner",
                    "channel": "email",
                    "evidence_ref_sha256": "a" * 64,
                    "evidence_type": "operator_attested_reference",
                },
                "email": "must-not-appear@example.com",
            }
        }
        report = AUDIT.build_report(submissions, outbox, audits, lifecycle, 30,
                                    generated_at="2026-12-26T00:00:00+00:00")
        self.assertEqual(report["d1"]["submissions"], 2)
        self.assertEqual(report["d1"]["without_lifecycle_record"], 1)
        self.assertEqual(report["d1"]["lifecycle_record_without_d1_row"], 0)
        self.assertEqual(report["outbox"]["notify:dead"], 1)
        self.assertEqual(report["lifecycle"]["saqo_and_won_pipeline_value_usd"], 25000)
        self.assertEqual(report["lifecycle"]["records_with_operator_event"], 1)
        self.assertEqual(report["lifecycle"]["records_with_operator_attested_first_response"], 1)
        self.assertEqual(report["lifecycle"]["median_first_response_hours"], 0.5)
        self.assertEqual(report["lifecycle"]["sales_first_response_evidence"],
                         "operator_attested_reference_hash_not_provider_verified")
        self.assertNotIn("email", str(report))
        self.assertNotIn("must-not-appear", str(report))

    def test_incomplete_first_response_evidence_is_not_counted_as_human_response(self):
        today = dt.datetime.now(dt.timezone.utc).date().isoformat()
        report = AUDIT.build_report(
            [{"submission_id": "sid-1"}], [], [],
            {"sid-1": {
                "created_at": today + "T08:00:00+00:00",
                "status": "new",
                "first_response": {
                    "responded_at": today + "T08:30:00+00:00",
                    "recorded_at": today + "T08:31:00+00:00",
                    "by": "sales-owner",
                    "channel": "email",
                    "evidence_ref_sha256": "short-hash",
                },
            }},
            30,
        )
        self.assertEqual(report["lifecycle"]["records_with_operator_attested_first_response"], 0)
        self.assertEqual(report["lifecycle"]["invalid_operator_first_response_evidence_records"], 1)
        self.assertIsNone(report["lifecycle"]["median_first_response_hours"])

    def test_out_of_window_ledger_records_are_not_counted_as_orphans(self):
        old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=60)).date().isoformat()
        report = AUDIT.build_report(
            [{"submission_id": "current"}], [], [],
            {"old": {"created_at": old, "status": "won", "pipeline_value": 5000}},
            30,
        )
        self.assertEqual(report["d1"]["lifecycle_record_without_d1_row"], 0)
        self.assertEqual(report["lifecycle"]["records_in_window"], 0)
        self.assertEqual(report["lifecycle"]["saqo_and_won_pipeline_value_usd"], 0)


if __name__ == "__main__":
    unittest.main()
