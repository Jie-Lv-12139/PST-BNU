import hashlib
import json
import unittest

from experiments.run_case14_13tap_targeted_pq_conditioning_bridge import (
    PREREGISTRATION,
    _smooth_reactive_factors,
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
    / "case14_13tap_targeted_pq_conditioning_bridge_training_v1.json"
)


class Case14TargetedPQConditioningBridgeProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        authorization = cls.registration["authorization_source"]
        cls.authorized = json.loads(
            (ROOT / authorization["path"]).read_text(encoding="utf-8")
        )

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_CONDITIONING_BRIDGE_AC",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_reactive_conditioning_preserves_total_q_and_is_mild(self):
        network = load_case14_network()
        original = self.authorized["selected_candidate"][
            "reactive_load_multipliers"
        ]
        original_total = sum(
            bus.qd_mvar * factor
            for bus, factor in zip(network.buses, original)
        )
        grid = self.registration["profile_grid"]
        for elasticity in grid["reactive_spatial_elasticities"]:
            conditioned, _center = _smooth_reactive_factors(
                network,
                original,
                elasticity,
            )
            conditioned_total = sum(
                bus.qd_mvar * factor
                for bus, factor in zip(network.buses, conditioned)
            )
            self.assertAlmostEqual(
                conditioned_total,
                original_total,
                places=9,
            )
            self.assertGreater(min(conditioned), 0.0)
        self.assertGreaterEqual(
            min(grid["reactive_spatial_elasticities"]),
            0.9,
        )
        self.assertLess(
            max(grid["reactive_spatial_elasticities"]),
            1.0,
        )

    def test_physical_scope_and_call_budget_are_closed(self):
        pst = self.registration["pst"]
        self.assertEqual(pst["count"], 4)
        self.assertEqual(pst["positions_per_pst"], 13)
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["direct_tap_cost"], 0.0)
        self.assertEqual(pst["cartesian_size_metadata_only"], 28561)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertTrue(
            set(pst["branch_indices"]).issubset(case14_cycle_branches())
        )
        self.assertEqual(self.registration["profile_grid"]["profile_count"], 28)
        self.assertEqual(
            self.registration["stage1"]["maximum_original_ac_calls"],
            56,
        )
        self.assertEqual(
            self.registration["stage2"]["maximum_original_ac_calls"],
            64,
        )
        self.assertEqual(
            self.registration["solver"]["maximum_total_original_ac_calls"],
            120,
        )

    def test_information_firewall_keeps_root_and_master_closed(self):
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

    def test_result_obeys_protocol_when_present(self):
        if not RESULT.is_file():
            self.skipTest("targeted P/Q conditioning bridge has not run")
        result = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertEqual(result["profile_count"], 28)
        self.assertEqual(result["stage1_ac_call_count"], 56)
        self.assertLessEqual(result["stage2_ac_call_count"], 64)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertIn(
            result["status"],
            {"GO_ORDER2_ROOT_PREREGISTRATION", "NO_GO"},
        )
        if result["status"] == "GO_ORDER2_ROOT_PREREGISTRATION":
            self.assertTrue(result["selected_candidate"]["stage2_pass"])


if __name__ == "__main__":
    unittest.main()
