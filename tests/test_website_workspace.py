import importlib.util
import os
import unittest
from pathlib import Path
from unittest import mock
from unittest import mock


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "workspace_config.py"
SPEC = importlib.util.spec_from_file_location("anari_workspace_config", MODULE_PATH)
WORKSPACE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(WORKSPACE)


class WebsiteWorkspaceTests(unittest.TestCase):
    def test_default_workspace_is_derived_from_ops_checkout(self):
        expected = MODULE_PATH.resolve().parents[1]
        self.assertEqual(WORKSPACE.resolve_workspace({}), expected)

    def test_absolute_environment_override_is_expanded_and_resolved(self):
        with mock.patch.dict(
            os.environ, {"ANARI_WEBSITE_WORKSPACE": "/tmp/anari-workspace"}
        ):
            self.assertEqual(
                WORKSPACE.resolve_workspace(),
                Path("/tmp/anari-workspace"),
            )

    def test_relative_environment_override_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "must be an absolute path"):
            WORKSPACE.resolve_workspace({"ANARI_WEBSITE_WORKSPACE": "relative/path"})

    def test_blank_override_uses_repo_derived_default(self):
        expected = MODULE_PATH.resolve().parents[1]
        self.assertEqual(
            WORKSPACE.resolve_workspace({"ANARI_WEBSITE_WORKSPACE": "  "}),
            expected,
        )


if __name__ == "__main__":
    unittest.main()
