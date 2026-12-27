#!/usr/bin/env python3
"""Read-only validator for byte-backed public-source capture manifests.

This module never fetches URLs. Capture is an explicit, separately governed step.
It verifies the manifest contract and the exact bytes already present in an
operator-controlled artifact directory.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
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
    "capture_method", "tool_name", "tool_version", "redirect_chain",
}
ALLOWED = REQUIRED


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
    if not isinstance(value, str) or value != value.strip() or any(ch.isspace() for ch in value):
        return False
    try:
        parsed = urlsplit(value)
        _ = parsed.port  # Force validation of malformed port syntax.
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


def _safe_artifact(root: Path, relative: Any) -> Path | None:
    if not isinstance(relative, str) or not relative or relative != relative.strip() or chr(92) in relative or chr(0) in relative:
        return None
    rel = Path(relative)
    if rel.is_absolute() or any(part in {"", ".", ".."} for part in rel.parts):
        return None
    root_resolved = root.resolve()
    candidate = root / rel
    # Reject symlinks in every path component, including the final artifact.
    current = root
    for part in rel.parts:
        current = current / part
        if current.is_symlink():
            return None
    try:
        resolved = candidate.resolve(strict=True)
        resolved.relative_to(root_resolved)
    except (OSError, RuntimeError, ValueError):
        return None
    return resolved if resolved.is_file() else None


def validate_manifest(document: Any, artifact_root: Path) -> list[dict[str, str]]:
    issues: list[dict[str, str]] = []

    def issue(path: str, code: str) -> None:
        issues.append({"path": path, "code": code})

    if not isinstance(document, dict):
        return [{"path": "$", "code": "must_be_object"}]
    if set(document) != {"schema_version", "pilot_id", "captures"}:
        issue("$", "top_level_keys_mismatch")
    if document.get("schema_version") != "1.0":
        issue("$.schema_version", "unsupported_schema_version")
    if not isinstance(document.get("pilot_id"), str) or not document["pilot_id"].strip():
        issue("$.pilot_id", "invalid_pilot_id")
    captures = document.get("captures")
    if not isinstance(captures, list) or not captures or len(captures) > 10000:
        return issues + [{"path": "$.captures", "code": "invalid_capture_list"}]

    seen: set[str] = set()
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
        if not isinstance(row.get("source_id"), str) or not row["source_id"].strip():
            issue(path + ".source_id", "invalid_source_id")
        for field in ("requested_url", "final_url"):
            if not _is_http_url(row.get(field)):
                issue(path + "." + field, "invalid_http_url")
        if not _valid_timestamp(row.get("captured_at")):
            issue(path + ".captured_at", "invalid_rfc3339_timestamp")
        status = row.get("http_status")
        if isinstance(status, bool) or not isinstance(status, int) or not 200 <= status <= 299:
            issue(path + ".http_status", "non_success_http_status")
        content_type = row.get("content_type")
        if not isinstance(content_type, str) or "/" not in content_type or len(content_type) > 256:
            issue(path + ".content_type", "invalid_content_type")
        if row.get("capture_method") not in {"http_response_body", "browser_saved_response", "manual_export"}:
            issue(path + ".capture_method", "invalid_capture_method")
        for field in ("tool_name", "tool_version"):
            if not isinstance(row.get(field), str) or not row[field].strip() or len(row[field]) > 128:
                issue(path + "." + field, "invalid_tool_metadata")
        redirects = row.get("redirect_chain")
        if not isinstance(redirects, list) or len(redirects) > 20 or any(not _is_http_url(item) for item in redirects):
            issue(path + ".redirect_chain", "invalid_redirect_chain")
        length = row.get("byte_length")
        if isinstance(length, bool) or not isinstance(length, int) or not 1 <= length <= MAX_BYTES:
            issue(path + ".byte_length", "invalid_byte_length")
        digest = row.get("sha256")
        if not isinstance(digest, str) or not SHA256.fullmatch(digest):
            issue(path + ".sha256", "invalid_sha256")
        artifact = _safe_artifact(artifact_root, row.get("artifact_path"))
        if artifact is None:
            issue(path + ".artifact_path", "unsafe_or_missing_artifact")
            continue
        try:
            stat_size = artifact.stat().st_size
            if stat_size > MAX_BYTES:
                issue(path + ".byte_length", "artifact_exceeds_maximum_size")
                continue
            raw = artifact.read_bytes()
        except OSError:
            issue(path + ".artifact_path", "artifact_unreadable")
            continue
        if isinstance(length, int) and not isinstance(length, bool) and len(raw) != length:
            issue(path + ".byte_length", "byte_length_mismatch")
        if isinstance(digest, str) and SHA256.fullmatch(digest) and hashlib.sha256(raw).hexdigest() != digest:
            issue(path + ".sha256", "sha256_mismatch")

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
