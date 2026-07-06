import unittest
from pathlib import Path

from pst_decomp.claim_integrity import (
    audit_default_claims,
    default_claim_registry,
    render_claim_integrity_report,
)


ROOT = Path(".")


class ClaimIntegrityTests(unittest.TestCase):
    def test_registry_covers_core_positive_claims_and_limitations(self):
        claims = default_claim_registry()
        claim_ids = {claim.claim_id for claim in claims}

        self.assertIn("toy_theory_cut_validity", claim_ids)
        self.assertIn("pst_master_subproblem_bridge", claim_ids)
        self.assertIn("case54_ac_smoke", claim_ids)
        self.assertIn("siting_sizing_capacity_gate", claim_ids)
        self.assertIn("finite_decomposition_exactness", claim_ids)
        self.assertIn("not_submission_ready", claim_ids)

    def test_positive_claims_bind_to_pass_reports(self):
        audit = audit_default_claims(ROOT)
        positive_rows = [
            row for row in audit.claims
            if row.claim_type == "positive_result"
        ]

        self.assertGreaterEqual(len(positive_rows), 5)
        self.assertTrue(all(row.evidence_path for row in positive_rows))
        self.assertTrue(all(row.evidence_status == "PASS" for row in positive_rows))

    def test_limitations_prevent_submission_ready_overclaim(self):
        audit = audit_default_claims(ROOT)
        limitations = [
            row for row in audit.claims
            if row.claim_type == "limitation"
        ]

        self.assertTrue(limitations)
        self.assertTrue(any(not row.allowed_in_manuscript for row in limitations))
        self.assertEqual(audit.verdict, "PASS")
        self.assertEqual(audit.manuscript_gate, "partial_pre_manuscript_only")
        self.assertTrue(all(row.evidence_status != "MISSING" for row in limitations))

    def test_report_names_the_pre_manuscript_scope(self):
        report = render_claim_integrity_report(audit_default_claims(ROOT))

        self.assertIn("Status: PASS", report)
        self.assertIn("partial_pre_manuscript_only", report)
        self.assertIn("not_submission_ready", report)


if __name__ == "__main__":
    unittest.main()
