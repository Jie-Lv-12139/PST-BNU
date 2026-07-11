import json
import unittest

from pst_decomp.meshed_topology_gate import (
    build_chorded_mesh_case,
    render_meshed_topology_gate_report,
    run_meshed_topology_gate,
)
from pst_decomp.ring_cycle_topology import find_ring_cycle_basis, find_ring_sdp_cycles


class MeshedTopologyGateTests(unittest.TestCase):
    def test_case_uses_scalable_cycle_basis_and_zero_tap_cost(self):
        case = build_chorded_mesh_case()

        self.assertEqual(case.bus_count, 4)
        self.assertEqual(case.branch_count, 5)
        self.assertEqual(case.cycle_family_mode, "cycle_basis")
        self.assertEqual(case.tap_weight, 0.0)
        self.assertEqual(case.angle_weight, 0.0)
        self.assertEqual(case.step_deg, 0.1)
        self.assertEqual(len(find_ring_cycle_basis(case)), 2)
        self.assertEqual(len(find_ring_sdp_cycles(case)), 3)
        self.assertEqual(sum(branch.has_pst for branch in case.branches), 1)
        self.assertTrue(case.branches[1].has_pst)

    def test_full_meshed_path_closes_demo_exactness_but_trans_readiness_stays_partial(self):
        result = run_meshed_topology_gate()

        self.assertEqual(result.active_path_status, "PASS")
        self.assertEqual(result.relative_gap_status, "PASS")
        self.assertEqual(result.topology_gate_status, "PASS")
        self.assertEqual(result.trans_readiness_status, "PARTIAL")
        self.assertEqual(result.ac_truth.best_tap, -1)
        self.assertEqual(result.benders.best_tap, result.ac_truth.best_tap)
        self.assertGreater(result.benders.lower_bound, 0.0)
        self.assertIn(
            result.benders.parametric_perspective_floor_status,
            {"PASS", "PASS_WITH_SOLVER_WARNING"},
        )
        self.assertIn(
            result.benders.parametric_perspective_obbt_status,
            {"PASS", "PASS_WITH_SOLVER_WARNING"},
        )
        self.assertEqual(result.benders.parametric_perspective_obbt_cut_count, 32)
        self.assertEqual(result.benders.status, "COMPLETE")
        self.assertEqual(
            result.benders.active_ring_kocuk_luo_solver_backed_closure_status,
            "PASS",
        )
        self.assertTrue(result.benders.benders_gap_closed)
        self.assertLess(result.ac_truth.max_residual, 1e-8)
        self.assertEqual(result.cycle_basis_count, 2)
        self.assertEqual(result.all_simple_cycle_count, 3)
        self.assertTrue(
            all(
                oracle.cycle_callback_scheduler_status
                == "KOCUK_CONFIGURED_CYCLE_BASIS_THREE_CYCLE_SUBFAMILY_SCHEDULER"
                and oracle.sdp_cycle_callback_scheduler_status
                == "KOCUK_CONFIGURED_CYCLE_BASIS_SDP_CALLBACK_SCHEDULER"
                and oracle.solved_node_count >= 1
                for oracle_group in result.benders.scenario_oracles
                for oracle in oracle_group
            )
        )
        self.assertGreaterEqual(
            result.benders.second_stage_branching_certificate_solved_nodes,
            3,
        )
        self.assertGreaterEqual(result.relative_benders_gap_percent, 0.0)
        self.assertLessEqual(result.relative_benders_gap_percent, 0.1)
        self.assertLess(len(set(result.benders.evaluated_taps)), len(result.case.tap_values))

        raw = json.loads(result.to_json())
        self.assertEqual(raw["case"]["tap_weight"], 0.0)
        self.assertEqual(raw["method"]["perspective_core_weight"], 0.99)
        self.assertEqual(raw["result"]["best_tap"], -1)
        self.assertEqual(raw["result"]["trans_readiness_status"], "PARTIAL")
        self.assertGreater(raw["result"]["parametric_perspective_floor"], 0.0)
        self.assertTrue(raw["result"]["absolute_tolerance_benders_gap_closed"])
        self.assertNotIn("benders_gap_closed", raw["result"])
        self.assertNotIn("active_solver_backed_closure_status", raw["result"])

        report = render_meshed_topology_gate_report(result)
        self.assertIn("Status: PASS", report)
        self.assertIn("Active Path: PASS", report)
        self.assertIn("Relative Gap Gate: PASS", report)
        self.assertIn("Topology Gate: PASS", report)
        self.assertIn("Trans Readiness: PARTIAL", report)
        self.assertIn("KOCUK_CONFIGURED_CYCLE_BASIS_FAMILY_SCHEDULER", report)
        self.assertIn("not a publication-scale performance result", report)
        self.assertIn("solver-backed exactness gate passes", report)
        self.assertIn("does not establish publication-scale performance", report)


if __name__ == "__main__":
    unittest.main()
