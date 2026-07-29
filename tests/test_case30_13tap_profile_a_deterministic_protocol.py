import hashlib
import json
import subprocess
import unittest
from pathlib import Path

from pst_decomp.matpower_network import cycle_branch_indices
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_deterministic_preregistration.json"
)
SIDECAR = REGISTRATION.with_suffix(".sha256")
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_profile_a_deterministic_execution_amendment_v2.json"
)
AMENDMENT_SIDECAR = AMENDMENT.with_suffix(".sha256")
HISTORICAL_FREEZE_COMMIT = "2f1b9b5"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _historical_sha256(relative_path: str) -> str:
    blob = subprocess.run(
        [
            "git",
            "show",
            f"{HISTORICAL_FREEZE_COMMIT}:{relative_path}",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    return hashlib.sha256(blob).hexdigest()


class Case30ProfileADeterministicProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
        cls.physical = build_preregistered_physical_bundle(
            ROOT / cls.registration["base_physical_protocol"]["path"]
        )

    def test_registration_runner_and_every_input_are_frozen(self):
        registration = self.registration
        self.assertEqual(registration["status"], "FROZEN_BEFORE_EXECUTION")
        expected_sidecar = SIDECAR.read_text(encoding="utf-8").split()[0]
        self.assertEqual(_sha256(REGISTRATION), expected_sidecar)
        for item in registration["frozen_inputs"]:
            current = _sha256(ROOT / item["path"])
            if current != item["sha256"]:
                self.assertEqual(
                    _historical_sha256(item["path"]),
                    item["sha256"],
                )
        amendment = self.amendment
        self.assertEqual(
            amendment["status"], "FROZEN_BEFORE_CORRECTED_EXECUTION"
        )
        self.assertEqual(
            amendment["base_preregistration"]["sha256"],
            _sha256(REGISTRATION),
        )
        expected_amendment = AMENDMENT_SIDECAR.read_text(
            encoding="utf-8"
        ).split()[0]
        self.assertEqual(_sha256(AMENDMENT), expected_amendment)
        self.assertEqual(
            registration["runner"]["sha256"],
            amendment["failed_pre_solve_invocation"]["runner_sha256"],
        )
        corrected = amendment["corrected_runner"]
        self.assertEqual(
            _sha256(ROOT / corrected["path"]), corrected["sha256"]
        )
        self.assertFalse(
            amendment["failed_pre_solve_invocation"][
                "output_artifact_created"
            ]
        )
        self.assertFalse(
            amendment["failed_pre_solve_invocation"]["solver_started"]
        )

    def test_physical_instance_is_two_meshed_zero_cost_thirteen_tap_psts(self):
        study = self.physical.study
        invariants = self.registration["frozen_invariants"]
        self.assertEqual(
            tuple(device.branch_index for device in study.pst_devices),
            tuple(invariants["pst_branch_indices"]),
        )
        self.assertEqual(study.selector_layout.block_sizes, (13, 13))
        self.assertEqual(study.tap_vector_count, 169)
        self.assertEqual(study.tap_cost((0, 0)), 0.0)
        self.assertTrue(
            set(invariants["pst_branch_indices"]).issubset(
                cycle_branch_indices(study.network)
            )
        )
        self.assertTrue(all(device.step_deg == 2.5 for device in study.pst_devices))

    def test_single_scenario_identity_is_exactly_the_frozen_profile_a(self):
        scenario_config = self.registration["scenario"]
        self.assertEqual(
            self.physical.scenarios.fingerprint,
            scenario_config["source_scenario_set_fingerprint"],
        )
        scenario = self.physical.scenarios.scenarios[
            scenario_config["source_index"]
        ]
        self.assertEqual(scenario.name, "congestion_profile_a")
        self.assertEqual(scenario.name, scenario_config["name"])
        self.assertEqual(scenario.factor_sha256, scenario_config["factor_sha256"])
        self.assertEqual(
            scenario_config["derived_single_scenario_set_fingerprint"],
            "a278b8a3e21dd6c7bc9bfbd04b3224fd87fa784986ab7edf52e27ebebc63c401",
        )
        self.assertEqual(scenario_config["total_variation_l1_radius"], 0.0)

    def test_method_and_acceptance_remain_pure_and_nontrivial(self):
        config = self.registration["m_configuration"]
        acceptance = self.registration["scientific_acceptance"]
        invariants = self.registration["frozen_invariants"]
        self.assertEqual(config["relative_gap_tolerance"], 0.005)
        self.assertEqual(config["partition_transfer_mode"], "full")
        self.assertEqual(config["partition_reference_max_rounds"], 6)
        self.assertTrue(config["use_leaf_parametric_cuts"])
        self.assertEqual(config["perspective_anchor_interaction_order"], 1)
        self.assertEqual(config["fractional_reanchor_interaction_order"], 1)
        self.assertEqual(config["ordinary_obbt_solver"], "GUROBI_NATIVE")
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["perspective_obbt_workers"], 4)
        self.assertEqual(invariants["selector_binary_count"], 26)
        self.assertFalse(invariants["materialize_cartesian_product"])
        self.assertFalse(invariants["read_exhaustive_truth"])
        self.assertEqual(acceptance["far_tap_minimum_max_abs_index"], 4)
        self.assertEqual(acceptance["maximum_combined_access_fraction"], 0.5)
        self.assertEqual(acceptance["pareto_row_count_policy"], "diagnostic_only")

    def test_claim_boundary_and_firewall_are_explicit(self):
        role = self.registration["evidence_role"]
        firewall = self.registration["information_firewall"]
        self.assertIn("four-PST scalability", role["does_not_prove"])
        self.assertIn(
            "distributionally robust multi-scenario closure",
            role["does_not_prove"],
        )
        forbidden = " ".join(firewall["forbidden_M_inputs"])
        self.assertIn("prior robust M selected tap", forbidden)
        self.assertIn("B1 or B2 discrete truth", forbidden)
        self.assertEqual(
            self.registration["stopping_rule"]["if_M_fails_any_gate"],
            "freeze PARTIAL and do not run benefit or comparator stages",
        )


if __name__ == "__main__":
    unittest.main()
