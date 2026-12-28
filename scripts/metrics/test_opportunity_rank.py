import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics import opportunity_rank as O

NOW = dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)


class OpportunityRankTests(unittest.TestCase):
    def _snapshot(self, root, path, end, impressions):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({
            "auth": "ok",
            "property": "sc-domain:anaricharge.com",
            "generated_at": "2026-12-16T10:00:00+00:00",
            "method": {"data_state": "final", "property_tz": "America/Los_Angeles",
                       "property_today": "2026-12-16"},
            "window": {"start": "2026-12-01", "end": end},
            "pages": [{"page": "https://www.anaricharge.com/a", "impressions": impressions,
                       "clicks": 0, "position": 8}]
        }), encoding="utf-8")
        return target

    def test_latest_snapshot_uses_window_end_across_root_and_daily(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            self._snapshot(root, "08-execution/gsc-20261220.json", "2026-12-14", 10)
            new = self._snapshot(root, "08-execution/daily/gsc-20261219.json", "2026-12-15", 20)
            data, source = O.latest_gsc(root, now=NOW)
            self.assertEqual(data["pages"][0]["impressions"], 20)
            self.assertEqual(source, str(new))

    def test_invalid_snapshot_is_ignored_and_missing_data_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = root / "08-execution/gsc-20261220.json"
            bad.parent.mkdir(parents=True)
            bad.write_text("{bad", encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=NOW)

    def test_failed_or_incomplete_newer_snapshot_is_not_selected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            valid = self._snapshot(root, "08-execution/gsc-20261216.json", "2026-12-14", 10)
            newer = self._snapshot(root, "08-execution/daily/gsc-20261220.json", "2026-12-15", 50)
            payload = json.loads(newer.read_text(encoding="utf-8"))
            payload["method"]["warning"] = "last 2 days incomplete"
            newer.write_text(json.dumps(payload), encoding="utf-8")
            selected, source = O.latest_gsc(root, now=NOW)
            self.assertEqual(selected["pages"][0]["impressions"], 10)
            self.assertEqual(source, str(valid))

    def test_auth_failure_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = self._snapshot(root, "08-execution/gsc-20261220.json", "2026-12-19", 20)
            payload = json.loads(target.read_text(encoding="utf-8"))
            payload["auth"] = "failed: expired token"
            target.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=NOW)

    def test_missing_auth_or_data_state_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = self._snapshot(root, "08-execution/gsc-20261220.json", "2026-12-19", 20)
            payload = json.loads(target.read_text(encoding="utf-8"))
            payload.pop("auth")
            target.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=NOW)

    def test_gsc_api_error_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = self._snapshot(root, "08-execution/gsc-20261220.json", "2026-12-19", 20)
            payload = json.loads(target.read_text(encoding="utf-8"))
            payload["gsc_error"] = "HTTP 429: quota exceeded"
            target.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=NOW)

    def test_non_object_snapshot_is_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / "08-execution/gsc-20261220.json"
            target.parent.mkdir(parents=True)
            target.write_text("[]", encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=NOW)

    def test_wrong_property_and_stale_data_are_never_selected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            wrong = self._snapshot(root, "08-execution/gsc-20261216.json", "2026-12-14", 99)
            data = json.loads(wrong.read_text(encoding="utf-8"))
            data["property"] = "sc-domain:other.example"
            wrong.write_text(json.dumps(data), encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            old = self._snapshot(root, "08-execution/gsc-20261201.json", "2026-12-01", 99)
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))

    def test_site_policy_requires_valid_freeze_and_active_experiment_config(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            site = root / "site"
            cohort_path = site / "knowledge/cohorts/2026-12.json"
            cohort_path.parent.mkdir(parents=True)
            cohort_path.write_text(json.dumps({
                "window": {"starts_at": "2026-12-13", "window_end": "2026-12-26"},
                "pages": [
                    {"url": "/solutions/cpo", "patch": {"new_title": "test"}},
                    {"url": "/about", "patch": {"new_title": "ignored"}, "excluded": True},
                ],
            }), encoding="utf-8")
            freeze_path = root / "FREEZE.json"
            freeze_path.write_text(json.dumps({
                "active": True, "start": "2026-12-15", "end": "2027-01-05",
            }), encoding="utf-8")
            policy = O.load_site_policy(site, dt.date(2026, 12, 16), freeze_path=freeze_path)
            self.assertTrue(policy["freeze_active"])
            self.assertTrue(policy["cohort_active"])
            self.assertEqual(policy["protected_paths"], {"/solutions/cpo"})
            self.assertFalse(policy["publication_authorized"])

    def test_site_policy_missing_or_invalid_file_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            site = Path(td) / "site"
            site.mkdir()
            freeze_path = Path(td) / "missing-freeze.json"
            with self.assertRaisesRegex(ValueError, "missing or invalid"):
                O.load_site_policy(site, dt.date(2026, 12, 16), freeze_path=freeze_path)

    def test_external_cohort_page_invalidates_protection_config(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            site = root / "site"
            cohort_path = site / "knowledge/cohorts/2026-12.json"
            cohort_path.parent.mkdir(parents=True)
            cohort_path.write_text(json.dumps({
                "window": {"starts_at": "2026-12-13", "window_end": "2026-12-26"},
                "pages": [{"url": "https://evil.example/page", "patch": {"new_title": "x"}}],
            }), encoding="utf-8")
            freeze_path = root / "FREEZE.json"
            freeze_path.write_text(json.dumps({
                "active": True, "start": "2026-12-15", "end": "2027-01-05",
            }), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "external URL"):
                O.load_site_policy(site, dt.date(2026, 12, 16), freeze_path=freeze_path)

    def test_path_normalization_protects_absolute_and_relative_urls(self):
        self.assertEqual(O._site_path("https://www.anaricharge.com/solutions/cpo/"), "/solutions/cpo")
        self.assertEqual(O._site_path("/solutions/cpo"), "/solutions/cpo")
        self.assertIsNone(O._site_path("https://evil.example/solutions/cpo"))

    def test_invalid_page_metrics_and_external_urls_are_not_selected(self):
        cases = [
            ("impressions", -1),
            ("clicks", 2.5),
            ("position", float("inf")),
        ]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                with tempfile.TemporaryDirectory() as td:
                    root = Path(td)
                    target = self._snapshot(root, "08-execution/gsc-20261216.json", "2026-12-14", 10)
                    payload = json.loads(target.read_text(encoding="utf-8"))
                    payload["pages"][0][key] = value
                    target.write_text(json.dumps(payload), encoding="utf-8")
                    with self.assertRaises(SystemExit):
                        O.latest_gsc(root, now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = self._snapshot(root, "08-execution/gsc-20261216.json", "2026-12-14", 10)
            payload = json.loads(target.read_text(encoding="utf-8"))
            payload["pages"][0]["page"] = "https://evil.example/page"
            target.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root, now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))

    def test_expected_ctr_uses_position_band(self):
        self.assertEqual(O.expected_ctr(8), 0.035)
        self.assertEqual(O.expected_ctr(101), 0.001)

    def test_anchor_variant_pages_aggregate_by_normalized_path(self):
        # 2026-12-16 real GSC data has /blog/x#a and /blog/x#b rows for the same page.
        pages = [
            {"page": "https://www.anaricharge.com/blog/x#a", "impressions": 20, "clicks": 0, "position": 8},
            {"page": "https://www.anaricharge.com/blog/x#b", "impressions": 10, "clicks": 1, "position": 6},
            {"page": "https://www.anaricharge.com/blog/y", "impressions": 50, "clicks": 0, "position": 4},
        ]
        rows = O.aggregate_page_rows(pages, protected=set(), min_imp=10)
        self.assertEqual(len(rows), 2)
        merged = [r for r in rows if r["page"].endswith("/blog/x")][0]
        self.assertEqual((merged["impressions"], merged["clicks"]), (30, 1))
        self.assertAlmostEqual(merged["position"], round((8 * 20 + 6 * 10) / 30, 1))


if __name__ == "__main__":
    unittest.main(verbosity=2)
