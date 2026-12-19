#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mission v1 contract validator for AnariCharge Growth Ops.

Standard-library only. Structural rules are mirrored in ops/schema/mission.schema.json;
this module adds cross-record integrity and execution-policy checks that JSON Schema
cannot express. It is read-only: validation never mutates a mission or any system.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
from typing import Any

MISSION_STATUSES = {"draft", "ready", "pending_approval", "approved", "executing", "completed", "blocked", "cancelled", "failed"}
SEGMENTS = {"CPO", "EPC", "FLEET_OPERATOR", "REGIONAL_INTEGRATOR", "DISTRIBUTOR", "ENERGY_COMPANY", "PROJECT_OWNER", "OTHER"}
EVIDENCE_TYPES = {"tender_notice", "company_website", "press_release", "public_registry", "customer_provided", "first_party", "official_document", "other"}
EVIDENCE_STATUSES = {"unverified", "verified", "rejected"}
TASK_TYPES = {"research", "account_qualification", "opportunity_brief", "email_draft", "email_send", "form_submit", "social_publish", "content_refresh", "paid_campaign", "crm_update", "follow_up", "other"}
ACTION_CLASSES = {"internal_only", "draft_only", "external_action", "data_write"}
TASK_STATUSES = {"planned", "in_progress", "pending_approval", "approved", "executing", "completed", "blocked", "cancelled", "failed"}
CHANNELS = {"internal", "email", "web_form", "linkedin", "website", "crm", "paid_media", "other"}
POLICY_GATES = {"not_applicable", "pending_review", "cleared", "blocked"}
APPROVAL_STATES = {"pending", "approved", "rejected", "revoked", "expired", "withdrawn"}
RECEIPT_STATES = {"accepted", "delivered", "succeeded", "failed", "bounced", "rejected", "timed_out", "unknown"}
COMMERCIAL_STAGES = {"unknown", "new", "mql", "sal", "saqo", "quoted", "won", "lost", "disqualified"}
SOURCE_SYSTEMS = {"unknown", "d1", "lifecycle_ledger", "brevo_crm", "human_verified", "imported"}
QUALIFICATION_KEYS = ("real_contact", "icp", "market", "need", "trigger", "accepted")
EXTERNAL_TASK_TYPES = {"email_send", "form_submit", "social_publish", "paid_campaign", "crm_update", "content_refresh"}
HEX_64 = re.compile(r"^[a-f0-9]{64}$")
RFC3339_TIMESTAMP = re.compile(
    r"^[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?(?:[Zz]|[+-][0-9]{2}:[0-9]{2})$"
)
ID_PATTERNS = {
    "mission_id": re.compile(r"^MSN-[A-Z0-9][A-Z0-9_-]{3,59}$"),
    "account_id": re.compile(r"^ACC-[A-Z0-9][A-Z0-9_-]{2,59}$"),
    "evidence_id": re.compile(r"^EV-[A-Z0-9][A-Z0-9_-]{2,59}$"),
    "task_id": re.compile(r"^TSK-[A-Z0-9][A-Z0-9_-]{2,59}$"),
    "approval_id": re.compile(r"^APR-[A-Z0-9][A-Z0-9_-]{2,59}$"),
    "receipt_id": re.compile(r"^RCT-[A-Z0-9][A-Z0-9_-]{2,59}$"),
}


class MissionValidationError(ValueError):
    """Raised when mission validation fails; message contains codes, not record content."""


def _parse_time(value: Any) -> dt.datetime | None:
    # fromisoformat() is deliberately permissive (for example, it accepts a
    # space separator and compact dates). Keep the runtime contract aligned
    # with JSON Schema's RFC 3339 date-time format instead of accepting those
    # alternative ISO 8601 spellings.
    if not isinstance(value, str) or value != value.strip() or not RFC3339_TIMESTAMP.fullmatch(value):
        return None
    normalized = value[:-1] + "+00:00" if value[-1:] in {"Z", "z"} else value
    try:
        stamp = dt.datetime.fromisoformat(normalized)
    except (TypeError, ValueError, OverflowError):
        return None
    if stamp.tzinfo is None:
        return None  # v1 timestamps must carry an explicit timezone
    return stamp.astimezone(dt.timezone.utc)


def _is_sha256(value: Any) -> bool:
    return isinstance(value, str) and bool(HEX_64.fullmatch(value))



def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject duplicate JSON keys so approval hashes cannot depend on parser quirks."""
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate_json_key")
        out[key] = value
    return out


def _reject_non_json_constant(value: str) -> None:
    raise ValueError("non_json_numeric_constant")


def _load_json_strict(handle: Any) -> Any:
    return json.load(handle, object_pairs_hook=_unique_object, parse_constant=_reject_non_json_constant)


def _is_positive_finite_number(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(value) and value > 0
    except (OverflowError, TypeError, ValueError):
        return False


def canonical_payload_sha256(payload: Any) -> str:
    """Hash a JSON payload using deterministic UTF-8 canonicalization.

    Object keys are sorted, insignificant whitespace is removed, Unicode is
    preserved, and NaN/Infinity are rejected because they are not JSON values.
    The exact canonicalization is part of the v1 approval-binding contract.
    """
    canonical = json.dumps(
        payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_mission(mission: Any, *, as_of: dt.datetime | None = None) -> list[dict[str, str]]:
    """Return deterministic, non-PII validation issues. Empty list means valid."""
    issues: list[dict[str, str]] = []
    clock = as_of or dt.datetime.now(dt.timezone.utc)
    if not isinstance(clock, dt.datetime):
        clock = dt.datetime.now(dt.timezone.utc)
    if clock.tzinfo is None:
        clock = clock.replace(tzinfo=dt.timezone.utc)
    else:
        clock = clock.astimezone(dt.timezone.utc)

    def issue(path: str, code: str) -> None:
        issues.append({"path": path, "code": code})

    def obj(value: Any, path: str, required: set[str], allowed: set[str]) -> bool:
        if not isinstance(value, dict):
            issue(path, "must_be_object")
            return False
        for key in sorted(required - set(value)):
            issue(f"{path}.{key}", "required")
        for key in sorted(set(value) - allowed):
            issue(f"{path}.{key}", "additional_property")
        return True

    def string(value: Any, path: str, *, min_len: int = 1, max_len: int = 2048) -> bool:
        if not isinstance(value, str) or not (min_len <= len(value.strip()) <= max_len):
            issue(path, "invalid_string")
            return False
        return True

    def enum(value: Any, allowed: set[str], path: str) -> bool:
        if not isinstance(value, str) or value not in allowed:
            issue(path, "invalid_enum")
            return False
        return True

    def timestamp(value: Any, path: str) -> dt.datetime | None:
        parsed = _parse_time(value)
        if parsed is None:
            issue(path, "invalid_rfc3339_timestamp")
        return parsed

    def identifier(value: Any, kind: str, path: str) -> bool:
        pattern = ID_PATTERNS[kind]
        if not isinstance(value, str) or not pattern.fullmatch(value):
            issue(path, "invalid_identifier")
            return False
        return True

    def string_array(value: Any, path: str, *, min_items: int = 0, max_items: int = 100) -> list[str]:
        if not isinstance(value, list) or not (min_items <= len(value) <= max_items):
            issue(path, "invalid_array_length")
            return []
        out: list[str] = []
        for index, item in enumerate(value):
            if string(item, f"{path}[{index}]", max_len=256):
                out.append(item)
        if len(set(out)) != len(out):
            issue(path, "duplicate_items")
        return out

    if not obj(mission, "$", {"schema_version", "mission_id", "status", "created_at", "updated_at", "owner_id", "objective", "account", "evidence", "growth_tasks", "approvals", "execution_receipts", "commercial_result"}, {"schema_version", "mission_id", "status", "created_at", "updated_at", "owner_id", "objective", "account", "evidence", "growth_tasks", "approvals", "execution_receipts", "commercial_result"}):
        return issues

    if mission.get("schema_version") != "1.0":
        issue("$.schema_version", "unsupported_schema_version")
    identifier(mission.get("mission_id"), "mission_id", "$.mission_id")
    enum(mission.get("status"), MISSION_STATUSES, "$.status")
    created = timestamp(mission.get("created_at"), "$.created_at")
    updated = timestamp(mission.get("updated_at"), "$.updated_at")
    if created and updated and updated < created:
        issue("$.updated_at", "before_created_at")
    string(mission.get("owner_id"), "$.owner_id", max_len=128)
    string(mission.get("objective"), "$.objective", min_len=10, max_len=2000)

    account = mission.get("account")
    if obj(account, "$.account", {"account_id", "name", "segment", "markets", "verification_status", "evidence_ids"}, {"account_id", "name", "domain", "segment", "markets", "verification_status", "evidence_ids"}):
        identifier(account.get("account_id"), "account_id", "$.account.account_id")
        string(account.get("name"), "$.account.name", max_len=256)
        if account.get("domain") is not None:
            domain = account.get("domain")
            if not isinstance(domain, str) or domain != domain.lower() or not re.fullmatch(r"[a-z0-9.-]+", domain):
                issue("$.account.domain", "domain_must_be_normalized_host")
        enum(account.get("segment"), SEGMENTS, "$.account.segment")
        markets = string_array(account.get("markets"), "$.account.markets", min_items=1, max_items=50)
        if any(m != m.upper() or len(m) != 2 for m in markets):
            issue("$.account.markets", "markets_must_be_iso_alpha2")
        enum(account.get("verification_status"), {"unverified", "verified", "disputed"}, "$.account.verification_status")
        account_evidence_refs = string_array(account.get("evidence_ids"), "$.account.evidence_ids", min_items=1, max_items=100)
    else:
        account_evidence_refs = []

    evidence_ids: set[str] = set()
    verified_evidence_ids: set[str] = set()
    rejected_evidence_ids: set[str] = set()
    evidence_rows = mission.get("evidence")
    if not isinstance(evidence_rows, list) or not (1 <= len(evidence_rows) <= 500):
        issue("$.evidence", "invalid_array_length")
        evidence_rows = []
    for i, item in enumerate(evidence_rows):
        path = f"$.evidence[{i}]"
        if not obj(item, path, {"evidence_id", "evidence_type", "source_ref", "captured_at", "title", "observation", "sha256", "verification_status", "classification"}, {"evidence_id", "evidence_type", "source_ref", "source_url", "captured_at", "published_at", "title", "observation", "excerpt", "sha256", "verification_status", "verified_by", "verified_at", "classification"}):
            continue
        eid = item.get("evidence_id")
        identifier(eid, "evidence_id", path + ".evidence_id")
        if isinstance(eid, str):
            if eid in evidence_ids:
                issue(path + ".evidence_id", "duplicate_identifier")
            evidence_ids.add(eid)
        enum(item.get("evidence_type"), EVIDENCE_TYPES, path + ".evidence_type")
        string(item.get("source_ref"), path + ".source_ref", max_len=512)
        if item.get("source_url") is not None:
            url = item.get("source_url")
            if not isinstance(url, str) or not (url.startswith("https://") or url.startswith("http://")):
                issue(path + ".source_url", "invalid_http_url")
        captured = timestamp(item.get("captured_at"), path + ".captured_at")
        if captured and captured > clock + dt.timedelta(minutes=5):
            issue(path + ".captured_at", "timestamp_in_future")
        if item.get("published_at") is not None and _parse_time(item.get("published_at")) is None:
            issue(path + ".published_at", "invalid_rfc3339_timestamp")
        string(item.get("title"), path + ".title", max_len=500)
        string(item.get("observation"), path + ".observation", min_len=10, max_len=2000)
        if item.get("excerpt") is not None:
            string(item.get("excerpt"), path + ".excerpt", max_len=500)
        if not _is_sha256(item.get("sha256")):
            issue(path + ".sha256", "invalid_sha256")
        vstate = item.get("verification_status")
        enum(vstate, EVIDENCE_STATUSES, path + ".verification_status")
        enum(item.get("classification"), {"public", "customer_provided", "internal"}, path + ".classification")
        if vstate == "verified":
            string(item.get("verified_by"), path + ".verified_by", max_len=128)
            verified_at = timestamp(item.get("verified_at"), path + ".verified_at")
            if verified_at and verified_at > clock + dt.timedelta(minutes=5):
                issue(path + ".verified_at", "timestamp_in_future")
            if isinstance(eid, str):
                verified_evidence_ids.add(eid)
        elif vstate == "rejected":
            if isinstance(eid, str):
                rejected_evidence_ids.add(eid)
            if item.get("verified_by") is not None or item.get("verified_at") is not None:
                issue(path, "verification_metadata_without_verified_status")
        elif item.get("verified_by") is not None or item.get("verified_at") is not None:
            issue(path, "verification_metadata_without_verified_status")

    for eid in account_evidence_refs:
        if eid not in evidence_ids:
            issue("$.account.evidence_ids", "unknown_evidence_reference")
        elif eid in rejected_evidence_ids:
            issue("$.account.evidence_ids", "rejected_evidence_reference")
    if isinstance(account, dict) and account.get("verification_status") == "verified":
        if any(eid not in verified_evidence_ids for eid in account_evidence_refs):
            issue("$.account.evidence_ids", "verified_account_requires_verified_evidence")
    if isinstance(mission.get("status"), str) and mission.get("status") in {"ready", "pending_approval", "approved", "executing", "completed"} and isinstance(account, dict) and account.get("verification_status") != "verified":
        issue("$.account.verification_status", "active_mission_requires_verified_account")

    task_rows = mission.get("growth_tasks")
    if not isinstance(task_rows, list) or not (1 <= len(task_rows) <= 200):
        issue("$.growth_tasks", "invalid_array_length")
        task_rows = []
    tasks: dict[str, dict[str, Any]] = {}
    task_approval_refs: dict[str, list[str]] = {}
    for i, task in enumerate(task_rows):
        path = f"$.growth_tasks[{i}]"
        if not obj(task, path, {"task_id", "task_type", "action_class", "channel", "status", "owner_id", "objective", "evidence_ids", "acceptance_criteria", "requires_approval", "policy_gate", "approval_ids"}, {"task_id", "task_type", "action_class", "channel", "status", "owner_id", "objective", "evidence_ids", "acceptance_criteria", "requires_approval", "policy_gate", "approval_ids", "action_payload_sha256", "approval_scope", "cancelled_by", "cancelled_by_actor_type", "cancelled_at", "cancellation_reason"}):
            continue
        tid = task.get("task_id")
        identifier(tid, "task_id", path + ".task_id")
        if isinstance(tid, str):
            if tid in tasks:
                issue(path + ".task_id", "duplicate_identifier")
            tasks[tid] = task
        enum(task.get("task_type"), TASK_TYPES, path + ".task_type")
        action_class = task.get("action_class")
        enum(action_class, ACTION_CLASSES, path + ".action_class")
        enum(task.get("channel"), CHANNELS, path + ".channel")
        enum(task.get("status"), TASK_STATUSES, path + ".status")
        string(task.get("owner_id"), path + ".owner_id", max_len=128)
        string(task.get("objective"), path + ".objective", min_len=10, max_len=1000)
        refs = string_array(task.get("evidence_ids"), path + ".evidence_ids", min_items=1, max_items=100)
        for ref in refs:
            if ref not in evidence_ids:
                issue(path + ".evidence_ids", "unknown_evidence_reference")
            elif ref in rejected_evidence_ids:
                issue(path + ".evidence_ids", "rejected_evidence_reference")
        string(task.get("acceptance_criteria"), path + ".acceptance_criteria", min_len=10, max_len=1000)
        task_type = task.get("task_type")
        required_approval = (
            (isinstance(action_class, str) and action_class in {"external_action", "data_write"})
            or (isinstance(task_type, str) and task_type in EXTERNAL_TASK_TYPES)
        )
        if task.get("requires_approval") is not required_approval:
            issue(path + ".requires_approval", "approval_policy_mismatch")
        enum(task.get("policy_gate"), POLICY_GATES, path + ".policy_gate")
        approval_refs = string_array(task.get("approval_ids"), path + ".approval_ids", max_items=100)
        if isinstance(tid, str):
            task_approval_refs[tid] = approval_refs
        payload_hash = task.get("action_payload_sha256")
        if required_approval and not _is_sha256(payload_hash):
            issue(path + ".action_payload_sha256", "external_action_requires_payload_hash")
        if required_approval:
            string(task.get("approval_scope"), path + ".approval_scope", min_len=10, max_len=1000)
        if not required_approval and payload_hash is not None and not _is_sha256(payload_hash):
            issue(path + ".action_payload_sha256", "invalid_sha256")
        if required_approval and isinstance(task.get("status"), str) and task.get("status") in {"approved", "executing", "completed"} and task.get("policy_gate") != "cleared":
            issue(path + ".policy_gate", "execution_policy_gate_not_cleared")
        if task.get("status") == "cancelled":
            string(task.get("cancelled_by"), path + ".cancelled_by", max_len=128)
            if task.get("cancelled_by_actor_type") != "human":
                issue(path + ".cancelled_by_actor_type", "task_cancellation_requires_human")
            cancelled_at = timestamp(task.get("cancelled_at"), path + ".cancelled_at")
            if cancelled_at and cancelled_at > clock + dt.timedelta(minutes=5):
                issue(path + ".cancelled_at", "timestamp_in_future")
            string(task.get("cancellation_reason"), path + ".cancellation_reason", min_len=5, max_len=1000)
        elif any(task.get(k) is not None for k in ("cancelled_by", "cancelled_by_actor_type", "cancelled_at", "cancellation_reason")):
            issue(path, "cancellation_metadata_without_cancelled_state")

    approval_rows = mission.get("approvals")
    if not isinstance(approval_rows, list) or len(approval_rows) > 500:
        issue("$.approvals", "invalid_array_length")
        approval_rows = []
    approvals: dict[str, dict[str, Any]] = {}
    for i, approval in enumerate(approval_rows):
        path = f"$.approvals[{i}]"
        if not obj(approval, path, {"approval_id", "task_id", "state", "requested_by", "requested_at", "scope", "payload_sha256"}, {"approval_id", "task_id", "state", "requested_by", "requested_at", "decided_by", "decided_by_actor_type", "decided_at", "expires_at", "revoked_by", "revoked_by_actor_type", "revoked_at", "revocation_reason", "withdrawn_by", "withdrawn_by_actor_type", "withdrawn_at", "withdrawal_reason", "scope", "payload_sha256", "decision_reason"}):
            continue
        aid = approval.get("approval_id")
        identifier(aid, "approval_id", path + ".approval_id")
        if isinstance(aid, str):
            if aid in approvals:
                issue(path + ".approval_id", "duplicate_identifier")
            approvals[aid] = approval
        tid = approval.get("task_id")
        if not isinstance(tid, str) or tid not in tasks:
            issue(path + ".task_id", "unknown_task_reference")
        enum(approval.get("state"), APPROVAL_STATES, path + ".state")
        string(approval.get("requested_by"), path + ".requested_by", max_len=128)
        requested = timestamp(approval.get("requested_at"), path + ".requested_at")
        if requested and requested > clock + dt.timedelta(minutes=5):
            issue(path + ".requested_at", "timestamp_in_future")
        string(approval.get("scope"), path + ".scope", min_len=5, max_len=1000)
        if not _is_sha256(approval.get("payload_sha256")):
            issue(path + ".payload_sha256", "invalid_sha256")
        state = approval.get("state")
        if state == "pending":
            decision_fields = ("decided_by", "decided_by_actor_type", "decided_at", "expires_at")
            revocation_fields = ("revoked_by", "revoked_by_actor_type", "revoked_at", "revocation_reason")
            withdrawal_fields = ("withdrawn_by", "withdrawn_by_actor_type", "withdrawn_at", "withdrawal_reason")
            if any(approval.get(k) is not None for k in decision_fields + revocation_fields + withdrawal_fields):
                issue(path, "pending_approval_has_decision_metadata")
            if isinstance(tid, str) and tid in tasks and tasks[tid].get("status") != "pending_approval":
                issue(path + ".state", "pending_approval_task_state_mismatch")
        elif state == "withdrawn":
            decision_fields = ("decided_by", "decided_by_actor_type", "decided_at", "expires_at", "decision_reason")
            revocation_fields = ("revoked_by", "revoked_by_actor_type", "revoked_at", "revocation_reason")
            if any(approval.get(k) is not None for k in decision_fields + revocation_fields):
                issue(path, "withdrawn_approval_has_decision_metadata")
            string(approval.get("withdrawn_by"), path + ".withdrawn_by", max_len=128)
            if approval.get("withdrawn_by_actor_type") != "human":
                issue(path + ".withdrawn_by_actor_type", "withdrawal_requires_human")
            withdrawn_at = timestamp(approval.get("withdrawn_at"), path + ".withdrawn_at")
            if requested and withdrawn_at and withdrawn_at < requested:
                issue(path + ".withdrawn_at", "withdrawal_before_request")
            if withdrawn_at and withdrawn_at > clock + dt.timedelta(minutes=5):
                issue(path + ".withdrawn_at", "timestamp_in_future")
            string(approval.get("withdrawal_reason"), path + ".withdrawal_reason", min_len=5, max_len=1000)
            if isinstance(tid, str) and tid in tasks and tasks[tid].get("status") != "cancelled":
                issue(path + ".state", "withdrawn_approval_task_not_cancelled")
        else:
            string(approval.get("decided_by"), path + ".decided_by", max_len=128)
            if approval.get("decided_by_actor_type") != "human":
                issue(path + ".decided_by_actor_type", "approval_decision_requires_human")
            if isinstance(state, str) and state in {"approved", "rejected", "revoked", "expired"} and approval.get("decided_by") == approval.get("requested_by"):
                issue(path + ".decided_by", "self_approval_forbidden")
            decided = timestamp(approval.get("decided_at"), path + ".decided_at")
            if requested and decided and decided < requested:
                issue(path + ".decided_at", "decision_before_request")
            if decided and decided > clock + dt.timedelta(minutes=5):
                issue(path + ".decided_at", "timestamp_in_future")
            if isinstance(state, str) and state in {"approved", "revoked", "expired"}:
                expiry = timestamp(approval.get("expires_at"), path + ".expires_at")
                if decided and expiry and expiry <= decided:
                    issue(path + ".expires_at", "expiry_not_after_decision")
            elif approval.get("expires_at") is not None:
                issue(path + ".expires_at", "rejected_approval_must_not_have_expiry")
            if state == "rejected":
                string(approval.get("decision_reason"), path + ".decision_reason", min_len=5, max_len=1000)
            if state == "revoked":
                string(approval.get("revoked_by"), path + ".revoked_by", max_len=128)
                if approval.get("revoked_by_actor_type") != "human":
                    issue(path + ".revoked_by_actor_type", "revocation_requires_human")
                revoked_at = timestamp(approval.get("revoked_at"), path + ".revoked_at")
                string(approval.get("revocation_reason"), path + ".revocation_reason", min_len=5, max_len=1000)
                if decided and revoked_at and revoked_at < decided:
                    issue(path + ".revoked_at", "revocation_before_approval")
                if revoked_at and revoked_at > clock + dt.timedelta(minutes=5):
                    issue(path + ".revoked_at", "timestamp_in_future")
            elif any(approval.get(k) is not None for k in ("revoked_by", "revoked_by_actor_type", "revoked_at", "revocation_reason")):
                issue(path, "revocation_metadata_without_revoked_state")
            if any(approval.get(k) is not None for k in ("withdrawn_by", "withdrawn_by_actor_type", "withdrawn_at", "withdrawal_reason")):
                issue(path, "withdrawal_metadata_without_withdrawn_state")
            if state == "expired":
                expiry = _parse_time(approval.get("expires_at"))
                if expiry and expiry > clock:
                    issue(path + ".state", "expired_state_before_expiry")
        if isinstance(tid, str) and tid in tasks:
            task = tasks[tid]
            if approval.get("payload_sha256") != task.get("action_payload_sha256"):
                issue(path + ".payload_sha256", "approval_payload_hash_mismatch")
            if approval.get("scope") != task.get("approval_scope"):
                issue(path + ".scope", "approval_scope_mismatch")
            if task.get("requires_approval") is not True:
                issue(path + ".task_id", "approval_for_non_approval_task")
            if aid not in task_approval_refs.get(tid, []):
                issue(path + ".approval_id", "approval_not_linked_from_task")
            if task.get("status") == "cancelled":
                cancelled_at = _parse_time(task.get("cancelled_at"))
                if state == "approved":
                    issue(path + ".state", "cancelled_task_requires_revoked_or_expired_approval")
                elif state == "withdrawn":
                    withdrawn_at = _parse_time(approval.get("withdrawn_at"))
                    if cancelled_at is None or withdrawn_at is None or withdrawn_at > cancelled_at:
                        issue(path + ".withdrawn_at", "approval_withdrawal_must_precede_task_cancellation")
                elif state == "revoked":
                    revoked_at = _parse_time(approval.get("revoked_at"))
                    if cancelled_at is None or revoked_at is None or revoked_at > cancelled_at:
                        issue(path + ".revoked_at", "approval_revocation_must_precede_task_cancellation")
                elif state == "expired":
                    expires_at = _parse_time(approval.get("expires_at"))
                    if cancelled_at is None or expires_at is None or expires_at > cancelled_at:
                        issue(path + ".expires_at", "approval_expiry_must_precede_task_cancellation")
                elif state == "rejected":
                    if cancelled_at is None or decided is None or decided > cancelled_at:
                        issue(path + ".decided_at", "approval_rejection_must_precede_task_cancellation")

    for tid, task in tasks.items():
        for aid in task_approval_refs.get(tid, []):
            approval = approvals.get(aid)
            if approval is None:
                issue(f"$.growth_tasks[{tid}].approval_ids", "unknown_approval_reference")
            elif approval.get("task_id") != tid:
                issue(f"$.growth_tasks[{tid}].approval_ids", "approval_task_mismatch")
        if task.get("requires_approval") and isinstance(task.get("status"), str) and task.get("status") in {"approved", "executing"}:
            active_approval = any(
                a.get("task_id") == tid
                and a.get("state") == "approved"
                and (expires := _parse_time(a.get("expires_at"))) is not None
                and expires > clock
                for a in approvals.values()
            )
            if not active_approval:
                issue(f"$.growth_tasks[{tid}].status", "task_execution_requires_current_approval")
        if task.get("requires_approval") and task.get("status") == "pending_approval":
            if not any(a.get("task_id") == tid and a.get("state") == "pending" for a in approvals.values()):
                issue(f"$.growth_tasks[{tid}].status", "task_pending_requires_pending_approval_record")
        if task.get("requires_approval") and task.get("status") == "cancelled":
            active_approval = any(
                a.get("task_id") == tid
                and a.get("state") == "approved"
                and (expires := _parse_time(a.get("expires_at"))) is not None
                and expires > clock
                for a in approvals.values()
            )
            if active_approval:
                issue(f"$.growth_tasks[{tid}].status", "cancelled_task_has_active_approval")

    receipt_rows = mission.get("execution_receipts")
    if not isinstance(receipt_rows, list) or len(receipt_rows) > 1000:
        issue("$.execution_receipts", "invalid_array_length")
        receipt_rows = []
    approval_required_receipt_tasks: set[str] = set()
    for i, receipt in enumerate(receipt_rows):
        path = f"$.execution_receipts[{i}]"
        if not obj(receipt, path, {"receipt_id", "task_id", "approval_id", "action", "status", "provider", "actor_id", "idempotency_key", "payload_sha256", "executed_at"}, {"receipt_id", "task_id", "approval_id", "action", "status", "provider", "actor_id", "idempotency_key", "payload_sha256", "executed_at", "provider_event_id", "http_status", "response_sha256"}):
            continue
        identifier(receipt.get("receipt_id"), "receipt_id", path + ".receipt_id")
        tid = receipt.get("task_id")
        task = tasks.get(tid) if isinstance(tid, str) else None
        if task is None:
            issue(path + ".task_id", "unknown_task_reference")
            continue
        enum(receipt.get("status"), RECEIPT_STATES, path + ".status")
        string(receipt.get("action"), path + ".action", max_len=128)
        if receipt.get("action") != task.get("task_type"):
            issue(path + ".action", "receipt_action_task_type_mismatch")
        if task.get("requires_approval"):
            if tid in approval_required_receipt_tasks:
                issue(path + ".task_id", "multiple_receipts_for_approval_required_task")
            approval_required_receipt_tasks.add(tid)
        string(receipt.get("provider"), path + ".provider", max_len=128)
        string(receipt.get("actor_id"), path + ".actor_id", max_len=128)
        string(receipt.get("idempotency_key"), path + ".idempotency_key", max_len=256)
        if not _is_sha256(receipt.get("payload_sha256")):
            issue(path + ".payload_sha256", "invalid_sha256")
        executed = timestamp(receipt.get("executed_at"), path + ".executed_at")
        if executed and executed > clock + dt.timedelta(minutes=5):
            issue(path + ".executed_at", "timestamp_in_future")
        task_state = task.get("status")
        if task_state == "cancelled":
            cancelled_at = _parse_time(task.get("cancelled_at"))
            if executed is None or cancelled_at is None or executed >= cancelled_at:
                issue(path + ".executed_at", "receipt_must_precede_task_cancellation")
        elif not isinstance(task_state, str) or task_state not in {"executing", "completed", "failed"}:
            issue(path + ".task_id", "receipt_requires_executing_or_terminal_task")
        if receipt.get("http_status") is not None and (isinstance(receipt.get("http_status"), bool) or not isinstance(receipt.get("http_status"), int) or not 100 <= receipt.get("http_status") <= 599):
            issue(path + ".http_status", "invalid_http_status")
        if receipt.get("response_sha256") is not None and not _is_sha256(receipt.get("response_sha256")):
            issue(path + ".response_sha256", "invalid_sha256")
        if task.get("requires_approval"):
            aid = receipt.get("approval_id")
            approval = approvals.get(aid) if isinstance(aid, str) else None
            if approval is None:
                issue(path + ".approval_id", "missing_or_unknown_approval")
            else:
                if aid not in task_approval_refs.get(tid, []):
                    issue(path + ".approval_id", "approval_not_linked_from_task")
                if approval.get("task_id") != tid:
                    issue(path + ".approval_id", "approval_task_mismatch")
                if not isinstance(approval.get("state"), str) or approval.get("state") not in {"approved", "revoked", "expired"}:
                    issue(path + ".approval_id", "approval_not_approved")
                if receipt.get("payload_sha256") != task.get("action_payload_sha256") or receipt.get("payload_sha256") != approval.get("payload_sha256"):
                    issue(path + ".payload_sha256", "receipt_payload_hash_mismatch")
                if approval.get("scope") != task.get("approval_scope"):
                    issue(path + ".approval_id", "approval_scope_mismatch")
                decided = _parse_time(approval.get("decided_at"))
                expires = _parse_time(approval.get("expires_at"))
                if executed and decided and executed < decided:
                    issue(path + ".executed_at", "execution_before_approval")
                if executed and expires and executed >= expires:
                    issue(path + ".executed_at", "execution_after_approval_expiry")
                if approval.get("state") == "revoked":
                    revoked = _parse_time(approval.get("revoked_at"))
                    if revoked is None or (executed and executed >= revoked):
                        issue(path + ".executed_at", "execution_after_approval_revocation")
                if task.get("policy_gate") != "cleared":
                    issue(path, "execution_policy_gate_not_cleared")
        elif receipt.get("approval_id") is not None:
            issue(path + ".approval_id", "approval_reference_on_unrestricted_task")

    result = mission.get("commercial_result")
    if obj(result, "$.commercial_result", {"stage", "source_system", "source_record_id", "updated_at", "qualification"}, {"stage", "source_system", "source_record_id", "verified_by", "verified_at", "updated_at", "qualification", "pipeline_value", "close_reason"}):
        stage = result.get("stage")
        enum(stage, COMMERCIAL_STAGES, "$.commercial_result.stage")
        enum(result.get("source_system"), SOURCE_SYSTEMS, "$.commercial_result.source_system")
        string(result.get("source_record_id"), "$.commercial_result.source_record_id", max_len=256)
        updated_result = timestamp(result.get("updated_at"), "$.commercial_result.updated_at")
        if updated_result and updated_result > clock + dt.timedelta(minutes=5):
            issue("$.commercial_result.updated_at", "timestamp_in_future")
        qualification = result.get("qualification")
        if obj(qualification, "$.commercial_result.qualification", set(QUALIFICATION_KEYS), set(QUALIFICATION_KEYS)):
            for key in QUALIFICATION_KEYS:
                value = qualification.get(key)
                if value is not None and not isinstance(value, bool):
                    issue(f"$.commercial_result.qualification.{key}", "must_be_boolean_or_null")
        pipeline = result.get("pipeline_value")
        has_historical_pipeline = stage == "lost" and pipeline is not None
        if isinstance(stage, str) and (stage in {"saqo", "quoted", "won"} or has_historical_pipeline):
            source_record_id = result.get("source_record_id")
            if result.get("source_system") == "unknown" or not isinstance(source_record_id, str) or source_record_id in {"", "not-linked", "unknown"}:
                issue("$.commercial_result.source_record_id", "qualified_result_requires_source_record")
            if not all(isinstance(qualification, dict) and qualification.get(k) is True for k in QUALIFICATION_KEYS):
                issue("$.commercial_result.qualification", "saqo_requires_all_six_true")
            string(result.get("verified_by"), "$.commercial_result.verified_by", max_len=128)
            verified_result_at = timestamp(result.get("verified_at"), "$.commercial_result.verified_at")
            if verified_result_at and verified_result_at > clock + dt.timedelta(minutes=5):
                issue("$.commercial_result.verified_at", "timestamp_in_future")
            if obj(pipeline, "$.commercial_result.pipeline_value", {"amount", "currency", "valuation_status"}, {"amount", "currency", "valuation_status"}):
                amount = pipeline.get("amount")
                currency = pipeline.get("currency")
                valuation_status = pipeline.get("valuation_status")
                enum(valuation_status, {"unknown", "estimated", "confirmed"}, "$.commercial_result.pipeline_value.valuation_status")
                if valuation_status == "unknown":
                    if amount is not None or currency is not None:
                        issue("$.commercial_result.pipeline_value", "unknown_pipeline_value_must_be_null")
                else:
                    if not _is_positive_finite_number(amount):
                        issue("$.commercial_result.pipeline_value.amount", "invalid_positive_amount")
                    if not isinstance(currency, str) or not re.fullmatch(r"[A-Z]{3}", currency):
                        issue("$.commercial_result.pipeline_value.currency", "invalid_iso_currency")
                if isinstance(stage, str) and stage in {"quoted", "won"} and valuation_status != "confirmed":
                    issue("$.commercial_result.pipeline_value.valuation_status", "quoted_or_won_requires_confirmed_value")
        elif result.get("pipeline_value") is not None:
            issue("$.commercial_result.pipeline_value", "pipeline_value_before_saqo")
        if isinstance(stage, str) and stage in {"lost", "disqualified"}:
            string(result.get("close_reason"), "$.commercial_result.close_reason", min_len=5, max_len=1000)
        verified_historical_loss = stage == "lost" and result.get("pipeline_value") is not None
        if (result.get("verified_by") is None) != (result.get("verified_at") is None):
            issue("$.commercial_result", "verification_metadata_must_be_paired")
        if (result.get("verified_at") is not None or result.get("verified_by") is not None) and (not isinstance(stage, str) or stage not in {"saqo", "quoted", "won", "lost"}):
            issue("$.commercial_result.verified_at", "verification_without_qualified_or_closed_stage")

    # Completed external tasks need a success receipt, not just an approval record.
    for tid, task in tasks.items():
        if task.get("requires_approval") and task.get("status") == "completed":
            if not any(
                isinstance(r, dict)
                and r.get("task_id") == tid
                and isinstance(r.get("status"), str)
                and r.get("status") in {"accepted", "delivered", "succeeded"}
                for r in receipt_rows
            ):
                issue(f"$.growth_tasks[{tid}].status", "completed_external_task_requires_success_receipt")

    # An approval that has expired and has not already been consumed cannot authorize a future action.
    for aid, approval in approvals.items():
        if approval.get("state") == "approved":
            expires = _parse_time(approval.get("expires_at"))
            if expires and expires <= clock:
                valid_prior_receipt = any(
                    isinstance(r, dict)
                    and r.get("approval_id") == aid
                    and (stamp := _parse_time(r.get("executed_at"))) is not None
                    and stamp < expires
                    for r in receipt_rows
                )
                if not valid_prior_receipt:
                    issue(f"$.approvals[{aid}].state", "approval_expired_at_validation_time")

    # State transitions are guarded by real evidence, not by a high score or activity count.
    status = mission.get("status")
    if isinstance(status, str) and status in {"ready", "pending_approval", "approved", "executing", "completed"}:
        if not verified_evidence_ids:
            issue("$.evidence", "active_mission_requires_verified_evidence")
    if status == "pending_approval":
        if not any(a.get("state") == "pending" for a in approvals.values()):
            issue("$.approvals", "pending_approval_status_without_pending_record")
    # Mission status is a workflow summary, never an authorization grant.
    # Authorization is evaluated independently for each task and each receipt above.
    if status == "completed" and any(not isinstance(t.get("status"), str) or t.get("status") not in {"completed", "cancelled"} for t in tasks.values()):
        issue("$.growth_tasks", "completed_mission_has_open_tasks")

    # Recheck account and all task evidence references after the evidence index is complete.
    for tid, task in tasks.items():
        refs = task.get("evidence_ids", []) if isinstance(task.get("evidence_ids"), list) else []
        for ref in refs:
            if isinstance(ref, str) and ref not in evidence_ids:
                issue(f"$.growth_tasks[{tid}].evidence_ids", "unknown_evidence_reference")
            if isinstance(ref, str) and (task.get("requires_approval") or (isinstance(task.get("status"), str) and task.get("status") in {"approved", "executing", "completed"})) and ref not in verified_evidence_ids:
                issue(f"$.growth_tasks[{tid}].evidence_ids", "execution_task_requires_verified_evidence")

    # Duplicate execution receipts / idempotency keys are never accepted.
    receipts = receipt_rows
    receipt_ids = [r.get("receipt_id") for r in receipts if isinstance(r, dict) and isinstance(r.get("receipt_id"), str)]
    idempotency_keys = [r.get("idempotency_key") for r in receipts if isinstance(r, dict) and isinstance(r.get("idempotency_key"), str)]
    if len(receipt_ids) != len(set(receipt_ids)):
        issue("$.execution_receipts", "duplicate_receipt_id")
    if len(idempotency_keys) != len(set(idempotency_keys)):
        issue("$.execution_receipts", "duplicate_idempotency_key")

    # Do not silently accept future timestamps or time-reversed records.
    for field, stamp in (("created_at", created), ("updated_at", updated)):
        if stamp and stamp > clock + dt.timedelta(minutes=5):
            issue(f"$.{field}", "timestamp_in_future")

    return sorted(issues, key=lambda item: (item["path"], item["code"]))


def validate_file(path: str, *, as_of: dt.datetime | None = None) -> tuple[str | None, list[dict[str, str]]]:
    try:
        with open(path, encoding="utf-8") as handle:
            mission = _load_json_strict(handle)
    except (OSError, UnicodeError, ValueError, RecursionError):
        return None, [{"path": "$", "code": "unreadable_or_invalid_json"}]
    mission_id = mission.get("mission_id") if isinstance(mission, dict) and isinstance(mission.get("mission_id"), str) else None
    return mission_id, validate_mission(mission, as_of=as_of)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AnariCharge Mission v1 contract tools")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("validate", help="Validate one Mission JSON record")
    check.add_argument("path", help="Path to one mission JSON document")
    check.add_argument("--as-of", help="Deterministic RFC3339 validation time (primarily for tests)")
    hash_cmd = sub.add_parser("payload-sha256", help="Hash a JSON action payload using Mission v1 canonicalization")
    hash_cmd.add_argument("path", help="Path to the exact JSON payload being submitted for approval")
    args = parser.parse_args(argv)
    if args.command == "payload-sha256":
        try:
            with open(args.path, encoding="utf-8") as handle:
                payload = _load_json_strict(handle)
            digest = canonical_payload_sha256(payload)
        except (OSError, UnicodeError, TypeError, ValueError, RecursionError):
            print(json.dumps({"valid": False, "error": "unreadable_invalid_or_noncanonical_json_payload"}, ensure_ascii=False))
            return 2
        print(json.dumps({"algorithm": "sha256", "canonicalization": "mission-json-v1", "payload_sha256": digest}, ensure_ascii=False, indent=2))
        return 0
    as_of = _parse_time(args.as_of) if args.as_of else None
    if args.as_of and as_of is None:
        print(json.dumps({"valid": False, "issues": [{"path": "--as-of", "code": "invalid_rfc3339_timestamp"}]}, ensure_ascii=False))
        return 2
    mission_id, issues = validate_file(args.path, as_of=as_of)
    output = {"valid": not issues, "mission_id": mission_id, "issue_count": len(issues), "issues": issues}
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if not issues else 1


if __name__ == "__main__":
    raise SystemExit(main())
