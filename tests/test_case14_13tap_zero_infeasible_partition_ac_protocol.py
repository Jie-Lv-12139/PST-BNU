import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case14_13tap_zero_infeasible_partition_ac_funnel import (
    PREREGISTRATION,
    _early_master_taps,
    _reactive_factors,
)
from pst_decomp.case14_congestion_protocol import (
    case14_cycle_branches,
    load_case14_network,
)


ROOT = Path(__file__).resolve().parents[1]
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_partition_ac_training_v1.json"
)


class Case14ZeroInfeasiblePartitionACProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.network = load_case14_network()

    def test_registration_and_sources_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORIGINAL_AC",
        )
        for source in self.registration["source_freeze"]:
            raw = (ROOT / source["path"]).read_bytes()
            self.assertEqual(
                hashlib.sha256(raw).hexdigest(),
                source["sha256"],
            )

    def test_dc_source_and_selected_identity_are_immutable(self):
        source = self.registration["dc_source"]
        path = ROOT / source["path"]
        self.assertEqual(
            hashlib.sha256(path.read_bytes()).hexdigest(),
            source["sha256"],
        )
        payload = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(
            payload["status"],
            "GO_ORIGINAL_AC_PREREGISTRATION",
        )
        selected = payload["selected_candidate"]
        expected = self.registration["selected_dc_candidate"]
        for key in (
            "profile_sha256",
            "recipient_buses",
            "transfer_share",
            "pst_branch_indices",
            "selected_far_tap_vector",
        ):
            self.assertEqual(selected[key], expected[key])

    def test_case_is_four_cycle_psts_with_zero_cost_and_no_cartesian_expansion(self):
        pst = self.registration["pst"]
        self.assertEqual(pst["count"], 4)
        self.assertEqual(pst["positions_per_pst"], 13)
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["direct_tap_cost"], 0.0)
        self.assertEqual(pst["cartesian_size_metadata_only"], 28561)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertTrue(
            set(
                self.registration["selected_dc_candidate"][
                    "pst_branch_indices"
                ]
            ).issubset(case14_cycle_branches())
        )

    def test_active_reactive_grid_is_total_preserving_and_positive(self):
        grid = self.registration["active_reactive_grid"]
        spatial = tuple(grid["spatial_active_load_multipliers"])
        base = sum(bus.pd_mw for bus in self.network.buses)
        shifted = sum(
            bus.pd_mw * spatial[index]
            for index, bus in enumerate(self.network.buses)
        )
        self.assertAlmostEqual(base, shifted, places=9)
        self.assertEqual(len(grid["active_load_scales"]), 15)
        self.assertEqual(grid["reactive_elasticities"], [0.5, 0.25, 0.0])
        for scale in grid["active_load_scales"]:
            active = tuple(scale * value for value in spatial)
            for elasticity in grid["reactive_elasticities"]:
                self.assertGreater(
                    min(_reactive_factors(active, elasticity)),
                    0.0,
                )

    def test_call_budget_and_early_sequence_are_factorized(self):
        grid = self.registration["active_reactive_grid"]
        stage1_calls = (
            len(grid["active_load_scales"])
            * len(grid["reactive_elasticities"])
            * len(grid["stage1_taps"])
        )
        self.assertEqual(stage1_calls, 90)
        self.assertEqual(
            self.registration["stage2_gate"][
                "maximum_new_original_ac_calls"
            ],
            42,
        )
        self.assertEqual(
            self.registration["solver"]["maximum_total_original_ac_calls"],
            132,
        )
        early = _early_master_taps(17)
        self.assertEqual(early[0], (0, 0, 0, 0))
        self.assertEqual(len(early), len(frozenset(early)))
        self.assertEqual(len(early[1:]), 16)

    def test_zero_infeasible_scope_does_not_weaken_decomposition_firewall(self):
        correction = self.registration["scope_correction"]
        self.assertTrue(correction["zero_tap_may_be_infeasible"])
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
            self.skipTest("case14 partition AC funnel has not been run")
        result = json.loads(RESULT.read_text(encoding="utf-8"))
        self.assertEqual(result["stage1_ac_call_count"], 90)
        self.assertLessEqual(result["stage2_new_ac_call_count"], 42)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertIn(
            result["status"],
            {"GO_ORDER2_ROOT_PREREGISTRATION", "NO_GO"},
        )
        if result["status"] == "GO_ORDER2_ROOT_PREREGISTRATION":
            self.assertIsNotNone(result["selected_ac_candidate"])
            self.assertTrue(
                result["selected_ac_candidate"]["stage2_pass"]
            )


if __name__ == "__main__":
    unittest.main()
