import hashlib
import json
import unittest
from pathlib import Path

import experiments.run_case30_13tap_profile_a_b2 as runner
import experiments.run_case30_13tap_profile_a_deterministic_m as profile_runner
from pst_decomp.matpower_network import cycle_branch_indices
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_profile_a_b2_preregistration.json"
)
AMENDMENT = (
    ROOT
    / "experiments/case30_13tap_profile_a_b2_execution_amendment.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30ProfileAB2ProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
        source_path = ROOT / cls.registration["scenario_source"]["path"]
        cls.source = json.loads(source_path.read_text(encoding="utf-8"))
        cls.physical = build_preregistered_physical_bundle(
            ROOT / cls.source["base_physical_protocol"]["path"]
        )
        cls.scenarios = profile_runner._single_scenario_set(
            cls.physical,
            cls.source,
        )

    def test_protocol_runner_and_inputs_are_hash_locked(self):
        registration = self.registration
        self.assertEqual(
            registration["status"],
            "FROZEN_BEFORE_INDEPENDENT_B2",
        )
        amendment = self.amendment
        self.assertEqual(
            amendment["status"],
            "FROZEN_BEFORE_CORRECTED_EXECUTION",
        )
        self.assertEqual(
            amendment["base_preregistration_sha256"],
            _sha256(REGISTRATION),
        )
        self.assertEqual(
            amendment["failed_pre_solve_invocation"]["runner_sha256"],
            registration["runner"]["sha256"],
        )
        self.assertFalse(
            amendment["failed_pre_solve_invocation"]["solver_started"]
        )
        self.assertFalse(
            amendment["failed_pre_solve_invocation"][
                "output_artifact_created"
            ]
        )
        self.assertEqual(
            _sha256(ROOT / amendment["corrected_runner_path"]),
            amendment["corrected_runner_sha256"],
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(_sha256(ROOT / item["path"]), item["sha256"])

    def test_physical_and_scenario_identity_are_exact(self):
        identity = self.registration["scenario_identity"]
        study = self.physical.study
        self.assertEqual(
            tuple(device.branch_index for device in study.pst_devices),
            tuple(identity["pst_branch_indices"]),
        )
        self.assertTrue(
            set(identity["pst_branch_indices"]).issubset(
                cycle_branch_indices(study.network)
            )
        )
        self.assertEqual(study.selector_layout.block_sizes, (13, 13))
        self.assertEqual(study.tap_vector_count, 169)
        self.assertEqual(study.tap_cost((0, 0)), 0.0)
        self.assertTrue(all(device.step_deg == 2.5 for device in study.pst_devices))
        self.assertEqual(
            self.scenarios.fingerprint,
            identity["scenario_set_fingerprint"],
        )
        self.assertEqual(
            self.scenarios.scenarios[0].factor_sha256,
            identity["factor_sha256"],
        )

    def test_b2_is_factorized_and_uses_the_frozen_solver_architecture(self):
        budget = self.registration["solver_budget"]
        acceptance = self.registration["scientific_acceptance"]
        self.assertEqual(budget["threads"], 4)
        self.assertEqual(budget["relative_gap_tolerance"], 0.02)
        self.assertEqual(budget["numeric_focus"], 3)
        self.assertEqual(acceptance["selector_binary_count"], 26)
        self.assertEqual(acceptance["analytical_cartesian_count"], 169)
        self.assertEqual(acceptance["far_tap_policy"], "diagnostic_only")
        self.assertEqual(
            acceptance["perspective_obbt_failure_count_policy"],
            "diagnostic_only",
        )

    def test_information_firewall_excludes_every_m_quantity(self):
        registration = self.registration
        forbidden = " ".join(registration["information_firewall"]["forbidden_inputs"])
        self.assertIn("M-selected tap", forbidden)
        self.assertIn("M lower or upper bound", forbidden)
        self.assertIn("M cut", forbidden)
        self.assertIn("warm start", forbidden)
        frozen_paths = {item["path"] for item in registration["frozen_inputs"]}
        self.assertNotIn(
            "results/experiments/case30_13tap_profile_a_deterministic_m_v1.json",
            frozen_paths,
        )
        self.assertEqual(
            runner.OUTPUT.relative_to(ROOT).as_posix(),
            registration["output"]["path"],
        )


if __name__ == "__main__":
    unittest.main()
