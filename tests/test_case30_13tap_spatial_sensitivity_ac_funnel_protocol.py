import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case30_13tap_spatial_sensitivity_ac_funnel import (
    _transfer_factors,
)
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_spatial_sensitivity_ac_funnel_preregistration.json"
)
EXPECTED_SHA256 = (
    "407c3ec58b2da85db571b857e77f8e4821cf6dfc83b907c1e06c011ae42f4c1b"
)


class Case30SpatialSensitivityACFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.physical = build_preregistered_physical_bundle()
        cls.network = cls.physical.study.network
        cls.source = cls.physical.scenarios.scenarios[1]

    def test_registration_runner_and_inputs_are_hash_locked(self):
        self.assertEqual(
            hashlib.sha256(REGISTRATION.read_bytes()).hexdigest(),
            EXPECTED_SHA256,
        )
        self.assertEqual(
            self.registration["status"], "FROZEN_BEFORE_EXECUTION"
        )
        runner = self.registration["runner"]
        self.assertEqual(
            hashlib.sha256((ROOT / runner["path"]).read_bytes()).hexdigest(),
            runner["sha256"],
        )
        for item in self.registration["frozen_inputs"]:
            self.assertEqual(
                hashlib.sha256((ROOT / item["path"]).read_bytes()).hexdigest(),
                item["sha256"],
            )

    def test_sensitivity_rule_is_deterministic_and_total_load_preserving(self):
        load_buses = tuple(bus for bus in self.network.buses if bus.pd_mw > 0.0)
        self.assertEqual(len(load_buses), 21)
        total = sum(bus.pd_mw for bus in self.network.buses)
        bump = self.registration["sensitivity_design"]["bump_mw"]
        self.assertAlmostEqual(bump, 0.01 * total, places=9)
        for bus in load_buses:
            factors = _transfer_factors(
                self.network,
                self.source.bus_load_multipliers,
                bus.bus_id,
                bump,
            )
            self.assertTrue(all(value > 0.0 for value in factors))
            stressed = sum(
                row.pd_mw * factor
                for row, factor in zip(self.network.buses, factors)
            )
            self.assertAlmostEqual(stressed, total, places=8)

    def test_candidate_transfers_remain_positive_without_network_changes(self):
        total = self.registration["source_profile"]["total_active_load_mw"]
        shares = self.registration["transfer_candidates"]["total_load_shares"]
        self.assertEqual(shares, [0.05, 0.1, 0.15, 0.2])
        for bus in (row for row in self.network.buses if row.pd_mw > 0.0):
            for share in shares:
                factors = _transfer_factors(
                    self.network,
                    self.source.bus_load_multipliers,
                    bus.bus_id,
                    share * total,
                )
                self.assertTrue(all(value > 0.0 for value in factors))
                stressed = sum(
                    row.pd_mw * factor
                    for row, factor in zip(self.network.buses, factors)
                )
                self.assertAlmostEqual(stressed, total, places=8)
        physics = self.registration["fixed_physics"]
        self.assertEqual(physics["pst_branch_indices"], [0, 5])
        self.assertEqual(physics["direct_tap_cost"], 0.0)
        self.assertTrue(physics["network_topology_lines_generators_costs_unchanged"])

    def test_m_is_forbidden_until_far_beats_sampled_inner_region(self):
        gates = self.registration["training_acceptance"]
        self.assertGreaterEqual(gates["minimum_relative_improvement"], 0.05)
        self.assertGreaterEqual(
            gates["minimum_fixed_far_over_inner_margin"], 0.01
        )
        self.assertGreaterEqual(
            gates["minimum_sampled_far_over_inner_margin"], 0.005
        )
        probes = tuple(
            tuple(row) for row in self.registration["ac_screen"]["probe_tap_vectors"]
        )
        self.assertEqual(len(probes), 45)
        self.assertEqual(len(frozenset(probes)), 45)
        self.assertLess(len(probes), 169)
        self.assertEqual(
            self.registration["formal_holdout_rule"]["formal_execution_in_this_stage"],
            "forbidden",
        )
        forbidden = " ".join(
            self.registration["information_firewall"][
                "future_formal_M_may_not_read"
            ]
        )
        self.assertIn("sensitivity taps", forbidden)
        self.assertIn("TRAIN M objective", forbidden)


if __name__ == "__main__":
    unittest.main()
