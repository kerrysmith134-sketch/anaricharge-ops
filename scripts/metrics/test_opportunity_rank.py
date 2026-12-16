import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics import opportunity_rank as O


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
            self._snapshot(root, "08-execution/gsc-20261220.json", "2026-12-18", 10)
            new = self._snapshot(root, "08-execution/daily/gsc-20261219.json", "2026-12-19", 20)
            data, source = O.latest_gsc(root)
            self.assertEqual(data["pages"][0]["impressions"], 20)
            self.assertEqual(source, str(new))

    def test_invalid_snapshot_is_ignored_and_missing_data_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            bad = root / "08-execution/gsc-20261220.json"
            bad.parent.mkdir(parents=True)
            bad.write_text("{bad", encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root)

    def test_failed_or_incomplete_newer_snapshot_is_not_selected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            valid = self._snapshot(root, "08-execution/gsc-20261216.json", "2026-12-14", 10)
            newer = self._snapshot(root, "08-execution/daily/gsc-20261220.json", "2026-12-19", 50)
            payload = json.loads(newer.read_text(encoding="utf-8"))
            payload["method"]["warning"] = "last 2 days incomplete"
            newer.write_text(json.dumps(payload), encoding="utf-8")
            selected, source = O.latest_gsc(root)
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
                O.latest_gsc(root)

    def test_missing_auth_or_data_state_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = self._snapshot(root, "08-execution/gsc-20261220.json", "2026-12-19", 20)
            payload = json.loads(target.read_text(encoding="utf-8"))
            payload.pop("auth")
            target.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root)

    def test_gsc_api_error_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = self._snapshot(root, "08-execution/gsc-20261220.json", "2026-12-19", 20)
            payload = json.loads(target.read_text(encoding="utf-8"))
            payload["gsc_error"] = "HTTP 429: quota exceeded"
            target.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root)

    def test_non_object_snapshot_is_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / "08-execution/gsc-20261220.json"
            target.parent.mkdir(parents=True)
            target.write_text("[]", encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root)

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

    def test_expected_ctr_uses_position_band(self):
        self.assertEqual(O.expected_ctr(8), 0.035)
        self.assertEqual(O.expected_ctr(101), 0.001)


if __name__ == "__main__":
    unittest.main(verbosity=2)
