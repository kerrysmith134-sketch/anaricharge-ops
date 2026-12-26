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

    def test_gsc_window_is_seven_days_and_ends_at_utc_t_minus_three(self):
        fixed_now = dt.datetime(2026, 12, 26, 12, 0, tzinfo=dt.timezone.utc)
        start, end = PREFLIGHT.gsc_preflight_window(fixed_now)
        self.assertEqual((end - start).days, 6)
        self.assertEqual(end, dt.date(2026, 12, 23))
        self.assertEqual(start, dt.date(2026, 12, 17))

    def test_worker_probe_has_healthy_unverified_and_failed_states(self):
        self.assertEqual(PREFLIGHT.worker_public_health_state(200), "healthy")
        self.assertEqual(PREFLIGHT.worker_public_health_state(403), "unverified")
        self.assertEqual(PREFLIGHT.worker_public_health_state(401), "unverified")
        self.assertEqual(PREFLIGHT.worker_public_health_state(503), "unhealthy")
        self.assertEqual(PREFLIGHT.worker_public_health_state(0), "unhealthy")


if __name__ == "__main__":
    unittest.main()
