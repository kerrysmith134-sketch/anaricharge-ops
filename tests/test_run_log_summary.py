import contextlib
import datetime as dt
import importlib.util
import io
import json
import os
import tempfile
import unittest
from argparse import Namespace
from unittest.mock import patch


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "metrics", "run_log.py")
SPEC = importlib.util.spec_from_file_location("anari_run_log", SCRIPT)
RUN_LOG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUN_LOG)


class RunLogSummaryTests(unittest.TestCase):
    def test_skipped_is_not_counted_as_failure_and_unknown_stays_unknown(self):
        now = dt.datetime.now().astimezone().isoformat(timespec="seconds")
        records = [
            {"at": now, "agent": "R2", "qa": "pass", "outputs": "a.md"},
            {"at": now, "agent": "R2", "qa": "fail", "outputs": ""},
            {"at": now, "agent": "R2", "qa": "skipped", "outputs": ""},
            {"at": now, "agent": "R2", "qa": "unknown", "outputs": ""},
            {"at": now, "agent": "R2", "outputs": ""},
        ]
        with tempfile.TemporaryDirectory() as directory:
            log_path = os.path.join(directory, "run-log.jsonl")
            with open(log_path, "w", encoding="utf-8") as handle:
                for record in records:
                    handle.write(json.dumps(record) + "\\n")
            output = io.StringIO()
            with patch.object(RUN_LOG, "LOG", log_path), contextlib.redirect_stdout(output):
                self.assertEqual(RUN_LOG.cmd_summary(Namespace(days=30)), 0)

        rendered = output.getvalue()
        self.assertIn("skipped", rendered)
        # pass=1, fail=1, skipped=1, unknown=2, outputs=1
        row = next(line for line in rendered.splitlines() if line.startswith("R2"))
        self.assertEqual(row.split(), ["R2", "5", "1", "1", "1", "2", "1"])

    def test_empty_log_reports_no_records(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(RUN_LOG, "LOG", os.path.join(directory, "missing.jsonl")):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    self.assertEqual(RUN_LOG.cmd_summary(Namespace(days=30)), 0)
        self.assertIn("没有 run 记录", output.getvalue())


if __name__ == "__main__":
    unittest.main()
