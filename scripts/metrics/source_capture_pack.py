#!/usr/bin/env python3
"""Build and verify deterministic, self-contained source-capture evidence packs.

The pack format is a directory, not a compressed archive. It contains the exact
source manifest, its referenced artifacts, and a deterministic integrity index.
No timestamps or network-derived claims are added by this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any

from scripts.metrics.source_capture import validate_manifest
from scripts.metrics.source_capture_review import verify_ledger

INDEX_NAME = "PACK-MANIFEST.json"
MANIFEST_NAME = "manifest.json"
REVIEW_LEDGER_NAME = "reviews.jsonl"
MAX_INDEX_BYTES = 4 * 1024 * 1024
MAX_MANIFEST_BYTES = 16 * 1024 * 1024
MAX_PACK_TOTAL_BYTES = 1024 * 1024 * 1024


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate_pack_index_key")
        result[key] = value
    return result


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _has_symlink_component(path: Path) -> bool:
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current = current / part
        if current.is_symlink():
            return True
    return False


def _regular_file(path: Path) -> bool:
    try:
        return path.is_file() and not path.is_symlink()
    except OSError:
        return False


def _safe_relative(value: Any) -> str:
    if not isinstance(value, str) or not value or len(value) > 512 or chr(92) in value or chr(0) in value:
        raise ValueError("unsafe_pack_path")
    path = PurePosixPath(value)
    if path.is_absolute() or any(part in {"", ".", ".."} for part in path.parts):
        raise ValueError("unsafe_pack_path")
    if path.as_posix() != value:
        raise ValueError("noncanonical_pack_path")
    return value


def _read_manifest(manifest_path: Path) -> tuple[bytes, dict[str, Any]]:
    if _has_symlink_component(manifest_path.parent) or not _regular_file(manifest_path):
        raise ValueError("manifest_must_be_regular_non_symlink_file")
    if manifest_path.stat().st_size > MAX_MANIFEST_BYTES:
        raise ValueError("source_manifest_exceeds_16_mib")
    raw = manifest_path.read_bytes()
    if len(raw) > MAX_MANIFEST_BYTES:
        raise ValueError("source_manifest_exceeds_16_mib")
    document = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(document, dict):
        raise ValueError("manifest_must_be_object")
    return raw, document


def _entries_for(manifest_bytes: bytes, document: dict[str, Any], artifact_root: Path) -> list[dict[str, Any]]:
    issues = validate_manifest(document, artifact_root)
    if issues:
        raise ValueError("source_manifest_invalid:" + ",".join(item["code"] for item in issues))
    entries = [{"path": MANIFEST_NAME, "byte_length": len(manifest_bytes), "sha256": _sha256(manifest_bytes)}]
    seen = {MANIFEST_NAME}
    for capture in document["captures"]:
        rel = _safe_relative(capture["artifact_path"])
        if rel in seen:
            raise ValueError("duplicate_pack_path")
        seen.add(rel)
        artifact = artifact_root / Path(*PurePosixPath(rel).parts)
        if _has_symlink_component(artifact.parent) or not _regular_file(artifact):
            raise ValueError("artifact_must_be_regular_non_symlink_file")
        raw = artifact.read_bytes()
        entries.append({"path": rel, "byte_length": len(raw), "sha256": _sha256(raw)})
    total = sum(row["byte_length"] for row in entries)
    if total > MAX_PACK_TOTAL_BYTES:
        raise ValueError("evidence_pack_exceeds_1_gib")
    return sorted(entries, key=lambda row: row["path"])


def _index_bytes(entries: list[dict[str, Any]]) -> bytes:
    index = {
        "format_version": "1.0",
        "manifest_path": MANIFEST_NAME,
        "entries": entries,
    }
    return (json.dumps(index, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n").encode("utf-8")


def build_pack(manifest_path: Path, artifact_root: Path, output_path: Path, review_ledger_path: Path | None = None) -> dict[str, Any]:
    if output_path.exists() or output_path.is_symlink():
        raise ValueError("pack_output_already_exists")
    output_parent = output_path.parent
    if _has_symlink_component(output_parent):
        raise ValueError("pack_output_parent_must_not_contain_symlinks")
    output_parent.mkdir(parents=True, exist_ok=True)
    if _has_symlink_component(output_parent) or not output_parent.is_dir():
        raise ValueError("pack_output_parent_must_be_real_directory")
    if _has_symlink_component(artifact_root) or not artifact_root.is_dir():
        raise ValueError("artifact_root_must_be_real_directory")

    manifest_bytes, document = _read_manifest(manifest_path)
    entries = _entries_for(manifest_bytes, document, artifact_root)
    review_ledger_bytes: bytes | None = None
    if review_ledger_path is not None:
        if _has_symlink_component(review_ledger_path.parent) or not _regular_file(review_ledger_path):
            raise ValueError("review_ledger_must_be_regular_non_symlink_file")
        review_result = verify_ledger(manifest_path, artifact_root, review_ledger_path)
        if review_result["event_count"] < 1:
            raise ValueError("review_ledger_must_contain_at_least_one_verified_event")
        review_ledger_bytes = review_ledger_path.read_bytes()
        entries.append({
            "path": REVIEW_LEDGER_NAME,
            "byte_length": len(review_ledger_bytes),
            "sha256": _sha256(review_ledger_bytes),
        })
        entries.sort(key=lambda row: row["path"])
    lock_path = output_path.with_name(output_path.name + ".lock")
    lock_flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY
    if hasattr(os, "O_NOFOLLOW"):
        lock_flags |= os.O_NOFOLLOW
    try:
        lock_fd = os.open(lock_path, lock_flags, 0o600)
    except FileExistsError as exc:
        raise ValueError("pack_output_locked_or_stale_lock_requires_operator_review") from exc

    staging: Path | None = None
    try:
        os.write(lock_fd, (str(os.getpid()) + "\n").encode("ascii"))
        os.fsync(lock_fd)
        os.close(lock_fd)
        lock_fd = -1
        staging = Path(tempfile.mkdtemp(prefix=output_path.name + ".", suffix=".tmp", dir=output_parent))
        (staging / MANIFEST_NAME).write_bytes(manifest_bytes)
        if review_ledger_bytes is not None:
            (staging / REVIEW_LEDGER_NAME).write_bytes(review_ledger_bytes)
        for entry in entries:
            if entry["path"] in {MANIFEST_NAME, REVIEW_LEDGER_NAME}:
                continue
            rel = PurePosixPath(entry["path"])
            destination = staging.joinpath(*rel.parts)
            destination.parent.mkdir(parents=True, exist_ok=True)
            source = artifact_root.joinpath(*rel.parts)
            if _has_symlink_component(source.parent):
                raise ValueError("artifact_must_be_regular_non_symlink_file")
            shutil.copyfile(source, destination, follow_symlinks=False)
        (staging / INDEX_NAME).write_bytes(_index_bytes(entries))
        verify_pack(staging)
        if output_path.exists() or output_path.is_symlink():
            raise ValueError("pack_output_already_exists")
        os.rename(staging, output_path)
        staging = None
    finally:
        if "lock_fd" in locals() and lock_fd >= 0:
            os.close(lock_fd)
        if staging is not None:
            shutil.rmtree(staging, ignore_errors=True)
        lock_path.unlink(missing_ok=True)

    return {
        "ok": True,
        "pack_path": str(output_path),
        "entry_count": len(entries),
        "manifest_sha256": _sha256(manifest_bytes),
        "index_sha256": _sha256((output_path / INDEX_NAME).read_bytes()),
    }


def verify_pack(pack_path: Path) -> dict[str, Any]:
    if _has_symlink_component(pack_path) or not pack_path.is_dir():
        raise ValueError("pack_root_must_be_real_directory")
    index_path = pack_path / INDEX_NAME
    if not _regular_file(index_path) or index_path.stat().st_size > MAX_INDEX_BYTES:
        raise ValueError("pack_index_missing_or_too_large")
    index_bytes = index_path.read_bytes()
    index = json.loads(index_bytes.decode("utf-8"), object_pairs_hook=_unique_object)
    if not isinstance(index, dict) or set(index) != {"format_version", "manifest_path", "entries"}:
        raise ValueError("pack_index_shape_invalid")
    if index["format_version"] != "1.0" or index["manifest_path"] != MANIFEST_NAME:
        raise ValueError("pack_format_version_or_manifest_path_invalid")
    entries = index["entries"]
    if not isinstance(entries, list) or not entries or len(entries) > 10001:
        raise ValueError("pack_entries_invalid")
    if (pack_path / MANIFEST_NAME).stat().st_size > MAX_MANIFEST_BYTES:
        raise ValueError("packed_manifest_exceeds_16_mib")
    total_bytes = 0
    expected: set[str] = {INDEX_NAME}
    seen: set[str] = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"path", "byte_length", "sha256"}:
            raise ValueError("pack_entry_shape_invalid")
        rel = _safe_relative(entry["path"])
        if rel in seen:
            raise ValueError("duplicate_pack_path")
        seen.add(rel)
        expected.add(rel)
        length, digest = entry["byte_length"], entry["sha256"]
        if isinstance(length, bool) or not isinstance(length, int) or length < 0:
            raise ValueError("pack_entry_length_invalid")
        if not isinstance(digest, str) or len(digest) != 64 or any(ch not in "0123456789abcdef" for ch in digest):
            raise ValueError("pack_entry_sha256_invalid")
        file_path = pack_path.joinpath(*PurePosixPath(rel).parts)
        # Reject linked parent directories before opening the entry; the later
        # inventory walk is too late to prevent reading through a symlink.
        if _has_symlink_component(file_path.parent) or not _regular_file(file_path):
            raise ValueError("pack_entry_missing_or_not_regular")
        raw = file_path.read_bytes()
        total_bytes += len(raw)
        if total_bytes > MAX_PACK_TOTAL_BYTES:
            raise ValueError("evidence_pack_exceeds_1_gib")
        if len(raw) != length or _sha256(raw) != digest:
            raise ValueError("pack_entry_integrity_mismatch")

    if MANIFEST_NAME not in seen:
        raise ValueError("pack_manifest_entry_missing")
    actual: set[str] = set()
    for root, dirs, files in os.walk(pack_path, followlinks=False):
        root_path = Path(root)
        for dirname in list(dirs):
            child = root_path / dirname
            if child.is_symlink():
                raise ValueError("pack_contains_symlink")
        for filename in files:
            child = root_path / filename
            if child.is_symlink():
                raise ValueError("pack_contains_symlink")
            if not child.is_file():
                raise ValueError("pack_contains_nonregular_file")
            actual.add(child.relative_to(pack_path).as_posix())
    if actual != expected:
        raise ValueError("pack_file_inventory_mismatch")

    manifest_bytes = (pack_path / MANIFEST_NAME).read_bytes()
    document = json.loads(manifest_bytes.decode("utf-8"), object_pairs_hook=_unique_object)
    artifact_root = pack_path
    issues = validate_manifest(document, artifact_root)
    if issues:
        raise ValueError("packed_source_manifest_invalid:" + ",".join(item["code"] for item in issues))
    expected_capture_paths = {capture["artifact_path"] for capture in document["captures"]}
    if expected_capture_paths != (seen - {MANIFEST_NAME, REVIEW_LEDGER_NAME}):
        raise ValueError("pack_artifacts_do_not_match_manifest")
    if REVIEW_LEDGER_NAME in seen:
        review_result = verify_ledger(
            pack_path / MANIFEST_NAME,
            pack_path,
            pack_path / REVIEW_LEDGER_NAME,
        )
        if review_result["event_count"] < 1:
            raise ValueError("packed_review_ledger_must_contain_at_least_one_event")
    return {
        "ok": True,
        "entry_count": len(entries),
        "manifest_sha256": _sha256(manifest_bytes),
        "index_sha256": _sha256(index_bytes),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    build = sub.add_parser("build")
    build.add_argument("--manifest", type=Path, required=True)
    build.add_argument("--artifact-root", type=Path, required=True)
    build.add_argument("--output", type=Path, required=True)
    build.add_argument("--review-ledger", type=Path, help="optional hash-chained human review ledger to bind into the pack")
    verify = sub.add_parser("verify")
    verify.add_argument("--pack", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = build_pack(args.manifest, args.artifact_root, args.output, args.review_ledger) if args.command == "build" else verify_pack(args.pack)
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
