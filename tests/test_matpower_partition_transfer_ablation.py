import json
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from pst_decomp.matpower_luo import PARTITION_TRANSFER_MODES, MatpowerMasterCut
from pst_decomp.matpower_network import MatpowerPSTCase
from pst_decomp.matpower_partition_transfer_ablation import (
    HYBRID_THEORY_PURITY_STATUS,
    load_partition_transfer_truth_reference,
    render_matpower_partition_transfer_ablation,
    run_matpower_partition_transfer_ablation,
)
from pst_decomp.pglib_small_case_matrix import build_named_publication_study


REFERENCE = Path("results/experiments/pglib_case5_pst2_comparators.json")


class MatpowerPartitionTransferAblationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_named_publication_study(
            "case5",
            pst_count=2,
            tap_values=(-1, 0, 1),
            placement_reference_artifact=REFERENCE,
        ).study
        cls.truth = load_partition_transfer_truth_reference(
            cls.study,
            REFERENCE,
        )

    def test_truth_reference_is_identity_checked_and_nonzero(self):
        payload = json.loads(REFERENCE.read_text(encoding="utf-8"))

        self.assertEqual(self.truth.truth_tap_vector, (-1, 1))
        self.assertEqual(
            self.truth.truth_objective,
            payload["truth_objective"],
        )
        self.assertTrue(any(self.truth.truth_tap_vector))
        self.assertEqual(len(self.truth.artifact_sha256), 64)

    def test_registered_ablation_is_family_isolated_and_noncartesian(self):
        study = self.study
        targets = study.tap_vectors()
        calls = []

        def cut(source, constant):
            return MatpowerMasterCut(
                coefficients=(0.0,) * study.selector_layout.width,
                constant=constant,
                source=source,
                selected_tap_vector=None,
                scenario_names=("load_0_1",),
                probabilities=(1.0,),
                cglp_certificate_count=1,
                max_cglp_certificate_residual=0.0,
                raw_dual_row_count=1,
                missing_dual_row_count=0,
            )

        def solve_luo(_study, **kwargs):
            mode = kwargs["partition_transfer_mode"]
            calls.append((mode, kwargs["partition_reference_max_rounds"]))
            cuts = (
                cut(
                    "luo_bnu_cglp_m_leaf_parametric_refinement",
                    1.0,
                ),
            )
            baseline_count = 0
            pareto_count = 0
            fractional_count = 0
            if mode != "baseline":
                cuts += (
                    cut(
                        "luo_bnu_cglp_m_partition_reference_baseline",
                        1.5,
                    ),
                )
                baseline_count = 1
            if mode in {"pareto", "full"}:
                cuts += (
                    cut(
                        "luo_bnu_cglp_m_partition_source_anchor_"
                        "current_pareto",
                        2.0,
                    ),
                    cut(
                        "luo_bnu_cglp_m_partition_source_anchor_core_pareto",
                        2.5,
                    ),
                )
                pareto_count = 2
            if mode in {"fractional", "full"}:
                cuts += (
                    cut(
                        "luo_bnu_cglp_m_partition_core_reanchored_baseline",
                        3.0,
                    ),
                )
                fractional_count = 1
            evaluated = (
                targets
                if mode == "baseline"
                else ((0, 0), self.truth.truth_tap_vector)
            )
            references = (
                ()
                if mode == "baseline"
                else (
                    self.truth.truth_tap_vector,
                    (1, -1),
                )
                if mode != "full"
                else (self.truth.truth_tap_vector,)
            )
            combined = len(frozenset(evaluated) | frozenset(references))
            return SimpleNamespace(
                status="PASS",
                strict_luo_status="PASS",
                integrated_kocuk_luo_status="PASS",
                best_tap_vector=self.truth.truth_tap_vector,
                lower_bound=self.truth.truth_objective,
                upper_bound=self.truth.truth_objective,
                relative_gap=0.0,
                termination_reason="gap_tolerance",
                master_iteration_count=2,
                evaluated_tap_vectors=evaluated,
                partition_reference_tap_vectors=references,
                partition_reference_distinct_tap_count=len(
                    frozenset(references)
                ),
                full_oracle_and_reference_distinct_tap_count=combined,
                full_oracle_and_reference_tap_fraction=(
                    combined / study.tap_vector_count
                ),
                partition_reference_round_count=len(references),
                partition_baseline_master_cut_count=baseline_count,
                partition_pareto_master_cut_count=pareto_count,
                partition_fractional_reanchor_master_cut_count=(
                    fractional_count
                ),
                partition_reference_leaf_solve_count=10,
                partition_reference_failure_count=0,
                partition_reference_selection_failure_count=0,
                partition_reference_selection_fallback_count=0,
                active_path_materialized_tap_vectors=False,
                active_path_uses_exhaustive_truth=False,
                wall_seconds=1.0,
                cuts=cuts,
                oracles=tuple(object() for _tap in evaluated),
            )

        with patch.object(
            MatpowerPSTCase,
            "tap_vectors",
            side_effect=AssertionError("M ablation enumerated tap products"),
        ):
            result = run_matpower_partition_transfer_ablation(
                study,
                truth_reference=self.truth,
                target_tap_vectors=targets,
                initial_tap_vector=(0, 0),
                solve_luo=solve_luo,
            )

        self.assertEqual(
            tuple(mode for mode, _rounds in calls),
            PARTITION_TRANSFER_MODES,
        )
        self.assertEqual(calls[0], ("baseline", 0))
        self.assertTrue(all(rounds == 12 for _mode, rounds in calls[1:]))
        self.assertEqual(result.status, "PASS")
        self.assertEqual(result.family_isolation_status, "PASS")
        self.assertEqual(result.hybrid_status, HYBRID_THEORY_PURITY_STATUS)
        self.assertTrue(result.all_modes_match_truth)
        self.assertTrue(result.full_method_oracle_fraction_pass)
        self.assertTrue(result.full_method_oracle_reduction_pass)
        self.assertTrue(result.full_method_combined_pure_fraction_pass)
        row_map = {row.mode: row for row in result.rows}
        self.assertEqual(row_map["baseline"].partition_baseline_cut_count, 0)
        self.assertEqual(row_map["pareto"].partition_fractional_cut_count, 0)
        self.assertEqual(row_map["fractional"].partition_pareto_cut_count, 0)
        self.assertEqual(row_map["full"].combined_pure_tap_count, 2)
        self.assertEqual(
            row_map["full"].partition_reference_selection_fallback_count,
            0,
        )
        self.assertTrue(all(target.full_lift == 2.0 for target in result.targets))

        record = json.loads(result.to_json())
        report = render_matpower_partition_transfer_ablation(result)
        self.assertEqual(record["status"], "PASS")
        self.assertEqual(len(record["rows"]), 4)
        self.assertIn("NOT_RUN_THEORY_PURITY", report)
        self.assertIn("not evidence", report)


if __name__ == "__main__":
    unittest.main()
