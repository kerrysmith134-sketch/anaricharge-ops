import hashlib
import importlib.util
import os
import tempfile
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "metrics", "run_log.py")
SPEC = importlib.util.spec_from_file_location("anari_run_log_evidence", SCRIPT)
RUN_LOG = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RUN_LOG)


class RunLogEvidenceTests(unittest.TestCase):
    def test_runtime_skill_file_is_hashed_from_exact_path(self):
        with tempfile.TemporaryDirectory() as directory:
            skill_dir = os.path.join(directory, "geo-ai-visibility")
            os.makedirs(skill_dir)
            payload = b"runtime skill content\n"
            with open(os.path.join(skill_dir, "SKILL.md"), "wb") as handle:
                handle.write(payload)
            rows = RUN_LOG.resolve_skill_file_evidence("geo-ai-visibility", directory)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["file_status"], "verified")
        self.assertEqual(rows[0]["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertEqual(rows[0]["usage_attestation"], "caller_declared")

    def test_missing_and_traversal_skills_are_not_reported_as_verified(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = RUN_LOG.resolve_skill_file_evidence("missing,../outside", directory)
        self.assertEqual({r["file_status"] for r in rows}, {"not_verified", "invalid_path"})
        self.assertTrue(all(r["sha256"] is None for r in rows))

    def test_method_file_is_hashed_and_traversal_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            payload = b"keyword method\n"
            with open(os.path.join(directory, "keyword-strategy.md"), "wb") as handle:
                handle.write(payload)
            rows = RUN_LOG.resolve_method_file_evidence(
                "keyword-strategy.md,../secrets.md", directory)
        verified = next(r for r in rows if r["file_status"] == "verified")
        invalid = next(r for r in rows if r["file_status"] == "invalid_path")
        self.assertEqual(verified["sha256"], hashlib.sha256(payload).hexdigest())
        self.assertIsNone(invalid["sha256"])


if __name__ == "__main__":
    unittest.main()
