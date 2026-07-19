import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pst_decomp.luo_mehrotra_decomposition import ScenarioCut
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_cglp import MatpowerCGLPCertificate, MatpowerCGLPResult
from pst_decomp.matpower_cut_transfer import (
    build_matpower_cut_transfer_matrix,
    build_matpower_matched_cut_family_transfer_matrix,
    render_matpower_matched_cut_family_transfer_matrix,
)
from pst_decomp.matpower_luo_master import MatpowerMasterCut
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice


CASE_PATH = Path("data/pglib/v23.07/pglib_opf_case5_pjm.m")


def cut(constant):
    return ScenarioCut(
        scenario="case5",
        coefficients=(0.0, 0.0, 0.0),
        constant=float(constant),
        leaf_count=1,
        cglp_objective=float(constant),
        node_ids=("leaf_0",),
    )


def cglp(constant):
    return MatpowerCGLPResult(
        scenario_cut=cut(constant),
        certificates=(MatpowerCGLPCertificate(
            node_id="leaf_0",
            sigma_multipliers=(),
            gamma_multipliers=(),
            max_residual=0.0,
        ),),
        max_certificate_residual=0.0,
    )


def master_cut(source, constant):
    return MatpowerMasterCut(
        coefficients=(0.0, 0.0, 0.0),
        constant=float(constant),
        source=source,
        selected_tap_vector=None,
        scenario_names=("case5",),
        probabilities=(1.0,),
        cglp_certificate_count=1,
        max_cglp_certificate_residual=0.0,
        raw_dual_row_count=1,
        missing_dual_row_count=0,
    )


class MatpowerCutTransferTests(unittest.TestCase):
    def setUp(self):
        self.study = MatpowerPSTCase(
            network=load_pglib_case(CASE_PATH),
            pst_devices=(PSTDevice(5, (-1, 0, 1), 1.0),),
        )
        self.targets = ((-1,), (0,), (1,))

    def test_matrix_compares_all_pure_cut_families_without_enumerating(self):
        rows = tuple(
            SimpleNamespace(
                y_reference=self.study.selector_layout.encode(target),
                cglp=cglp(3.0),
                selected_cglp=cglp(4.0),
            )
            for target in self.targets
        )
        pool = SimpleNamespace(rows=rows)
        master = MatpowerMasterCut(
            coefficients=(0.0, 0.0, 0.0),
            constant=0.5,
            source="initial",
            selected_tap_vector=None,
            scenario_names=("case5",),
            probabilities=(1.0,),
            cglp_certificate_count=0,
            max_cglp_certificate_residual=0.0,
            raw_dual_row_count=0,
            missing_dual_row_count=0,
        )
        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("cut-transfer audit enumerated taps"),
        ):
            matrix = build_matpower_cut_transfer_matrix(
                self.study,
                (0,),
                self.targets,
                source_baseline_cut=cut(1.0),
                source_pareto_cuts=tuple(
                    (target, cut(2.0)) for target in self.targets
                ),
                partition_reference_pool=pool,
                initial_master_cuts=(master,),
                global_floor=0.0,
                truth_objectives=tuple(
                    (target, 10.0) for target in self.targets
                ),
            )

        self.assertEqual(matrix.status, "PASS")
        self.assertTrue(matrix.truth_complete)
        self.assertTrue(matrix.selected_cut_complete)
        self.assertEqual(matrix.max_truth_violation, 0.0)
        self.assertEqual(len(matrix.entries), 3)
        self.assertTrue(all(row.source_pareto_lift == 1.0 for row in matrix.entries))
        self.assertTrue(
            all(row.partition_baseline_lift == 2.5 for row in matrix.entries)
        )
        self.assertTrue(
            all(row.partition_pareto_lift == 3.5 for row in matrix.entries)
        )

    def test_missing_selected_family_keeps_matrix_partial(self):
        matrix = build_matpower_cut_transfer_matrix(
            self.study,
            (0,),
            self.targets,
            source_baseline_cut=cut(1.0),
            truth_objectives=tuple((target, 10.0) for target in self.targets),
            global_floor=0.0,
        )

        self.assertEqual(matrix.status, "PARTIAL")
        self.assertFalse(matrix.selected_cut_complete)

    def test_matrix_audits_source_current_and_core_pareto_envelope(self):
        partition_pool = SimpleNamespace(rows=tuple(
            SimpleNamespace(
                y_reference=self.study.selector_layout.encode(target),
                cglp=cglp(3.0),
                selected_cglp=None,
            )
            for target in self.targets
        ))
        source_pool = SimpleNamespace(rows=(
            SimpleNamespace(
                reference_id="current_master",
                cglp=cglp(2.0),
            ),
            SimpleNamespace(
                reference_id="product_simplex_core",
                cglp=cglp(4.0),
            ),
        ))
        fractional_pool = SimpleNamespace(rows=(
            SimpleNamespace(
                reference_id="product_simplex_core",
                cglp=cglp(5.0),
            ),
        ))
        matrix = build_matpower_cut_transfer_matrix(
            self.study,
            (0,),
            self.targets,
            source_baseline_cut=cut(1.0),
            partition_reference_pool=partition_pool,
            source_reference_pool=source_pool,
            fractional_reanchor_pool=fractional_pool,
            truth_objectives=tuple(
                (target, 10.0) for target in self.targets
            ),
            global_floor=0.5,
        )

        self.assertEqual(matrix.status, "PASS")
        self.assertTrue(matrix.selected_cut_complete)
        self.assertTrue(matrix.source_reference_family_complete)
        self.assertTrue(matrix.fractional_reanchor_family_complete)
        self.assertTrue(all(
            row.source_current_pareto_value == 2.0
            and row.source_core_pareto_value == 4.0
            and row.source_reference_envelope_value == 4.0
            and row.fractional_reanchor_envelope_value == 5.0
            and row.full_transfer_value == 5.0
            and row.source_reference_lift == 3.0
            and row.fractional_reanchor_lift == 4.5
            and row.full_transfer_lift == 4.5
            for row in matrix.entries
        ))

    def test_matched_full_run_matrix_proves_unvisited_family_lift(self):
        full_result = SimpleNamespace(
            status="PASS",
            termination_reason="gap_tolerance",
            strict_luo_status="PASS",
            integrated_kocuk_luo_status="PASS",
            branching_certificate_status="PASS",
            branching_certificate_solved_nodes=3,
            certificate_runtime_seconds=0.25,
            best_tap_vector=(0,),
            lower_bound=10.0,
            upper_bound=10.0,
            relative_gap=0.0,
            partition_transfer_mode="full",
            cuts=(
                master_cut("luo_bnu_cglp_m_leaf_parametric_refinement", 1.0),
                master_cut(
                    "luo_bnu_cglp_m_partition_reference_baseline",
                    2.0,
                ),
                master_cut(
                    "luo_bnu_cglp_m_partition_dual_feasible_core_reference",
                    3.0,
                ),
                master_cut(
                    "luo_bnu_cglp_m_partition_core_reanchored_baseline",
                    4.0,
                ),
            ),
            evaluated_tap_vectors=((0,),),
            partition_reference_tap_vectors=((0,),),
            partition_reference_failure_count=0,
            partition_reference_selection_failure_count=0,
            partition_reference_selection_fallback_count=0,
            scenario_count=1,
            oracles=(SimpleNamespace(
                scenario_name="nominal",
                tap_vector=(0,),
                upper_bound=10.0,
                ac_balance_residual=1e-9,
                ac_limit_violation=0.0,
            ),),
            active_path_materialized_tap_vectors=False,
            active_path_uses_exhaustive_truth=False,
        )

        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("matched transfer matrix enumerated taps"),
        ):
            matrix = build_matpower_matched_cut_family_transfer_matrix(
                self.study,
                full_result,
                self.targets,
                truth_objectives=tuple(
                    (target, 10.0 if target == (0,) else 11.0)
                    for target in self.targets
                ),
                require_branching_certificate=True,
                require_selected_tap_ac_checks=True,
            )

        self.assertEqual(matrix.status, "PASS")
        self.assertEqual(matrix.unvisited_strength_status, "PASS")
        self.assertEqual(matrix.pareto_contribution_status, "PASS")
        self.assertEqual(matrix.branching_certificate_status, "PASS")
        self.assertEqual(matrix.branching_certificate_solved_nodes, 3)
        self.assertEqual(matrix.selected_tap_ac_status, "PASS")
        self.assertEqual(matrix.selected_tap_ac_balance_residual, 1e-9)
        self.assertEqual(matrix.unvisited_target_count, 2)
        self.assertEqual(matrix.pareto_positive_unvisited_count, 2)
        self.assertEqual(matrix.fractional_positive_unvisited_count, 2)
        self.assertEqual(matrix.full_positive_unvisited_count, 2)
        self.assertEqual(matrix.max_truth_violation, 0.0)
        self.assertTrue(matrix.matches_independent_truth)
        self.assertEqual(matrix.best_tap_vector, (0,))
        self.assertEqual(matrix.truth_best_tap_vector, (0,))
        self.assertEqual(matrix.full_oracle_distinct_tap_count, 1)
        self.assertAlmostEqual(matrix.full_oracle_fraction, 1.0 / 3.0)
        self.assertTrue(all(
            entry.partition_baseline_lift == 1.0
            and entry.pareto_lift == 2.0
            and entry.fractional_lift == 3.0
            and entry.full_lift == 3.0
            for entry in matrix.entries
        ))
        self.assertIn("Unvisited strength status: PASS", (
            render_matpower_matched_cut_family_transfer_matrix(matrix)
        ))
        self.assertIn('"unvisited_strength_status": "PASS"', matrix.to_json())

        full_result.branching_certificate_status = "PARTIAL"
        missing_certificate = build_matpower_matched_cut_family_transfer_matrix(
            self.study,
            full_result,
            self.targets,
            truth_objectives=tuple(
                (target, 10.0 if target == (0,) else 11.0)
                for target in self.targets
            ),
            require_branching_certificate=True,
            require_selected_tap_ac_checks=True,
        )
        self.assertEqual(missing_certificate.status, "PARTIAL")

        full_result.branching_certificate_status = "PASS"
        full_result.oracles = ()
        missing_ac = build_matpower_matched_cut_family_transfer_matrix(
            self.study,
            full_result,
            self.targets,
            truth_objectives=tuple(
                (target, 10.0 if target == (0,) else 11.0)
                for target in self.targets
            ),
            require_branching_certificate=True,
            require_selected_tap_ac_checks=True,
        )
        self.assertEqual(missing_ac.status, "PARTIAL")
        self.assertEqual(missing_ac.selected_tap_ac_status, "NOT_AUDITED")


if __name__ == "__main__":
    unittest.main()
