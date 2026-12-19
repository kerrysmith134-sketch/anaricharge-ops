#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline integrity tests for the inquiry lifecycle JSONL ledger.

Run: python scripts/metrics/test_lead_lifecycle.py
No D1 or Brevo API calls are made.
"""
import io
import json
import multiprocessing
import os
import tempfile
import time
import unittest
from argparse import Namespace
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

try:
    import lead_lifecycle as L
except ModuleNotFoundError:
    from scripts.metrics import lead_lifecycle as L


def record(status="new", submission_id="sid-1", **extra):
    rec = {
        "submission_id": submission_id,
        "status": status,
        "qualification": {},
        "pipeline_value": 0,
        "events": [],
        "created_at": "2026-12-14T00:00:00+00:00",
    }
    rec.update(extra)
    return rec


def add_record_in_process(ledger_path, submission_id):
    L.LEDGER = ledger_path
    with L.edit_ledger() as (recs, commit):
        time.sleep(0.03)  # widen the race window for competing writers
        recs[submission_id] = record(submission_id=submission_id)
        commit()


class LifecycleLedgerIntegrityTests(unittest.TestCase):
    def test_snapshot_json_comparison_preserves_json_types(self):
        self.assertFalse(L._snapshot_values_equal("true", "1"))
        self.assertFalse(
            L._snapshot_values_equal('{"nested":[true]}', '{"nested":[1]}')
        )
        self.assertTrue(
            L._snapshot_values_equal(
                '{"b":2, "a":1}', '{"a":1,"b":2}'
            )
        )
        self.assertFalse(L._snapshot_values_equal('["a","b"]', '["b","a"]'))
        self.assertTrue(L._snapshot_values_equal("not-json", "not-json"))
        self.assertFalse(L._snapshot_values_equal("not-json", "other"))


    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ledger_path = os.path.join(self.tmp.name, "lifecycle.jsonl")
        self.patch_ledger = patch.object(L, "LEDGER", self.ledger_path)
        self.patch_ledger.start()

    def tearDown(self):
        self.patch_ledger.stop()
        self.tmp.cleanup()

    def put(self, rec):
        L.save({rec["submission_id"]: rec})

    def test_load_refuses_malformed_line_without_rewriting_file(self):
        original = (
            json.dumps(record(), ensure_ascii=False) + "\n"
            + "{not valid json\n"
        )
        with open(self.ledger_path, "w", encoding="utf-8") as f:
            f.write(original)
        with self.assertRaisesRegex(ValueError, "line 2"):
            L.load()
        with open(self.ledger_path, encoding="utf-8") as f:
            self.assertEqual(f.read(), original)

    def test_load_rejects_duplicate_submission_ids(self):
        payload = json.dumps(record(), ensure_ascii=False)
        with open(self.ledger_path, "w", encoding="utf-8") as f:
            f.write(payload + "\n" + payload + "\n")
        with self.assertRaisesRegex(ValueError, "duplicate submission_id"):
            L.load()

    def test_load_rejects_missing_submission_id(self):
        with open(self.ledger_path, "w", encoding="utf-8") as f:
            f.write(json.dumps({"status": "new"}) + "\n")
        with self.assertRaisesRegex(ValueError, "submission_id"):
            L.load()

    def test_atomic_save_round_trips_records(self):
        expected = record()
        L.save({expected["submission_id"]: expected})
        self.assertEqual(L.load(), {expected["submission_id"]: expected})
        self.assertEqual(
            [name for name in os.listdir(self.tmp.name) if name.endswith(".tmp")],
            [],
        )

    def test_edit_ledger_commits_under_lock(self):
        with L.edit_ledger() as (recs, commit):
            recs["sid-1"] = record()
            commit()
        self.assertEqual(L.load()["sid-1"]["status"], "new")
        self.assertTrue(os.path.exists(self.ledger_path + ".lock"))

    def test_atomic_save_fsyncs_file_and_parent_directory(self):
        real_fsync = os.fsync
        with patch.object(L.os, "fsync", wraps=real_fsync) as fsync:
            L.save({"sid-1": record()})
        self.assertEqual(fsync.call_count, 2)

    def test_concurrent_process_writers_do_not_lose_ledger_records(self):
        ids = [f"sid-concurrent-{i}" for i in range(4)]
        ctx = multiprocessing.get_context("spawn")
        processes = [
            ctx.Process(target=add_record_in_process, args=(self.ledger_path, sid))
            for sid in ids
        ]
        for process in processes:
            process.start()
        for process in processes:
            process.join(timeout=15)
        for process in processes:
            if process.is_alive():
                process.terminate()
                process.join()
                self.fail("concurrent lifecycle writer timed out waiting for ledger lock")
            self.assertEqual(process.exitcode, 0)
        saved = L.load()
        self.assertTrue(set(ids).issubset(saved))

    def test_qualification_change_writes_before_after_audit_event(self):
        self.put(record())
        args = Namespace(
            submission_id="sid-1", real_contact=True, icp=False, market=None,
            need=None, trigger=None, accepted=None, by="operator-1", note="checked website",
        )
        self.assertEqual(L.cmd_qualify(args), 0)
        saved = L.load()["sid-1"]
        event = saved["events"][-1]
        self.assertEqual(event["reason"], "qualification_update")
        self.assertEqual(event["by"], "operator-1")
        self.assertEqual(event["note"], "checked website")
        self.assertEqual(event["qualification_before"], {"real_contact": False})
        self.assertEqual(event["qualification_after"], {"real_contact": True})
        self.assertEqual(event["changed"], ["real_contact"])

    def test_qualification_noop_does_not_add_a_fake_event(self):
        self.put(record(qualification={"real_contact": True}, events=[]))
        args = Namespace(
            submission_id="sid-1", real_contact=True, icp=None, market=None,
            need=None, trigger=None, accepted=None, by="operator-1", note="",
        )
        self.assertEqual(L.cmd_qualify(args), 0)
        self.assertEqual(L.load()["sid-1"]["events"], [])

    def test_closed_lead_cannot_be_requalified(self):
        self.put(record(status="lost"))
        args = Namespace(
            submission_id="sid-1", real_contact=True, icp=None, market=None,
            need=None, trigger=None, accepted=None, by="operator-1", note="",
        )
        self.assertEqual(L.cmd_qualify(args), 1)
        self.assertEqual(L.load()["sid-1"]["events"], [])

    def test_pipeline_value_is_rejected_before_saqo(self):
        self.put(record(status="mql"))
        args = Namespace(
            submission_id="sid-1", status="sal", value=120000, reason="",
            by="operator-1", note="", owner="",
        )
        self.assertEqual(L.cmd_set(args), 1)
        saved = L.load()["sid-1"]
        self.assertEqual(saved["pipeline_value"], 0)
        self.assertEqual(saved["status"], "mql")
        self.assertEqual(saved["events"], [])

    def test_saqo_pipeline_value_is_recorded_in_status_event(self):
        self.put(record(status="sal", qualification={k: True for k in L.QUAL_KEYS}))
        args = Namespace(
            submission_id="sid-1", status="saqo", value=240000, reason="accepted",
            by="operator-1", note="budget confirmed", owner="sales-owner",
        )
        self.assertEqual(L.cmd_set(args), 0)
        saved = L.load()["sid-1"]
        self.assertEqual(saved["pipeline_value"], 240000)
        self.assertEqual(saved["status"], "saqo")
        event = saved["events"][-1]
        self.assertEqual(event["pipeline_before"], 0)
        self.assertEqual(event["pipeline_after"], 240000)
        self.assertEqual(event["by"], "operator-1")

    def test_negative_pipeline_value_is_rejected(self):
        self.put(record(status="saqo"))
        args = Namespace(
            submission_id="sid-1", value=-1, by="operator-1", note="",
        )
        self.assertEqual(L.cmd_revalue(args), 1)
        self.assertEqual(L.load()["sid-1"]["pipeline_value"], 0)

    def test_unknown_source_status_fails_closed_but_known_worker_statuses_do_not(self):
        known = [
            "stored", "pending_brevo", "sent", "dead", "suppressed",
            "email_fallback",
        ]
        rows = [
            {
                "submission_id": f"sid-known-{status}",
                "email": f"{status}@example.com",
                "form_type": "inquiry",
                "payload": "{}",
                "consent": 0,
                "status": status,
            }
            for status in known
        ]
        rows.append({
            "submission_id": "sid-future-state",
            "email": "future@example.com",
            "form_type": "inquiry",
            "payload": "{}",
            "consent": 0,
            "status": "future_worker_state",
        })
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        saved = L.load()
        for status in known:
            self.assertTrue(
                L.is_intake_eligible(saved[f"sid-known-{status}"]),
                status,
            )
        self.assertEqual(saved["sid-future-state"]["intake_review"], "pending")

    def test_sync_backfills_missing_attribution_fields_for_existing_submission(self):
        original = record(
            status="saqo",
            submission_id="sid-attribution-backfill",
            source_status="stored",
            intake_review="not_required",
            attr_first="",
            attr_last=None,
            content_path="",
            events=[{"reason": "keep sales history"}],
        )
        self.put(original)
        rows = [{
            "submission_id": "sid-attribution-backfill",
            "status": "stored",
            "attr_first": '{"line":"C-organic","landing":"/markets/kenya"}',
            "attr_last": '{"line":"C-organic","landing":"/products/aquila"}',
            "content_path": '[{"p":"/markets/kenya"},{"p":"/products/aquila"}]',
        }]
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        saved = L.load()["sid-attribution-backfill"]
        self.assertEqual(saved["attr_first"], rows[0]["attr_first"])
        self.assertEqual(saved["attr_last"], rows[0]["attr_last"])
        self.assertEqual(saved["content_path"], rows[0]["content_path"])
        self.assertEqual(saved["status"], "saqo")
        self.assertEqual(saved["events"], original["events"])
        self.assertNotIn("attribution_conflicts", saved)

    def test_sync_never_overwrites_nonempty_attribution_and_hashes_conflicts(self):
        original = record(
            submission_id="sid-attribution-conflict",
            source_status="stored",
            intake_review="not_required",
            attr_first='{"line":"C-organic","landing":"/old"}',
            attr_last='{"line":"C-organic","landing":"/same"}',
            content_path='["/old"]',
        )
        self.put(original)
        rows = [{
            "submission_id": "sid-attribution-conflict",
            "status": "stored",
            "attr_first": '{"line":"C-organic","landing":"/new"}',
            "attr_last": '{"landing":"/same","line":"C-organic"}',
            "content_path": '["/new"]',
        }]
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        saved = L.load()["sid-attribution-conflict"]
        self.assertEqual(saved["attr_first"], original["attr_first"])
        self.assertEqual(saved["attr_last"], original["attr_last"])
        self.assertEqual(saved["content_path"], original["content_path"])
        conflicts = saved["attribution_conflicts"]
        self.assertEqual({item["field"] for item in conflicts}, {"attr_first", "content_path"})
        for item in conflicts:
            self.assertRegex(item["existing_sha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(item["d1_sha256"], r"^[0-9a-f]{64}$")
            self.assertNotIn("value", item)
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        self.assertEqual(len(L.load()["sid-attribution-conflict"]["attribution_conflicts"]), 2)

    def test_sync_normalizes_legacy_empty_json_attribution_values(self):
        for empty_value in ('[]', '{}', 'null', '""'):
            with self.subTest(empty_value=empty_value):
                self.put(record(
                    submission_id="sid-empty-normalized",
                    attr_first=empty_value,
                    attr_last=empty_value,
                    content_path=empty_value,
                ))
                rows = [{
                    "submission_id": "sid-empty-normalized",
                    "status": "stored",
                    "attr_first": None,
                    "attr_last": None,
                    "content_path": None,
                }]
                with patch.object(L, "d1_submissions", return_value=rows):
                    self.assertEqual(L.cmd_sync(Namespace()), 0)
                saved = L.load()["sid-empty-normalized"]
                self.assertEqual(saved["attr_first"], "")
                self.assertEqual(saved["attr_last"], "")
                self.assertEqual(saved["content_path"], "")

    def test_sync_keeps_unknown_when_d1_attribution_is_absent(self):
        original = record(
            submission_id="sid-attribution-unknown",
            source_status="stored",
            intake_review="not_required",
            attr_first="",
            attr_last="",
            content_path="",
        )
        self.put(original)
        rows = [{
            "submission_id": "sid-attribution-unknown",
            "status": "stored",
            "attr_first": None,
            "attr_last": None,
            "content_path": "[]",
        }]
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        saved = L.load()["sid-attribution-unknown"]
        self.assertEqual(saved["attr_first"], "")
        self.assertEqual(saved["attr_last"], "")
        self.assertEqual(saved["content_path"], "")
        self.assertNotIn("attribution_conflicts", saved)

    def test_sync_new_records_include_first_last_and_content_path(self):
        rows = [{
            "submission_id": "sid-new-attribution",
            "email": "buyer@example.com",
            "form_type": "inquiry",
            "payload": "{}",
            "consent": 0,
            "status": "stored",
            "attr_first": '{"line":"C-organic"}',
            "attr_last": '{"line":"C-organic"}',
            "content_path": '["/products/aquila"]',
        }]
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        saved = L.load()["sid-new-attribution"]
        self.assertEqual(saved["attr_first"], rows[0]["attr_first"])
        self.assertEqual(saved["attr_last"], rows[0]["attr_last"])
        self.assertEqual(saved["content_path"], rows[0]["content_path"])

    def test_sync_marks_turnstile_failed_as_pending_manual_review(self):
        rows = [
            {
                "submission_id": "sid-turnstile",
                "email": "buyer@example.com",
                "form_type": "lead_chat_project_brief",
                "payload": json.dumps({"EMAIL": "buyer@example.com", "COUNTRY": "Kenya"}),
                "consent": 0,
                "status": "turnstile_failed",
                "created_at": "2026-12-14T00:00:00+00:00",
            },
            {
                "submission_id": "sid-stored",
                "email": "other@example.com",
                "form_type": "lead_chat_project_brief",
                "payload": json.dumps({"EMAIL": "other@example.com", "COUNTRY": "Ghana"}),
                "consent": 0,
                "status": "stored",
                "created_at": "2026-12-14T00:00:01+00:00",
            },
        ]
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        saved = L.load()
        self.assertEqual(saved["sid-turnstile"]["source_status"], "turnstile_failed")
        self.assertEqual(saved["sid-turnstile"]["intake_review"], "pending")
        self.assertFalse(L.is_intake_eligible(saved["sid-turnstile"]))
        self.assertEqual(saved["sid-stored"]["intake_review"], "not_required")
        self.assertTrue(L.is_intake_eligible(saved["sid-stored"]))

    def test_sync_backfills_review_state_for_existing_turnstile_rows(self):
        existing = record(status="new", submission_id="sid-old")
        self.put(existing)
        rows = [{
            "submission_id": "sid-old",
            "email": "buyer@example.com",
            "form_type": "inquiry",
            "payload": "{}",
            "consent": 0,
            "status": "turnstile_failed",
        }]
        with patch.object(L, "d1_submissions", return_value=rows):
            self.assertEqual(L.cmd_sync(Namespace()), 0)
        saved = L.load()["sid-old"]
        self.assertEqual(saved["intake_review"], "pending")
        self.assertEqual(saved["source_status"], "turnstile_failed")
        self.assertEqual(saved["status"], "new")

    def test_sales_stage_is_blocked_until_intake_review_approved(self):
        self.put(record(status="new", intake_review="pending", source_status="turnstile_failed"))
        args = Namespace(
            submission_id="sid-1", status="mql", value=None, reason="",
            by="operator-1", note="qualified", owner="",
        )
        self.assertEqual(L.cmd_set(args), 1)
        saved = L.load()["sid-1"]
        self.assertEqual(saved["status"], "new")
        self.assertEqual(saved["events"], [])

    def test_manual_intake_approval_is_audited_and_unlocks_sales_stage(self):
        self.put(record(status="new", intake_review="pending", source_status="turnstile_failed"))
        review = Namespace(
            submission_id="sid-1", decision="approve", by="operator-1",
            reason="Reviewed the customer email and request.",
        )
        self.assertEqual(L.cmd_review(review), 0)
        saved = L.load()["sid-1"]
        self.assertEqual(saved["intake_review"], "approved")
        self.assertTrue(L.is_intake_eligible(saved))
        self.assertEqual(saved["events"][-1]["reason"], "intake_review_approved")
        stage = Namespace(
            submission_id="sid-1", status="mql", value=None, reason="",
            by="operator-1", note="qualified", owner="",
        )
        self.assertEqual(L.cmd_set(stage), 0)
        self.assertEqual(L.load()["sid-1"]["status"], "mql")

    def test_rejected_intake_cannot_be_qualified(self):
        self.put(record(status="new", intake_review="pending", source_status="turnstile_failed"))
        review = Namespace(
            submission_id="sid-1", decision="reject", by="operator-1",
            reason="No real customer submission could be confirmed.",
        )
        self.assertEqual(L.cmd_review(review), 0)
        saved = L.load()["sid-1"]
        self.assertEqual(saved["intake_review"], "rejected")
        self.assertFalse(L.is_intake_eligible(saved))
        stage = Namespace(
            submission_id="sid-1", status="mql", value=None, reason="",
            by="operator-1", note="", owner="",
        )
        self.assertEqual(L.cmd_set(stage), 1)
        self.assertEqual(L.load()["sid-1"]["status"], "new")

    def test_qualification_is_blocked_for_pending_intake(self):
        self.put(record(status="new", intake_review="pending"))
        args = Namespace(
            submission_id="sid-1", real_contact=True, icp=True, market=True,
            need=True, trigger=True, accepted=True, by="operator-1", note="",
        )
        self.assertEqual(L.cmd_qualify(args), 1)
        self.assertEqual(L.load()["sid-1"]["qualification"], {})

    def test_pipeline_revalue_is_blocked_until_intake_review(self):
        self.put(record(status="saqo", pipeline_value=120000, intake_review="pending"))
        args = Namespace(submission_id="sid-1", value=150000, by="operator-1", note="revised estimate")
        self.assertEqual(L.cmd_revalue(args), 1)
        saved = L.load()["sid-1"]
        self.assertEqual(saved["pipeline_value"], 120000)
        self.assertEqual(saved["events"], [])

    def test_report_excludes_pending_and_rejected_intake_from_sales_funnel(self):
        records = {
            "sid-safe": record(
                status="saqo", submission_id="sid-safe",
                max_stage=L.ORDER["saqo"], pipeline_value=1000,
                intake_review="not_required",
            ),
            "sid-pending": record(
                status="saqo", submission_id="sid-pending",
                max_stage=L.ORDER["saqo"], pipeline_value=2000,
                intake_review="pending",
            ),
            "sid-rejected": record(
                status="saqo", submission_id="sid-rejected",
                max_stage=L.ORDER["saqo"], pipeline_value=3000,
                intake_review="rejected",
            ),
        }
        L.save(records)
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(L.cmd_report(Namespace(days=365)), 0)
        report = output.getvalue()
        self.assertIn("D1 已记录提交       3", report)
        self.assertIn("待人工复核           1", report)
        self.assertIn("复核拒绝             1", report)
        self.assertIn("可进入销售漏斗       1", report)
        self.assertIn("SAQO（北极星）     1", report)
        self.assertIn("Pipeline (USD)    1,000", report)

    def test_d1_submissions_reads_all_pages_in_stable_order(self):
        pages = [
            [{"submission_id": "sid-1"}, {"submission_id": "sid-2"}],
            [{"submission_id": "sid-3"}, {"submission_id": "sid-4"}],
            [{"submission_id": "sid-5"}],
        ]
        fake = SimpleNamespace(query=lambda sql, via: pages.pop(0))
        with patch.dict("sys.modules", {"d1_query": fake}):
            rows = L.d1_submissions(page_size=2)
        self.assertEqual([r["submission_id"] for r in rows],
                         ["sid-1", "sid-2", "sid-3", "sid-4", "sid-5"])

    def test_d1_submissions_returns_none_when_a_later_page_fails(self):
        page = [{"submission_id": "sid-1"}, {"submission_id": "sid-2"}]
        responses = [page, None, None]
        def query(sql, via):
            return responses.pop(0)
        fake = SimpleNamespace(query=query)
        with patch.dict("sys.modules", {"d1_query": fake}):
            rows = L.d1_submissions(page_size=2)
        self.assertIsNone(rows)

    def test_cmd_sync_leaves_ledger_unchanged_when_d1_snapshot_is_incomplete(self):
        original = record(status="mql", submission_id="existing")
        self.put(original)
        with patch.object(L, "d1_submissions", return_value=None):
            result = L.cmd_sync(Namespace())
        self.assertEqual(result, 1)
        self.assertEqual(L.load(), {"existing": original})


if __name__ == "__main__":
    unittest.main(verbosity=2)
