import unittest
from pathlib import Path

from pst_decomp.claim_integrity import (
    audit_default_claims,
    audit_manuscript_boundaries,
    default_claim_registry,
    render_claim_integrity_report,
)


ROOT = Path(".")


class ClaimIntegrityTests(unittest.TestCase):
    def test_registry_covers_current_positive_claims_and_boundaries(self):
        claim_ids = {claim.claim_id for claim in default_claim_registry()}

        self.assertIn("theory_mainline_complete", claim_ids)
        self.assertIn("case14_deterministic_exact", claim_ids)
        self.assertIn("case14_robust_complete", claim_ids)
        self.assertIn("case57_deterministic_requested_epsilon", claim_ids)
        self.assertIn("case57_robust_requested_epsilon", claim_ids)
        self.assertIn("case30_realistic_range_core", claim_ids)
        self.assertIn("case30_physical_mechanism", claim_ids)
        self.assertIn("transfer_ablation", claim_ids)
        self.assertIn("case14_four_pst_13_position_partial", claim_ids)
        self.assertIn("case118_partial", claim_ids)
        self.assertIn("case30_b2_partial", claim_ids)
        self.assertIn("submission_metadata_pending", claim_ids)
        self.assertNotIn("case54_ac_smoke", claim_ids)

    def test_required_claims_bind_to_accepted_evidence(self):
        audit = audit_default_claims(ROOT)
        required = [claim for claim in audit.claims if claim.required]

        self.assertTrue(required)
        self.assertTrue(all(claim.evidence_accepted for claim in required))
        self.assertTrue(
            all(claim.evidence_status != "MISSING" for claim in required)
        )

    def test_revision3_gate_passes_with_explicit_partial_boundaries(self):
        audit = audit_default_claims(ROOT)
        limitations = [
            claim for claim in audit.claims
            if claim.claim_type == "limitation"
        ]

        self.assertEqual(audit.verdict, "PASS")
        self.assertEqual(
            audit.manuscript_gate,
            "revision3_technical_claims_verified__submission_metadata_pending",
        )
        self.assertEqual(audit.manuscript_boundary_violations, ())
        self.assertEqual(len(limitations), 3)
        self.assertTrue(
            all(claim.allowed_in_manuscript for claim in limitations)
        )
        self.assertTrue(
            all(claim.evidence_accepted for claim in limitations)
        )

    def test_manuscript_boundary_scanner_rejects_missing_and_overclaims(self):
        incomplete = (
            "B2 remains PARTIAL. We do not claim four-PST 13-position closure. "
            "We do not claim broad large-network closure."
        )
        overclaim = (
            incomplete
            + " The case14 restoration interval is 27.1127\\%. "
            + "This is complete case118 closure."
        )

        self.assertIn(
            "missing_case14_restoration_gap",
            audit_manuscript_boundaries(incomplete),
        )
        self.assertIn(
            "claims_complete_case118",
            audit_manuscript_boundaries(overclaim),
        )

    def test_committed_report_matches_renderer(self):
        audit = audit_default_claims(ROOT)
        report = (
            ROOT / "results/validation/claim_integrity_audit.md"
        ).read_text(encoding="utf-8")

        self.assertEqual(report, render_claim_integrity_report(audit))
        self.assertIn("Status: PASS", report)
        self.assertIn(
            "revision3_technical_claims_verified__submission_metadata_pending",
            report,
        )
        self.assertIn(
            "case14_four_pst_13_position_partial",
            report,
        )


if __name__ == "__main__":
    unittest.main()
