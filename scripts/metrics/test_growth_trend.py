#!/usr/bin/env python3
"""Regression tests for the GSC growth control loop."""
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.metrics import growth_trend as gt


class GrowthTrendTests(unittest.TestCase):
    def test_default_workspace_is_derived_from_repository_location(self):
        self.assertEqual(
            gt.DEFAULT_WORKSPACE,
            Path(gt.__file__).resolve().parents[2],
        )

    def test_workspace_override_is_resolved_from_environment(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.dict("os.environ", {"ANARI_WEBSITE_WORKSPACE": td}):
                self.assertEqual(gt.resolve_workspace(), Path(td))

    def test_workspace_override_rejects_relative_path(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.multiple(
                gt,
                WS=Path("relative/workspace"),
                SITE=Path("relative/workspace/06-site/anari-new-site"),
                COHORT_FILE=Path("relative/workspace/knowledge/cohorts/2026-12.json"),
                FREEZE_FILE=Path("relative/workspace/ops/FREEZE.json"),
            ), patch.dict("os.environ", {"ANARI_WEBSITE_WORKSPACE": "relative/workspace"}):
                with self.assertRaisesRegex(
                    gt.DataQualityError, "ANARI_WEBSITE_WORKSPACE must be an absolute path"
                ):
                    gt.validate_workspace()

    def test_workspace_validation_accepts_explicit_linux_workspace_layout(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "scripts").mkdir()
            (root / "scripts/gsc_pull.py").write_text("# fixture\\n", encoding="utf-8")
            (root / "06-site/anari-new-site/site").mkdir(parents=True)
            (root / "knowledge/cohorts").mkdir(parents=True)
            (root / "knowledge/cohorts/2026-12.json").write_text("{}", encoding="utf-8")
            (root / "ops").mkdir()
            (root / "ops/FREEZE.json").write_text("{}", encoding="utf-8")
            with patch.multiple(
                gt,
                WS=root,
                SITE=root / "06-site/anari-new-site",
                COHORT_FILE=root / "knowledge/cohorts/2026-12.json",
                FREEZE_FILE=root / "ops/FREEZE.json",
            ):
                gt.validate_workspace()

    def test_workspace_validation_fails_with_actionable_missing_paths(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            with patch.multiple(
                gt,
                WS=root,
                SITE=root / "06-site/anari-new-site",
                COHORT_FILE=root / "knowledge/cohorts/2026-12.json",
                FREEZE_FILE=root / "ops/FREEZE.json",
            ), patch.dict("os.environ", {"ANARI_WEBSITE_WORKSPACE": ""}, clear=False):
                with self.assertRaisesRegex(
                    gt.DataQualityError,
                    "ANARI_WEBSITE_WORKSPACE.*absolute path",
                ):
                    gt.validate_workspace()

    def test_week_windows_uses_last_complete_monday_sunday_week(self):
        windows = gt.week_windows(2, dt.date(2026, 12, 15))
        self.assertEqual(
            windows,
            [
                (dt.date(2026, 11, 30), dt.date(2026, 12, 6)),
                (dt.date(2026, 12, 7), dt.date(2026, 12, 13)),
            ],
        )

    def test_week_windows_applies_t_plus_two_when_as_of_sunday(self):
        windows = gt.week_windows(2, dt.date(2026, 12, 13))
        self.assertEqual(
            windows,
            [
                (dt.date(2026, 11, 23), dt.date(2026, 11, 29)),
                (dt.date(2026, 11, 30), dt.date(2026, 12, 6)),
            ],
        )

    def test_week_windows_rejects_less_than_two_weeks(self):
        with self.assertRaises(ValueError):
            gt.week_windows(1, dt.date(2026, 12, 15))

    def fixture(self):
        return {
            "auth": "ok",
            "window": {"start": "2026-12-07", "end": "2026-12-13"},
            "page_totals": {
                "clicks": 8, "impressions": 1000, "ctr": 0.8,
                "avg_position_weighted": 12.5,
            },
            "pages": [
                {"page": "https://www.anaricharge.com/blog/a", "clicks": 0,
                 "impressions": 400, "position": 8.0},
                {"page": "https://www.anaricharge.com/markets/france", "clicks": 8,
                 "impressions": 600, "position": 20.0},
            ],
        }

    def test_load_accepts_complete_authenticated_snapshot(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "gsc.json"
            path.write_text(json.dumps(self.fixture()), encoding="utf-8")
            data = gt.load(path, (dt.date(2026, 12, 7), dt.date(2026, 12, 13)))
            self.assertEqual(data["page_totals"]["impressions"], 1000)

    def test_load_rejects_auth_failure_instead_of_zeroing_traffic(self):
        data = self.fixture()
        data["auth"] = "failed: expired token"
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "gsc.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(gt.DataQualityError):
                gt.load(path)

    def test_load_rejects_wrong_window(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "gsc.json"
            path.write_text(json.dumps(self.fixture()), encoding="utf-8")
            with self.assertRaisesRegex(gt.DataQualityError, "date window mismatch"):
                gt.load(path, (dt.date(2026, 11, 30), dt.date(2026, 12, 6)))

    def test_load_rejects_gsc_api_error(self):
        data = self.fixture()
        data["gsc_error"] = "quota exceeded"
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "gsc.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(gt.DataQualityError):
                gt.load(path)

    def test_build_week_uses_page_total_counts_and_reports_target_gap(self):
        data = self.fixture()
        week = gt.build_week_record(
            dt.date(2026, 12, 7), dt.date(2026, 12, 13), data
        )
        self.assertEqual(week["clicks_per_day"], round(8 / 7, 2))
        self.assertEqual(week["impressions_per_day"], round(1000 / 7, 1))
        self.assertEqual(week["ctr_pct"], 0.8)
        self.assertEqual(week["target"]["impressions_per_day"], 1000)
        self.assertEqual(week["target"]["ctr_pct"], 5.0)
        self.assertEqual(week["target"]["clicks_per_day_at_both_targets"], 50)

    def test_grouping_preserves_language_segment(self):
        self.assertEqual(gt.group_of("/es/blog/guia"), "es/blog")
        self.assertEqual(gt.group_of("/markets/france"), "markets")
        self.assertEqual(gt.group_of("/"), "home")


    def test_age_cohorts_separate_mature_new_and_unknown_pages(self):
        pages = {
            "/blog/established": {
                "impressions": 700, "clicks": 7, "ctr_pct": 1.0, "position": 9.0
            },
            "/markets/recent": {
                "impressions": 200, "clicks": 1, "ctr_pct": 0.5, "position": 25.0
            },
            "/blog/untracked": {
                "impressions": 100, "clicks": 0, "ctr_pct": 0.0, "position": 40.0
            },
        }
        dates = {
            "/blog/established": dt.date(2026, 10, 1),
            "/markets/recent": dt.date(2026, 12, 10),
        }
        with patch.object(
            gt, "first_commit_date", side_effect=lambda path, cache: dates.get(path)
        ):
            cohorts = gt.age_cohort_metrics(pages, dt.date(2026, 12, 13), {})
        self.assertEqual(cohorts["mature_ge14d"]["impressions"], 700)
        self.assertEqual(cohorts["new_lt14d"]["impressions"], 200)
        self.assertEqual(cohorts["unknown_age"]["impressions"], 100)
        self.assertEqual(pages["/blog/established"]["age_cohort"], "mature_ge14d")

    def test_mature_page_loss_plus_new_page_share_gain_emits_mix_warning(self):
        base = {
            "start": "2026-11-30", "end": "2026-12-06", "days": 7,
            "impressions_per_day": 1000, "clicks_per_day": 10, "position": 20.0,
            "pages": {}, "groups": {}, "churn": {},
            "age_cohorts": {
                "mature_ge14d": {"impressions": 7000, "impression_share_pct": 70},
                "new_lt14d": {"impressions": 3000, "impression_share_pct": 30},
                "unknown_age": {"impressions": 0, "impression_share_pct": 0},
            },
        }
        current = {
            "start": "2026-12-07", "end": "2026-12-13", "days": 7,
            "impressions_per_day": 1000, "clicks_per_day": 10, "position": 20.0,
            "pages": {}, "groups": {}, "churn": {},
            "age_cohorts": {
                "mature_ge14d": {"impressions": 3500, "impression_share_pct": 50},
                "new_lt14d": {"impressions": 3500, "impression_share_pct": 50},
                "unknown_age": {"impressions": 0, "impression_share_pct": 0},
            },
        }
        payload, alerts = gt.make_report([base, current], set())
        self.assertTrue(any("mix-shift warning" in item for item in alerts))
        self.assertEqual(payload["weeks"][1]["age_mix_wow"]["new_page_impression_share_delta_pp"], 20)


    def test_freeze_state_is_active_only_inside_approved_window(self):
        state = {
            "active": True,
            "start": "2026-12-15",
            "end": "2027-01-05",
            "approved_by": "user",
            "reason": "approved freeze",
            "allow_during_freeze": ["noindex cleanup"],
            "blocked_during_freeze": ["new pages", "bulk title edits"],
            "measurement": {"review_on": "2027-01-05"},
        }
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "FREEZE.json"
            path.write_text(json.dumps(state), encoding="utf-8")
            with patch.object(gt, "FREEZE_FILE", path):
                active = gt.load_site_freeze(dt.date(2026, 12, 15))
                self.assertTrue(active["active"])
                self.assertEqual(active["deferred_until"], "2027-01-06")
                before = gt.load_site_freeze(dt.date(2026, 12, 14))
                self.assertFalse(before["active"])
                self.assertEqual(before["state"], "scheduled")
                after = gt.load_site_freeze(dt.date(2027, 1, 6))
                self.assertFalse(after["active"])
                self.assertEqual(after["state"], "expired")

    def test_missing_or_invalid_freeze_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "missing.json"
            with patch.object(gt, "FREEZE_FILE", path):
                with self.assertRaises(gt.DataQualityError):
                    gt.load_site_freeze(dt.date(2026, 12, 15))
            path.write_text('{"active": true}', encoding="utf-8")
            with patch.object(gt, "FREEZE_FILE", path):
                with self.assertRaises(gt.DataQualityError):
                    gt.load_site_freeze(dt.date(2026, 12, 15))

    def test_active_freeze_keeps_diagnostics_but_defers_content_actions(self):
        data = self.fixture()
        week = gt.build_week_record(
            dt.date(2026, 12, 7), dt.date(2026, 12, 13), data
        )
        freeze = {
            "active": True,
            "state": "active",
            "start": "2026-12-15",
            "end": "2027-01-05",
            "deferred_until": "2027-01-06",
            "review_on": "2027-01-05",
            "allow_during_freeze": ["noindex cleanup"],
            "blocked_during_freeze": ["new pages"],
        }
        payload, _ = gt.make_report([week], set(), freeze)
        opportunities = payload["weeks"][0]["opportunities"]
        self.assertGreater(len(opportunities), 0)
        self.assertTrue(all(item["action_allowed"] is False for item in opportunities))
        self.assertTrue(all(item["action_status"] == "deferred_by_site_freeze" for item in opportunities))
        self.assertTrue(all(item["deferred_until"] == "2027-01-06" for item in opportunities))
        self.assertTrue(payload["site_freeze"]["active"])

    def test_priority_classifier_separates_ctr_and_ranking_opportunities(self):
        pages = {
            "/blog/low-ctr": {
                "impressions": 400, "clicks": 0, "ctr_pct": 0.0, "position": 8.0
            },
            "/markets/deep-ranking": {
                "impressions": 250, "clicks": 1, "ctr_pct": 0.4, "position": 35.0
            },
        }
        result = gt.page_opportunities(pages, set())
        by_path = {item["path"]: item["issue"] for item in result}
        self.assertIn("low-CTR", by_path["/blog/low-ctr"])
        self.assertIn("ranking/coverage", by_path["/markets/deep-ranking"])

    def test_registered_cohort_pages_are_held_out_of_edit_recommendations(self):
        pages = {
            "/blog/ev-charging-revenue-share-hotels-parking": {
                "impressions": 100, "clicks": 0, "ctr_pct": 0.0, "position": 5.0
            },
            "/blog/other-opportunity": {
                "impressions": 200, "clicks": 0, "ctr_pct": 0.0, "position": 8.0
            },
        }
        held = {"/blog/ev-charging-revenue-share-hotels-parking"}
        result = gt.page_opportunities(pages, held)
        self.assertEqual([item["path"] for item in result], ["/blog/other-opportunity"])

    def test_report_lists_held_pages_separately_from_actionable_opportunities(self):
        data = self.fixture()
        hold = "/blog/a"
        week = gt.build_week_record(
            dt.date(2026, 12, 7), dt.date(2026, 12, 13), data
        )
        payload, _ = gt.make_report([week], {hold})
        self.assertEqual(
            [item["path"] for item in payload["weeks"][0]["held_pages"]],
            [hold],
        )
        self.assertNotIn(
            hold,
            [item["path"] for item in payload["weeks"][0]["opportunities"]],
        )

    def test_missing_cohort_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            with patch.object(gt, "COHORT_FILE", Path(td) / "missing.json"):
                with self.assertRaises(gt.DataQualityError):
                    gt.load_cohort_holds(dt.date(2026, 12, 15))

    def test_failed_pull_is_reported_not_accepted_as_empty_week(self):
        with tempfile.TemporaryDirectory() as td:
            fake_ws = Path(td)
            (fake_ws / "scripts").mkdir()
            (fake_ws / "scripts/gsc_pull.py").write_text("", encoding="utf-8")
            with patch.object(gt, "WS", fake_ws), patch.object(gt, "DAILY", fake_ws / "daily"), \
                 patch.object(gt, "run_checked", return_value=type(
                     "Result", (), {"returncode": 1, "stderr": "token expired", "stdout": ""})()):
                with self.assertRaisesRegex(gt.DataQualityError, "GSC pull failed"):
                    gt.ensure_pull(dt.date(2026, 12, 7), dt.date(2026, 12, 13))


if __name__ == "__main__":
    unittest.main()
