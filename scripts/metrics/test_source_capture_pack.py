#!/usr/bin/env python3
"""Offline tests for deterministic source evidence packs."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics.source_capture_ingest import ingest_capture
from scripts.metrics.source_capture_review import append_review
from scripts.metrics.source_capture_pack import INDEX_NAME, build_pack, verify_pack


class SourceCapturePackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "saved-response.txt"
        self.sidecar = self.root / "capture.json"
        self.artifact_root = self.root / "artifacts"
        self.manifest = self.root / "manifest.json"
        self.ledger = self.root / "reviews.jsonl"
        self.pack_a = self.root / "pack-a"
        self.pack_b = self.root / "pack-b"
        self.source.write_text("DC charger deployment planned for 12 sites.\n", encoding="utf-8")
        self.sidecar.write_text(json.dumps({
            "pilot_id": "SEN-PUBLIC-DC-FAST-2026-12",
            "capture_id": "CAP-SEN-E02-001",
            "source_id": "SEN-E02",
            "requested_url": "https://example.org/tender",
            "final_url": "https://example.org/tender",
            "captured_at": "2026-12-27T10:00:00Z",
            "http_status": 200,
            "content_type": "text/plain; charset=utf-8",
            "capture_method": "browser_saved_response",
            "tool_name": "operator-browser-export",
            "tool_version": "1.0",
            "redirect_chain": [],
            "claims": [{"claim_id": "CLAIM-SEN-E02-SITES", "excerpt": "12 sites"}],
        }), encoding="utf-8")
        ingest_capture(self.source, self.sidecar, self.artifact_root, self.manifest)

    def test_build_and_verify_self_contained_pack(self):
        result = build_pack(self.manifest, self.artifact_root, self.pack_a)
        verified = verify_pack(self.pack_a)
        self.assertTrue(result["ok"])
        self.assertTrue(verified["ok"])
        self.assertEqual(result["entry_count"], 2)
        self.assertEqual((self.pack_a / "manifest.json").read_bytes(), self.manifest.read_bytes())
        self.assertTrue((self.pack_a / "captures" / "CAP-SEN-E02-001.bin").is_file())

    def test_pack_index_is_deterministic_across_builds(self):
        build_pack(self.manifest, self.artifact_root, self.pack_a)
        build_pack(self.manifest, self.artifact_root, self.pack_b)
        self.assertEqual((self.pack_a / INDEX_NAME).read_bytes(), (self.pack_b / INDEX_NAME).read_bytes())

    def _create_review_ledger(self):
        append_review(
            self.manifest, self.artifact_root, self.ledger,
            "CAP-SEN-E02-001", "CLAIM-SEN-E02-SITES", "verified",
            "reviewer:alice", "2026-12-27T12:00:00Z",
            "Confirmed against the original source document.",
        )

    def test_pack_binds_and_verifies_human_review_ledger(self):
        self._create_review_ledger()
        result = build_pack(
            self.manifest, self.artifact_root, self.pack_a,
            review_ledger_path=self.ledger,
        )
        verified = verify_pack(self.pack_a)
        self.assertTrue(result["ok"])
        self.assertTrue(verified["ok"])
        self.assertEqual(result["entry_count"], 3)
        self.assertEqual(
            (self.pack_a / "reviews.jsonl").read_bytes(),
            self.ledger.read_bytes(),
        )

    def test_pack_rejects_invalid_review_chain_even_if_index_hash_is_recomputed(self):
        self._create_review_ledger()
        build_pack(
            self.manifest, self.artifact_root, self.pack_a,
            review_ledger_path=self.ledger,
        )
        ledger_path = self.pack_a / "reviews.jsonl"
        event = json.loads(ledger_path.read_text(encoding="utf-8"))
        event["reason"] = "tampered review reason"
        ledger_path.write_text(json.dumps(event, sort_keys=True, separators=(",", ":")) + "\\n", encoding="utf-8")
        index_path = self.pack_a / INDEX_NAME
        index = json.loads(index_path.read_text(encoding="utf-8"))
        for entry in index["entries"]:
            if entry["path"] == "reviews.jsonl":
                raw = ledger_path.read_bytes()
                entry["byte_length"] = len(raw)
                entry["sha256"] = hashlib.sha256(raw).hexdigest()
        index_path.write_text(json.dumps(index, sort_keys=True, separators=(",", ":")) + "\\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "review_event_hash_mismatch"):
            verify_pack(self.pack_a)

    def test_artifact_tampering_is_detected(self):
        build_pack(self.manifest, self.artifact_root, self.pack_a)
        (self.pack_a / "captures" / "CAP-SEN-E02-001.bin").write_bytes(b"tampered")
        with self.assertRaisesRegex(ValueError, "integrity_mismatch"):
            verify_pack(self.pack_a)

    def test_manifest_tampering_is_detected(self):
        build_pack(self.manifest, self.artifact_root, self.pack_a)
        with (self.pack_a / "manifest.json").open("ab") as handle:
            handle.write(b" ")
        with self.assertRaisesRegex(ValueError, "integrity_mismatch"):
            verify_pack(self.pack_a)

    def test_extra_file_is_detected(self):
        build_pack(self.manifest, self.artifact_root, self.pack_a)
        (self.pack_a / "unexpected.txt").write_text("extra", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "inventory_mismatch"):
            verify_pack(self.pack_a)

    def test_missing_artifact_is_detected(self):
        build_pack(self.manifest, self.artifact_root, self.pack_a)
        (self.pack_a / "captures" / "CAP-SEN-E02-001.bin").unlink()
        with self.assertRaisesRegex(ValueError, "entry_missing"):
            verify_pack(self.pack_a)

    def test_symlink_inside_pack_is_rejected(self):
        build_pack(self.manifest, self.artifact_root, self.pack_a)
        target = self.root / "outside.txt"
        target.write_text("outside", encoding="utf-8")
        (self.pack_a / "outside-link").symlink_to(target)
        with self.assertRaisesRegex(ValueError, "pack_contains_symlink"):
            verify_pack(self.pack_a)

    def test_symlinked_entry_parent_is_rejected_before_read(self):
        build_pack(self.manifest, self.artifact_root, self.pack_a)
        captures = self.pack_a / "captures"
        saved = self.root / "saved-captures"
        captures.rename(saved)
        outside = self.root / "outside-captures"
        outside.mkdir()
        (outside / "CAP-SEN-E02-001.bin").write_bytes(
            (saved / "CAP-SEN-E02-001.bin").read_bytes()
        )
        captures.symlink_to(outside, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "pack_entry_missing_or_not_regular"):
            verify_pack(self.pack_a)

    def test_pack_output_must_not_overwrite_existing_directory(self):
        self.pack_a.mkdir()
        with self.assertRaisesRegex(ValueError, "output_already_exists"):
            build_pack(self.manifest, self.artifact_root, self.pack_a)

    def test_pack_output_lock_fails_closed(self):
        lock = self.root / "pack-a.lock"
        lock.write_text("operator-review-required", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "locked_or_stale_lock"):
            build_pack(self.manifest, self.artifact_root, self.pack_a)
        self.assertTrue(lock.exists())
        self.assertFalse(self.pack_a.exists())

    def test_symlinked_artifact_root_parent_is_rejected(self):
        link = self.root / "artifact-parent-link"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "artifact_root_must_be_real_directory"):
            build_pack(self.manifest, link / "artifacts", self.pack_a)

    def test_symlinked_output_parent_is_rejected(self):
        link = self.root / "output-parent-link"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "pack_output_parent_must_not_contain_symlinks"):
            build_pack(self.manifest, self.artifact_root, link / "pack-a")
        self.assertFalse(self.pack_a.exists())

    def test_symlinked_manifest_parent_is_rejected(self):
        link = self.root / "manifest-parent-link"
        link.symlink_to(self.root, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "manifest_must_be_regular_non_symlink_file"):
            build_pack(link / "manifest.json", self.artifact_root, self.pack_a)

    def test_oversized_source_manifest_is_rejected_before_json_parse(self):
        oversized = self.root / "oversized-manifest.json"
        with oversized.open("wb") as handle:
            handle.truncate(16 * 1024 * 1024 + 1)
        with self.assertRaisesRegex(ValueError, "source_manifest_exceeds"):
            build_pack(oversized, self.artifact_root, self.pack_a)
        self.assertFalse(self.pack_a.exists())

    def test_manifest_artifact_mismatch_is_rejected_during_build(self):
        broken = json.loads(self.manifest.read_text(encoding="utf-8"))
        broken["captures"][0]["artifact_path"] = "../outside.bin"
        bad_manifest = self.root / "bad-manifest.json"
        bad_manifest.write_text(json.dumps(broken), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "source_manifest_invalid"):
            build_pack(bad_manifest, self.artifact_root, self.pack_a)
        self.assertFalse(self.pack_a.exists())


if __name__ == "__main__":
    unittest.main()
