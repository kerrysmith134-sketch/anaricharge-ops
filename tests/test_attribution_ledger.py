import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from unittest import mock


SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    "scripts", "knowledge", "attribution_ledger.py",
)
SPEC = importlib.util.spec_from_file_location("attribution_ledger", SCRIPT)
ATTRIBUTION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ATTRIBUTION)


class AttributionLedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.workspace = os.path.join(self.temp.name, "ops-workspace")
        self.ledger_dir = os.path.join(self.workspace, "knowledge", "attribution")
        os.makedirs(self.ledger_dir)
        self.ledger_path = os.path.join(self.ledger_dir, "ledger.jsonl")
        self.registry_path = os.path.join(
            self.workspace, "knowledge", "experiments", "registry.json"
        )
        os.makedirs(os.path.dirname(self.registry_path))
        self.patches = [
            mock.patch.object(ATTRIBUTION, "WS", self.workspace),
            mock.patch.object(ATTRIBUTION, "LEDGER", self.ledger_path),
            mock.patch.object(ATTRIBUTION, "REGISTRY", self.registry_path),
        ]
        for patcher in self.patches:
            patcher.start()

    def tearDown(self):
        for patcher in reversed(self.patches):
            patcher.stop()
        self.temp.cleanup()

    def run_cli(self, *args):
        import sys
        with mock.patch.object(sys, "argv", [SCRIPT, *args]):
            with contextlib.redirect_stdout(io.StringIO()):
                return ATTRIBUTION.main()

    def test_workspace_path_is_portable_and_env_overridable(self):
        override = os.path.join(self.temp.name, "custom-ops")
        self.assertEqual(
            ATTRIBUTION.workspace_from_env({
                ATTRIBUTION.WORKSPACE_ENV: override,
            }),
            os.path.abspath(override),
        )
        self.assertEqual(ATTRIBUTION.workspace_from_env({}), ATTRIBUTION.OPS_ROOT)

    def test_add_update_and_check_use_workspace_files(self):
        with open(self.registry_path, "w", encoding="utf-8") as handle:
            json.dump({"experiments": [{"id": "experiment-1", "status": "running"}]}, handle)

        self.assertEqual(self.run_cli(
            "add", "--skill", "search-keywords", "--action", "commercial query review",
            "--expect", "clicks_14d", "--experiment", "experiment-1",
        ), 0)
        rows = ATTRIBUTION.read()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["experiment"], "experiment-1")
        self.assertEqual(rows[0]["result"], "pending")
        self.assertEqual(self.run_cli("check"), 0)

        self.assertEqual(self.run_cli(
            "update", "--experiment", "experiment-1", "--result", "pass",
            "--evidence", "verified report reference",
        ), 0)
        updated = ATTRIBUTION.read()[0]
        self.assertEqual(updated["result"], "pass")
        self.assertEqual(updated["evidence"], "verified report reference")
        self.assertIn("updated_at", updated)
        self.assertEqual(self.run_cli("check"), 0)

    def test_check_rejects_judged_experiment_with_pending_ledger_entry(self):
        with open(self.registry_path, "w", encoding="utf-8") as handle:
            json.dump({"experiments": [{"id": "experiment-1", "status": "judged"}]}, handle)
        ATTRIBUTION.write([{
            "at": "2026-12-01", "skill": "geo-ai-visibility", "card_ids": [],
            "action": "test", "expect": "clicks_14d", "baseline": "",
            "result": "pending", "evidence": "", "experiment": "experiment-1",
        }])
        self.assertEqual(self.run_cli("check"), 1)

    def test_write_replaces_ledger_atomically_without_leaving_temp_files(self):
        ATTRIBUTION.write([{"experiment": "atomic-test", "result": "pending"}])
        self.assertTrue(os.path.isfile(self.ledger_path))
        self.assertEqual(
            [name for name in os.listdir(self.ledger_dir) if name.startswith(".ledger-")],
            [],
        )
        self.assertEqual(ATTRIBUTION.read()[0]["experiment"], "atomic-test")


if __name__ == "__main__":
    unittest.main()
