import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "knowledge" / "cohort_contamination_check.py"
SPEC = importlib.util.spec_from_file_location("anari_cohort_contamination", MODULE_PATH)
CONTAMINATION = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CONTAMINATION)


class CohortContaminationCheckTests(unittest.TestCase):
    def test_git_boundaries_use_property_timezone_and_dst(self):
        winter = CONTAMINATION.git_boundary("2026-12-13")
        summer = CONTAMINATION.git_boundary("2026-07-13")
        self.assertTrue(winter.endswith("-08:00"))
        self.assertTrue(summer.endswith("-07:00"))

    def test_site_repo_preflight_accepts_expected_ssh_origin(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(
            CONTAMINATION.subprocess,
            "run",
            side_effect=[
                mock.Mock(returncode=0, stdout="true\n", stderr=""),
                mock.Mock(
                    returncode=0,
                    stdout="git@github.com:kerrysmith134-sketch/anaricharge-website.git\n",
                    stderr="",
                ),
                mock.Mock(returncode=0, stdout="false\n", stderr=""),
                mock.Mock(returncode=0, stdout="", stderr=""),
            ],
        ):
            self.assertIsNone(CONTAMINATION.site_repo_preflight(td))

    def test_site_repo_preflight_rejects_wrong_remote(self):
        with tempfile.TemporaryDirectory() as td, mock.patch.object(
            CONTAMINATION.subprocess,
            "run",
            side_effect=[
                mock.Mock(returncode=0, stdout="true\n", stderr=""),
                mock.Mock(returncode=0, stdout="https://github.com/other/website.git\n", stderr=""),
            ],
        ):
            self.assertIn("origin remote", CONTAMINATION.site_repo_preflight(td))

    def test_site_repo_preflight_rejects_shallow_or_dirty_checkout(self):
        with tempfile.TemporaryDirectory() as td:
            shallow_results = [
                mock.Mock(returncode=0, stdout="true\n", stderr=""),
                mock.Mock(returncode=0, stdout="https://github.com/kerrysmith134-sketch/anaricharge-website.git\n", stderr=""),
                mock.Mock(returncode=0, stdout="true\n", stderr=""),
            ]
            with mock.patch.object(CONTAMINATION.subprocess, "run", side_effect=shallow_results):
                self.assertIn("shallow", CONTAMINATION.site_repo_preflight(td))

            dirty_results = [
                mock.Mock(returncode=0, stdout="true\n", stderr=""),
                mock.Mock(returncode=0, stdout="https://github.com/kerrysmith134-sketch/anaricharge-website.git\n", stderr=""),
                mock.Mock(returncode=0, stdout="false\n", stderr=""),
                mock.Mock(returncode=0, stdout=" M site/index.html\n", stderr=""),
            ]
            with mock.patch.object(CONTAMINATION.subprocess, "run", side_effect=dirty_results):
                self.assertIn("dirty", CONTAMINATION.site_repo_preflight(td))

    def test_remote_default_branch_tip_must_be_present_and_ancestor(self):
        with tempfile.TemporaryDirectory() as td:
            sha = "a" * 40
            with mock.patch.object(
                CONTAMINATION.subprocess,
                "run",
                side_effect=[
                    mock.Mock(returncode=0, stdout=f"{sha}\\tHEAD\\n", stderr=""),
                    mock.Mock(returncode=0, stdout="", stderr=""),
                    mock.Mock(returncode=0, stdout="", stderr=""),
                ],
            ):
                self.assertIsNone(CONTAMINATION.remote_default_branch_preflight(td))

    def test_missing_remote_tip_object_returns_unknown(self):
        with tempfile.TemporaryDirectory() as td:
            sha = "b" * 40
            with mock.patch.object(
                CONTAMINATION.subprocess,
                "run",
                side_effect=[
                    mock.Mock(returncode=0, stdout=f"{sha}\\tHEAD\\n", stderr=""),
                    mock.Mock(returncode=1, stdout="", stderr="missing"),
                ],
            ):
                self.assertIn(
                    "absent from the local object database",
                    CONTAMINATION.remote_default_branch_preflight(td),
                )

    def test_stale_local_head_returns_unknown(self):
        with tempfile.TemporaryDirectory() as td:
            sha = "c" * 40
            with mock.patch.object(
                CONTAMINATION.subprocess,
                "run",
                side_effect=[
                    mock.Mock(returncode=0, stdout=f"{sha}\\tHEAD\\n", stderr=""),
                    mock.Mock(returncode=0, stdout="", stderr=""),
                    mock.Mock(returncode=1, stdout="", stderr="not ancestor"),
                ],
            ):
                self.assertIn(
                    "does not contain",
                    CONTAMINATION.remote_default_branch_preflight(td),
                )

    def test_missing_site_workspace_is_unknown_not_clean(self):
        with tempfile.TemporaryDirectory() as td:
            cohort = Path(td) / "cohort.json"
            cohort.write_text(json.dumps({"pages": []}), encoding="utf-8")
            with (
                mock.patch.object(CONTAMINATION, "COHORT", str(cohort)),
                mock.patch.object(CONTAMINATION, "SITE", str(Path(td) / "missing-site")),
                mock.patch("sys.argv", ["cohort_contamination_check.py"]),
            ):
                self.assertEqual(CONTAMINATION.main(), 2)

    def test_non_git_site_directory_is_unknown_not_clean(self):
        with tempfile.TemporaryDirectory() as td:
            cohort = Path(td) / "cohort.json"
            cohort.write_text(
                json.dumps({"pages": [{"patch": {"file": "index.html"}}]}),
                encoding="utf-8",
            )
            with (
                mock.patch.object(CONTAMINATION, "COHORT", str(cohort)),
                mock.patch.object(CONTAMINATION, "SITE", td),
                mock.patch("sys.argv", ["cohort_contamination_check.py"]),
            ):
                self.assertEqual(CONTAMINATION.main(), 2)


if __name__ == "__main__":
    unittest.main()
