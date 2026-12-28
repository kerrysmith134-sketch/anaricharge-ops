#!/usr/bin/env python3
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics import topic_demand_gate as G

NOW = dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)


class TopicDemandGateSourceQualityTests(unittest.TestCase):
    def _write(self, payload):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        path = Path(td.name) / "gsc.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return str(path)

    def valid(self):
        return {
            "auth": "ok",
            "property": "sc-domain:anaricharge.com",
            "generated_at": "2026-12-16T10:00:00+00:00",
            "window": {"start": "2026-12-01", "end": "2026-12-14"},
            "method": {"data_state": "final", "property_tz": "America/Los_Angeles",
                       "property_today": "2026-12-16"},
            "queries": [{"query": "cpo fast charging", "impressions": 10, "clicks": 1, "position": 8}],
            "pages": [{"page": "https://www.anaricharge.com/solutions/cpo",
                       "impressions": 10, "clicks": 1, "position": 8}],
        }

    def test_newest_gsc_uses_latest_valid_data_window_not_filename_order(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "08-execution"
            root.mkdir(parents=True)
            older_window = self.valid()
            older_window["window"]["end"] = "2026-12-13"
            newer_window = self.valid()
            newer_window["window"]["end"] = "2026-12-15"
            older_path = root / "gsc-20261216.json"
            newer_path = root / "gsc-20261214.json"
            older_path.write_text(json.dumps(older_window), encoding="utf-8")
            newer_path.write_text(json.dumps(newer_window), encoding="utf-8")
            selected = G.newest_gsc(
                Path(td), now=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)
            )
            self.assertEqual(selected, str(newer_path))

    def test_newest_gsc_skips_invalid_property_and_stale_candidates(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "08-execution"
            root.mkdir(parents=True)
            valid = self.valid()
            valid["window"]["end"] = "2026-12-14"
            valid_path = root / "gsc-20261214.json"
            valid_path.write_text(json.dumps(valid), encoding="utf-8")
            invalid = self.valid()
            invalid["property"] = "sc-domain:other.example"
            (root / "gsc-20261216.json").write_text(json.dumps(invalid), encoding="utf-8")
            selected = G.newest_gsc(
                Path(td), now=dt.datetime(2026, 12, 16, 12, tzinfo=dt.timezone.utc)
            )
            self.assertEqual(selected, str(valid_path))

    def test_authenticated_complete_snapshot_loads(self):
        _, queries, pages = G.load_gsc(self._write(self.valid()), now=NOW)
        self.assertEqual(len(queries), 1)
        self.assertEqual(pages["/solutions/cpo"]["imp"], 10)

    def test_wrong_search_console_property_is_rejected(self):
        data = self.valid()
        data["property"] = "sc-domain:another-site.example"
        with self.assertRaisesRegex(ValueError, "cross-property"):
            G.load_gsc(self._write(data), now=NOW)

    def test_stale_or_future_gsc_windows_are_rejected(self):
        data = self.valid()
        data["window"]["end"] = "2026-12-01"
        with self.assertRaisesRegex(ValueError, "window end is stale"):
            G.load_gsc(self._write(data), now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        data = self.valid()
        data["window"]["end"] = "2026-12-16"
        with self.assertRaisesRegex(ValueError, "reaches property-local today"):
            G.load_gsc(self._write(data), now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))

    def test_stale_or_future_generated_snapshot_is_rejected(self):
        data = self.valid()
        data["generated_at"] = "2026-12-01T00:00:00+00:00"
        with self.assertRaisesRegex(ValueError, "snapshot is stale"):
            G.load_gsc(self._write(data), now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))
        data["generated_at"] = "2026-12-17T00:00:00+00:00"
        with self.assertRaisesRegex(ValueError, "in the future"):
            G.load_gsc(self._write(data), now=dt.datetime(2026, 12, 16, tzinfo=dt.timezone.utc))

    def test_auth_failure_is_unknown_not_zero_demand(self):
        data = self.valid()
        data["auth"] = "failed: token expired"
        with self.assertRaisesRegex(ValueError, "auth is not confirmed"):
            G.load_gsc(self._write(data), now=NOW)

    def test_api_error_is_not_interpreted_as_empty_queries(self):
        data = self.valid()
        data["gsc_error"] = "HTTP 429: quota exceeded"
        with self.assertRaisesRegex(ValueError, "GSC API error"):
            G.load_gsc(self._write(data), now=NOW)

    def test_incomplete_window_is_not_interpreted_as_zero_demand(self):
        data = self.valid()
        data["method"]["warning"] = "last days incomplete"
        with self.assertRaisesRegex(ValueError, "window is incomplete"):
            G.load_gsc(self._write(data), now=NOW)

    def test_missing_query_or_page_arrays_fail_closed(self):
        data = self.valid()
        data.pop("pages")
        with self.assertRaisesRegex(ValueError, "query and page arrays"):
            G.load_gsc(self._write(data), now=NOW)

    def test_invalid_query_and_page_metrics_fail_closed(self):
        cases = [
            ("queries", "impressions", -1),
            ("queries", "clicks", 1.5),
            ("queries", "position", float("nan")),
            ("pages", "clicks", 11),
        ]
        for collection, field, value in cases:
            with self.subTest(collection=collection, field=field, value=value):
                data = self.valid()
                data[collection][0][field] = value
                with self.assertRaises(ValueError):
                    G.load_gsc(self._write(data), now=NOW)

    def test_external_page_url_cannot_enter_demand_coverage(self):
        data = self.valid()
        data["pages"][0]["page"] = "https://evil.example/solutions/cpo"
        with self.assertRaisesRegex(ValueError, "must belong"):
            G.load_gsc(self._write(data), now=NOW)

    def test_empty_but_authenticated_arrays_are_valid_observation(self):
        data = self.valid()
        data["queries"] = []
        data["pages"] = []
        _, queries, pages = G.load_gsc(self._write(data), now=NOW)
        self.assertEqual(queries, [])
        self.assertEqual(pages, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
