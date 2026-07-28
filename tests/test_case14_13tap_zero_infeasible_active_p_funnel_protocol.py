import hashlib
import json
import unittest
from pathlib import Path

from experiments.case14_independent_pq_ac_support import (
    build_case14_independent_pq_study,
)
from pst_decomp.case14_congestion_protocol import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_active_p_funnel_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_active_p_funnel.py"
)
ENDPOINT_REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_active_p_endpoint_preregistration.json"
)
ENDPOINT_RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_active_p_endpoint.py"
)
SCALE_REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_active_scale_ladder_preregistration.json"
)
SCALE_RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_active_scale_ladder.py"
)
SCALE_RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_active_scale_ladder_training_v1.json"
)


class Case14ZeroInfeasibleActivePFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_physical_scope_and_noncartesian_budget_are_frozen(self):
        physical = self.registration["physical_scope"]
        self.assertFalse(physical["zero_tap_feasibility_required"])
        self.assertEqual(physical["pst_direct_cost"], 0.0)
        self.assertEqual(physical["positions_per_pst"], 13)
        self.assertEqual(physical["step_degrees"], 2.5)
        self.assertEqual(self.registration["dc_grid"]["profile_count"], 630)
        self.assertEqual(
            self.registration["dc_grid"]["maximum_placement_solve_count"],
            2520,
        )
        self.assertEqual(self.registration["ac_gate"]["maximum_ac_calls"], 64)
        self.assertFalse(
            self.registration["information_firewall"][
                "cartesian_tap_domain_may_be_expanded"
            ]
        )
        self.assertFalse(
            self.registration["information_firewall"]["master_may_run"]
        )

    def test_registered_sources_are_hash_locked(self):
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, source["sha256"])

    def test_runner_does_not_construct_the_tap_product(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn(".tap_vectors(", source)
        self.assertNotIn("itertools.product", source)
        self.assertIn("GO_STRICT_ORDER2_ROOT", source)
        self.assertIn("zero_tap_feasibility_required", source)

    def test_independent_pq_profile_is_case_data_not_a_tap_cost_change(self):
        active = (1.0,) * 14
        reactive = (0.9,) * 14
        study = build_case14_independent_pq_study(
            (0, 1, 2, 7),
            active,
            reactive,
        )
        self.assertEqual(study.tap_vector_count, 13**4)
        self.assertEqual(study.tap_cost((0, 0, 0, 0)), 0.0)
        self.assertTrue(study.network.source_path.endswith("#independent-pq"))
        original_q = tuple(
            bus.qd_mvar / 0.9 for bus in study.network.buses
        )
        self.assertAlmostEqual(
            sum(bus.qd_mvar for bus in study.network.buses),
            0.9 * sum(original_q),
            places=10,
        )

    def test_endpoint_reuses_frozen_candidates_without_new_search(self):
        endpoint = json.loads(ENDPOINT_REGISTRATION.read_text(encoding="utf-8"))
        self.assertEqual(endpoint["candidate_count"], 8)
        self.assertEqual(
            endpoint["ac_gate"]["reactive_elasticities"],
            [0.25, 0.0],
        )
        self.assertEqual(endpoint["ac_gate"]["maximum_ac_calls"], 64)
        self.assertFalse(
            endpoint["information_firewall"]["dc_search_may_run"]
        )
        source = ENDPOINT_RUNNER.read_text(encoding="utf-8")
        self.assertNotIn("solve_dc_opf", source)
        self.assertNotIn(".tap_vectors(", source)

    def test_endpoint_sources_and_no_go_result_are_hash_locked(self):
        endpoint = json.loads(ENDPOINT_REGISTRATION.read_text(encoding="utf-8"))
        rows = endpoint["source_freeze"] + [endpoint["source_result"]]
        for source in rows:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_scale_ladder_is_bounded_and_reuses_frozen_rows(self):
        ladder = json.loads(SCALE_REGISTRATION.read_text(encoding="utf-8"))
        self.assertEqual(ladder["candidate_count"], 8)
        self.assertEqual(ladder["active_scales"], [
            0.9, 0.95, 1.0, 1.05, 1.1, 1.15, 1.2, 1.25
        ])
        self.assertEqual(
            ladder["ac_gate"]["stage_1_maximum_ac_calls"],
            128,
        )
        self.assertEqual(
            ladder["ac_gate"]["stage_2_maximum_ac_calls"],
            16,
        )
        self.assertFalse(ladder["physical_scope"]["new_tap_search"])
        source = SCALE_RUNNER.read_text(encoding="utf-8")
        self.assertNotIn("solve_dc_opf", source)
        self.assertNotIn(".tap_vectors(", source)

    def test_scale_ladder_sources_are_hash_locked(self):
        ladder = json.loads(SCALE_REGISTRATION.read_text(encoding="utf-8"))
        rows = ladder["source_freeze"] + [ladder["source_result"]]
        for source in rows:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_scale_ladder_closes_the_registered_restoration_direction(self):
        result = json.loads(SCALE_RESULT.read_text(encoding="utf-8"))
        self.assertEqual(result["status"], "NO_GO")
        self.assertEqual(result["stage1_ac_call_count"], 128)
        self.assertEqual(result["stage2_ac_call_count"], 0)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertIsNone(result["selected_candidate"])
        for candidate in result["candidate_records"]:
            rows = candidate["scale_rows"]
            zero_scales = [
                row["active_scale"]
                for row in rows
                if row["zero"]["physical_status"] == "PASS"
            ]
            far_scales = [
                row["active_scale"]
                for row in rows
                if row["far"]["physical_status"] == "PASS"
            ]
            self.assertEqual(max(zero_scales), 1.0)
            self.assertLess(max(far_scales, default=0.0), 1.0)
            self.assertFalse(any(
                row["zero_infeasible_far_physical"] for row in rows
            ))


if __name__ == "__main__":
    unittest.main()
