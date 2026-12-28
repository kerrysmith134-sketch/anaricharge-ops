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
        candidate_ids = {item.get("candidate_id", item.get("id")) for item in self.candidates["candidates"]}
        self.assertEqual(len(dossier_ids), len(set(dossier_ids)))
        self.assertTrue(set(dossier_ids).issubset(candidate_ids))
        self.assertEqual(len(dossier_ids), 9)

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
                controls = self.dossiers["common_controls"]
                self.assertEqual(controls["evidence_verification_status"], "unverified")
                self.assertFalse(controls["mission_draft_created"])
                self.assertFalse(controls["external_contact_authorized"])

    def test_undp_pista_signal_is_official_but_not_hardware_procurement(self):
        sources = {item["source_id"]: item for item in self.candidates["sources"]}
        pista = sources["SEN-E32"]
        self.assertEqual(pista["grade"], "A")
        self.assertEqual(pista["procurement_type"], "consulting_services_not_charger_hardware")
        self.assertEqual(pista["deadline_metadata"], "2027-01-11T11:10:00-04:00")
        self.assertIn("deadline", pista["status"])
        self.assertEqual(pista["deadline_amendment_signal"]["grade"], "C")
        self.assertIn("signed corrigendum", pista["deadline_amendment_signal"]["limitation"].lower())
        self.assertIn("SEN-E32", next(
            item for item in self.candidates["candidates"] if item["id"] == "SEN-002"
        )["source_ids"])

    def test_review_event_schema_is_strict_and_complete(self):
        schema_path = ROOT / "ops/schema/source-capture-review-event.schema.json"
        schema = json.loads(schema_path.read_text(encoding="utf-8"))
        required = {
            "event_version", "event_id", "manifest_sha256", "capture_id",
            "source_id", "claim_id", "excerpt_sha256", "decision",
            "reviewer_id", "reviewed_at", "reason", "previous_event_hash", "event_hash",
        }
        self.assertFalse(schema["additionalProperties"])
        self.assertEqual(set(schema["required"]), required)
        self.assertEqual(set(schema["properties"]), required)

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
        self.assertEqual(
            by_id["SEN-002"]["commercial_qualification_gate"]["hardware_purchase_signal"],
            "expired_hardware_tender_plus_consultancy_not_current_hardware_buy",
        )
        self.assertIn("close timestamp", by_id["SEN-002"]["primary_unknowns"][0].lower())


if __name__ == "__main__":
    unittest.main()
