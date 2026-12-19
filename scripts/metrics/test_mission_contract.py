#!/usr/bin/env python3
"""Offline regression tests for Mission v1 schema and cross-record policy."""
import copy
import datetime as dt
import json
import os
import tempfile
import unittest

from scripts.metrics import mission_contract as M

AS_OF = dt.datetime(2026, 12, 19, 9, 45, tzinfo=dt.timezone.utc)
HASH_A = "a" * 64
HASH_B = "b" * 64


def evidence(*, verified=False, eid="EV-REF-001"):
    row = {
        "evidence_id": eid,
        "evidence_type": "company_website",
        "source_ref": "public-source:company-profile-001",
        "source_url": "https://example.com/about",
        "captured_at": "2026-12-19T08:30:00Z",
        "published_at": None,
        "title": "Company profile and charging business description",
        "observation": "The public company profile describes an EV charging network business.",
        "excerpt": "Public corporate profile, synthetic test fixture.",
        "sha256": HASH_A,
        "verification_status": "verified" if verified else "unverified",
        "classification": "public",
    }
    if verified:
        row["verified_by"] = "reviewer-1"
        row["verified_at"] = "2026-12-19T08:45:00Z"
    return row


def base_mission():
    return {
        "schema_version": "1.0",
        "mission_id": "MSN-20261219-CPO-001",
        "status": "draft",
        "created_at": "2026-12-19T08:00:00Z",
        "updated_at": "2026-12-19T08:50:00Z",
        "owner_id": "growth-operator-1",
        "objective": "Verify a potential CPO account and establish a documented next step.",
        "account": {
            "account_id": "ACC-CPO-001",
            "name": "Synthetic CPO Example",
            "domain": "example.com",
            "segment": "CPO",
            "markets": ["KE"],
            "verification_status": "unverified",
            "evidence_ids": ["EV-REF-001"],
        },
        "evidence": [evidence()],
        "growth_tasks": [
            {
                "task_id": "TSK-RESEARCH-001",
                "task_type": "research",
                "action_class": "internal_only",
                "channel": "internal",
                "status": "planned",
                "owner_id": "research-agent-1",
                "objective": "Check the account's operating footprint and project signals.",
                "evidence_ids": ["EV-REF-001"],
                "acceptance_criteria": "Record two independent public facts or mark the hypothesis unsupported.",
                "requires_approval": False,
                "policy_gate": "not_applicable",
                "approval_ids": [],
            }
        ],
        "approvals": [],
        "execution_receipts": [],
        "commercial_result": {
            "stage": "unknown",
            "source_system": "unknown",
            "source_record_id": "not-linked",
            "updated_at": "2026-12-19T08:50:00Z",
            "qualification": {key: None for key in M.QUALIFICATION_KEYS},
        },
    }


def approved_external_mission():
    doc = base_mission()
    doc["status"] = "completed"
    doc["account"]["verification_status"] = "verified"
    doc["evidence"] = [evidence(verified=True)]
    task = doc["growth_tasks"][0]
    task.update({
        "task_id": "TSK-EMAIL-SEND-001",
        "task_type": "email_send",
        "action_class": "external_action",
        "channel": "email",
        "status": "completed",
        "objective": "Send the exact user-approved partner introduction email.",
        "acceptance_criteria": "Provider reports the approved message as delivered to the approved destination.",
        "requires_approval": True,
        "policy_gate": "cleared",
        "approval_ids": ["APR-EMAIL-001"],
        "action_payload_sha256": HASH_A,
        "approval_scope": "Send one approved partner email to this reviewed account only.",
    })
    doc["approvals"] = [{
        "approval_id": "APR-EMAIL-001",
        "task_id": "TSK-EMAIL-SEND-001",
        "state": "approved",
        "requested_by": "agent-research-1",
        "requested_at": "2026-12-19T09:00:00Z",
        "decided_by": "human-owner-1",
        "decided_by_actor_type": "human",
        "decided_at": "2026-12-19T09:05:00Z",
        "expires_at": "2026-12-19T10:05:00Z",
        "scope": "Send one approved partner email to this reviewed account only.",
        "payload_sha256": HASH_A,
    }]
    doc["execution_receipts"] = [{
        "receipt_id": "RCT-EMAIL-001",
        "task_id": "TSK-EMAIL-SEND-001",
        "approval_id": "APR-EMAIL-001",
        "action": "email_send",
        "status": "delivered",
        "provider": "brevo",
        "actor_id": "outbound-gateway-1",
        "idempotency_key": "MSN-20261219-CPO-001:TSK-EMAIL-SEND-001:v1",
        "payload_sha256": HASH_A,
        "executed_at": "2026-12-19T09:10:00Z",
        "provider_event_id": "provider-event-123",
        "http_status": 201,
    }]
    return doc


class MissionContractTests(unittest.TestCase):
    def test_valid_draft_mission(self):
        self.assertEqual(M.validate_mission(base_mission(), as_of=AS_OF), [])


    def test_machine_actor_cannot_approve_external_action(self):
        doc = approved_external_mission()
        doc["approvals"][0]["decided_by_actor_type"] = "agent"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_decision_requires_human", codes)

    def test_requester_cannot_self_approve_external_action(self):
        doc = approved_external_mission()
        doc["approvals"][0]["decided_by"] = doc["approvals"][0]["requested_by"]
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("self_approval_forbidden", codes)

    def test_approval_scope_must_match_task_scope(self):
        doc = approved_external_mission()
        doc["approvals"][0]["scope"] = "Send anything to anyone at any time."
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_scope_mismatch", codes)

    def test_completed_action_requires_verified_evidence(self):
        doc = approved_external_mission()
        doc["evidence"] = [evidence(verified=False)]
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("execution_task_requires_verified_evidence", codes)

    def test_schema_is_versioned_and_strict(self):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        path = os.path.join(root, "ops", "schema", "mission.schema.json")
        with open(path, encoding="utf-8") as handle:
            schema = json.load(handle)
        self.assertEqual(schema["$id"], "urn:anaricharge:mission:1.0")
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(schema["properties"]["schema_version"]["const"], "1.0")

    def test_unknown_properties_fail_closed(self):
        doc = base_mission()
        doc["unreviewed_override"] = True
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("additional_property", codes)

    def test_ready_mission_requires_verified_evidence(self):
        doc = base_mission()
        doc["status"] = "ready"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("active_mission_requires_verified_evidence", codes)

    def test_verified_account_requires_verified_supporting_evidence(self):
        doc = base_mission()
        doc["account"]["verification_status"] = "verified"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("verified_account_requires_verified_evidence", codes)

    def test_unknown_evidence_reference_is_rejected(self):
        doc = base_mission()
        doc["account"]["evidence_ids"] = ["EV-MISSING-001"]
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("unknown_evidence_reference", codes)

    def test_external_action_requires_explicit_approval_and_payload_hash(self):
        doc = base_mission()
        task = doc["growth_tasks"][0]
        task.update({"task_type": "email_send", "action_class": "external_action", "channel": "email"})
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_policy_mismatch", codes)
        self.assertIn("external_action_requires_payload_hash", codes)

    def test_crm_writes_and_content_edits_cannot_be_mislabelled_as_internal(self):
        for task_type in ("crm_update", "content_refresh"):
            with self.subTest(task_type=task_type):
                doc = base_mission()
                doc["growth_tasks"][0].update({"task_type": task_type, "action_class": "internal_only"})
                codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
                self.assertIn("approval_policy_mismatch", codes)
                self.assertIn("external_action_requires_payload_hash", codes)

    def test_approved_external_execution_receipt_is_valid_when_bound_to_hash(self):
        doc = approved_external_mission()
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_approval_must_link_to_task_and_match_action_payload_hash(self):
        doc = approved_external_mission()
        doc["approvals"][0]["payload_sha256"] = HASH_B
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_payload_hash_mismatch", codes)

    def test_execution_receipt_must_match_approved_payload_hash(self):
        doc = approved_external_mission()
        doc["execution_receipts"][0]["payload_sha256"] = HASH_B
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("receipt_payload_hash_mismatch", codes)

    def test_execution_before_approval_is_rejected(self):
        doc = approved_external_mission()
        doc["execution_receipts"][0]["executed_at"] = "2026-12-19T09:02:00Z"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("execution_before_approval", codes)

    def test_expired_approval_cannot_authorize_execution(self):
        doc = approved_external_mission()
        doc["approvals"][0]["expires_at"] = "2026-12-19T09:09:00Z"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_expired_at_validation_time", codes)
        self.assertIn("execution_after_approval_expiry", codes)

    def test_pending_approval_cannot_have_execution_receipt(self):
        doc = approved_external_mission()
        approval = doc["approvals"][0]
        approval.update({"state": "pending", "decided_by": None, "decided_by_actor_type": None, "decided_at": None, "expires_at": None})
        task = doc["growth_tasks"][0]
        task["status"] = "pending_approval"
        doc["status"] = "pending_approval"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_not_approved", codes)


    def test_completed_external_task_requires_success_receipt(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("completed_external_task_requires_success_receipt", codes)

    def test_duplicate_idempotency_keys_are_rejected(self):
        doc = approved_external_mission()
        second = copy.deepcopy(doc["execution_receipts"][0])
        second["receipt_id"] = "RCT-EMAIL-002"
        doc["execution_receipts"].append(second)
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("duplicate_idempotency_key", codes)

    def test_saqo_requires_six_human_verified_qualification_flags(self):
        doc = base_mission()
        doc["commercial_result"].update({
            "stage": "saqo",
            "source_system": "lifecycle_ledger",
            "source_record_id": "submission-001",
            "verified_by": "sales-owner-1",
            "verified_at": "2026-12-19T09:00:00Z",
            "pipeline_value": {"amount": 80000, "currency": "USD", "valuation_status": "estimated"},
            "qualification": {"real_contact": True, "icp": True, "market": True, "need": True, "trigger": True, "accepted": False},
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("saqo_requires_all_six_true", codes)


    def test_unknown_saqo_pipeline_value_is_not_fabricated_as_zero(self):
        doc = base_mission()
        doc["commercial_result"].update({
            "stage": "saqo",
            "source_system": "lifecycle_ledger",
            "source_record_id": "submission-002",
            "verified_by": "sales-owner-1",
            "verified_at": "2026-12-19T09:00:00Z",
            "pipeline_value": {"amount": None, "currency": None, "valuation_status": "unknown"},
            "qualification": {key: True for key in M.QUALIFICATION_KEYS},
        })
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_quoted_and_won_require_confirmed_pipeline_value(self):
        doc = base_mission()
        doc["commercial_result"].update({
            "stage": "quoted",
            "source_system": "lifecycle_ledger",
            "source_record_id": "submission-003",
            "verified_by": "sales-owner-1",
            "verified_at": "2026-12-19T09:00:00Z",
            "pipeline_value": {"amount": 80000, "currency": "USD", "valuation_status": "estimated"},
            "qualification": {key: True for key in M.QUALIFICATION_KEYS},
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("quoted_or_won_requires_confirmed_value", codes)

    def test_early_lifecycle_stage_cannot_claim_pipeline_value(self):
        doc = base_mission()
        doc["commercial_result"].update({"stage": "sal", "pipeline_value": {"amount": 1000, "currency": "USD", "valuation_status": "estimated"}})
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("pipeline_value_before_saqo", codes)

    def test_lost_stage_may_preserve_only_a_previously_verified_pipeline_value(self):
        doc = base_mission()
        doc["commercial_result"].update({
            "stage": "lost", "source_system": "lifecycle_ledger", "source_record_id": "submission-lost-001",
            "verified_by": "sales-owner-1", "verified_at": "2026-12-19T09:00:00Z",
            "close_reason": "Budget was withdrawn after qualification.",
            "pipeline_value": {"amount": 80000, "currency": "USD", "valuation_status": "estimated"},
            "qualification": {key: True for key in M.QUALIFICATION_KEYS},
        })
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_lost_stage_cannot_claim_unverified_historical_pipeline(self):
        doc = base_mission()
        doc["commercial_result"].update({
            "stage": "lost", "close_reason": "Budget was withdrawn after qualification.",
            "pipeline_value": {"amount": 80000, "currency": "USD", "valuation_status": "estimated"},
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("saqo_requires_all_six_true", codes)

    def test_canonical_payload_hash_is_independent_of_object_key_order(self):
        a = {"recipient": "sales@example.com", "subject": "Project inquiry", "metadata": {"country": "KE", "count": 2}}
        b = {"metadata": {"count": 2, "country": "KE"}, "subject": "Project inquiry", "recipient": "sales@example.com"}
        self.assertEqual(M.canonical_payload_sha256(a), M.canonical_payload_sha256(b))
        self.assertNotEqual(M.canonical_payload_sha256(a), M.canonical_payload_sha256(dict(a, subject="Different")))
        with self.assertRaises(ValueError):
            M.canonical_payload_sha256({"not_json": float("nan")})

    def test_duplicate_json_keys_are_rejected_by_file_validation_and_payload_hashing(self):
        root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "duplicate.json")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('{"schema_version":"1.0","schema_version":"0.9"}')
            _, issues = M.validate_file(path, as_of=AS_OF)
            self.assertIn("unreadable_or_invalid_json", {issue["code"] for issue in issues})
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('{"a":1,"a":2}')
            with open(path, encoding="utf-8") as handle:
                with self.assertRaises(ValueError):
                    M.canonical_payload_sha256(M._load_json_strict(handle))
            with open(path, "w", encoding="utf-8") as handle:
                handle.write('{"a":NaN}')
            with open(path, encoding="utf-8") as handle:
                with self.assertRaises(ValueError):
                    M._load_json_strict(handle)

    def test_extremely_large_pipeline_number_is_rejected_without_exception(self):
        doc = base_mission()
        doc["commercial_result"].update({
            "stage": "saqo", "verified_by": "sales-owner-1",
            "verified_at": "2026-12-19T09:00:00Z",
            "pipeline_value": {"amount": 10 ** 10000, "currency": "USD", "valuation_status": "estimated"},
            "qualification": {key: True for key in M.QUALIFICATION_KEYS},
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("invalid_positive_amount", codes)

    def test_malformed_types_return_validation_issues_not_exceptions(self):
        doc = base_mission()
        doc["approvals"] = [{"approval_id": [], "task_id": {}, "state": "approved"}]
        doc["execution_receipts"] = [{"receipt_id": {}, "task_id": [], "approval_id": {}}]
        issues = M.validate_mission(doc, as_of=AS_OF)
        self.assertTrue(issues)

    def test_timestamps_require_timezone(self):
        doc = base_mission()
        doc["created_at"] = "2026-12-19T08:00:00"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("invalid_rfc3339_timestamp", codes)

    def test_future_execution_receipt_is_rejected(self):
        doc = approved_external_mission()
        doc["execution_receipts"][0]["executed_at"] = "2026-12-20T09:10:00Z"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("timestamp_in_future", codes)


    def test_future_tasks_do_not_need_preapproval_when_mission_is_executing(self):
        doc = approved_external_mission()
        future = copy.deepcopy(doc["growth_tasks"][0])
        future.update({"task_id": "TSK-CRM-UPDATE-002", "task_type": "crm_update", "action_class": "data_write", "channel": "crm", "status": "planned", "requires_approval": True, "policy_gate": "pending_review", "approval_ids": [], "action_payload_sha256": HASH_B, "approval_scope": "Update this one CRM record after separate review."})
        doc["growth_tasks"].append(future)
        # The first task has its own approval and receipt. The future CRM action
        # must not be pre-authorized merely because the Mission is executing.
        doc["status"] = "executing"
        doc["growth_tasks"][0]["status"] = "completed"
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_rejected_evidence_cannot_support_account_or_task(self):
        doc = base_mission()
        doc["evidence"][0]["verification_status"] = "rejected"
        doc["account"]["evidence_ids"] = ["EV-REF-001"]
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("rejected_evidence_reference", codes)

    def test_receipt_action_must_match_normalized_task_type(self):
        doc = approved_external_mission()
        doc["execution_receipts"][0]["action"] = "crm_update"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("receipt_action_task_type_mismatch", codes)

    def test_receipt_cannot_precede_task_execution_state(self):
        doc = approved_external_mission()
        doc["growth_tasks"][0]["status"] = "approved"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("receipt_requires_executing_or_terminal_task", codes)

    def test_revoked_approval_preserves_valid_pre_revocation_receipt(self):
        doc = approved_external_mission()
        approval = doc["approvals"][0]
        approval.update({"state": "revoked", "revoked_by": "human-owner-1", "revoked_by_actor_type": "human", "revoked_at": "2026-12-19T09:20:00Z", "revocation_reason": "Pause further executions for this account."})
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_revoked_approval_cannot_authorize_later_receipt(self):
        doc = approved_external_mission()
        approval = doc["approvals"][0]
        approval.update({"state": "revoked", "revoked_by": "human-owner-1", "revoked_by_actor_type": "human", "revoked_at": "2026-12-19T09:08:00Z", "revocation_reason": "Pause further executions for this account."})
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("execution_after_approval_revocation", codes)

    def test_qualified_result_requires_linked_source_record(self):
        doc = base_mission()
        doc["commercial_result"].update({"stage":"saqo", "source_system":"unknown", "source_record_id":"not-linked", "verified_by":"sales-owner-1", "verified_at":"2026-12-19T09:00:00Z", "pipeline_value":{"amount":None,"currency":None,"valuation_status":"unknown"}, "qualification":{key:True for key in M.QUALIFICATION_KEYS}})
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("qualified_result_requires_source_record", codes)


    def test_revoked_approval_cannot_leave_task_in_executing_state(self):
        doc = approved_external_mission()
        doc["growth_tasks"][0]["status"] = "executing"
        approval = doc["approvals"][0]
        approval.update({"state": "revoked", "revoked_by": "human-owner-1", "revoked_by_actor_type": "human", "revoked_at": "2026-12-19T09:20:00Z", "revocation_reason": "Pause further executions for this account."})
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("task_execution_requires_current_approval", codes)

    def test_rejected_approval_requires_a_human_decision_reason(self):
        doc = approved_external_mission()
        approval = doc["approvals"][0]
        approval.update({"state": "rejected", "decided_by": "human-owner-1", "decided_by_actor_type": "human", "decided_at": "2026-12-19T09:05:00Z", "expires_at": None, "decision_reason": None})
        doc["growth_tasks"][0]["status"] = "blocked"
        doc["execution_receipts"] = []
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("invalid_string", codes)


    def test_unhashable_state_enums_return_issues_not_exceptions(self):
        doc = base_mission()
        doc["status"] = []
        doc["growth_tasks"][0]["task_type"] = []
        doc["growth_tasks"][0]["action_class"] = {}
        doc["growth_tasks"][0]["status"] = []
        doc["commercial_result"]["stage"] = {}
        issues = M.validate_mission(doc, as_of=AS_OF)
        self.assertTrue(issues)

    def test_unhashable_qualified_source_record_id_returns_issue_not_exception(self):
        doc = base_mission()
        doc["commercial_result"].update({"stage":"saqo", "source_system":"human_verified", "source_record_id":[], "verified_by":"sales-owner-1", "verified_at":"2026-12-19T09:00:00Z", "pipeline_value":{"amount":None,"currency":None,"valuation_status":"unknown"}, "qualification":{key:True for key in M.QUALIFICATION_KEYS}})
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("qualified_result_requires_source_record", codes)


    def test_second_receipt_for_same_approval_required_task_is_rejected(self):
        doc = approved_external_mission()
        second = copy.deepcopy(doc["execution_receipts"][0])
        second["receipt_id"] = "RCT-EMAIL-002"
        second["idempotency_key"] = "MSN-20261219-CPO-001:TSK-EMAIL-SEND-001:retry-2"
        second["provider_event_id"] = "provider-event-456"
        doc["execution_receipts"].append(second)
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("multiple_receipts_for_approval_required_task", codes)

    def test_planned_external_task_can_be_cancelled_without_an_approval(self):
        doc = base_mission()
        doc["evidence"] = [evidence(verified=True)]
        task = doc["growth_tasks"][0]
        task.update({
            "task_type": "email_send", "action_class": "external_action", "channel": "email",
            "status": "cancelled", "requires_approval": True, "policy_gate": "pending_review",
            "action_payload_sha256": HASH_A,
            "approval_scope": "Send one approved partner email to this reviewed account only.",
            "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z",
            "cancellation_reason": "The planned outreach was withdrawn before approval.",
        })
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_pending_approval_must_be_withdrawn_before_task_cancellation(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        approval = doc["approvals"][0]
        approval.update({
            "state": "pending", "decided_by": None, "decided_by_actor_type": None,
            "decided_at": None, "expires_at": None,
        })
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Withdraw this pending action before any execution.",
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("pending_approval_task_state_mismatch", codes)

    def test_cancelled_task_cannot_receive_a_new_execution_receipt(self):
        doc = approved_external_mission()
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Stop this task before any further provider action.",
        })
        doc["approvals"][0].update({
            "state": "revoked", "revoked_by": "human-owner-1", "revoked_by_actor_type": "human",
            "revoked_at": "2026-12-19T09:19:00Z", "revocation_reason": "The task was cancelled after approval.",
        })
        doc["execution_receipts"][0]["executed_at"] = "2026-12-19T09:21:00Z"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("receipt_must_precede_task_cancellation", codes)
        self.assertIn("execution_after_approval_revocation", codes)

    def test_withdrawn_pending_approval_allows_audited_task_cancellation(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Withdraw this pending action before any execution.",
        })
        doc["approvals"][0].update({
            "state": "withdrawn", "decided_by": None, "decided_by_actor_type": None,
            "decided_at": None, "expires_at": None,
            "withdrawn_by": "human-owner-1", "withdrawn_by_actor_type": "human",
            "withdrawn_at": "2026-12-19T09:19:59Z",
            "withdrawal_reason": "The task was cancelled before the approval decision.",
        })
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_cancelled_task_requires_prior_approved_grant_to_be_revoked(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Stop this approved task before execution.",
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("cancelled_task_requires_revoked_or_expired_approval", codes)

    def test_rejected_approval_can_be_followed_by_task_cancellation(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Stop this task after the review rejection.",
        })
        doc["approvals"][0].update({
            "state": "rejected", "decided_by": "human-reviewer-2",
            "decided_by_actor_type": "human", "decided_at": "2026-12-19T09:05:00Z",
            "expires_at": None, "decision_reason": "The evidence is not sufficient for this action.",
        })
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_rejected_approval_cannot_be_self_decided(self):
        doc = approved_external_mission()
        approval = doc["approvals"][0]
        approval.update({
            "state": "rejected", "decided_by": approval["requested_by"],
            "decided_by_actor_type": "human", "decided_at": "2026-12-19T09:05:00Z",
            "expires_at": None, "decision_reason": "The requester rejected their own action.",
        })
        doc["growth_tasks"][0]["status"] = "blocked"
        doc["execution_receipts"] = []
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("self_approval_forbidden", codes)

    def test_cancelled_task_preserves_receipt_executed_before_cancellation(self):
        doc = approved_external_mission()
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Stop any future execution after this completed provider action.",
        })
        approval = doc["approvals"][0]
        approval.update({
            "state": "revoked", "revoked_by": "human-owner-1", "revoked_by_actor_type": "human",
            "revoked_at": "2026-12-19T09:19:00Z", "revocation_reason": "Revoke further execution rights after the recorded receipt.",
        })
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_cancelled_task_requires_human_cancellation_metadata(self):
        doc = base_mission()
        task = doc["growth_tasks"][0]
        task["status"] = "cancelled"
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("invalid_string", codes)
        self.assertIn("task_cancellation_requires_human", codes)

    def test_snapshot_cannot_prove_withdrawal_transition_without_append_only_history(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Stop this approved task.",
        })
        approval = doc["approvals"][0]
        approval.update({
            "state": "withdrawn", "decided_by": None, "decided_by_actor_type": None,
            "decided_at": None, "expires_at": None, "decision_reason": None,
            "revoked_by": None, "revoked_by_actor_type": None, "revoked_at": None, "revocation_reason": None,
            "withdrawn_by": "human-owner-1", "withdrawn_by_actor_type": "human",
            "withdrawn_at": "2026-12-19T09:19:00Z", "withdrawal_reason": "Attempted to withdraw a previously approved grant.",
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        # The snapshot validator cannot prove past transitions; this is an explicit limitation,
        # not evidence that the action is safe. Production must read append-only approval events.
        self.assertNotIn("cancelled_task_requires_revoked_or_expired_approval", codes)
        self.assertEqual(M.validate_mission(doc, as_of=AS_OF), [])

    def test_pending_approval_missing_record_issue_is_not_duplicated(self):
        doc = base_mission()
        doc["growth_tasks"][0]["task_type"] = "email_send"
        doc["growth_tasks"][0]["action_class"] = "external_action"
        doc["growth_tasks"][0]["channel"] = "email"
        doc["growth_tasks"][0]["requires_approval"] = True
        doc["growth_tasks"][0]["policy_gate"] = "pending_review"
        doc["growth_tasks"][0]["action_payload_sha256"] = HASH_A
        doc["growth_tasks"][0]["approval_scope"] = "Send one approved partner email to this reviewed account only."
        doc["growth_tasks"][0]["status"] = "pending_approval"
        codes = [issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)]
        self.assertEqual(codes.count("task_pending_requires_pending_approval_record"), 1)

    def test_withdrawal_at_cancellation_timestamp_is_not_before_cancellation(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Cancel after withdrawing the pending approval.",
        })
        doc["approvals"][0].update({
            "state": "withdrawn", "decided_by": None, "decided_by_actor_type": None,
            "decided_at": None, "expires_at": None,
            "withdrawn_by": "human-owner-1", "withdrawn_by_actor_type": "human",
            "withdrawn_at": "2026-12-19T09:20:00Z",
            "withdrawal_reason": "The approval request was withdrawn.",
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_withdrawal_must_precede_task_cancellation", codes)

    def test_revocation_at_cancellation_timestamp_is_not_before_cancellation(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Cancel after revoking the approval.",
        })
        doc["approvals"][0].update({
            "state": "revoked", "revoked_by": "human-owner-1", "revoked_by_actor_type": "human",
            "revoked_at": "2026-12-19T09:20:00Z", "revocation_reason": "The approved action was revoked.",
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_revocation_must_precede_task_cancellation", codes)

    def test_expiry_at_cancellation_timestamp_is_not_before_cancellation(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Cancel after expiry of the approval.",
        })
        doc["approvals"][0].update({
            "state": "expired", "expires_at": "2026-12-19T09:20:00Z",
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_expiry_must_precede_task_cancellation", codes)

    def test_rejection_at_cancellation_timestamp_is_not_before_cancellation(self):
        doc = approved_external_mission()
        doc["execution_receipts"] = []
        task = doc["growth_tasks"][0]
        task.update({
            "status": "cancelled", "cancelled_by": "human-owner-1", "cancelled_by_actor_type": "human",
            "cancelled_at": "2026-12-19T09:20:00Z", "cancellation_reason": "Cancel after the request was rejected.",
        })
        doc["approvals"][0].update({
            "state": "rejected", "decided_by": "human-reviewer-2", "decided_by_actor_type": "human",
            "decided_at": "2026-12-19T09:20:00Z", "expires_at": None,
            "decision_reason": "The proposed action was not approved.",
        })
        codes = {issue["code"] for issue in M.validate_mission(doc, as_of=AS_OF)}
        self.assertIn("approval_rejection_must_precede_task_cancellation", codes)


if __name__ == "__main__":
    unittest.main()
