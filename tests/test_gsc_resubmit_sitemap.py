import importlib.util
import json
from pathlib import Path
import unittest


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "tools" / "gsc_resubmit_sitemap.py"
SPEC = importlib.util.spec_from_file_location("anari_gsc_resubmit_sitemap", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class GscResubmitSitemapTests(unittest.TestCase):
    def test_property_date_uses_los_angeles_timezone(self):
        import datetime
        utc = datetime.datetime.fromisoformat("2026-12-28T01:00:00+00:00")
        self.assertEqual(MODULE.property_today(utc).isoformat(), "2026-12-27")

    def test_only_target_sitemap_last_read_change_is_verified(self):
        before = json.dumps(["https://www.anaricharge.com/sitemap.xml Success Dec 26, 2026"])
        after = json.dumps(["https://www.anaricharge.com/sitemap.xml Success Dec 27, 2026"])
        self.assertEqual(
            MODULE.classify_submission(before, after, "", "https://www.anaricharge.com/sitemap.xml", "Dec 27, 2026"),
            "last_read_updated",
        )

    def test_unrelated_sitemap_today_does_not_prove_target_refresh(self):
        before = json.dumps(["https://www.anaricharge.com/sitemap.xml Success Dec 26, 2026"])
        after = json.dumps([
            "https://www.anaricharge.com/sitemap.xml Success Dec 26, 2026",
            "https://www.anaricharge.com/other.xml Success Dec 27, 2026",
        ])
        self.assertEqual(
            MODULE.classify_submission(before, after, "Success", "https://www.anaricharge.com/sitemap.xml", "Dec 27, 2026"),
            "unknown",
        )

    def test_sitemap_url_prefix_does_not_match_a_different_sitemap(self):
        rows = json.dumps(["https://www.anaricharge.com/sitemap.xml.gz Success Dec 27, 2026"])
        self.assertEqual(
            MODULE.row_for_sitemap(rows, "https://www.anaricharge.com/sitemap.xml"),
            "",
        )

    def test_already_today_before_submit_is_not_a_new_refresh(self):
        rows = json.dumps(["https://www.anaricharge.com/sitemap.xml Success Dec 27, 2026"])
        self.assertEqual(
            MODULE.classify_submission(rows, rows, "", "https://www.anaricharge.com/sitemap.xml", "Dec 27, 2026"),
            "last_read_already_today",
        )

    def test_already_submitted_message_is_not_reported_as_verified_refresh(self):
        rows = json.dumps(["https://www.anaricharge.com/sitemap.xml Success Dec 26, 2026"])
        self.assertEqual(
            MODULE.classify_submission(rows, rows, "Sitemap already submitted", "https://www.anaricharge.com/sitemap.xml", "Dec 27, 2026"),
            "submission_accepted_unverified",
        )


if __name__ == "__main__":
    unittest.main()
