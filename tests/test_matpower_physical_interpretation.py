import unittest

from pst_decomp.matpower_acopf import MatpowerACOPFResult
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import MatpowerPSTCase, PSTDevice
from pst_decomp.matpower_physical_interpretation import (
    build_fixed_tap_physical_snapshot,
    compare_fixed_tap_physical_snapshots,
)


class MatpowerPhysicalInterpretationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        network = load_pglib_case(
            "data/pglib/v23.07/pglib_opf_case14_ieee.m"
        )
        cls.study = MatpowerPSTCase(
            network,
            tuple(
                PSTDevice(branch, (-1, 0, 1), 1.0)
                for branch in (1, 2, 0, 3)
            ),
        )

    def test_snapshot_reconstructs_branch_losses_and_pst_metrics(self):
        result = _result(
            self.study,
            tap_vector=(0, 0, 0, 0),
            objective=100.0,
            pg_mw=(274.9771369951127, 0.0, 0.0, 0.0, 0.0),
            vm=(
                1.06, 1.032468119389419, 1.006656260977241,
                1.007057032483898, 1.009737572168304, 1.06,
                1.042435276506569, 1.06, 1.039354364993852,
                1.035451261908653, 1.044035411406046,
                1.044557096570917, 1.039227971326659,
                1.021055616579082,
            ),
            va_deg=(
                0.0, -6.006727323035415, -13.915342794597267,
                -11.22370203796804, -9.598324716672767,
                -15.234839925942811, -14.309757564788923,
                -14.309757564788924, -15.917582980468897,
                -16.086950127108054, -15.791041319971304,
                -16.107487156104657, -16.180576769761828,
                -17.059461802415527,
            ),
        )

        snapshot = build_fixed_tap_physical_snapshot(self.study, result)

        self.assertEqual(len(snapshot.pst_branches), 4)
        self.assertEqual(
            tuple(row.branch_index for row in snapshot.pst_branches),
            (1, 2, 0, 3),
        )
        self.assertAlmostEqual(snapshot.branch_active_loss_mw, 15.977136995, 6)
        self.assertAlmostEqual(
            snapshot.generation_minus_load_mw,
            snapshot.branch_active_loss_mw,
            6,
        )
        self.assertEqual(snapshot.maximum_loading_branch_index, 1)
        self.assertEqual(snapshot.active_generator_count, 1)

    def test_comparison_reports_loss_and_flow_rerouting(self):
        baseline_result = _result(
            self.study,
            tap_vector=(0, 0, 0, 0),
            objective=2178.080428260151,
            pg_mw=(274.9771369951127, 0.0, 0.0, 0.0, 0.0),
            vm=(
                1.06, 1.032468119389419, 1.006656260977241,
                1.007057032483898, 1.009737572168304, 1.06,
                1.042435276506569, 1.06, 1.039354364993852,
                1.035451261908653, 1.044035411406046,
                1.044557096570917, 1.039227971326659,
                1.021055616579082,
            ),
            va_deg=(
                0.0, -6.006727323035415, -13.915342794597267,
                -11.22370203796804, -9.598324716672767,
                -15.234839925942811, -14.309757564788923,
                -14.309757564788924, -15.917582980468897,
                -16.086950127108054, -15.791041319971304,
                -16.107487156104657, -16.180576769761828,
                -17.059461802415527,
            ),
        )
        selected_result = _result(
            self.study,
            tap_vector=(-1, -1, 1, 1),
            objective=2176.139429978297,
            pg_mw=(274.7320908785737, 0.0, 0.0, 0.0, 0.0),
            vm=(
                1.06, 1.033008138185221, 1.007182909019291,
                1.007403583859266, 1.009679153505048, 1.06,
                1.042529517151283, 1.06, 1.039348001890696,
                1.035431088314801, 1.044008996927357,
                1.044567641688339, 1.039212676978939,
                1.021041397388661,
            ),
            va_deg=(
                0.0, -6.650116465463276, -13.986653813922189,
                -11.704771867530791, -9.90787710375169,
                -15.596535488527701, -14.760742869666114,
                -14.760742869666117, -16.353463022307437,
                -16.50978609705177, -16.183763024244442,
                -16.474288079058812, -16.552706238452714,
                -17.46762907885647,
            ),
        )
        baseline = build_fixed_tap_physical_snapshot(
            self.study,
            baseline_result,
        )
        selected = build_fixed_tap_physical_snapshot(
            self.study,
            selected_result,
        )

        comparison = compare_fixed_tap_physical_snapshots(baseline, selected)

        self.assertLess(comparison.objective_change, 0.0)
        self.assertAlmostEqual(
            comparison.branch_active_loss_change_mw,
            -0.2450461165,
            6,
        )
        self.assertGreater(comparison.pst_from_active_power_changes_mw[0], 0.0)
        self.assertGreater(comparison.pst_from_active_power_changes_mw[1], 0.0)
        self.assertLess(comparison.pst_from_active_power_changes_mw[2], 0.0)
        self.assertLess(comparison.pst_from_active_power_changes_mw[3], 0.0)


def _result(study, *, tap_vector, objective, pg_mw, vm, va_deg):
    return MatpowerACOPFResult(
        status="OPTIMAL",
        tap_vector=tap_vector,
        objective=objective,
        lower_bound=objective - 1e-5,
        relative_gap=1e-8,
        runtime_seconds=1.0,
        pg_mw=pg_mw,
        qg_mvar=tuple(0.0 for _ in study.network.generators),
        vm=vm,
        va_deg=va_deg,
        branch_from_mva=tuple(0.0 for _ in study.network.branches),
        branch_to_mva=tuple(0.0 for _ in study.network.branches),
        max_power_balance_residual_mva=1e-12,
        max_limit_violation=0.0,
        solver_status_code=2,
    )


if __name__ == "__main__":
    unittest.main()
