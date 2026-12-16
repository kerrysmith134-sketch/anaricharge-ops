import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics import opportunity_rank as O


class OpportunityRankTests(unittest.TestCase):
    def _snapshot(self, root, path, end, impressions):
        target = root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps({"window": {"start": "2026-12-01", "end": end},
                                      "pages": [{"page": "https://www.anaricharge.com/a", "impressions": impressions,
                                                 "clicks": 0, "position": 8}]}), encoding="utf-8")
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

    def test_non_object_snapshot_is_ignored(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            target = root / "08-execution/gsc-20261220.json"
            target.parent.mkdir(parents=True)
            target.write_text("[]", encoding="utf-8")
            with self.assertRaises(SystemExit):
                O.latest_gsc(root)

    def test_expected_ctr_uses_position_band(self):
        self.assertEqual(O.expected_ctr(8), 0.035)
        self.assertEqual(O.expected_ctr(101), 0.001)


if __name__ == "__main__":
    unittest.main(verbosity=2)
