import hashlib
import json
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from experiments.run_case30_13tap_single_recipient_formal_backup import (
    AMENDMENT,
    _checkpoint_from_luo_locals,
    _load_registration,
    _scenario_set,
)
from pst_decomp.matpower_luo import MatpowerLuoIteration
from pst_decomp.pst_13tap_physical import build_preregistered_physical_bundle


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_single_recipient_formal_backup_preregistration.json"
)
EXPECTED_SHA256 = (
    "46bde564e1143d111f18df0242551247a9a0078533be9d4330095016fc720315"
)
EXPECTED_AMENDMENT_SHA256 = (
    "ef5a3fa4a1dffa9e78ff14d088600b7b4632b7e8ec534177e1336dc57efbd975"
)


class Case30SingleRecipientFormalBackupProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.physical = build_preregistered_physical_bundle(
            ROOT / cls.registration["base_physical_protocol"]["path"]
        )

    def test_registration_runner_and_inputs_are_hash_locked(self):
        self.assertEqual(
            hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        (
            registration,
            registration_sha,
            amendment,
            amendment_sha,
        ) = _load_registration()
        self.assertEqual(registration_sha, EXPECTED_SHA256)
        self.assertEqual(amendment_sha, EXPECTED_AMENDMENT_SHA256)
        self.assertEqual(
            hashlib.sha256(AMENDMENT.read_bytes()).hexdigest(),
            EXPECTED_AMENDMENT_SHA256,
        )
        self.assertEqual(
            registration["status"], "FROZEN_BEFORE_FORMAL_EXECUTION"
        )
        self.assertEqual(
            amendment["status"], "FROZEN_BEFORE_CORRECTED_FORMAL_EXECUTION"
        )
        runner = amendment["corrected_runner"]
        self.assertEqual(
            hashlib.sha256((ROOT / runner["path"]).read_bytes()).hexdigest(),
            runner["sha256"],
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )

    def test_formal_factor_and_placement_reconstruct_without_train_input(self):
        study, scenario_set, factors = _scenario_set(
            self.physical,
            self.registration,
            json.loads(AMENDMENT.read_text(encoding="utf-8")),
        )
        self.assertEqual(
            tuple(device.branch_index for device in study.pst_devices),
            (0, 5),
        )
        formal = self.registration["formal_factor"]
        self.assertEqual(len(factors), 30)
        self.assertEqual(
            scenario_set.scenarios[0].factor_sha256,
            "e5ec3634072677d4b8c5aa0bc25918df753a9245eeb0fb35e62516eff163c95e",
        )
        self.assertEqual(
            scenario_set.fingerprint,
            "106e85e340cdd62ef4582e1c87c4819e32a937e1f29bee6fb7872d4fab6d98ce",
        )
        self.assertEqual(scenario_set.role, "INTEGRATION")
        self.assertEqual(formal["role"], "FORMAL_TEST")
        frozen_paths = " ".join(
            item["path"] for item in self.registration["frozen_inputs"]
        ).lower()
        self.assertNotIn("training_factor", frozen_paths)
        self.assertNotIn("_m_preflight", frozen_paths)
        self.assertTrue(
            self.registration["information_firewall"][
                "runner_frozen_inputs_contain_no_train_artifact"
            ]
        )

    def test_realistic_range_budget_and_scientific_gates_are_frozen(self):
        physics = self.registration["fixed_physics"]
        self.assertEqual(physics["tap_values"], list(range(-6, 7)))
        self.assertEqual(physics["step_degrees"], 2.5)
        self.assertEqual(physics["phase_range_degrees"], [-15.0, 15.0])
        self.assertEqual(physics["direct_tap_cost"], 0.0)
        config = self.registration["m_configuration"]
        self.assertEqual(config["wall_seconds"], 14400.0)
        self.assertEqual(config["relative_gap_tolerance"], 0.01)
        self.assertEqual(config["max_spatial_nodes"], 31)
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["partition_reference_max_rounds"], 6)
        self.assertEqual(config["partition_transfer_mode"], "full")
        self.assertEqual(config["initial_tap_policy"], "zero_tap_then_master")
        self.assertEqual(config["branching_certificate_wall_fraction"], 0.2)
        gates = self.registration["scientific_acceptance"]
        self.assertEqual(gates["far_tap_minimum_index"], 4)
        self.assertEqual(gates["minimum_relative_improvement"], 0.05)
        self.assertEqual(gates["minimum_benefit_to_gap_ratio"], 5.0)
        self.assertEqual(gates["maximum_combined_access_fraction"], 0.5)
        self.assertEqual(
            self.registration["post_m_ac_audit"]["relative_gap_tolerance"],
            0.01,
        )
        self.assertIn("missing_dual_leaves_zero", gates["hard_gates"])
        self.assertIn(
            "no_cartesian_materialization_or_exhaustive_truth",
            gates["hard_gates"],
        )

    def test_progress_checkpoint_exposes_registered_observables_only(self):
        iteration = MatpowerLuoIteration(
            iteration=3,
            selected_tap_vector=(4, 0),
            master_lower_bound=6400.0,
            incumbent_upper_bound=6500.0,
            relative_gap=0.015384615384615385,
            scenario_lower_bounds=(6400.0,),
            scenario_upper_bounds=(6500.0,),
            lower_cut_probabilities=(1.0,),
            upper_bound_probabilities=(1.0,),
            generated_cut_source="test",
        )
        oracle = SimpleNamespace(
            spatial_nodes=7,
            missing_dual_leaf_count=0,
            ac_status="PASS",
        )
        checkpoint = _checkpoint_from_luo_locals({
            "iterations": (iteration,),
            "oracles": (oracle,),
            "scenario_oracles": (oracle,),
            "evaluated": ((0, 0), (4, 0)),
            "partition_reference_taps": ((2, 0),),
            "incumbent_tap": (4, 0),
            "partition_reference_failures": 0,
            "partition_reference_selection_failures": 0,
            "partition_reference_selection_fallbacks": 0,
            "branching_certificate_status": "NOT_STARTED",
            "termination_reason": "RUNNING",
            "start": time.perf_counter(),
        })
        self.assertEqual(checkpoint["status"], "RUNNING")
        self.assertEqual(
            checkpoint["latest_iteration"]["selected_tap_vector"],
            (4, 0),
        )
        self.assertEqual(checkpoint["combined_distinct_tap_count"], 3)
        self.assertEqual(checkpoint["spatial_node_count"], 7)
        self.assertEqual(checkpoint["missing_dual_leaf_count"], 0)
        self.assertEqual(checkpoint["latest_scenario_ac_statuses"], ["PASS"])
        self.assertIn("not resumable solver state", checkpoint["monitor_scope"])


if __name__ == "__main__":
    unittest.main()
