#!/usr/bin/env python3
"""Offline tests for the operator-saved source capture ingest adapter."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics.source_capture_ingest import ingest_capture


class SourceCaptureIngestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "saved-response.txt"
        self.metadata = self.root / "capture.json"
        self.artifacts = self.root / "evidence"
        self.manifest = self.root / "manifest.json"
        self.payload = "Projet: déploiement de bornes DC sur 12 sites.\n".encode("utf-8")
        self.source.write_bytes(self.payload)
        self.meta = {
            "pilot_id": "SEN-PUBLIC-DC-FAST-2026-12",
            "capture_id": "CAP-SEN-E02-001",
            "source_id": "SEN-E02",
            "requested_url": "https://example.org/tender",
            "final_url": "https://example.org/archive/tender",
            "captured_at": "2026-12-27T10:00:00Z",
            "http_status": 200,
            "content_type": "text/plain; charset=utf-8",
            "capture_method": "browser_saved_response",
            "tool_name": "operator-browser-export",
            "tool_version": "1.0",
            "redirect_chain": ["https://example.org/tender", "https://example.org/archive/tender"],
            "claims": [{"claim_id": "CLAIM-SEN-E02-SITES", "excerpt": "12 sites"}],
        }
        self.write_metadata()

    def write_metadata(self):
        self.metadata.write_text(json.dumps(self.meta, ensure_ascii=False), encoding="utf-8")

    def test_ingest_copies_exact_bytes_and_emits_pending_claim(self):
        result = ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        saved = self.artifacts / result["artifact_path"]
        document = json.loads(self.manifest.read_text(encoding="utf-8"))
        capture = document["captures"][0]
        self.assertEqual(saved.read_bytes(), self.payload)
        self.assertEqual(result["sha256"], hashlib.sha256(self.payload).hexdigest())
        self.assertEqual(capture["byte_length"], len(self.payload))
        self.assertEqual(capture["claims"][0]["review_status"], "pending")
        self.assertIsNone(capture["claims"][0]["reviewer_id"])
        self.assertIsNone(capture["claims"][0]["reviewed_at"])

    def test_ambiguous_excerpt_requires_occurrence_index(self):
        self.source.write_bytes(b"charger charger")
        self.meta["claims"][0]["excerpt"] = "charger"
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "claim_excerpt_ambiguous"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_occurrence_index_selects_exact_repeated_excerpt(self):
        self.source.write_bytes(b"charger charger")
        self.meta["claims"][0]["excerpt"] = "charger"
        self.meta["claims"][0]["occurrence_index"] = 1
        self.write_metadata()
        ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        claim = json.loads(self.manifest.read_text(encoding="utf-8"))["captures"][0]["claims"][0]
        self.assertEqual(self.source.read_bytes()[claim["start_byte"]:claim["end_byte"]], b"charger")
        self.assertEqual(claim["start_byte"], 8)

    def test_missing_capture_timestamp_is_not_invented(self):
        self.meta["captured_at"] = None
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "invalid_rfc3339_capture_timestamp"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_invalid_enum_type_returns_validation_error(self):
        self.meta["capture_method"] = ["browser_saved_response"]
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "invalid_capture_method"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_claim_excerpt_must_exist(self):
        self.meta["claims"][0]["excerpt"] = "not present"
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "claim_excerpt_not_found"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_redirect_chain_must_match_endpoints(self):
        self.meta["redirect_chain"] = ["https://example.org/wrong", self.meta["final_url"]]
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "redirect_endpoints_mismatch"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_non_success_http_status_is_rejected(self):
        self.meta["http_status"] = 404
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "success_http_status"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_non_utf8_capture_is_rejected(self):
        self.source.write_bytes(b"\xff\xfe")
        with self.assertRaisesRegex(ValueError, "capture_must_be_utf8_text"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_duplicate_capture_id_cannot_overwrite_existing_artifact(self):
        ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        with self.assertRaisesRegex(ValueError, "artifact_already_exists"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_preexisting_artifact_symlink_is_rejected_without_touching_target(self):
        captures = self.artifacts / "captures"
        captures.mkdir(parents=True)
        target = self.root / "outside.bin"
        target.write_bytes(b"keep-me")
        (captures / "CAP-SEN-E02-001.bin").symlink_to(target)
        with self.assertRaisesRegex(ValueError, "artifact_already_exists"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        self.assertEqual(target.read_bytes(), b"keep-me")
        self.assertFalse(self.manifest.exists())

    def test_claim_id_collision_across_captures_fails_and_cleans_new_artifact(self):
        ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        self.meta["capture_id"] = "CAP-SEN-E02-002"
        self.meta["source_id"] = "SEN-E02-SECONDARY"
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "duplicate_claim_id"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        self.assertFalse((self.artifacts / "captures" / "CAP-SEN-E02-002.bin").exists())
        self.assertEqual(len(json.loads(self.manifest.read_text(encoding="utf-8"))["captures"]), 1)

    def test_manifest_appends_distinct_capture_without_replacing_prior_evidence(self):
        ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        first_bytes = (self.artifacts / "captures" / "CAP-SEN-E02-001.bin").read_bytes()
        self.meta["capture_id"] = "CAP-SEN-E02-002"
        self.meta["source_id"] = "SEN-E02-SECONDARY"
        self.meta["claims"][0]["claim_id"] = "CLAIM-SEN-E02-SECONDARY-SITES"
        self.write_metadata()
        ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        document = json.loads(self.manifest.read_text(encoding="utf-8"))
        self.assertEqual(len(document["captures"]), 2)
        self.assertEqual((self.artifacts / "captures" / "CAP-SEN-E02-001.bin").read_bytes(), first_bytes)

    def test_symlinked_source_is_rejected(self):
        link = self.root / "source-link.txt"
        link.symlink_to(self.source)
        with self.assertRaisesRegex(ValueError, "regular_non_symlink"):
            ingest_capture(link, self.metadata, self.artifacts, self.manifest)

    def test_symlinked_source_parent_is_rejected(self):
        real_parent = self.root / "real-source-dir"
        real_parent.mkdir()
        nested_source = real_parent / "saved.txt"
        nested_source.write_bytes(self.payload)
        link_parent = self.root / "linked-source-dir"
        link_parent.symlink_to(real_parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "regular_non_symlink"):
            ingest_capture(link_parent / "saved.txt", self.metadata, self.artifacts, self.manifest)

    def test_symlinked_artifact_root_ancestor_is_rejected(self):
        real_parent = self.root / "real-artifacts-parent"
        real_parent.mkdir()
        link_parent = self.root / "linked-artifacts-parent"
        link_parent.symlink_to(real_parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "artifact_root_must_be_a_real_directory"):
            ingest_capture(self.source, self.metadata, link_parent / "evidence", self.manifest)
        self.assertFalse((real_parent / "evidence").exists())

    def test_symlinked_manifest_parent_ancestor_is_rejected(self):
        real_parent = self.root / "real-manifest-parent"
        real_parent.mkdir()
        link_parent = self.root / "linked-manifest-parent"
        link_parent.symlink_to(real_parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "manifest_parent_must_not_contain_symlinks"):
            ingest_capture(self.source, self.metadata, self.artifacts, link_parent / "manifest.json")
        self.assertFalse((real_parent / "manifest.json").exists())

    def test_manifest_cannot_overwrite_original_source(self):
        with self.assertRaisesRegex(ValueError, "paths_must_be_distinct"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.source)

    def test_manifest_cannot_overwrite_metadata_sidecar(self):
        with self.assertRaisesRegex(ValueError, "paths_must_be_distinct"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.metadata)

    def test_oversized_sidecar_is_rejected(self):
        with self.metadata.open("wb") as handle:
            handle.truncate(1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, "metadata_file_exceeds"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)

    def test_existing_manifest_lock_fails_closed(self):
        lock = self.manifest.with_name(self.manifest.name + ".lock")
        lock.write_text("operator-review-required", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "locked_or_stale_lock"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        self.assertTrue(lock.exists())
        self.assertFalse(self.manifest.exists())

    def test_lock_is_released_after_ingest_validation_error(self):
        self.meta["captured_at"] = None
        self.write_metadata()
        with self.assertRaisesRegex(ValueError, "invalid_rfc3339_capture_timestamp"):
            ingest_capture(self.source, self.metadata, self.artifacts, self.manifest)
        self.assertFalse(self.manifest.with_name(self.manifest.name + ".lock").exists())


if __name__ == "__main__":
    unittest.main()
