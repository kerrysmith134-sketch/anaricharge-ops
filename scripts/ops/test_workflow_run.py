#!/usr/bin/env python3
"""Tests for truthful workflow execution status."""
import unittest

from scripts.ops import workflow_run


class WorkflowStatusTests(unittest.TestCase):
    def test_successful_readonly_workflow_is_auto_done(self):
        self.assertEqual(
            workflow_run.workflow_status([{"ok": True}], "auto_execute_readonly"),
            "auto_done",
        )

    def test_successful_user_action_is_pending_approval(self):
        self.assertEqual(
            workflow_run.workflow_status([{"ok": True}], "requires_user"),
            "pending_approval",
        )

    def test_failed_readonly_workflow_is_failed_not_auto_done(self):
        self.assertEqual(
            workflow_run.workflow_status([{"ok": False, "code": 3}], "auto_execute_readonly"),
            "failed",
        )

    def test_partial_failure_is_failed(self):
        self.assertEqual(
            workflow_run.workflow_status([{"ok": True}, {"ok": False}], "requires_user"),
            "failed",
        )

    def test_empty_workflow_is_successful(self):
        self.assertEqual(
            workflow_run.workflow_status([], "auto_execute_readonly"),
            "auto_done",
        )


if __name__ == "__main__":
    unittest.main()
