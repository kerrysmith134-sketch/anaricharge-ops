#!/usr/bin/env python3
"""Offline tests for byte-backed public-source capture provenance."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics import source_capture as S


class SourceCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "artifacts"
        self.root.mkdir()
        self.payload = b'{"title":"Synthetic public tender","status":"expired"}\n'
        (self.root / "capture.json").write_bytes(self.payload)
        self.row = {
            "capture_id": "CAP-SEN-E02-001",
            "source_id": "SEN-E02",
            "requested_url": "https://example.org/tender",
            "final_url": "https://example.org/archive/tender",
            "captured_at": "2026-12-27T10:00:00Z",
            "http_status": 200,
            "content_type": "application/json",
            "artifact_path": "capture.json",
            "byte_length": len(self.payload),
            "sha256": hashlib.sha256(self.payload).hexdigest(),
            "capture_method": "http_response_body",
            "tool_name": "synthetic-fixture",
            "tool_version": "1.0",
            "redirect_chain": ["https://example.org/tender", "https://example.org/archive/tender"],
        }
        self.document = {"schema_version": "1.0", "pilot_id": "SEN-PUBLIC-DC-FAST-2026-12", "captures": [self.row]}

    def test_valid_manifest_binds_exact_artifact_bytes(self):
        self.assertEqual(S.validate_manifest(self.document, self.root), [])

    def test_changed_artifact_bytes_fail_hash_and_length(self):
        (self.root / "capture.json").write_bytes(b"tampered")
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("byte_length_mismatch", codes)
        self.assertIn("sha256_mismatch", codes)

    def test_missing_capture_timestamp_is_rejected(self):
        self.row["captured_at"] = None
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("invalid_rfc3339_timestamp", codes)

    def test_date_only_capture_is_not_accepted_as_timestamp(self):
        self.row["captured_at"] = "2026-12-27"
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("invalid_rfc3339_timestamp", codes)

    def test_timezone_is_required(self):
        self.row["captured_at"] = "2026-12-27T10:00:00"
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("invalid_rfc3339_timestamp", codes)

    def test_paths_cannot_escape_artifact_root(self):
        self.row["artifact_path"] = "../outside.json"
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("unsafe_or_missing_artifact", codes)

    def test_windows_style_paths_are_rejected(self):
        self.row["artifact_path"] = "..\\\\outside.json"
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("unsafe_or_missing_artifact", codes)

    def test_absolute_paths_are_rejected(self):
        self.row["artifact_path"] = str((self.root / "capture.json").resolve())
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("unsafe_or_missing_artifact", codes)

    def test_symlink_artifacts_are_rejected(self):
        target = Path(self.temp.name) / "outside.json"
        target.write_bytes(self.payload)
        link = self.root / "link.json"
        link.symlink_to(target)
        self.row["artifact_path"] = "link.json"
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("unsafe_or_missing_artifact", codes)

    def test_duplicate_capture_ids_are_rejected(self):
        self.document["captures"].append(dict(self.row))
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("duplicate_capture_id", codes)

    def test_urls_with_whitespace_or_invalid_ports_are_rejected(self):
        for value in ("https://example.org/a b", "https://example.org:bad/tender"):
            with self.subTest(value=value):
                self.row["final_url"] = value
                codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
                self.assertIn("invalid_http_url", codes)

    def test_oversized_artifact_is_rejected_before_read(self):
        artifact = self.root / "capture.json"
        with artifact.open("wb") as handle:
            handle.truncate(S.MAX_BYTES + 1)
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("artifact_exceeds_maximum_size", codes)

    def test_non_http_urls_are_rejected(self):
        self.row["final_url"] = "file:///etc/passwd"
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("invalid_http_url", codes)

    def test_non_2xx_response_is_not_accepted_as_a_capture(self):
        self.row["http_status"] = 404
        codes = {item["code"] for item in S.validate_manifest(self.document, self.root)}
        self.assertIn("non_success_http_status", codes)

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate_json_key"):
            json.loads('{"schema_version":"1.0","schema_version":"2.0"}', object_pairs_hook=S._unique_object)


if __name__ == "__main__":
    unittest.main()
