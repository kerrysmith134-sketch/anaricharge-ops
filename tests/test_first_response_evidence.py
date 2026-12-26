import contextlib
import hashlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from argparse import Namespace
from unittest.mock import patch


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "metrics", "lead_lifecycle.py")
SPEC = importlib.util.spec_from_file_location("lead_lifecycle_response", SCRIPT)
LEADS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(LEADS)


class FirstResponseEvidenceTests(unittest.TestCase):
    def _ledger(self, directory, record):
        path = os.path.join(directory, "lifecycle.jsonl")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")
        return path

    def _args(self, **overrides):
        values = {
            "submission_id": "sid-1",
            "responded_at": "2026-12-26T10:30:00+00:00",
            "by": "sales-owner",
            "channel": "email",
            "evidence_ref": "crm-message-123",
        }
        values.update(overrides)
        return Namespace(**values)

    def _record(self, **overrides):
        value = {
            "submission_id": "sid-1",
            "created_at": "2026-12-26T10:00:00+00:00",
            "status": "new",
            "events": [],
        }
        value.update(overrides)
        return value

    def test_records_first_response_and_only_reference_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self._ledger(directory, self._record())
            with patch.object(LEADS, "LEDGER", path):
                self.assertEqual(LEADS.cmd_record_response(self._args()), 0)
                saved = LEADS.load()["sid-1"]
        response = saved["first_response"]
        self.assertEqual(response["responded_at"], "2026-12-26T10:30:00+00:00")
        self.assertEqual(response["by"], "sales-owner")
        self.assertEqual(response["channel"], "email")
        self.assertEqual(response["evidence_ref_sha256"],
                         hashlib.sha256(b"crm-message-123").hexdigest())
        self.assertNotIn("crm-message-123", str(saved))
        self.assertEqual(saved["events"][-1]["reason"], "first_response_recorded")

    def test_first_response_is_immutable(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self._ledger(directory, self._record(first_response={"responded_at": "existing"}))
            with patch.object(LEADS, "LEDGER", path), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(LEADS.cmd_record_response(self._args()), 1)
                saved = LEADS.load()["sid-1"]
        self.assertEqual(saved["first_response"]["responded_at"], "existing")

    def test_rejects_timezone_naive_or_pre_submission_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self._ledger(directory, self._record())
            with patch.object(LEADS, "LEDGER", path), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(LEADS.cmd_record_response(
                    self._args(responded_at="2026-12-26T10:30:00")), 2)
                self.assertEqual(LEADS.cmd_record_response(
                    self._args(responded_at="2026-12-26T09:00:00+00:00")), 1)
                self.assertNotIn("first_response", LEADS.load()["sid-1"])

    def test_requires_intake_review_before_response_recording(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self._ledger(directory, self._record(intake_review="pending"))
            with patch.object(LEADS, "LEDGER", path), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(LEADS.cmd_record_response(self._args()), 1)
                self.assertNotIn("first_response", LEADS.load()["sid-1"])


if __name__ == "__main__":
    unittest.main()
