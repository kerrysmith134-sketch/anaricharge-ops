import datetime as dt
import importlib.util
import os
import unittest


SCRIPT = os.path.join(os.path.dirname(os.path.dirname(__file__)),
                      "scripts", "preflight_daily.py")
SPEC = importlib.util.spec_from_file_location("anari_preflight_daily", SCRIPT)
PREFLIGHT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PREFLIGHT)


class DailyPreflightTests(unittest.TestCase):
    def test_workspace_is_derived_from_repository_location(self):
        expected = os.path.dirname(os.path.dirname(os.path.abspath(SCRIPT)))
        self.assertEqual(PREFLIGHT.WS, expected)
        self.assertNotIn("/Users/", PREFLIGHT.WS)

    def test_site_workspace_must_be_explicit_and_is_normalized(self):
        self.assertIsNone(PREFLIGHT.site_workspace_from_env({}))
        path = PREFLIGHT.site_workspace_from_env({"ANARICHARGE_SITE_WORKSPACE": "~/anari-workspace"})
        self.assertTrue(path.endswith(os.path.join("anari-workspace")))

    def test_gsc_window_uses_property_timezone_across_utc_date_boundary(self):
        # 01:00 UTC is still the previous calendar day in Los Angeles (17:00 PST).
        fixed_now = dt.datetime(2026, 12, 26, 1, 0, tzinfo=dt.timezone.utc)
        start, end = PREFLIGHT.gsc_preflight_window(fixed_now)
        self.assertEqual((end - start).days, 6)
        self.assertEqual(end, dt.date(2026, 12, 22))
        self.assertEqual(start, dt.date(2026, 12, 16))

    def test_gsc_result_requires_auth_and_no_partial_error(self):
        self.assertTrue(PREFLIGHT.gsc_result_is_healthy(0, {"auth": "ok", "pages": []}))
        self.assertFalse(PREFLIGHT.gsc_result_is_healthy(0, {"auth": "failed"}))
        self.assertFalse(PREFLIGHT.gsc_result_is_healthy(0, {"auth": "ok", "gsc_error": "HTTP 403"}))
        self.assertFalse(PREFLIGHT.gsc_result_is_healthy(1, {"auth": "ok"}))
        self.assertFalse(PREFLIGHT.gsc_result_is_healthy(0, None))

    def test_worker_probe_has_healthy_unverified_and_failed_states(self):
        self.assertEqual(PREFLIGHT.worker_public_health_state(200), "healthy")
        self.assertEqual(PREFLIGHT.worker_public_health_state(403), "unverified")
        self.assertEqual(PREFLIGHT.worker_public_health_state(401), "unverified")
        self.assertEqual(PREFLIGHT.worker_public_health_state(503), "unhealthy")
        self.assertEqual(PREFLIGHT.worker_public_health_state(0), "unhealthy")


if __name__ == "__main__":
    unittest.main()
