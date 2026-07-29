import hashlib
import json
import unittest

from experiments.run_case14_13tap_targeted_pq_boundary_continuation import (
    PREREGISTRATION,
)
from experiments.run_case14_13tap_targeted_pq_direction import (
    _profile,
    targeted_direction,
)
from pst_decomp.case14_congestion_protocol import (
    ROOT,
    case14_cycle_branches,
    load_case14_network,
)


RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_boundary_continuation_training_v1.json"
)
RESULT_SHA256 = (
    "031610862b6ab878a20c75f43af52703fb538cbdc157eb9c47dd3a597d2b5f1c"
)


class Case14TargetedPQBoundaryContinuationProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_TARGETED_BOUNDARY_AC",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_scope_is_four_cycle_psts_thirteen_positions_and_zero_cost(self):
        pst = self.registration["pst"]
        self.assertEqual(pst["count"], 4)
        self.assertEqual(pst["positions_per_pst"], 13)
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["range_degrees"], [-15.0, 15.0])
        self.assertEqual(pst["direct_tap_cost"], 0.0)
        self.assertEqual(pst["cartesian_size_metadata_only"], 28561)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertGreaterEqual(
            max(abs(value) for value in pst["far_tap_vector"]),
            4,
        )
        self.assertTrue(
            set(pst["branch_indices"]).issubset(case14_cycle_branches())
        )

    def test_profile_grid_reuses_the_frozen_direction_and_stays_positive(self):
        source = self.registration["targeted_direction_source"]
        source_registration = json.loads(
            (ROOT / source["registration_path"]).read_text(encoding="utf-8")
        )
        anchor_source = source_registration["active_anchor_source"]
        anchor_payload = json.loads(
            (ROOT / anchor_source["path"]).read_text(encoding="utf-8")
        )
        anchor = anchor_payload["selected_candidate"]["profile"][
            "bus_load_multipliers"
        ]
        network = load_case14_network()
        active_delta, reactive_delta, _shifted = targeted_direction(
            network,
            source_registration,
        )
        grid = self.registration["profile_grid"]
        identities = set()
        for direction_scale in grid["direction_scales"]:
            for alpha in grid["active_contrast_alphas"]:
                profile = _profile(
                    network,
                    anchor,
                    grid["active_center_multiplier"],
                    alpha,
                    direction_scale,
                    active_delta,
                    reactive_delta,
                )
                self.assertGreater(
                    min(profile["active_load_multipliers"]),
                    0.0,
                )
                self.assertGreater(
                    min(profile["reactive_load_multipliers"]),
                    0.0,
                )
                identities.add((float(alpha), float(direction_scale)))
        self.assertEqual(len(identities), grid["profile_count"])

    def test_call_budget_and_information_firewall_are_closed(self):
        self.assertEqual(
            self.registration["stage1"]["maximum_original_ac_calls"],
            96,
        )
        self.assertEqual(
            self.registration["stage2"]["maximum_original_ac_calls"],
            64,
        )
        self.assertEqual(
            self.registration["solver"]["maximum_total_original_ac_calls"],
            160,
        )
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["formal_scenario_created"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(
            firewall[
                "screened_tap_objective_bound_or_ac_state_may_enter_future_master"
            ]
        )

    def test_result_obeys_the_registered_gate_when_present(self):
        if not RESULT.is_file():
            self.skipTest("targeted P/Q boundary continuation has not run")
        result = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertEqual(
            hashlib.sha256(RESULT.read_bytes()).hexdigest(),
            RESULT_SHA256,
        )
        self.assertEqual(result["profile_count"], 48)
        self.assertEqual(result["stage1_ac_call_count"], 96)
        self.assertEqual(result["stage2_ac_call_count"], 32)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertEqual(result["status"], "NO_GO")
        self.assertIsNone(result["selected_candidate"])
        self.assertEqual(len(result["stage2_records"]), 2)
        closest = min(
            result["stage2_records"],
            key=lambda row: row["active_contrast_alpha"],
        )
        self.assertEqual(closest["direction_scale"], 0.25)
        self.assertEqual(closest["active_contrast_alpha"], 1.03)
        self.assertEqual(closest["first8_feasible_count"], 3)
        self.assertEqual(closest["first16_feasible_count"], 4)
        self.assertGreater(
            closest["far_over_best_early_advantage"],
            0.02,
        )


if __name__ == "__main__":
    unittest.main()
