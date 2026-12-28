#!/usr/bin/env python3
"""Ingest an operator-saved HTTP/browser/manual capture into a byte-backed evidence pack.

This adapter is deliberately offline: it never opens URLs or makes network requests.
The supplied sidecar must carry the original capture timestamp and transport metadata.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

from scripts.metrics.source_capture import MAX_BYTES, _is_http_url, _valid_timestamp, validate_manifest

CAPTURE_ID = re.compile(r"^CAP-[A-Z0-9][A-Z0-9_-]{2,59}$")
METHODS = {"http_response_body", "browser_saved_response", "manual_export"}
META_REQUIRED = {
    "pilot_id", "capture_id", "source_id", "requested_url", "final_url",
    "captured_at", "http_status", "content_type", "capture_method",
    "tool_name", "tool_version", "redirect_chain", "claims",
}
CLAIM_REQUIRED = {"claim_id", "excerpt"}
OPTIONAL_CLAIM_FIELDS = {"occurrence_index"}


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_json_key")
        result[key] = value
    return result


def _read_json(path: Path) -> Any:
    if _has_symlink_component(path.parent) or not _regular_file(path):
        raise ValueError("metadata_must_be_regular_non_symlink_file")
    if path.stat().st_size > 1024 * 1024:
        raise ValueError("metadata_file_exceeds_1_mib")
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle, object_pairs_hook=_unique_object)


def _regular_file(path: Path) -> bool:
    try:
        return path.is_file() and not path.is_symlink()
    except OSError:
        return False


def _has_symlink_component(path: Path) -> bool:
    """Reject symlinks in every existing path component, not only the leaf."""
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        if current.is_symlink():
            return True
    return False


def _find_excerpt(raw: bytes, excerpt: str, occurrence_index: Any) -> tuple[int, int]:
    if not isinstance(excerpt, str) or not excerpt:
        raise ValueError("claim_excerpt_must_be_nonempty_text")
    needle = excerpt.encode("utf-8")
    starts: list[int] = []
    cursor = 0
    while True:
        found = raw.find(needle, cursor)
        if found < 0:
            break
        starts.append(found)
        cursor = found + 1
    if not starts:
        raise ValueError("claim_excerpt_not_found_in_capture")
    if occurrence_index is None:
        if len(starts) != 1:
            raise ValueError("claim_excerpt_ambiguous_requires_occurrence_index")
        selected = starts[0]
    else:
        if isinstance(occurrence_index, bool) or not isinstance(occurrence_index, int) or not 0 <= occurrence_index < len(starts):
            raise ValueError("invalid_claim_occurrence_index")
        selected = starts[occurrence_index]
    return selected, selected + len(needle)


def _validate_metadata(meta: Any) -> None:
    if not isinstance(meta, dict) or set(meta) != META_REQUIRED:
        raise ValueError("metadata_keys_mismatch")
    if not isinstance(meta["pilot_id"], str) or not meta["pilot_id"].strip() or len(meta["pilot_id"]) > 128:
        raise ValueError("invalid_pilot_id")
    if not isinstance(meta["capture_id"], str) or not CAPTURE_ID.fullmatch(meta["capture_id"]):
        raise ValueError("invalid_capture_id")
    if not isinstance(meta["source_id"], str) or not meta["source_id"].strip() or len(meta["source_id"]) > 128:
        raise ValueError("invalid_source_id")
    if not _is_http_url(meta["requested_url"]) or not _is_http_url(meta["final_url"]):
        raise ValueError("invalid_http_url")
    if not _valid_timestamp(meta["captured_at"]):
        raise ValueError("invalid_rfc3339_capture_timestamp")
    status = meta["http_status"]
    if isinstance(status, bool) or not isinstance(status, int) or not 200 <= status <= 299:
        raise ValueError("capture_requires_success_http_status")
    content_type = meta["content_type"]
    if not isinstance(content_type, str) or "/" not in content_type or len(content_type) > 256:
        raise ValueError("invalid_content_type")
    if not isinstance(meta["capture_method"], str) or meta["capture_method"] not in METHODS:
        raise ValueError("invalid_capture_method")
    for key in ("tool_name", "tool_version"):
        if not isinstance(meta[key], str) or not meta[key].strip() or len(meta[key]) > 128:
            raise ValueError("invalid_" + key)
    redirects = meta["redirect_chain"]
    if not isinstance(redirects, list) or len(redirects) > 20 or any(not _is_http_url(item) for item in redirects):
        raise ValueError("invalid_redirect_chain")
    if redirects:
        if redirects[0] != meta["requested_url"] or redirects[-1] != meta["final_url"]:
            raise ValueError("redirect_endpoints_mismatch")
    elif meta["requested_url"] != meta["final_url"]:
        raise ValueError("missing_redirect_chain")
    claims = meta["claims"]
    if not isinstance(claims, list) or not claims or len(claims) > 500:
        raise ValueError("invalid_claim_list")
    seen: set[str] = set()
    for claim in claims:
        if not isinstance(claim, dict) or set(claim) - (CLAIM_REQUIRED | OPTIONAL_CLAIM_FIELDS) or not CLAIM_REQUIRED <= set(claim):
            raise ValueError("claim_metadata_keys_mismatch")
        claim_id = claim["claim_id"]
        if not isinstance(claim_id, str) or not claim_id.strip() or len(claim_id) > 160 or claim_id in seen:
            raise ValueError("invalid_or_duplicate_claim_id")
        seen.add(claim_id)


def _ingest_capture_locked(source_path: Path, metadata_path: Path, artifact_root: Path, manifest_path: Path) -> dict[str, Any]:
    if (
        _has_symlink_component(source_path.parent)
        or _has_symlink_component(metadata_path.parent)
        or not _regular_file(source_path)
        or not _regular_file(metadata_path)
    ):
        raise ValueError("source_and_metadata_must_be_regular_non_symlink_files")
    if _has_symlink_component(manifest_path.parent):
        raise ValueError("manifest_parent_must_not_contain_symlinks")
    source_identity = source_path.resolve()
    metadata_identity = metadata_path.resolve()
    manifest_identity = manifest_path.resolve()
    if source_identity == metadata_identity or manifest_identity in {source_identity, metadata_identity}:
        raise ValueError("input_and_manifest_paths_must_be_distinct")
    try:
        source_size = source_path.stat().st_size
    except OSError as exc:
        raise ValueError("source_stat_failed") from exc
    if source_size < 1 or source_size > MAX_BYTES:
        raise ValueError("capture_size_out_of_range")
    raw = source_path.read_bytes()
    if len(raw) != source_size:
        raise ValueError("source_changed_during_ingest")
    if not raw or len(raw) > MAX_BYTES:
        raise ValueError("capture_size_out_of_range")
    meta = _read_json(metadata_path)
    _validate_metadata(meta)
    try:
        raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("capture_must_be_utf8_text_for_claim_byte_binding") from exc

    if _has_symlink_component(artifact_root):
        raise ValueError("artifact_root_must_be_a_real_directory")
    artifact_root.mkdir(parents=True, exist_ok=True)
    if _has_symlink_component(artifact_root) or not artifact_root.is_dir():
        raise ValueError("artifact_root_must_be_a_real_directory")
    relative_artifact = Path("captures") / (meta["capture_id"] + ".bin")
    destination = artifact_root / relative_artifact
    if destination.exists() or destination.is_symlink():
        raise ValueError("artifact_already_exists")
    if _has_symlink_component(destination.parent):
        raise ValueError("artifact_directory_must_not_be_symlinked")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if _has_symlink_component(destination.parent) or not destination.parent.is_dir():
        raise ValueError("artifact_directory_must_not_be_symlinked")

    claim_rows = []
    for claim in meta["claims"]:
        start, end = _find_excerpt(raw, claim["excerpt"], claim.get("occurrence_index"))
        excerpt_bytes = raw[start:end]
        claim_rows.append({
            "claim_id": claim["claim_id"],
            "start_byte": start,
            "end_byte": end,
            "excerpt_sha256": hashlib.sha256(excerpt_bytes).hexdigest(),
            "review_status": "pending",
            "reviewer_id": None,
            "reviewed_at": None,
        })

    capture = {
        "capture_id": meta["capture_id"],
        "source_id": meta["source_id"],
        "requested_url": meta["requested_url"],
        "final_url": meta["final_url"],
        "captured_at": meta["captured_at"],
        "http_status": meta["http_status"],
        "content_type": meta["content_type"],
        "artifact_path": relative_artifact.as_posix(),
        "byte_length": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "capture_method": meta["capture_method"],
        "tool_name": meta["tool_name"],
        "tool_version": meta["tool_version"],
        "redirect_chain": meta["redirect_chain"],
        "claims": claim_rows,
    }

    if manifest_path.exists() or manifest_path.is_symlink():
        if manifest_path.is_symlink() or not manifest_path.is_file():
            raise ValueError("manifest_must_be_regular_non_symlink_file")
        document = _read_json(manifest_path)
        if not isinstance(document, dict) or document.get("schema_version") != "1.1":
            raise ValueError("existing_manifest_schema_mismatch")
        if document.get("pilot_id") != meta["pilot_id"] or not isinstance(document.get("captures"), list):
            raise ValueError("existing_manifest_pilot_or_capture_mismatch")
    else:
        document = {"schema_version": "1.1", "pilot_id": meta["pilot_id"], "captures": []}

    document["captures"].append(capture)
    artifact_fd = None
    try:
        artifact_flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
        if hasattr(os, "O_NOFOLLOW"):
            artifact_flags |= os.O_NOFOLLOW
        artifact_fd = os.open(destination, artifact_flags, 0o600)
        with os.fdopen(artifact_fd, "wb") as artifact_handle:
            artifact_fd = None
            artifact_handle.write(raw)
            artifact_handle.flush()
            os.fsync(artifact_handle.fileno())
        issues = validate_manifest(document, artifact_root)
        if issues:
            raise ValueError("generated_manifest_failed_validation:" + ",".join(item["code"] for item in issues))
        if _has_symlink_component(manifest_path.parent):
            raise ValueError("manifest_parent_must_not_contain_symlinks")
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        if _has_symlink_component(manifest_path.parent):
            raise ValueError("manifest_parent_must_not_contain_symlinks")
        fd, temporary_name = tempfile.mkstemp(prefix=manifest_path.name + ".", suffix=".tmp", dir=manifest_path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(document, handle, ensure_ascii=False, indent=2)
                handle.write("\n")
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temporary_name, manifest_path)
        finally:
            if os.path.exists(temporary_name):
                os.unlink(temporary_name)
    except Exception:
        if artifact_fd is not None:
            os.close(artifact_fd)
        destination.unlink(missing_ok=True)
        raise

    return {
        "capture_id": meta["capture_id"],
        "artifact_path": relative_artifact.as_posix(),
        "byte_length": len(raw),
        "sha256": capture["sha256"],
        "claim_count": len(claim_rows),
        "review_status": "pending",
        "manifest_path": str(manifest_path),
    }


def ingest_capture(source_path: Path, metadata_path: Path, artifact_root: Path, manifest_path: Path) -> dict[str, Any]:
    """Serialize writers for a manifest; stale locks intentionally fail closed."""
    if _has_symlink_component(manifest_path.parent):
        raise ValueError("manifest_parent_must_not_contain_symlinks")
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    if _has_symlink_component(manifest_path.parent):
        raise ValueError("manifest_parent_must_not_contain_symlinks")
    lock_path = manifest_path.with_name(manifest_path.name + ".lock")
    flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        lock_fd = os.open(lock_path, flags, 0o600)
    except FileExistsError as exc:
        raise ValueError("manifest_locked_or_stale_lock_requires_operator_review") from exc
    try:
        os.write(lock_fd, (str(os.getpid()) + "\n").encode("ascii"))
        os.fsync(lock_fd)
        os.close(lock_fd)
        lock_fd = -1
        return _ingest_capture_locked(source_path, metadata_path, artifact_root, manifest_path)
    finally:
        if "lock_fd" in locals() and lock_fd >= 0:
            os.close(lock_fd)
        lock_path.unlink(missing_ok=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True, help="operator-saved raw response/export bytes")
    parser.add_argument("--metadata", type=Path, required=True, help="sidecar JSON with original capture metadata and claim excerpts")
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = ingest_capture(args.source, args.metadata, args.artifact_root, args.manifest)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, **result}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
