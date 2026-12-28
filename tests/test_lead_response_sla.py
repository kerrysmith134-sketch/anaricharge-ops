import datetime as dt
import importlib.util
import os
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "metrics", "lead_response_sla.py")
SPEC = importlib.util.spec_from_file_location("lead_response_sla", SCRIPT)
SLA = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(SLA)


class LeadResponseSlaTests(unittest.TestCase):
    def test_aggregate_coverage_and_latency_without_pii(self):
        now = dt.datetime(2026, 12, 26, 12, 0, tzinfo=dt.timezone.utc)
        records = [
            {
                "submission_id": "secret-id-1",
                "email": "private@example.com",
                "created_at": "2026-12-26T10:00:00+00:00",
                "first_response": {
                    "responded_at": "2026-12-26T11:00:00+00:00",
                    "recorded_at": "2026-12-26T11:01:00+00:00",
                    "by": "sales-owner",
                    "channel": "email",
                    "evidence_ref_sha256": "a" * 64,
                    "evidence_type": "operator_attested_reference",
                },
            },
            {
                "submission_id": "secret-id-2",
                "created_at": "2026-12-26T09:00:00+00:00",
            },
            {
                "submission_id": "secret-id-3",
                "created_at": "2026-12-26T08:00:00+00:00",
                "first_response": {
                    "responded_at": "2026-12-26T10:00:00+00:00",
                    "recorded_at": "2026-12-26T10:01:00+00:00",
                    "by": "sales-owner",
                    "channel": "whatsapp",
                    "evidence_ref_sha256": "b" * 64,
                    "evidence_type": "operator_attested_reference",
                },
            },
        ]
        report = SLA.build_report(records, 30, now)
        self.assertEqual(report["cohort_submissions"], 3)
        self.assertEqual(report["operator_attested_first_responses"], 2)
        self.assertEqual(report["response_coverage_pct"], 66.67)
        self.assertEqual(report["response_latency_hours"]["median"], 1.5)
        self.assertEqual(report["channels"], {"email": 1, "whatsapp": 1})
        self.assertIsNone(report["sla_target"])
        self.assertNotIn("private@example.com", str(report))
        self.assertNotIn("secret-id", str(report))

    def test_future_response_timestamp_is_not_counted(self):
        now = dt.datetime(2026, 12, 26, 12, 0, tzinfo=dt.timezone.utc)
        report = SLA.build_report([{
            "created_at": "2026-12-26T08:00:00+00:00",
            "first_response": {
                "responded_at": "2026-12-27T09:00:00+00:00",
                "recorded_at": "2026-12-27T09:01:00+00:00",
                "by": "sales-owner", "channel": "email",
                "evidence_ref_sha256": "c" * 64,
                "evidence_type": "operator_attested_reference",
            },
        }], 30, now)
        self.assertEqual(report["invalid_response_records"], 1)
        self.assertEqual(report["operator_attested_first_responses"], 0)

    def test_response_without_operator_attestation_or_full_sha256_is_invalid(self):
        now = dt.datetime(2026, 12, 26, 12, 0, tzinfo=dt.timezone.utc)
        report = SLA.build_report([{
            "created_at": "2026-12-26T08:00:00+00:00",
            "first_response": {
                "responded_at": "2026-12-26T09:00:00+00:00",
                "recorded_at": "2026-12-26T09:01:00+00:00",
                "by": "sales-owner",
                "channel": "email",
                "evidence_ref_sha256": "abc",
            },
        }], 30, now)
        self.assertEqual(report["invalid_response_records"], 1)
        self.assertEqual(report["operator_attested_first_responses"], 0)
        self.assertEqual(report["unresponded_or_unrecorded"], 0)

    def test_invalid_and_timezone_naive_response_is_not_counted(self):
        now = dt.datetime(2026, 12, 26, 12, 0, tzinfo=dt.timezone.utc)
        report = SLA.build_report([{
            "created_at": "2026-12-26T08:00:00+00:00",
            "first_response": {
                "responded_at": "2026-12-26T09:00:00",
                "recorded_at": "2026-12-26T09:01:00+00:00",
                "by": "sales-owner", "channel": "email",
                "evidence_ref_sha256": "d" * 64,
                "evidence_type": "operator_attested_reference",
            },
        }], 30, now)
        self.assertEqual(report["invalid_response_records"], 1)
        self.assertEqual(report["operator_attested_first_responses"], 0)


if __name__ == "__main__":
    unittest.main()
