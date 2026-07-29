import hashlib
import json
import unittest
from pathlib import Path
from types import SimpleNamespace

from experiments.run_case24_13tap_factorized_root_compatibility import (
    PREREGISTRATION,
)
from experiments.run_case24_13tap_restoration_ac_funnel import (
    _build_study,
    _reactive_factors,
)
from pst_decomp.matpower_perspective_anchors import (
    factorized_perspective_anchors,
)


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case24_13tap_factorized_root_compatibility_v1.json"
)


class Case24FactorizedRootCompatibilityProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_FACTORIZED_ROOT",
        )
        for source in self.registration["source_freeze"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(
                hashlib.sha256(raw).hexdigest(),
                source["sha256"],
            )

    def test_physical_source_and_case_identity_are_exact(self):
        source = self.registration["physical_ac_source"]
        path = ROOT / source["path"]
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(),
            source["sha256"],
        )
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(payload["status"], source["frozen_status_label"])
        selected = payload["selected_case"]
        expected = self.registration["selected_case"]
        for key in (
            "candidate_id",
            "pst_branch_indices",
            "load_scale",
            "reactive_elasticity",
            "admission_mode",
        ):
            self.assertEqual(selected[key], expected[key])

    def test_order_one_is_the_maximal_noncartesian_two_pst_order(self):
        correction = self.registration["semantic_correction"]
        self.assertEqual(
            correction["maximum_strictly_noncartesian_interaction_order"],
            1,
        )
        self.assertEqual(correction["authorized_anchor_interaction_order"], 1)
        self.assertEqual(correction["forbidden_anchor_interaction_order"], 2)
        self.assertFalse(
            correction[
                "frozen_order_two_status_label_is_algorithm_authorization"
            ]
        )
        layout = SimpleNamespace(block_sizes=(13, 13))
        order_one = factorized_perspective_anchors(layout, 0.35, 1)
        order_two = factorized_perspective_anchors(layout, 0.35, 2)
        self.assertEqual(len(order_one), 27)
        self.assertEqual(len(order_two), 196)
        self.assertEqual(len(order_two) - len(order_one), 169)

    def test_study_is_factorized_zero_cost_and_profile_frozen(self):
        expected = self.registration["selected_case"]
        transfer = tuple(self.registration["transfer_only_active_factors"])
        active = tuple(expected["load_scale"] * value for value in transfer)
        reactive = _reactive_factors(
            active,
            expected["reactive_elasticity"],
        )
        study = _build_study(
            tuple(expected["pst_branch_indices"]),
            active,
            reactive,
        )
        self.assertEqual(
            study.network.source_sha256,
            expected["registered_profile_sha256"],
        )
        self.assertEqual(study.selector_layout.block_sizes, (13, 13))
        self.assertEqual(study.selector_layout.width, 26)
        self.assertEqual(study.tap_vector_count, 169)
        self.assertEqual(study.tap_cost((0, 0)), 0.0)

    def test_firewall_forbids_cartesian_truth_and_master_access(self):
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["formal_scenario_created"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(
            firewall[
                "screened_tap_objective_bound_dc_or_ac_state_may_enter_future_master"
            ]
        )

    def test_frozen_result_obeys_protocol_when_present(self):
        if not RESULT.is_file():
            self.skipTest("case24 factorized root has not been run")
        result = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertFalse(
            result["tap_domain"]["cartesian_domain_expanded"]
        )
        self.assertEqual(result["expected_factorized_anchor_count"], 27)
        self.assertIn(result["status"], {"GO_M_PREREGISTRATION", "NO_GO"})
        if result["root_floor"]["status"] == "SOLVER_FAILURE":
            self.assertEqual(result["status"], "NO_GO")
            self.assertFalse(result["strict_dual_pass"])
            return
        self.assertEqual(
            result["root_floor"].get("selector_block_sizes"),
            [13, 13],
        )
        if result["status"] == "GO_M_PREREGISTRATION":
            self.assertLessEqual(
                result["root_floor"]["max_dual_objective_gap"],
                1e-4,
            )
            self.assertTrue(result["strict_dual_pass"])
            self.assertTrue(result["nonenumeration_pass"])
        else:
            self.assertFalse(result["strict_dual_pass"])
            self.assertGreater(
                result["root_floor"]["max_dual_objective_gap"],
                1e-4,
            )


if __name__ == "__main__":
    unittest.main()
