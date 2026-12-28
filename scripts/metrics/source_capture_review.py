#!/usr/bin/env python3
"""Append-only, hash-chained human review events for captured source claims.

The source manifest and evidence bytes are never modified. A review event records
one final human decision against an exact manifest digest and excerpt digest.
This is tamper-evident bookkeeping, not a digital signature or identity provider.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Any

from scripts.metrics.source_capture import _unique_object, _valid_timestamp, validate_manifest

GENESIS = "0" * 64
MAX_LEDGER_BYTES = 64 * 1024 * 1024
EVENT_FIELDS = {
    "event_version", "event_id", "manifest_sha256", "capture_id", "source_id",
    "claim_id", "excerpt_sha256", "decision", "reviewer_id", "reviewed_at",
    "reason", "previous_event_hash", "event_hash",
}


def _canonical(value: Any) -> bytes:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _regular_or_missing(path: Path) -> bool:
    return not path.is_symlink() and (not path.exists() or path.is_file())


def _has_symlink_component(path: Path) -> bool:
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        if current.is_symlink():
            return True
    return False


def _load_manifest(path: Path, artifact_root: Path) -> tuple[bytes, dict[str, Any]]:
    if path.is_symlink() or _has_symlink_component(path.parent) or not path.is_file():
        raise ValueError("manifest_must_be_regular_non_symlink_file")
    if artifact_root.is_symlink() or _has_symlink_component(artifact_root) or not artifact_root.is_dir():
        raise ValueError("artifact_root_must_be_real_directory")
    raw = path.read_bytes()
    document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    issues = validate_manifest(document, artifact_root)
    if issues:
        raise ValueError("source_manifest_invalid:" + ",".join(item["code"] for item in issues))
    return raw, document


def _claim_lookup(document: dict[str, Any]) -> dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]]:
    found: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any]]] = {}
    for capture in document["captures"]:
        for claim in capture["claims"]:
            found[(capture["capture_id"], claim["claim_id"])] = (capture, claim)
    return found


def _read_events(ledger_path: Path) -> list[dict[str, Any]]:
    if _has_symlink_component(ledger_path.parent) or ledger_path.is_symlink():
        raise ValueError("review_ledger_path_must_not_contain_symlinks")
    if not ledger_path.exists():
        return []
    if not ledger_path.is_file() or ledger_path.stat().st_size > MAX_LEDGER_BYTES:
        raise ValueError("review_ledger_missing_regular_file_or_too_large")
    raw = ledger_path.read_bytes()
    if raw and not raw.endswith(b"\n"):
        raise ValueError("review_ledger_has_incomplete_trailing_record")
    events: list[dict[str, Any]] = []
    for line_number, line in enumerate(raw.splitlines(), start=1):
        try:
            event = json.loads(line.decode("utf-8"), object_pairs_hook=_unique_object)
        except (UnicodeError, json.JSONDecodeError, ValueError) as exc:
            raise ValueError("invalid_review_event_line_" + str(line_number)) from exc
        if not isinstance(event, dict) or set(event) != EVENT_FIELDS:
            raise ValueError("review_event_shape_invalid_line_" + str(line_number))
        events.append(event)
    return events


def verify_ledger(manifest_path: Path, artifact_root: Path, ledger_path: Path) -> dict[str, Any]:
    manifest_bytes, document = _load_manifest(manifest_path, artifact_root)
    manifest_hash = _sha256(manifest_bytes)
    lookup = _claim_lookup(document)
    events = _read_events(ledger_path)
    previous = GENESIS
    seen_event_ids: set[str] = set()
    seen_claims: set[tuple[str, str]] = set()
    for number, event in enumerate(events, start=1):
        if event["event_version"] != "1.0":
            raise ValueError("unsupported_review_event_version_line_" + str(number))
        for field in ("manifest_sha256", "previous_event_hash", "event_hash", "excerpt_sha256"):
            value = event[field]
            if not isinstance(value, str) or len(value) != 64 or any(ch not in "0123456789abcdef" for ch in value):
                raise ValueError("invalid_review_digest_" + field + "_line_" + str(number))
        if event["manifest_sha256"] != manifest_hash:
            raise ValueError("review_event_manifest_digest_mismatch_line_" + str(number))
        if event["previous_event_hash"] != previous:
            raise ValueError("review_event_chain_mismatch_line_" + str(number))
        event_id = event["event_id"]
        if not isinstance(event_id, str) or not event_id or len(event_id) > 64 or event_id in seen_event_ids:
            raise ValueError("duplicate_or_invalid_review_event_id_line_" + str(number))
        seen_event_ids.add(event_id)
        for field in ("capture_id", "source_id", "claim_id"):
            if not isinstance(event[field], str) or not event[field]:
                raise ValueError("invalid_review_reference_" + field + "_line_" + str(number))
        if not re.fullmatch(r"CAP-[A-Z0-9][A-Z0-9_-]{2,59}", event["capture_id"]):
            raise ValueError("invalid_review_reference_capture_id_line_" + str(number))
        if len(event["source_id"]) > 128 or len(event["claim_id"]) > 160:
            raise ValueError("oversized_review_reference_line_" + str(number))
        key = (event["capture_id"], event["claim_id"])
        if key not in lookup:
            raise ValueError("review_event_unknown_claim_line_" + str(number))
        if key in seen_claims:
            raise ValueError("claim_has_multiple_final_review_events_line_" + str(number))
        seen_claims.add(key)
        capture, claim = lookup[key]
        if event["source_id"] != capture["source_id"] or event["excerpt_sha256"] != claim["excerpt_sha256"]:
            raise ValueError("review_event_claim_binding_mismatch_line_" + str(number))
        if not isinstance(event["decision"], str) or event["decision"] not in {"verified", "rejected"}:
            raise ValueError("invalid_review_decision_line_" + str(number))
        if not isinstance(event["reviewer_id"], str) or not event["reviewer_id"].strip() or len(event["reviewer_id"]) > 256:
            raise ValueError("invalid_review_identity_line_" + str(number))
        if not _valid_timestamp(event["reviewed_at"]):
            raise ValueError("invalid_review_timestamp_line_" + str(number))
        if not isinstance(event["reason"], str) or not event["reason"].strip() or len(event["reason"]) > 4000:
            raise ValueError("invalid_review_reason_line_" + str(number))
        unsigned = dict(event)
        supplied_hash = unsigned.pop("event_hash")
        expected_hash = _sha256(_canonical(unsigned))
        if supplied_hash != expected_hash:
            raise ValueError("review_event_hash_mismatch_line_" + str(number))
        previous = supplied_hash
    return {
        "ok": True,
        "event_count": len(events),
        "manifest_sha256": manifest_hash,
        "last_event_hash": previous,
        "reviewed_claim_count": len(seen_claims),
    }


def append_review(
    manifest_path: Path,
    artifact_root: Path,
    ledger_path: Path,
    capture_id: str,
    claim_id: str,
    decision: str,
    reviewer_id: str,
    reviewed_at: str,
    reason: str,
) -> dict[str, Any]:
    if not isinstance(decision, str) or decision not in {"verified", "rejected"}:
        raise ValueError("decision_must_be_verified_or_rejected")
    if not isinstance(capture_id, str) or not re.fullmatch(r"CAP-[A-Z0-9][A-Z0-9_-]{2,59}", capture_id):
        raise ValueError("invalid_capture_id")
    if not isinstance(claim_id, str) or not claim_id.strip() or len(claim_id) > 160:
        raise ValueError("invalid_claim_id")
    if not isinstance(reviewer_id, str) or not reviewer_id.strip() or len(reviewer_id) > 256:
        raise ValueError("invalid_reviewer_id")
    if not _valid_timestamp(reviewed_at):
        raise ValueError("reviewed_at_must_be_offset_aware_rfc3339")
    if not isinstance(reason, str) or not reason.strip() or len(reason) > 4000:
        raise ValueError("reason_must_be_nonempty_and_at_most_4000_chars")
    if _has_symlink_component(ledger_path.parent) or not ledger_path.parent.is_dir():
        raise ValueError("review_ledger_parent_must_be_real_directory")
    if not _regular_or_missing(ledger_path):
        raise ValueError("review_ledger_must_be_regular_non_symlink_file")

    lock_path = ledger_path.with_name(ledger_path.name + ".lock")
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        lock_fd = os.open(lock_path, flags, 0o600)
    except FileExistsError as exc:
        raise ValueError("review_ledger_locked_or_stale_lock_requires_operator_review") from exc

    try:
        os.write(lock_fd, (str(os.getpid()) + "\n").encode("ascii"))
        os.fsync(lock_fd)
        os.close(lock_fd)
        lock_fd = -1

        manifest_bytes, document = _load_manifest(manifest_path, artifact_root)
        lookup = _claim_lookup(document)
        key = (capture_id, claim_id)
        if key not in lookup:
            raise ValueError("unknown_capture_or_claim")
        capture, claim = lookup[key]
        if claim["review_status"] != "pending" or claim["reviewer_id"] is not None or claim["reviewed_at"] is not None:
            raise ValueError("manifest_claim_not_pending")
        previous_state = verify_ledger(manifest_path, artifact_root, ledger_path)
        for event in _read_events(ledger_path):
            if event["capture_id"] == capture_id and event["claim_id"] == claim_id:
                raise ValueError("claim_already_has_final_review_event")

        unsigned = {
            "event_version": "1.0",
            "event_id": str(uuid.uuid4()),
            "manifest_sha256": _sha256(manifest_bytes),
            "capture_id": capture_id,
            "source_id": capture["source_id"],
            "claim_id": claim_id,
            "excerpt_sha256": claim["excerpt_sha256"],
            "decision": decision,
            "reviewer_id": reviewer_id.strip(),
            "reviewed_at": reviewed_at,
            "reason": reason.strip(),
            "previous_event_hash": previous_state["last_event_hash"],
        }
        event = dict(unsigned)
        event["event_hash"] = _sha256(_canonical(unsigned))
        line = _canonical(event) + b"\n"
        current_size = ledger_path.stat().st_size if ledger_path.exists() else 0
        if current_size + len(line) > MAX_LEDGER_BYTES:
            raise ValueError("review_ledger_would_exceed_64_mib")
        append_flags = os.O_CREAT | os.O_APPEND | os.O_WRONLY
        if hasattr(os, "O_NOFOLLOW"):
            append_flags |= os.O_NOFOLLOW
        fd = os.open(ledger_path, append_flags, 0o600)
        try:
            with os.fdopen(fd, "ab", closefd=False) as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
        finally:
            os.close(fd)
        return {
            "ok": True,
            "event_id": event["event_id"],
            "event_hash": event["event_hash"],
            "decision": decision,
            "capture_id": capture_id,
            "claim_id": claim_id,
            "manifest_sha256": event["manifest_sha256"],
        }
    finally:
        if "lock_fd" in locals() and lock_fd >= 0:
            os.close(lock_fd)
        lock_path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    verify = sub.add_parser("verify")
    verify.add_argument("--manifest", type=Path, required=True)
    verify.add_argument("--artifact-root", type=Path, required=True)
    verify.add_argument("--ledger", type=Path, required=True)
    review = sub.add_parser("review")
    review.add_argument("--manifest", type=Path, required=True)
    review.add_argument("--artifact-root", type=Path, required=True)
    review.add_argument("--ledger", type=Path, required=True)
    review.add_argument("--capture-id", required=True)
    review.add_argument("--claim-id", required=True)
    review.add_argument("--decision", choices=("verified", "rejected"), required=True)
    review.add_argument("--reviewer-id", required=True)
    review.add_argument("--reviewed-at", required=True)
    review.add_argument("--reason", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "verify":
            result = verify_ledger(args.manifest, args.artifact_root, args.ledger)
        else:
            result = append_review(
                args.manifest, args.artifact_root, args.ledger, args.capture_id,
                args.claim_id, args.decision, args.reviewer_id, args.reviewed_at, args.reason,
            )
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
