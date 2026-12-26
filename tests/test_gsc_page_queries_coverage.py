import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "knowledge", "gsc_page_queries.py")
SPEC = importlib.util.spec_from_file_location("gsc_page_queries", SCRIPT)
GSC_PAGES = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GSC_PAGES)


class GscPageQueryCoverageTests(unittest.TestCase):
    def _site_snapshot(self, root, name, start="2026-11-01", end="2026-11-30",
                       timezone="America/Los_Angeles", data_state="all",
                       page_impressions=100):
        daily = Path(root) / "08-execution" / "daily"
        daily.mkdir(parents=True, exist_ok=True)
        path = daily / name
        document = {
            "auth": "ok",
            "window": {"start": start, "end": end},
            "method": {"property_tz": timezone, "data_state": data_state},
            "page_totals": {"impressions": page_impressions},
            "pages": [],
        }
        path.write_text(json.dumps(document), encoding="utf-8")
        return path

    def test_coverage_uses_only_exact_matching_window_timezone_and_state(self):
        with tempfile.TemporaryDirectory() as root:
            self._site_snapshot(root, "gsc-20261226.json")
            # A newer but differently-windowed snapshot must not become the denominator.
            self._site_snapshot(root, "gsc-20261227.json",
                                start="2026-11-02", end="2026-12-01",
                                page_impressions=1)
            result = GSC_PAGES.coverage_report(
                [{"impressions": 44}], "2026-11-01", "2026-11-30", root)
        self.assertEqual(result["status"], "matched_window")
        self.assertEqual(result["denominator_impressions"], 100)
        self.assertEqual(result["coverage_pct"], 44.0)

    def test_coverage_is_unknown_when_window_does_not_match(self):
        with tempfile.TemporaryDirectory() as root:
            self._site_snapshot(root, "gsc-20261226.json",
                                start="2026-10-01", end="2026-10-31")
            result = GSC_PAGES.coverage_report(
                [{"impressions": 44}], "2026-11-01", "2026-11-30", root)
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["coverage_pct"])
        self.assertIsNone(result["denominator_impressions"])

    def test_coverage_is_unknown_when_timezone_or_state_differs(self):
        with tempfile.TemporaryDirectory() as root:
            self._site_snapshot(root, "gsc-20261226.json", timezone="UTC")
            result = GSC_PAGES.coverage_report(
                [{"impressions": 44}], "2026-11-01", "2026-11-30", root)
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["coverage_pct"])

    def test_coverage_is_unknown_when_data_state_differs(self):
        with tempfile.TemporaryDirectory() as root:
            self._site_snapshot(root, "gsc-20261226.json", data_state="final")
            result = GSC_PAGES.coverage_report(
                [{"impressions": 44}], "2026-11-01", "2026-11-30", root)
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["coverage_pct"])

    def test_coverage_is_unknown_when_matching_denominator_is_zero(self):
        with tempfile.TemporaryDirectory() as root:
            self._site_snapshot(root, "gsc-20261226.json", page_impressions=0)
            result = GSC_PAGES.coverage_report(
                [{"impressions": 44}], "2026-11-01", "2026-11-30", root)
        self.assertEqual(result["status"], "unknown")
        self.assertIsNone(result["coverage_pct"])


if __name__ == "__main__":
    unittest.main()
