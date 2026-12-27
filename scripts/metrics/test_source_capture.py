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
        self.payload = 'Titre: borne rapide — réseau'.encode("utf-8") + b"\n"
        (self.root / "capture.txt").write_bytes(self.payload)
        excerpt = "borne rapide".encode("utf-8")
        start = self.payload.index(excerpt)
        self.claim = {
            "claim_id": "CLAIM-SEN-E02-SPEC",
            "start_byte": start,
            "end_byte": start + len(excerpt),
            "excerpt_sha256": hashlib.sha256(excerpt).hexdigest(),
            "review_status": "pending",
            "reviewer_id": None,
            "reviewed_at": None,
        }
        self.row = {
            "capture_id": "CAP-SEN-E02-001",
            "source_id": "SEN-E02",
            "requested_url": "https://example.org/tender",
            "final_url": "https://example.org/archive/tender",
            "captured_at": "2026-12-27T10:00:00Z",
            "http_status": 200,
            "content_type": "text/plain; charset=utf-8",
            "artifact_path": "capture.txt",
            "byte_length": len(self.payload),
            "sha256": hashlib.sha256(self.payload).hexdigest(),
            "capture_method": "http_response_body",
            "tool_name": "synthetic-fixture",
            "tool_version": "1.0",
            "redirect_chain": ["https://example.org/tender", "https://example.org/archive/tender"],
            "claims": [self.claim],
        }
        self.document = {"schema_version": "1.1", "pilot_id": "SEN-PUBLIC-DC-FAST-2026-12", "captures": [self.row]}

    def codes(self):
        return {item["code"] for item in S.validate_manifest(self.document, self.root)}

    def test_valid_manifest_binds_exact_artifact_and_claim_bytes(self):
        self.assertEqual(S.validate_manifest(self.document, self.root), [])

    def test_changed_artifact_bytes_fail_hash_and_length(self):
        (self.root / "capture.txt").write_bytes(b"tampered")
        self.assertTrue({"byte_length_mismatch", "sha256_mismatch"} <= self.codes())

    def test_missing_capture_timestamp_is_rejected(self):
        self.row["captured_at"] = None
        self.assertIn("invalid_rfc3339_timestamp", self.codes())

    def test_date_only_capture_is_not_accepted_as_timestamp(self):
        self.row["captured_at"] = "2026-12-27"
        self.assertIn("invalid_rfc3339_timestamp", self.codes())

    def test_timezone_is_required(self):
        self.row["captured_at"] = "2026-12-27T10:00:00"
        self.assertIn("invalid_rfc3339_timestamp", self.codes())

    def test_fractional_seconds_are_accepted(self):
        self.row["captured_at"] = "2026-12-27T10:00:00.123456+08:00"
        self.assertEqual(S.validate_manifest(self.document, self.root), [])

    def test_paths_cannot_escape_artifact_root(self):
        self.row["artifact_path"] = "../outside.txt"
        self.assertIn("unsafe_or_missing_artifact", self.codes())

    def test_windows_style_paths_are_rejected(self):
        self.row["artifact_path"] = "..\\\\outside.txt"
        self.assertIn("unsafe_or_missing_artifact", self.codes())

    def test_absolute_paths_are_rejected(self):
        self.row["artifact_path"] = str((self.root / "capture.txt").resolve())
        self.assertIn("unsafe_or_missing_artifact", self.codes())

    def test_symlinked_artifact_root_is_rejected(self):
        real_root = Path(self.temp.name) / "real-artifacts"
        self.root.rename(real_root)
        self.root.symlink_to(real_root, target_is_directory=True)
        self.assertIn(
            "unsafe_or_missing_artifact",
            {item["code"] for item in S.validate_manifest(self.document, self.root)},
        )

    def test_artifact_root_with_symlinked_parent_is_rejected(self):
        real_parent = Path(self.temp.name) / "real-parent"
        real_parent.mkdir()
        real_root = real_parent / "artifacts"
        real_root.mkdir()
        (real_root / "capture.txt").write_bytes(self.payload)
        linked_parent = Path(self.temp.name) / "linked-parent"
        linked_parent.symlink_to(real_parent, target_is_directory=True)
        linked_root = linked_parent / "artifacts"
        self.assertIn(
            "unsafe_or_missing_artifact",
            {item["code"] for item in S.validate_manifest(self.document, linked_root)},
        )

    def test_symlinked_intermediate_artifact_directory_is_rejected(self):
        real_dir = Path(self.temp.name) / "real-dir"
        real_dir.mkdir()
        (real_dir / "capture.txt").write_bytes(self.payload)
        link_dir = self.root / "linked-dir"
        link_dir.symlink_to(real_dir, target_is_directory=True)
        self.row["artifact_path"] = "linked-dir/capture.txt"
        self.assertIn("unsafe_or_missing_artifact", self.codes())

    def test_nested_regular_artifact_is_read_through_directory_descriptors(self):
        nested = self.root / "nested"
        nested.mkdir()
        (nested / "capture.txt").write_bytes(self.payload)
        self.row["artifact_path"] = "nested/capture.txt"
        self.assertEqual(S.validate_manifest(self.document, self.root), [])

    def test_symlink_artifacts_are_rejected(self):
        target = Path(self.temp.name) / "outside.txt"
        target.write_bytes(self.payload)
        (self.root / "link.txt").symlink_to(target)
        self.row["artifact_path"] = "link.txt"
        self.assertIn("unsafe_or_missing_artifact", self.codes())

    def test_duplicate_capture_ids_are_rejected(self):
        self.document["captures"].append(dict(self.row))
        self.assertIn("duplicate_capture_id", self.codes())

    def test_duplicate_artifact_path_is_rejected(self):
        duplicate = dict(self.row)
        duplicate["capture_id"] = "CAP-SEN-E02-002"
        self.document["captures"].append(duplicate)
        self.assertIn("duplicate_artifact_path", self.codes())

    def test_redirect_chain_must_match_requested_and_final_urls(self):
        self.row["redirect_chain"] = ["https://example.org/other", self.row["final_url"]]
        self.assertIn("redirect_endpoints_mismatch", self.codes())

    def test_missing_redirect_chain_is_rejected_when_urls_differ(self):
        self.row["redirect_chain"] = []
        self.assertIn("missing_redirect_chain", self.codes())

    def test_urls_with_whitespace_or_invalid_ports_are_rejected(self):
        for value in ("https://example.org/a b", "https://example.org:bad/tender"):
            with self.subTest(value=value):
                self.row["final_url"] = value
                self.assertIn("invalid_http_url", self.codes())

    def test_oversized_artifact_is_rejected_before_full_read(self):
        artifact = self.root / "capture.txt"
        with artifact.open("wb") as handle:
            handle.truncate(S.MAX_BYTES + 1)
        self.assertIn("artifact_exceeds_maximum_size", self.codes())

    def test_non_http_urls_are_rejected(self):
        self.row["final_url"] = "file:///etc/passwd"
        self.assertIn("invalid_http_url", self.codes())

    def test_url_length_matches_schema_maximum(self):
        self.row["final_url"] = "https://example.org/" + ("a" * 2048)
        self.assertIn("invalid_http_url", self.codes())

    def test_non_2xx_response_is_not_accepted_as_a_capture(self):
        self.row["http_status"] = 404
        self.assertIn("non_success_http_status", self.codes())

    def test_unhashable_capture_method_is_reported_without_crashing(self):
        self.row["capture_method"] = ["http_response_body"]
        self.assertIn("invalid_capture_method", self.codes())

    def test_unhashable_review_status_is_reported_without_crashing(self):
        self.claim["review_status"] = ["verified"]
        self.assertIn("invalid_review_status", self.codes())

    def test_duplicate_json_keys_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "duplicate_json_key"):
            json.loads('{"schema_version":"1.1","schema_version":"2.0"}', object_pairs_hook=S._unique_object)

    def test_claim_excerpt_hash_must_match_exact_byte_range(self):
        self.claim["excerpt_sha256"] = "0" * 64
        self.assertIn("claim_excerpt_hash_mismatch", self.codes())

    def test_claim_range_must_be_within_artifact(self):
        self.claim["end_byte"] = len(self.payload) + 10
        self.assertIn("byte_range_out_of_bounds", self.codes())

    def test_claim_range_must_align_to_utf8_boundaries(self):
        start = self.payload.index("—".encode("utf-8")) + 1
        self.claim["start_byte"] = start
        self.claim["end_byte"] = start + 1
        self.claim["excerpt_sha256"] = hashlib.sha256(self.payload[start:start + 1]).hexdigest()
        self.assertIn("byte_range_not_utf8_aligned", self.codes())

    def test_verified_claim_requires_human_reviewer_and_timestamp(self):
        self.claim["review_status"] = "verified"
        self.assertIn("review_decision_requires_reviewer_and_timestamp", self.codes())

    def test_human_review_requires_offset_aware_timestamp(self):
        self.claim.update({
            "review_status": "verified",
            "reviewer_id": "reviewer-01",
            "reviewed_at": "2026-12-27T10:30:00",
        })
        self.assertIn("review_decision_requires_reviewer_and_timestamp", self.codes())

    def test_valid_human_review_is_accepted(self):
        self.claim.update({
            "review_status": "verified",
            "reviewer_id": "reviewer-01",
            "reviewed_at": "2026-12-27T10:30:00Z",
        })
        self.assertEqual(S.validate_manifest(self.document, self.root), [])

    def test_pending_claim_cannot_claim_reviewer_identity(self):
        self.claim["reviewer_id"] = "reviewer-01"
        self.assertIn("pending_claim_must_not_have_review_identity", self.codes())

    def test_manifest_string_lengths_match_schema_bounds(self):
        cases = [
            ("pilot_id", "p" * 129, "invalid_pilot_id"),
            ("source_id", "s" * 129, "invalid_source_id"),
            ("content_type", "x" * 257, "invalid_content_type"),
            ("artifact_path", "a" * 513, "unsafe_or_missing_artifact"),
        ]
        for field, value, expected in cases:
            with self.subTest(field=field):
                original = self.document["pilot_id"] if field == "pilot_id" else self.row[field]
                if field == "pilot_id":
                    self.document[field] = value
                else:
                    self.row[field] = value
                self.assertIn(expected, self.codes())
                if field == "pilot_id":
                    self.document[field] = original
                else:
                    self.row[field] = original

    def test_claim_and_reviewer_identifiers_respect_schema_max_lengths(self):
        self.claim["claim_id"] = "c" * 161
        self.assertIn("invalid_claim_id", self.codes())
        self.claim["claim_id"] = "CLAIM-SEN-E02-SPEC"
        self.claim.update({
            "review_status": "verified",
            "reviewer_id": "r" * 257,
            "reviewed_at": "2026-12-27T10:30:00Z",
        })
        self.assertIn("review_decision_requires_reviewer_and_timestamp", self.codes())


if __name__ == "__main__":
    unittest.main()
