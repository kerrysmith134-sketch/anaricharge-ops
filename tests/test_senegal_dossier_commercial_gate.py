import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DOSSIER_PATH = ROOT / "ops/research/senegal/2026-12-19-review-dossiers-v1.json"
CANDIDATE_PATH = ROOT / "ops/research/senegal/2026-12-19-candidate-pool-v1.json"


class SenegalDossierCommercialGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dossiers = json.loads(DOSSIER_PATH.read_text(encoding="utf-8"))
        cls.candidates = json.loads(CANDIDATE_PATH.read_text(encoding="utf-8"))

    def test_review_queue_and_candidate_ids_reconcile(self):
        dossier_ids = [item["candidate_id"] for item in self.dossiers["dossiers"]]
        candidate_ids = {item["candidate_id"] for item in self.candidates["candidates"]}
        self.assertEqual(len(dossier_ids), len(set(dossier_ids)))
        self.assertTrue(set(dossier_ids).issubset(candidate_ids))
        self.assertEqual(len(dossier_ids), 8)

    def test_every_dossier_has_explicit_non_verified_commercial_gate(self):
        for dossier in self.dossiers["dossiers"]:
            with self.subTest(candidate_id=dossier["candidate_id"]):
                gate = dossier["commercial_qualification_gate"]
                self.assertEqual(gate["review_status"], "research_hypothesis_only")
                self.assertTrue(gate["role"])
                self.assertTrue(gate["hardware_purchase_signal"])
                self.assertTrue(gate["basis"])
                self.assertTrue(gate["next_evidence"])
                self.assertIn("Do not create", gate["mission_gate"])
                self.assertIsNone(gate["verified_by"])
                self.assertIsNone(gate["verified_at"])
                self.assertEqual(
                    dossier["common_controls"]["evidence_verification_status"],
                    "unverified",
                )
                self.assertFalse(dossier["common_controls"]["mission_draft_created"])
                self.assertFalse(dossier["common_controls"]["external_contact_authorized"])

    def test_public_influencer_and_expired_tender_are_not_mislabeled_as_hardware_buyers(self):
        by_id = {item["candidate_id"]: item for item in self.dossiers["dossiers"]}
        self.assertEqual(
            by_id["SEN-012"]["commercial_qualification_gate"]["hardware_purchase_signal"],
            "expired_standards_consultancy_not_hardware_procurement",
        )
        self.assertEqual(
            by_id["SEN-001"]["commercial_qualification_gate"]["hardware_purchase_signal"],
            "no_current_hardware_procurement_evidenced",
        )


if __name__ == "__main__":
    unittest.main()
