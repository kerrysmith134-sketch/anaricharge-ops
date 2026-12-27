#!/usr/bin/env python3
"""Read-only validator for byte-backed public-source capture manifests.

This module never fetches URLs. Capture is an explicit, separately governed step.
It verifies exact artifact bytes and claim-to-source byte ranges. A verified
claim requires a named human reviewer and an offset-aware review timestamp.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

RFC3339 = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:Z|[+-][0-9]{2}:[0-9]{2})$")
SHA256 = re.compile(r"^[a-f0-9]{64}$")
CAPTURE_ID = re.compile(r"^CAP-[A-Z0-9][A-Z0-9_-]{2,59}$")
MAX_BYTES = 50 * 1024 * 1024
REQUIRED = {
    "capture_id", "source_id", "requested_url", "final_url", "captured_at",
    "http_status", "content_type", "artifact_path", "byte_length", "sha256",
    "capture_method", "tool_name", "tool_version", "redirect_chain", "claims",
}
CLAIM_REQUIRED = {
    "claim_id", "start_byte", "end_byte", "excerpt_sha256",
    "review_status", "reviewer_id", "reviewed_at",
}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError("non_json_numeric_constant")


def _is_http_url(value: Any) -> bool:
    if not isinstance(value, str) or len(value) > 2048 or value != value.strip() or any(ch.isspace() for ch in value):
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port
        return parsed.scheme in {"http", "https"} and bool(parsed.hostname) and parsed.username is None and parsed.password is None
    except ValueError:
        return False


def _valid_timestamp(value: Any) -> bool:
    if not isinstance(value, str) or not RFC3339.fullmatch(value):
        return False
    normalized = value[:-1] + "+00:00" if value.endswith("Z") else value
    try:
        parsed = dt.datetime.fromisoformat(normalized)
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except (TypeError, ValueError, OverflowError):
        return False


def _has_symlink_component(path: Path) -> bool:
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        if current.is_symlink():
            return True
    return False


def _read_artifact(root: Path, relative: Any) -> bytes | None:
    """Read a regular artifact through pinned directory descriptors.

    Every path component is opened relative to an already-open directory with
    O_NOFOLLOW. This avoids a check-then-open symlink swap between validation
    and reading. Platforms without the required POSIX flags fail closed.
    """
    if not isinstance(relative, str) or not relative or len(relative) > 512 or relative != relative.strip() or chr(92) in relative or chr(0) in relative:
        return None
    rel = Path(relative)
    if rel.is_absolute() or any(part in {"", ".", ".."} for part in rel.parts):
        return None
    if not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY"):
        return None

    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    file_flags = os.O_RDONLY | os.O_NOFOLLOW
    root_fd: int | None = None
    directory_fd: int | None = None
    opened_fds: list[int] = []
    try:
        absolute_root = Path(os.path.abspath(root))
        root_fd = os.open(absolute_root.anchor, directory_flags)
        directory_fd = root_fd
        for part in absolute_root.parts[1:]:
            next_fd = os.open(part, directory_flags, dir_fd=directory_fd)
            opened_fds.append(next_fd)
            directory_fd = next_fd

        for part in rel.parts[:-1]:
            next_fd = os.open(part, directory_flags, dir_fd=directory_fd)
            opened_fds.append(next_fd)
            directory_fd = next_fd

        artifact_fd = os.open(rel.parts[-1], file_flags, dir_fd=directory_fd)
        try:
            metadata = os.fstat(artifact_fd)
            if not stat.S_ISREG(metadata.st_mode) or metadata.st_size > MAX_BYTES:
                return b"" if metadata.st_size > MAX_BYTES else None
            chunks: list[bytes] = []
            remaining = MAX_BYTES + 1
            while remaining:
                chunk = os.read(artifact_fd, min(1024 * 1024, remaining))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            raw = b"".join(chunks)
            return raw if len(raw) <= MAX_BYTES else b""
        finally:
            os.close(artifact_fd)
    except (OSError, ValueError, TypeError):
        return None
    finally:
        for fd in reversed(opened_fds):
            try:
                os.close(fd)
            except OSError:
                pass
        if root_fd is not None:
            os.close(root_fd)


def validate_manifest(document: Any, artifact_root: Path) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []

    def issue(path: str, code: str) -> None:
        issues.append({"path": path, "code": code})

    if not isinstance(document, dict):
        return [{"path": "$", "code": "must_be_object"}]
    if set(document) != {"schema_version", "pilot_id", "captures"}:
        issue("$", "top_level_keys_mismatch")
    if document.get("schema_version") != "1.1":
        issue("$.schema_version", "unsupported_schema_version")
    if not isinstance(document.get("pilot_id"), str) or not document["pilot_id"].strip() or len(document["pilot_id"]) > 128:
        issue("$.pilot_id", "invalid_pilot_id")
    captures = document.get("captures")
    if not isinstance(captures, list) or not captures or len(captures) > 10000:
        return issues + [{"path": "$.captures", "code": "invalid_capture_list"}]

    seen: set[str] = set()
    seen_claims: set[str] = set()
    seen_artifact_paths: set[str] = set()
    for index, row in enumerate(captures):
        path = f"$.captures[{index}]"
        if not isinstance(row, dict):
            issue(path, "must_be_object")
            continue
        if set(row) != REQUIRED:
            issue(path, "capture_keys_mismatch")
        capture_id = row.get("capture_id")
        if not isinstance(capture_id, str) or not CAPTURE_ID.fullmatch(capture_id):
            issue(path + ".capture_id", "invalid_capture_id")
        elif capture_id in seen:
            issue(path + ".capture_id", "duplicate_capture_id")
        else:
            seen.add(capture_id)
        if not isinstance(row.get("source_id"), str) or not row["source_id"].strip() or len(row["source_id"]) > 128:
            issue(path + ".source_id", "invalid_source_id")
        requested_url = row.get("requested_url")
        final_url = row.get("final_url")
        for field in ("requested_url", "final_url"):
            if not _is_http_url(row.get(field)):
                issue(path + "." + field, "invalid_http_url")
        if not _valid_timestamp(row.get("captured_at")):
            issue(path + ".captured_at", "invalid_rfc3339_timestamp")
        status = row.get("http_status")
        if isinstance(status, bool) or not isinstance(status, int) or not 200 <= status <= 299:
            issue(path + ".http_status", "non_success_http_status")
        content_type = row.get("content_type")
        if not isinstance(content_type, str) or len(content_type) < 3 or "/" not in content_type or len(content_type) > 256:
            issue(path + ".content_type", "invalid_content_type")
        capture_method = row.get("capture_method")
        if not isinstance(capture_method, str) or capture_method not in {"http_response_body", "browser_saved_response", "manual_export"}:
            issue(path + ".capture_method", "invalid_capture_method")
        for field in ("tool_name", "tool_version"):
            if not isinstance(row.get(field), str) or not row[field].strip() or len(row[field]) > 128:
                issue(path + "." + field, "invalid_tool_metadata")
        redirects = row.get("redirect_chain")
        if not isinstance(redirects, list) or len(redirects) > 20 or any(not _is_http_url(item) for item in redirects):
            issue(path + ".redirect_chain", "invalid_redirect_chain")
        elif redirects:
            if redirects[0] != requested_url or redirects[-1] != final_url:
                issue(path + ".redirect_chain", "redirect_endpoints_mismatch")
        elif requested_url != final_url:
            issue(path + ".redirect_chain", "missing_redirect_chain")
        length = row.get("byte_length")
        if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= MAX_BYTES:
            issue(path + ".byte_length", "invalid_byte_length")
        digest = row.get("sha256")
        if not isinstance(digest, str) or not SHA256.fullmatch(digest):
            issue(path + ".sha256", "invalid_sha256")
        claims = row.get("claims")
        if not isinstance(claims, list) or not claims or len(claims) > 500:
            issue(path + ".claims", "invalid_claim_list")
            claims = []
        artifact_path = row.get("artifact_path")
        if isinstance(artifact_path, str):
            if artifact_path in seen_artifact_paths:
                issue(path + ".artifact_path", "duplicate_artifact_path")
            else:
                seen_artifact_paths.add(artifact_path)
        raw = _read_artifact(artifact_root, artifact_path)
        if raw is None:
            issue(path + ".artifact_path", "unsafe_or_missing_artifact")
        elif len(raw) == 0:
            # Empty source artifacts are invalid; an oversized file is also
            # represented by this sentinel so it cannot be hash-validated.
            issue(path + ".byte_length", "artifact_empty_or_exceeds_maximum_size")
            raw = None
        if raw is not None:
            if isinstance(length, int) and not isinstance(length, bool) and len(raw) != length:
                issue(path + ".byte_length", "byte_length_mismatch")
            if isinstance(digest, str) and SHA256.fullmatch(digest) and hashlib.sha256(raw).hexdigest() != digest:
                issue(path + ".sha256", "sha256_mismatch")

        for claim_index, claim in enumerate(claims):
            claim_path = f"{path}.claims[{claim_index}]"
            if not isinstance(claim, dict):
                issue(claim_path, "must_be_object")
                continue
            if set(claim) != CLAIM_REQUIRED:
                issue(claim_path, "claim_keys_mismatch")
            claim_id = claim.get("claim_id")
            if not isinstance(claim_id, str) or not claim_id.strip() or len(claim_id) > 160:
                issue(claim_path + ".claim_id", "invalid_claim_id")
            elif claim_id in seen_claims:
                issue(claim_path + ".claim_id", "duplicate_claim_id")
            else:
                seen_claims.add(claim_id)
            start, end = claim.get("start_byte"), claim.get("end_byte")
            offsets_valid = (
                isinstance(start, int) and not isinstance(start, bool)
                and isinstance(end, int) and not isinstance(end, bool)
                and start >= 0 and end > start
            )
            if not offsets_valid:
                issue(claim_path, "invalid_byte_range")
            excerpt_digest = claim.get("excerpt_sha256")
            if not isinstance(excerpt_digest, str) or not SHA256.fullmatch(excerpt_digest):
                issue(claim_path + ".excerpt_sha256", "invalid_sha256")
            elif raw is not None and offsets_valid:
                if end > len(raw):
                    issue(claim_path, "byte_range_out_of_bounds")
                else:
                    excerpt = raw[start:end]
                    try:
                        excerpt.decode("utf-8")
                    except UnicodeDecodeError:
                        issue(claim_path, "byte_range_not_utf8_aligned")
                    if hashlib.sha256(excerpt).hexdigest() != excerpt_digest:
                        issue(claim_path + ".excerpt_sha256", "claim_excerpt_hash_mismatch")
            status = claim.get("review_status")
            reviewer = claim.get("reviewer_id")
            reviewed_at = claim.get("reviewed_at")
            if not isinstance(status, str) or status not in {"pending", "verified", "rejected"}:
                issue(claim_path + ".review_status", "invalid_review_status")
            elif status == "pending":
                if reviewer is not None or reviewed_at is not None:
                    issue(claim_path, "pending_claim_must_not_have_review_identity")
            elif not isinstance(reviewer, str) or not reviewer.strip() or len(reviewer) > 256 or not _valid_timestamp(reviewed_at):
                issue(claim_path, "review_decision_requires_reviewer_and_timestamp")

    return sorted(issues, key=lambda item: (item["path"], item["code"]))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--artifact-root", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        with args.manifest.open("r", encoding="utf-8") as handle:
            document = json.load(handle, object_pairs_hook=_unique_object, parse_constant=_reject_constant)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"valid": False, "issues": [{"path": "$", "code": str(exc) or "manifest_read_error"}]}, ensure_ascii=False))
        return 2
    issues = validate_manifest(document, args.artifact_root)
    print(json.dumps({"valid": not issues, "issues": issues}, ensure_ascii=False, sort_keys=True))
    return 0 if not issues else 1


if __name__ == "__main__":
    sys.exit(main())
