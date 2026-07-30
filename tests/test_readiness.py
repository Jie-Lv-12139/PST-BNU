import json
import tempfile
import unittest
from pathlib import Path

from pst_decomp.readiness import (
    EvidenceItem,
    build_trans_readiness_matrix,
    overall_readiness_verdict,
    read_evidence_status,
    read_report_status,
    render_trans_readiness_report,
)
from pst_decomp.readiness_registry import READINESS_SPEC_GROUPS, READINESS_SPECS


ROOT = Path(".")


class TransReadinessTests(unittest.TestCase):
    def test_committed_audit_exactly_matches_revision3_renderer(self):
        report = (
            ROOT / "results/validation/trans_readiness_audit.md"
        ).read_text(encoding="utf-8")

        self.assertEqual(report, render_trans_readiness_report(ROOT))
        self.assertIn("Status: PASS", report)
        self.assertIn(
            "technical_evidence_ready__submission_metadata_pending",
            report,
        )
        self.assertIn(
            "Case14 four-PST 13-position feasibility-restoration boundary",
            report,
        )
        self.assertIn("27.1127-percent interval", report)

    def test_markdown_status_reader_strips_code_ticks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.md"
            path.write_text("# Report\n\nStatus: `PASS`\n", encoding="utf-8")

            self.assertEqual(read_report_status(path), "PASS")

    def test_json_status_reader_supports_nested_rows_and_booleans(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "artifact.json"
            path.write_text(
                json.dumps(
                    {
                        "rows": [{"status": "PASS"}],
                        "closed": True,
                    }
                ),
                encoding="utf-8",
            )

            self.assertEqual(
                read_evidence_status(
                    root,
                    "artifact.json",
                    ("rows", 0, "status"),
                ),
                "PASS",
            )
            self.assertEqual(
                read_evidence_status(root, "artifact.json", ("closed",)),
                "true",
            )
            self.assertEqual(
                read_evidence_status(root, "artifact.json", ("missing",)),
                "INVALID_STATUS_PATH",
            )

    def test_registry_is_revision3_evidence_not_historical_smoke_ledger(self):
        group_names = tuple(name for name, _specs in READINESS_SPEC_GROUPS)
        requirements = {spec.requirement for spec in READINESS_SPECS}

        self.assertEqual(
            group_names,
            ("theory", "publication_cases", "boundaries"),
        )
        self.assertIn("Literature-to-PST mathematical closure", requirements)
        self.assertIn(
            "Case14 deterministic four-PST three-level exact closure",
            requirements,
        )
        self.assertIn(
            "Case57 robust requested-epsilon closure",
            requirements,
        )
        self.assertIn(
            "Case30 paired two-PST 13-position evidence",
            requirements,
        )
        self.assertNotIn("PGLib case30 budgeted pilot", requirements)
        self.assertTrue(all(spec.evidence_path for spec in READINESS_SPECS))

    def test_all_required_revision3_evidence_is_accepted(self):
        matrix = build_trans_readiness_matrix(ROOT)
        required = [item for item in matrix if item.blocking]

        self.assertTrue(required)
        self.assertTrue(
            all(item.state in {"proved", "complete"} for item in required)
        )
        self.assertTrue(all(item.evidence_accepted for item in required))

    def test_partial_scale_boundaries_are_explicit_and_nonblocking(self):
        matrix = build_trans_readiness_matrix(ROOT)
        boundaries = {
            item.requirement: item
            for item in matrix
            if item.state == "partial"
        }

        self.assertEqual(
            set(boundaries),
            {
                "Case14 four-PST 13-position feasibility-restoration boundary",
                "Case118 four-PST 13-position trajectory boundary",
                "Case30 independent B2 comparator boundary",
            },
        )
        self.assertTrue(
            all(not item.blocking for item in boundaries.values())
        )
        self.assertTrue(
            all(item.evidence_accepted for item in boundaries.values())
        )

    def test_closed_state_with_rejected_evidence_still_blocks(self):
        matrix = (
            EvidenceItem(
                "rejected",
                "complete",
                True,
                "artifact.json",
                "PARTIAL",
                "must pass",
                False,
            ),
        )

        self.assertEqual(
            overall_readiness_verdict(matrix),
            "technical_evidence_not_ready",
        )

    def test_pending_metadata_does_not_downgrade_technical_evidence(self):
        matrix = build_trans_readiness_matrix(ROOT)
        pending = [item for item in matrix if item.state == "pending_user"]

        self.assertEqual(len(pending), 1)
        self.assertTrue(pending[0].evidence_accepted)
        self.assertEqual(
            overall_readiness_verdict(matrix),
            "technical_evidence_ready__submission_metadata_pending",
        )


if __name__ == "__main__":
    unittest.main()
