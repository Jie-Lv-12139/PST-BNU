import json
import unittest
from pathlib import Path

from pst_decomp.readiness import (
    EvidenceItem,
    build_trans_readiness_matrix,
    overall_readiness_verdict,
    read_report_status,
    render_trans_readiness_report,
)
from pst_decomp.readiness_registry import READINESS_SPEC_GROUPS, READINESS_SPECS


ROOT = Path(".")


class TransReadinessTests(unittest.TestCase):
    def test_committed_audit_exactly_matches_renderer_and_records_case30(self):
        report = (
            ROOT / "results/validation/trans_readiness_audit.md"
        ).read_text(encoding="utf-8")

        self.assertEqual(report, render_trans_readiness_report(ROOT))
        self.assertIn(
            "| PGLib case30 budgeted pilot | partial | True | PARTIAL | "
            "`results/experiments/pglib_case30_pst2_comparators_pilot.md` |",
            report,
        )
        self.assertIn("- verdict: `not_ready_for_trans_submission`", report)
        self.assertIn("**PGLib case30 budgeted pilot:**", report)

    def test_reads_validation_report_status(self):
        status = read_report_status(ROOT / "results/validation/toy_validation.md")

        self.assertEqual(status, "PASS")

    def test_matrix_marks_toy_decomposition_as_proved(self):
        matrix = build_trans_readiness_matrix(ROOT)

        toy_items = [
            item for item in matrix
            if item.requirement == "Toy recourse cut validity"
        ]

        self.assertEqual(len(toy_items), 1)
        self.assertEqual(toy_items[0].state, "proved")
        self.assertEqual(toy_items[0].evidence_status, "PASS")

    def test_matrix_keeps_blocking_trans_gaps_visible(self):
        matrix = build_trans_readiness_matrix(ROOT)
        blocking = {
            item.requirement
            for item in matrix
            if item.blocking and item.state not in {"proved", "complete"}
        }

        self.assertIn("Full near-AC decomposition benchmark", blocking)
        self.assertNotIn("Ring PST Benders master-cut loop", blocking)
        self.assertNotIn("PGLib case14 exactness comparator gate", blocking)
        self.assertNotIn("PGLib two-PST correctness gate", blocking)
        self.assertIn("PGLib case30 budgeted pilot", blocking)
        self.assertIn("Pure partition-transfer ablation", blocking)
        self.assertIn("Baseline, scalability, and ablation benchmark", blocking)
        self.assertIn("Manuscript claim/reference integrity gate", blocking)

    def test_proved_and_complete_states_close_blocking_requirements(self):
        closed_matrix = (
            EvidenceItem("proved", "proved", True, "", "PASS", ""),
            EvidenceItem("complete", "complete", True, "", "PASS", ""),
        )
        partial_matrix = closed_matrix + (
            EvidenceItem("partial", "partial", True, "", "PARTIAL", ""),
        )

        self.assertEqual(
            overall_readiness_verdict(closed_matrix),
            "ready_for_draft_review",
        )
        self.assertEqual(
            overall_readiness_verdict(partial_matrix),
            "not_ready_for_trans_submission",
        )

    def test_complete_publication_gates_are_not_rendered_as_blocking_gaps(self):
        report = render_trans_readiness_report(ROOT)
        blocking_section = report.split("## Blocking Gaps", 1)[1].split(
            "## Interpretation", 1
        )[0]
        complete_requirements = {
            item.requirement
            for item in build_trans_readiness_matrix(ROOT)
            if item.state == "complete"
        }

        self.assertIn("PGLib case14 exactness comparator gate", complete_requirements)
        self.assertIn("PGLib two-PST correctness gate", complete_requirements)
        for requirement in complete_requirements:
            with self.subTest(requirement=requirement):
                self.assertNotIn(f"**{requirement}:**", blocking_section)
        self.assertIn("**PGLib case30 budgeted pilot:**", blocking_section)

    def test_registry_contains_current_trans_evidence_without_status_io(self):
        requirements = {spec.requirement for spec in READINESS_SPECS}

        self.assertIn("Toy recourse cut validity", requirements)
        self.assertIn("Parametric OBBT dual cut generation", requirements)
        self.assertIn("Luo-Mehrotra leaf CGLP aggregation", requirements)
        self.assertIn("Luo-Mehrotra node dual status audit", requirements)
        self.assertIn("Small ring AC PST nonzero tap", requirements)
        self.assertIn("Ring PST Benders master-cut loop", requirements)
        self.assertIn("54-node BIM/SOCP master tap sweep", requirements)
        self.assertIn("54-node BIM/SOCP siting-sizing bridge", requirements)
        self.assertIn("BIM/SOCP siting-sizing load stress sweep", requirements)
        self.assertIn("BIM/SOCP siting-sizing lower-bound audit", requirements)
        self.assertIn(
            "BIM/SOCP siting-sizing lower-bound load stress sweep",
            requirements,
        )
        self.assertIn("BIM/SOCP lower-bound finite master loop", requirements)
        self.assertIn(
            "BIM/SOCP finite master loop load stress sweep",
            requirements,
        )
        self.assertIn(
            "BIM/SOCP finite master loop domain scaling",
            requirements,
        )
        self.assertIn(
            "BIM/SOCP loss-weighted finite master loop",
            requirements,
        )
        self.assertIn(
            "BIM/SOCP loss-weighted load stress sweep",
            requirements,
        )
        self.assertIn("Edge-SOC solver-backed node smoke", requirements)
        self.assertIn("Network lifted Edge-SOC solver smoke", requirements)
        self.assertIn("Fixed-tap BIM/SOCP feasibility smoke", requirements)
        self.assertIn("BIM/SOCP voltage objective lower-bound audit", requirements)
        self.assertIn("Decomposition load stress sweep", requirements)
        self.assertIn("Meshed active Kocuk-Luo topology gate", requirements)
        self.assertIn("PGLib case14 exactness comparator gate", requirements)
        self.assertIn("PGLib two-PST correctness gate", requirements)
        self.assertIn("PGLib case30 budgeted pilot", requirements)
        self.assertIn("Pure partition-transfer ablation", requirements)
        self.assertIn("Manuscript claim/reference integrity gate", requirements)
        self.assertTrue(all(spec.evidence_path for spec in READINESS_SPECS))
        ring_spec = next(
            spec for spec in READINESS_SPECS
            if spec.requirement == "Ring PST Benders master-cut loop"
        )
        self.assertIn("raw_symbolic_coverage", ring_spec.note)
        self.assertIn("fixed-leaf raw AC/SOCP", ring_spec.note)
        self.assertIn("scenario-node CGLP multiplier-certificate", ring_spec.note)

    def test_registry_is_split_into_named_groups(self):
        group_names = tuple(name for name, _specs in READINESS_SPEC_GROUPS)

        self.assertEqual(group_names, ("core", "relaxation", "publication"))
        self.assertEqual(
            sum(len(specs) for _name, specs in READINESS_SPEC_GROUPS),
            len(READINESS_SPECS),
        )
        self.assertEqual(READINESS_SPECS[0].requirement, "Toy recourse cut validity")
        self.assertEqual(
            READINESS_SPECS[-1].requirement,
            "Manuscript claim/reference integrity gate",
        )

    def test_meshed_topology_gate_is_complete_evidence_but_suite_still_blocking(self):
        matrix = build_trans_readiness_matrix(ROOT)

        item = next(
            row
            for row in matrix
            if row.requirement == "Meshed active Kocuk-Luo topology gate"
        )

        self.assertEqual(item.state, "complete")
        self.assertTrue(item.blocking)
        self.assertEqual(item.evidence_status, "PASS")

    def test_overall_verdict_is_not_ready_until_blocking_gaps_close(self):
        matrix = build_trans_readiness_matrix(ROOT)

        verdict = overall_readiness_verdict(matrix)

        self.assertEqual(verdict, "not_ready_for_trans_submission")

    def test_case14_exactness_is_complete_without_claiming_publication_ready(self):
        matrix = build_trans_readiness_matrix(ROOT)
        item = next(
            row
            for row in matrix
            if row.requirement == "PGLib case14 exactness comparator gate"
        )

        self.assertEqual(item.state, "complete")
        self.assertEqual(item.evidence_status, "PASS")
        self.assertTrue(item.blocking)
        self.assertEqual(overall_readiness_verdict(matrix), "not_ready_for_trans_submission")

    def test_publication_readiness_notes_derive_from_authoritative_artifacts(self):
        cases = (
            (
                "results/experiments/pglib_case5_pst2_comparators.json",
                "PGLib two-PST correctness gate",
            ),
            (
                "results/experiments/pglib_case14_comparators.json",
                "PGLib case14 exactness comparator gate",
            ),
        )

        for artifact_relpath, requirement in cases:
            raw = json.loads((ROOT / artifact_relpath).read_text(encoding="utf-8"))
            rows = {row["method"]: row for row in raw["rows"]}
            spec = next(
                item for item in READINESS_SPECS if item.requirement == requirement
            )
            factorized_methods = ("B2", "B3", "B4", "B5", "M")
            selector_width = rows["B2"]["selector_binary_count"]
            cartesian_count = rows["B2"]["cartesian_tap_vector_count"]
            truth_tap = raw["truth_tap_vector"]
            truth_tap_text = (
                str(truth_tap[0])
                if len(truth_tap) == 1
                else f"({','.join(str(value) for value in truth_tap)})"
            )

            with self.subTest(requirement=requirement):
                self.assertEqual(spec.state, "complete")
                self.assertIn(f"selector width {selector_width}", spec.note)
                self.assertIn(
                    f"analytical Cartesian domain {cartesian_count}", spec.note
                )
                self.assertIn(f"truth tap {truth_tap_text}", spec.note)
                self.assertIn(f"objective {raw['truth_objective']}", spec.note)
                self.assertTrue(
                    all(
                        not rows[method]["active_path_materialized_tap_vectors"]
                        for method in factorized_methods
                    )
                )
                self.assertIn("active-path Cartesian materialization is false", spec.note)
                visits = {
                    rows[method]["unique_tap_vectors_evaluated"]
                    for method in ("B3", "B4", "B5", "M")
                }
                self.assertEqual(visits, {cartesian_count})
                self.assertIn(f"{cartesian_count}/{cartesian_count}", spec.note)
                self.assertIn(
                    f"B2 gap {rows['B2']['gap_percent']:.6f} percent", spec.note
                )
                self.assertIn(
                    f"B4/M times {rows['B4']['wall_seconds']:.2f}/"
                    f"{rows['M']['wall_seconds']:.2f} seconds",
                    spec.note,
                )

        self.assertEqual(
            overall_readiness_verdict(build_trans_readiness_matrix(ROOT)),
            "not_ready_for_trans_submission",
        )

    def test_case30_budgeted_pilot_readiness_is_partial_and_json_backed(self):
        artifact_path = Path(
            "results/experiments/pglib_case30_pst2_comparators_pilot.json"
        )
        raw = json.loads((ROOT / artifact_path).read_text(encoding="utf-8"))
        rows = {row["method"]: row for row in raw["rows"]}
        spec = next(
            item
            for item in READINESS_SPECS
            if item.requirement == "PGLib case30 budgeted pilot"
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(tuple(rows), ("B0", "B2"))
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertEqual(spec.state, "partial")
        self.assertTrue(spec.blocking)
        self.assertEqual(
            spec.evidence_path,
            "results/experiments/pglib_case30_pst2_comparators_pilot.md",
        )
        self.assertIn(f"branches {tuple(raw['pst_branch_indices'])}", spec.note)
        self.assertIn("configured 300 s", spec.note)
        self.assertIn(f"B0 UB {rows['B0']['upper_bound']}", spec.note)
        self.assertIn(f"B0 LB {rows['B0']['lower_bound']}", spec.note)
        self.assertIn(f"B2 LB {rows['B2']['lower_bound']}", spec.note)
        self.assertIn(f"B2 UB {rows['B2']['upper_bound']}", spec.note)
        self.assertIn(f"B2 gap {rows['B2']['gap_percent']:.6f} percent", spec.note)
        self.assertIn("selector width 6 versus analytical domain 9", spec.note)
        self.assertIn("no B1 truth", spec.note)
        self.assertIn("negative scale evidence", spec.note)

        item = next(
            row
            for row in build_trans_readiness_matrix(ROOT)
            if row.requirement == "PGLib case30 budgeted pilot"
        )
        self.assertEqual(item.evidence_status, "PARTIAL")
        self.assertEqual(
            overall_readiness_verdict(build_trans_readiness_matrix(ROOT)),
            "not_ready_for_trans_submission",
        )

    def test_case30_referenced_b5_readiness_is_partial_and_json_backed(self):
        raw = json.loads(
            (
                ROOT
                / "results/experiments/"
                "pglib_case30_pst2_comparators_referenced-b5.json"
            ).read_text(encoding="utf-8")
        )
        row, = raw["rows"]
        spec = next(
            item
            for item in READINESS_SPECS
            if item.requirement == "PGLib case30 referenced B5 anytime gate"
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(row["tap_vector"], [1, -1])
        self.assertEqual(spec.state, "partial")
        self.assertTrue(spec.blocking)
        self.assertIn(str(row["upper_bound"]), spec.note)
        self.assertIn(str(row["lower_bound"]), spec.note)
        self.assertIn(f"gap {row['gap_percent']:.6f} percent", spec.note)
        self.assertIn(
            f"{row['cuts_by_family']['obbt_solver_failure']} of "
            f"{row['obbt_problems']} node OBBT solves",
            spec.note,
        )

        item = next(
            entry
            for entry in build_trans_readiness_matrix(ROOT)
            if entry.requirement == "PGLib case30 referenced B5 anytime gate"
        )
        self.assertEqual(item.evidence_status, "PARTIAL")

    def test_case30_budgeted_b1_truth_audit_is_partial_and_json_backed(self):
        raw = json.loads(
            (
                ROOT
                / "results/experiments/"
                "pglib_case30_pst2_comparators_referenced-b1-60s.json"
            ).read_text(encoding="utf-8")
        )
        audit = raw["truth_tap_audit"]
        spec = next(
            item
            for item in READINESS_SPECS
            if item.requirement == "PGLib case30 budgeted B1 truth audit"
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertIsNone(raw["truth_tap_vector"])
        self.assertEqual(spec.state, "partial")
        self.assertFalse(spec.blocking)
        self.assertIn(str(audit["upper_bound"]), spec.note)
        self.assertIn(str(audit["lower_bound"]), spec.note)
        self.assertIn(f"gap {audit['gap_percent']:.6f} percent", spec.note)
        self.assertIn("Top-level truth remains null", spec.note)

        item = next(
            entry
            for entry in build_trans_readiness_matrix(ROOT)
            if entry.requirement == "PGLib case30 budgeted B1 truth audit"
        )
        self.assertEqual(item.evidence_status, "PARTIAL")

    def test_case30_scheme_a_truth_closure_is_complete_and_json_backed(self):
        raw = json.loads(
            (
                ROOT
                / "results/experiments/"
                "pglib_case30_pst2_truth_closure_scheme-a.json"
            ).read_text(encoding="utf-8")
        )
        audit = raw["truth_tap_audit"]
        spec = next(
            item
            for item in READINESS_SPECS
            if item.requirement
            == "PGLib case30 Scheme-A strict B1 truth closure"
        )

        self.assertEqual(raw["status"], "PASS")
        self.assertEqual(audit["certified_truth_tap_vector"], [1, -1])
        self.assertTrue(audit["objective_gap_closed"])
        self.assertTrue(audit["tap_identity_certified"])
        self.assertEqual(spec.state, "complete")
        self.assertFalse(spec.blocking)
        self.assertIn(str(audit["upper_bound"]), spec.note)
        self.assertIn(str(audit["lower_bound"]), spec.note)

        item = next(
            entry
            for entry in build_trans_readiness_matrix(ROOT)
            if entry.requirement
            == "PGLib case30 Scheme-A strict B1 truth closure"
        )
        self.assertEqual(item.evidence_status, "PASS")

    def test_case30_b1_candidate_refinement_is_superseded(self):
        raw = json.loads(
            (
                ROOT
                / "results/experiments/"
                "pglib_case30_pst2_truth_refinement_300s.json"
            ).read_text(encoding="utf-8")
        )
        spec = next(
            item
            for item in READINESS_SPECS
            if item.requirement == "PGLib case30 B1 candidate refinement"
        )

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertIsNone(raw["certified_truth_tap_vector"])
        self.assertEqual(spec.state, "partial")
        self.assertFalse(spec.blocking)
        self.assertIn(str(raw["lower_bound"]), spec.note)
        self.assertIn(str(raw["upper_bound"]), spec.note)
        best_tap = "(" + ",".join(
            str(value) for value in raw["best_feasible_tap_vector"]
        ) + ")"
        self.assertIn(best_tap, spec.note)
        self.assertIn(f"{raw['gap_percent']:.6f} percent", spec.note)


if __name__ == "__main__":
    unittest.main()
