import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from pst_decomp.matpower_acopf import MatpowerACOPFResult
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import cycle_branch_indices
from pst_decomp.matpower_publication_study import (
    build_publication_study,
    eligible_pst_branch_indices,
)


PGLIB_DIR = Path("data/pglib/v23.07")


class MatpowerPublicationStudyTests(unittest.TestCase):
    @staticmethod
    def _baseline_result(
        status="OPTIMAL",
        *,
        relative_gap=0.0,
        runtime_seconds=12.5,
        residual=0.0,
        limit_violation=0.0,
    ):
        network = load_pglib_case(PGLIB_DIR / "pglib_opf_case14_ieee.m")
        return MatpowerACOPFResult(
            status=status,
            tap_vector=(0,),
            objective=100.0,
            lower_bound=100.0 * (1.0 - relative_gap),
            relative_gap=relative_gap,
            runtime_seconds=runtime_seconds,
            pg_mw=tuple(0.0 for _ in network.generators),
            qg_mvar=tuple(0.0 for _ in network.generators),
            vm=tuple(1.0 for _ in network.buses),
            va_deg=tuple(0.0 for _ in network.buses),
            branch_from_mva=tuple(float(index + 1) for index in range(len(network.branches))),
            branch_to_mva=tuple(float(index + 1) for index in range(len(network.branches))),
            max_power_balance_residual_mva=residual,
            max_limit_violation=limit_violation,
            solver_status_code=0,
        )

    def test_case14_and_case30_are_hash_verified_v2307_inputs(self):
        case14 = load_pglib_case(PGLIB_DIR / "pglib_opf_case14_ieee.m")
        case30 = load_pglib_case(PGLIB_DIR / "pglib_opf_case30_ieee.m")

        self.assertEqual((len(case14.buses), case14.cycle_rank), (14, 7))
        self.assertEqual((len(case30.buses), case30.cycle_rank), (30, 12))
        self.assertEqual(case14.dataset_version, "v23.07")
        self.assertEqual(case30.dataset_version, "v23.07")

    def test_public_eligible_branch_validation_matches_physical_rule(self):
        network = load_pglib_case(PGLIB_DIR / "pglib_opf_case30_ieee.m")
        eligible = eligible_pst_branch_indices(network)
        cycle_indices = frozenset(cycle_branch_indices(network))

        self.assertTrue(eligible)
        for index in eligible:
            branch = network.branches[index]
            self.assertIn(index, cycle_indices)
            self.assertGreater(branch.status, 0)
            self.assertGreater(branch.rate_a_mva, 0.0)
            self.assertAlmostEqual(branch.effective_ratio, 1.0)
            self.assertAlmostEqual(branch.angle_deg, 0.0)

    def test_zero_tap_loading_rule_returns_nontransformer_cycle_edges(self):
        publication = build_publication_study(
            PGLIB_DIR / "pglib_opf_case14_ieee.m",
            pst_count=2,
            tap_values=(-1, 0, 1),
        )

        self.assertEqual(publication.placement.rule, "zero_tap_ac_loading")
        self.assertEqual(publication.placement.information_scope, "zero_tap_ac_only")
        self.assertEqual(publication.baseline_ac.tap_vector, (0,))
        self.assertEqual(len(publication.study.pst_devices), 2)
        self.assertEqual(
            publication.placement.selected_branch_indices,
            tuple(score.branch_index for score in publication.placement.scores[:2]),
        )
        self.assertTrue(publication.placement.scores)
        loading_scores = tuple(score.loading_ratio for score in publication.placement.scores)
        self.assertEqual(loading_scores, tuple(sorted(loading_scores, reverse=True)))
        cycle_indices = frozenset(cycle_branch_indices(publication.study.network))
        for device in publication.study.pst_devices:
            branch = publication.study.network.branches[device.branch_index]
            self.assertIn(device.branch_index, cycle_indices)
            self.assertGreater(branch.rate_a_mva, 0.0)
            self.assertAlmostEqual(branch.effective_ratio, 1.0)
            self.assertAlmostEqual(branch.angle_deg, 0.0)

    def test_invalid_publication_study_inputs_fail_fast(self):
        case_path = PGLIB_DIR / "pglib_opf_case14_ieee.m"

        with self.assertRaisesRegex(ValueError, "PST count"):
            build_publication_study(case_path, pst_count=0, tap_values=(-1, 0, 1))
        with self.assertRaisesRegex(ValueError, "tap domain"):
            build_publication_study(case_path, pst_count=1, tap_values=(0, 1))

    def test_default_policy_still_rejects_time_limited_placement_incumbent(self):
        baseline = self._baseline_result(
            "TIME_LIMIT_WITH_SOLUTION",
            relative_gap=0.02,
        )

        with patch(
            "pst_decomp.matpower_publication_study.solve_fixed_tap_acopf",
            return_value=baseline,
        ):
            with self.assertRaisesRegex(ValueError, "did not close"):
                build_publication_study(
                    PGLIB_DIR / "pglib_opf_case14_ieee.m",
                    pst_count=2,
                    tap_values=(-1, 0, 1),
                )

    def test_pilot_policy_accepts_only_physically_audited_incumbents(self):
        accepted = (
            "OPTIMAL",
            "TIME_LIMIT_WITH_SOLUTION",
            "SUBOPTIMAL_WITH_SOLUTION",
        )
        for status in accepted:
            with self.subTest(status=status):
                baseline = self._baseline_result(
                    status,
                    relative_gap=0.0123,
                    runtime_seconds=45.6,
                    residual=2.5e-8,
                    limit_violation=4.0e-8,
                )
                with patch(
                    "pst_decomp.matpower_publication_study.solve_fixed_tap_acopf",
                    return_value=baseline,
                ) as solve_ac:
                    publication = build_publication_study(
                        PGLIB_DIR / "pglib_opf_case14_ieee.m",
                        pst_count=2,
                        tap_values=(-1, 0, 1),
                        placement_baseline_policy="feasible_incumbent_pilot",
                        baseline_time_limit_seconds=47.25,
                    )

                self.assertEqual(
                    solve_ac.call_args.kwargs["time_limit_seconds"],
                    47.25,
                )
                self.assertIn("feasible_incumbent_pilot", publication.placement.rule)
                scope = publication.placement.information_scope
                self.assertIn("feasible_incumbent_not_global_truth", scope)
                self.assertIn(f"baseline_status={status}", scope)
                self.assertIn("baseline_relative_gap=0.0123", scope)
                self.assertIn("baseline_runtime_seconds=45.6", scope)
                self.assertIn("configured_placement_time_limit_seconds=47.25", scope)
                self.assertIn("physical_audit=PASS", scope)
                self.assertIn("max_power_balance_residual_mva=2.5e-08", scope)
                self.assertIn("max_limit_violation=4e-08", scope)
                self.assertIn("physical_audit_tolerance=1e-6", scope)

        rejected = (
            self._baseline_result("INFEASIBLE"),
            self._baseline_result("TIME_LIMIT_WITH_SOLUTION", residual=1e-3),
            self._baseline_result("SUBOPTIMAL_WITH_SOLUTION", limit_violation=1e-3),
            self._baseline_result("TIME_LIMIT_WITH_SOLUTION", residual=float("nan")),
            self._baseline_result(
                "TIME_LIMIT_WITH_SOLUTION",
                limit_violation=float("inf"),
            ),
            replace(
                self._baseline_result("TIME_LIMIT_WITH_SOLUTION"),
                relative_gap=float("nan"),
            ),
            replace(
                self._baseline_result("TIME_LIMIT_WITH_SOLUTION"),
                runtime_seconds=float("inf"),
            ),
        )
        for baseline in rejected:
            with self.subTest(status=baseline.status, residual=baseline.max_power_balance_residual_mva):
                with patch(
                    "pst_decomp.matpower_publication_study.solve_fixed_tap_acopf",
                    return_value=baseline,
                ):
                    with self.assertRaises(ValueError):
                        build_publication_study(
                            PGLIB_DIR / "pglib_opf_case14_ieee.m",
                            pst_count=2,
                            tap_values=(-1, 0, 1),
                            placement_baseline_policy="feasible_incumbent_pilot",
                        )

    def test_strict_policy_metadata_remains_backward_compatible(self):
        baseline = self._baseline_result()
        with patch(
            "pst_decomp.matpower_publication_study.solve_fixed_tap_acopf",
            return_value=baseline,
        ):
            publication = build_publication_study(
                PGLIB_DIR / "pglib_opf_case14_ieee.m",
                pst_count=2,
                tap_values=(-1, 0, 1),
                placement_baseline_policy="strict_optimal",
            )

        self.assertEqual(publication.placement.rule, "zero_tap_ac_loading")
        self.assertEqual(publication.placement.information_scope, "zero_tap_ac_only")

    def test_placement_time_limit_must_be_finite_and_positive_before_solve(self):
        for invalid in (0.0, -1.0, float("nan"), float("inf")):
            with self.subTest(invalid=invalid):
                with patch(
                    "pst_decomp.matpower_publication_study.solve_fixed_tap_acopf"
                ) as solve_ac:
                    with self.assertRaisesRegex(
                        ValueError,
                        "placement time limit must be finite and positive",
                    ):
                        build_publication_study(
                            PGLIB_DIR / "pglib_opf_case14_ieee.m",
                            pst_count=2,
                            tap_values=(-1, 0, 1),
                            baseline_time_limit_seconds=invalid,
                            placement_baseline_policy="feasible_incumbent_pilot",
                        )

                solve_ac.assert_not_called()


if __name__ == "__main__":
    unittest.main()
