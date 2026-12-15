#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Offline regression tests for Brevo CRM contact/deal associations.

Run: python3 scripts/metrics/test_brevo_crm.py
All API calls are mocked; these tests never contact Brevo or modify production data.
"""
import os
import sys
import unittest
from argparse import Namespace
from unittest.mock import call as mock_call, patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import brevo_crm as CRM  # noqa: E402


class BrevoCRMContactLinkTests(unittest.TestCase):
    def test_push_does_not_create_deals_for_pending_intake_review(self):
        rec = {
            "submission_id": "sid-unverified",
            "status": "mql",
            "email": "buyer@example.com",
            "intake_review": "pending",
            "source_status": "turnstile_failed",
        }
        with patch.object(CRM, "ledger", return_value=[rec]), \
             patch.object(CRM, "all_deals") as deals, \
             patch.object(CRM, "call") as api:
            result = CRM.cmd_push(Namespace(dry=False))
        self.assertEqual(result, 0)
        deals.assert_not_called()
        api.assert_not_called()

    def test_existing_contact_is_reused(self):
        with patch.object(CRM, "call", return_value=(200, {"id": 17})) as api:
            result = CRM.ensure_contact_id({"email": "lead+tag@example.com"})
        self.assertEqual(result, 17)
        api.assert_called_once_with("GET", "/contacts/lead%2Btag%40example.com")

    def test_missing_contact_is_created_without_marketing_subscription(self):
        with patch.object(CRM, "call", side_effect=[(404, {}), (201, {"id": 31})]) as api:
            result = CRM.ensure_contact_id({"email": "buyer@example.com"})
        self.assertEqual(result, 31)
        self.assertEqual(api.call_args_list[1], mock_call("POST", "/contacts", {"email": "buyer@example.com"}))
        self.assertNotIn("listIds", api.call_args_list[1].args[2])

    def test_lookup_permission_error_fails_closed(self):
        with patch.object(CRM, "call", return_value=(403, {"error": "forbidden"})) as api:
            with self.assertRaises(RuntimeError):
                CRM.ensure_contact_id({"email": "buyer@example.com"})
        self.assertEqual(api.call_count, 1)

    def test_invalid_email_fails_closed(self):
        with self.assertRaises(ValueError):
            CRM.ensure_contact_id({"email": ""})

    def test_deal_payload_includes_contact_link(self):
        payload = CRM.deal_payload({"submission_id": "sid-1", "status": "saqo", "country": "Kenya",
                                   "project_type": "public-dc-fast-charging", "pipeline_value": 100000}, 88)
        self.assertEqual(payload["linkedContactsIds"], [88])
        self.assertNotIn("linkedCompaniesIds", payload)

    def test_create_path_links_contact_to_new_deal(self):
        rec = {"submission_id": "sid-create", "status": "mql", "email": "new@example.com",
               "country": "Ghana", "project_type": "public-dc-fast-charging", "qualification": {}}
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=[]), \
             patch.object(CRM, "call", side_effect=[(404, {}), (201, {"id": 71}), (201, {"id": "deal-1"})]) as api:
            result = CRM.cmd_push(Namespace(dry=False))
        self.assertEqual(result, 0)
        create_call = api.call_args_list[2]
        self.assertEqual(create_call.args[0:2], ("POST", "/crm/deals"))
        self.assertEqual(create_call.args[2]["linkedContactsIds"], [71])
        self.assertNotIn("linkedCompaniesIds", create_call.args[2])

    def test_update_path_links_without_replacing_existing_associations(self):
        rec = {"submission_id": "sid-update", "status": "saqo", "email": "existing@example.com",
               "country": "Kenya", "project_type": "fleet", "qualification": {}}
        existing = [{"id": "deal-2", "attributes": {"deal_description": "submission_id=sid-update; status=mql"}}]
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=existing), \
             patch.object(CRM, "call", side_effect=[(200, {"id": 92}), (204, {}), (204, {})]) as api:
            result = CRM.cmd_push(Namespace(dry=False))
        self.assertEqual(result, 0)
        self.assertEqual(api.call_args_list[1].args[2]["name"].startswith("SAQO"), True)
        self.assertEqual(api.call_args_list[2], mock_call("PATCH", "/crm/deals/link-unlink/deal-2", {"linkContactIds": [92]}))

    def test_dry_run_does_not_create_or_link_contacts(self):
        rec = {"submission_id": "sid-dry", "status": "mql", "email": "dry@example.com",
               "country": "Kenya", "project_type": "fleet", "qualification": {}}
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=[]), \
             patch.object(CRM, "call") as api:
            result = CRM.cmd_push(Namespace(dry=True))
        self.assertEqual(result, 0)
        api.assert_not_called()

    def test_verify_detects_existing_deal_for_pending_intake_review(self):
        rec = {
            "submission_id": "sid-pending-deal",
            "status": "mql",
            "email": "buyer@example.com",
            "intake_review": "pending",
            "source_status": "turnstile_failed",
        }
        deal = {
            "id": "deal-pending",
            "attributes": {"deal_description": "submission_id=sid-pending-deal"},
            "linkedContactsIds": [],
        }
        with patch.object(CRM, "ledger", return_value=[rec]), \
             patch.object(CRM, "all_deals", return_value=[deal]), \
             patch.object(CRM, "find_contact_id") as contact_lookup:
            result = CRM.cmd_verify(Namespace())
        self.assertEqual(result, 1)
        contact_lookup.assert_not_called()

    def test_verify_detects_unlinked_contact(self):
        rec = {"submission_id": "sid-verify", "status": "mql", "email": "buyer@example.com"}
        deal = {"id": "deal-verify", "attributes": {"deal_description": "submission_id=sid-verify"},
                "linkedContactsIds": []}
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=[deal]), \
             patch.object(CRM, "find_contact_id", return_value=55):
            result = CRM.cmd_verify(Namespace())
        self.assertEqual(result, 1)

    def test_verify_accepts_linked_contact(self):
        rec = {"submission_id": "sid-linked", "status": "saqo", "email": "buyer@example.com"}
        deal = {"id": "deal-linked", "attributes": {"deal_description": "submission_id=sid-linked"},
                "linkedContactsIds": [55]}
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=[deal]), \
             patch.object(CRM, "find_contact_id", return_value=55):
            result = CRM.cmd_verify(Namespace())
        self.assertEqual(result, 0)


    def test_verify_returns_unverifiable_when_deal_list_cannot_be_read(self):
        rec = {"submission_id": "sid-unavailable", "status": "mql", "email": "buyer@example.com"}
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", side_effect=SystemExit("Brevo API unavailable")):
            result = CRM.cmd_verify(Namespace())
        self.assertEqual(result, CRM.VERIFY_UNVERIFIABLE)

    def test_verify_returns_unverifiable_when_contact_lookup_fails(self):
        rec = {"submission_id": "sid-contact-unavailable", "status": "mql", "email": "buyer@example.com"}
        deal = {"id": "deal-contact-unavailable", "attributes": {"deal_description": "submission_id=sid-contact-unavailable"}, "linkedContactsIds": []}
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=[deal]), patch.object(CRM, "find_contact_id", side_effect=RuntimeError("HTTP 403 forbidden")):
            result = CRM.cmd_verify(Namespace())
        self.assertEqual(result, CRM.VERIFY_UNVERIFIABLE)


    def test_all_deals_reads_every_page_and_uses_stable_ascending_order(self):
        pages = [
            {"items": [{"id": "deal-1"}, {"id": "deal-2"}]},
            {"items": [{"id": "deal-3"}, {"id": "deal-4"}]},
            {"items": [{"id": "deal-5"}]},
        ]
        with patch.object(CRM, "call", side_effect=[(200, p) for p in pages]) as api:
            result = CRM.all_deals(limit=2)
        self.assertEqual([d["id"] for d in result], ["deal-1", "deal-2", "deal-3", "deal-4", "deal-5"])
        self.assertEqual(
            [c.args[1] for c in api.call_args_list],
            [
                "/crm/deals?limit=2&offset=0&sort=asc",
                "/crm/deals?limit=2&offset=2&sort=asc",
                "/crm/deals?limit=2&offset=4&sort=asc",
            ],
        )

    def test_all_deals_fails_closed_on_repeated_page(self):
        page = {"items": [{"id": "deal-1"}, {"id": "deal-2"}]}
        with patch.object(CRM, "call", side_effect=[(200, page), (200, page)]):
            with self.assertRaises(SystemExit):
                CRM.all_deals(limit=2)

    def test_verify_detects_duplicate_deals_for_one_submission(self):
        rec = {"submission_id": "sid-duplicate", "status": "mql", "email": "buyer@example.com"}
        deals = [
            {"id": "deal-a", "attributes": {"deal_description": "submission_id=sid-duplicate"}, "linkedContactsIds": [55]},
            {"id": "deal-b", "attributes": {"deal_description": "submission_id=sid-duplicate"}, "linkedContactsIds": [55]},
        ]
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=deals), patch.object(CRM, "find_contact_id", return_value=55):
            result = CRM.cmd_verify(Namespace())
        self.assertEqual(result, 1)

    def test_push_refuses_duplicate_deals_before_any_write(self):
        rec = {"submission_id": "sid-duplicate", "status": "mql", "email": "buyer@example.com"}
        deals = [
            {"id": "deal-a", "attributes": {"deal_description": "submission_id=sid-duplicate"}},
            {"id": "deal-b", "attributes": {"deal_description": "submission_id=sid-duplicate"}},
        ]
        with patch.object(CRM, "ledger", return_value=[rec]), patch.object(CRM, "all_deals", return_value=deals), patch.object(CRM, "call") as api:
            result = CRM.cmd_push(Namespace(dry=False))
        self.assertEqual(result, 1)
        api.assert_not_called()


if __name__ == "__main__":
    unittest.main(verbosity=2)
