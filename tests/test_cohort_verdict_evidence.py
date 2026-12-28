import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "knowledge" / "cohort_verdict.py"
SPEC = importlib.util.spec_from_file_location("anari_cohort_verdict", MODULE_PATH)
VERDICT = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERDICT)


def valid_gsc():
    return {
        "auth": "ok",
        "property": "sc-domain:anaricharge.com",
        "window": {"start": "2026-12-13", "end": "2026-12-26"},
        "method": {
            "data_state": "all",
            "property_tz": "America/Los_Angeles",
            "pulled_at_property_tz": "2026-12-28T08:00:00-08:00",
            "scope": "overall",
            "search_type": "web",
            "first_incomplete_date": None,
        },
        "pages": [],
    }


class CohortVerdictEvidenceTests(unittest.TestCase):
    def test_test_bypasses_are_disabled_by_default(self):
        self.assertFalse(VERDICT.test_bypasses_enabled({}))
        self.assertFalse(VERDICT.test_bypasses_enabled({"ANARI_ENABLE_TEST_VERDICT_BYPASSES": "true"}))

    def test_test_bypasses_require_exact_explicit_opt_in(self):
        self.assertTrue(
            VERDICT.test_bypasses_enabled({"ANARI_ENABLE_TEST_VERDICT_BYPASSES": "1"})
        )

    def test_cli_rejects_each_bypass_flag_without_opt_in(self):
        for flag in ("ignore_contamination", "ignore_execution"):
            with self.subTest(flag=flag):
                kwargs = {"ignore_contamination": False, "ignore_execution": False}
                kwargs[flag] = True
                self.assertIn(
                    "test-only",
                    VERDICT.validate_test_bypass_flags(**kwargs, environ={}),
                )

    def test_cli_accepts_bypass_only_with_exact_test_opt_in(self):
        self.assertIsNone(
            VERDICT.validate_test_bypass_flags(
                True, True, {"ANARI_ENABLE_TEST_VERDICT_BYPASSES": "1"}
            )
        )
        self.assertIsNone(
            VERDICT.validate_test_bypass_flags(False, False, {})
        )

    def test_accepts_exact_preregistered_window_and_property(self):
        self.assertIsNone(
            VERDICT.validate_gsc_evidence(
                valid_gsc(), "2026-12-13", "2026-12-26"
            )
        )

    def test_rejects_wider_or_narrower_window(self):
        for window in (
            {"start": "2026-12-12", "end": "2026-12-26"},
            {"start": "2026-12-13", "end": "2026-12-27"},
            {"start": "2026-12-13", "end": "2026-12-25"},
        ):
            with self.subTest(window=window):
                data = valid_gsc()
                data["window"] = window
                self.assertIn(
                    "exactly match",
                    VERDICT.validate_gsc_evidence(
                        data, "2026-12-13", "2026-12-26"
                    ),
                )

    def test_rejects_auth_property_timezone_and_data_state_errors(self):
        cases = [
            ("auth", "failed"),
            ("property", "sc-domain:other.example"),
        ]
        for key, value in cases:
            with self.subTest(key=key):
                data = valid_gsc()
                data[key] = value
                self.assertIsNotNone(
                    VERDICT.validate_gsc_evidence(
                        data, "2026-12-13", "2026-12-26"
                    )
                )
        for key, value in (
            ("property_tz", "UTC"),
            ("data_state", "final"),
            ("scope", "generativeAi"),
            ("search_type", "discover"),
        ):
            with self.subTest(method_key=key):
                data = valid_gsc()
                data["method"][key] = value
                self.assertIsNotNone(
                    VERDICT.validate_gsc_evidence(
                        data, "2026-12-13", "2026-12-26"
                    )
                )

    def test_rejects_partial_gsc_pull_and_overlapping_incomplete_date(self):
        data = valid_gsc()
        data["gsc_error"] = "timeout"
        self.assertIn(
            "API error",
            VERDICT.validate_gsc_evidence(data, "2026-12-13", "2026-12-26"),
        )
        data = valid_gsc()
        data["method"]["first_incomplete_date"] = "2026-12-26"
        self.assertIn(
            "incomplete data",
            VERDICT.validate_gsc_evidence(data, "2026-12-13", "2026-12-26"),
        )
        data["method"]["first_incomplete_date"] = "not-a-date"
        self.assertIn(
            "valid ISO date",
            VERDICT.validate_gsc_evidence(data, "2026-12-13", "2026-12-26"),
        )

    def test_rejects_missing_naive_or_early_pull_timestamp(self):
        for timestamp in (None, "2026-12-28T08:00:00", "2026-12-27T08:00:00-08:00"):
            with self.subTest(timestamp=timestamp):
                data = valid_gsc()
                data["method"]["pulled_at_property_tz"] = timestamp
                self.assertIsNotNone(
                    VERDICT.validate_gsc_evidence(
                        data, "2026-12-13", "2026-12-26"
                    )
                )

    def test_directional_window_must_start_at_preregistered_start(self):
        data = valid_gsc()
        data["window"]["end"] = "2026-12-20"
        self.assertIsNone(
            VERDICT.validate_gsc_evidence(
                data, "2026-12-13", "2026-12-26", directional=True
            )
        )
        data["window"]["start"] = "2026-12-12"
        self.assertIn(
            "directional GSC window",
            VERDICT.validate_gsc_evidence(
                data, "2026-12-13", "2026-12-26", directional=True
            ),
        )


if __name__ == "__main__":
    unittest.main()
