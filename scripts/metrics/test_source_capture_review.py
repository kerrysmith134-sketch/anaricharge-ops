#!/usr/bin/env python3
"""Offline tests for append-only human claim review events."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.metrics.source_capture_ingest import ingest_capture
from scripts.metrics.source_capture_review import append_review, verify_ledger


class SourceCaptureReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / "saved-response.txt"
        self.sidecar = self.root / "capture.json"
        self.artifact_root = self.root / "artifacts"
        self.manifest = self.root / "manifest.json"
        self.ledger = self.root / "reviews.jsonl"
        self.source.write_text("The project plans 12 DC charging sites.\n", encoding="utf-8")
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
            "claims": [
                {"claim_id": "CLAIM-SEN-E02-SITES", "excerpt": "12 DC charging sites"},
                {"claim_id": "CLAIM-SEN-E02-PLAN", "excerpt": "project plans"},
            ],
        }), encoding="utf-8")
        ingest_capture(self.source, self.sidecar, self.artifact_root, self.manifest)
        self.args = (
            self.manifest, self.artifact_root, self.ledger, "CAP-SEN-E02-001",
            "CLAIM-SEN-E02-SITES", "verified", "reviewer:alice",
            "2026-12-27T12:00:00Z", "Confirmed against the source tender document.",
        )

    def test_append_and_verify_final_human_decision(self):
        result = append_review(*self.args)
        verified = verify_ledger(self.manifest, self.artifact_root, self.ledger)
        self.assertTrue(result["ok"])
        self.assertTrue(verified["ok"])
        self.assertEqual(verified["event_count"], 1)
        self.assertEqual(verified["reviewed_claim_count"], 1)

    def test_source_manifest_is_not_mutated_by_review(self):
        before = self.manifest.read_bytes()
        append_review(*self.args)
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_second_final_decision_is_rejected(self):
        append_review(*self.args)
        with self.assertRaisesRegex(ValueError, "already_has_final"):
            append_review(*self.args[:8], "A second decision is not permitted.")

    def test_event_tampering_is_detected(self):
        append_review(*self.args)
        lines = self.ledger.read_text(encoding="utf-8").splitlines()
        event = json.loads(lines[0])
        event["reason"] = "silently changed"
        self.ledger.write_text(json.dumps(event) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "hash_mismatch"):
            verify_ledger(self.manifest, self.artifact_root, self.ledger)

    def test_manifest_change_invalidates_review_binding(self):
        append_review(*self.args)
        manifest = json.loads(self.manifest.read_text(encoding="utf-8"))
        manifest["pilot_id"] = "SEN-PUBLIC-DC-FAST-2026-12-REV"
        self.manifest.write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "manifest_digest_mismatch"):
            verify_ledger(self.manifest, self.artifact_root, self.ledger)

    def test_review_requires_offset_aware_timestamp(self):
        bad = list(self.args)
        bad[7] = "2026-12-27T12:00:00"
        with self.assertRaisesRegex(ValueError, "offset_aware"):
            append_review(*bad)

    def test_review_requires_reason(self):
        bad = list(self.args)
        bad[8] = " "
        with self.assertRaisesRegex(ValueError, "reason_must_be_nonempty"):
            append_review(*bad)

    def test_malformed_review_input_types_fail_with_value_error(self):
        for index, value, error in (
            (3, ["not-a-capture-id"], "invalid_capture_id"),
            (4, ["not-a-claim-id"], "invalid_claim_id"),
            (5, ["verified"], "decision_must_be_verified_or_rejected"),
        ):
            with self.subTest(index=index):
                bad = list(self.args)
                bad[index] = value
                with self.assertRaisesRegex(ValueError, error):
                    append_review(*bad)

    def test_oversized_claim_id_is_rejected_before_lookup(self):
        bad = list(self.args)
        bad[4] = "x" * 161
        with self.assertRaisesRegex(ValueError, "invalid_claim_id"):
            append_review(*bad)

    def test_existing_lock_fails_closed_and_is_preserved(self):
        lock = self.ledger.with_name(self.ledger.name + ".lock")
        lock.write_text("operator-review-required", encoding="ascii")
        with self.assertRaisesRegex(ValueError, "locked_or_stale_lock"):
            append_review(*self.args)
        self.assertTrue(lock.exists())
        self.assertFalse(self.ledger.exists())

    def test_symlink_ledger_is_rejected(self):
        target = self.root / "outside.jsonl"
        target.write_text("", encoding="utf-8")
        self.ledger.symlink_to(target)
        with self.assertRaisesRegex(ValueError, "non_symlink"):
            append_review(*self.args)

    def test_symlinked_artifact_root_is_rejected(self):
        link = self.root / "artifact-root-link"
        link.symlink_to(self.artifact_root, target_is_directory=True)
        bad = list(self.args)
        bad[1] = link
        with self.assertRaisesRegex(ValueError, "artifact_root_must_be_real_directory"):
            append_review(*bad)

    def test_symlinked_ledger_parent_is_rejected(self):
        real_parent = self.root / "real-ledger-dir"
        real_parent.mkdir()
        link_parent = self.root / "linked-ledger-dir"
        link_parent.symlink_to(real_parent, target_is_directory=True)
        bad = list(self.args)
        bad[2] = link_parent / "reviews.jsonl"
        with self.assertRaisesRegex(ValueError, "review_ledger_parent_must_be_real_directory"):
            append_review(*bad)

    def test_verifier_rejects_symlinked_ledger_parent(self):
        append_review(*self.args)
        real_parent = self.root / "real-ledger-dir"
        real_parent.mkdir()
        target = real_parent / "reviews.jsonl"
        target.write_bytes(self.ledger.read_bytes())
        link_parent = self.root / "linked-ledger-dir"
        link_parent.symlink_to(real_parent, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "review_ledger_path_must_not_contain_symlinks"):
            verify_ledger(self.manifest, self.artifact_root, link_parent / "reviews.jsonl")

    def test_verifier_rejects_overlong_event_id(self):
        append_review(*self.args)
        event = json.loads(self.ledger.read_text(encoding="utf-8"))
        event["event_id"] = "x" * 65
        unsigned = dict(event)
        unsigned.pop("event_hash")
        import hashlib
        event["event_hash"] = hashlib.sha256(
            json.dumps(unsigned, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        ).hexdigest()
        self.ledger.write_text(json.dumps(event) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "duplicate_or_invalid_review_event_id"):
            verify_ledger(self.manifest, self.artifact_root, self.ledger)

    def test_review_ledger_chain_is_verified_across_multiple_claims(self):
        append_review(*self.args)
        append_review(
            self.manifest, self.artifact_root, self.ledger, "CAP-SEN-E02-001",
            "CLAIM-SEN-E02-PLAN", "rejected", "reviewer:bob",
            "2026-12-27T12:05:00Z", "The wording does not establish a funded procurement.",
        )
        result = verify_ledger(self.manifest, self.artifact_root, self.ledger)
        self.assertEqual(result["event_count"], 2)
        self.assertEqual(result["reviewed_claim_count"], 2)

    def test_malformed_event_reference_type_fails_closed(self):
        append_review(*self.args)
        event = json.loads(self.ledger.read_text(encoding="utf-8"))
        event["capture_id"] = ["not", "a", "string"]
        self.ledger.write_text(json.dumps(event) + "\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "invalid_review_reference_capture_id"):
            verify_ledger(self.manifest, self.artifact_root, self.ledger)

    def test_ledger_without_final_newline_is_rejected(self):
        self.ledger.write_bytes(b'{"partial":true}')
        with self.assertRaisesRegex(ValueError, "incomplete_trailing"):
            verify_ledger(self.manifest, self.artifact_root, self.ledger)


if __name__ == "__main__":
    unittest.main()
