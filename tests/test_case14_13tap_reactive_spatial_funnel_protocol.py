import hashlib
import json
import unittest

from experiments.run_case14_13tap_reactive_spatial_funnel import (
    _profile_factors,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_reactive_spatial_funnel_preregistration.json"
)
RUNNER = (
    ROOT / "experiments" / "run_case14_13tap_reactive_spatial_funnel.py"
)


class Case14ReactiveSpatialFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.anchor_payload = json.loads(
            (
                ROOT / cls.registration["active_anchor_source"]["path"]
            ).read_text(encoding="utf-8")
        )

    def test_physical_scope_is_unchanged_and_zero_may_be_infeasible(self):
        scope = self.registration["physical_scope"]
        self.assertFalse(scope["zero_tap_feasibility_required"])
        self.assertFalse(scope["line_parameters_changed"])
        self.assertFalse(scope["generator_costs_changed"])
        self.assertFalse(scope["generator_limits_changed"])
        self.assertFalse(scope["network_topology_changed"])
        self.assertEqual(scope["pst_direct_cost"], 0.0)
        self.assertEqual(self.registration["placement"], [0, 2, 5, 9])
        self.assertEqual(self.registration["far_tap_vector"], [1, -4, 3, 1])

    def test_profile_grid_preserves_active_and_reactive_totals(self):
        network = load_case14_network()
        selected = self.anchor_payload["selected_candidate"]
        anchor = selected["profile"]["bus_load_multipliers"]
        grid = self.registration["profile_grid"]
        active_totals = []
        for alpha in grid["active_contrast_alphas"]:
            for elasticity in grid["reactive_spatial_elasticities"]:
                active, reactive, _center = _profile_factors(
                    network,
                    anchor,
                    grid["active_center_multiplier"],
                    alpha,
                    elasticity,
                )
                active_total = sum(
                    bus.pd_mw * factor
                    for bus, factor in zip(network.buses, active)
                )
                reactive_total = sum(
                    bus.qd_mvar * factor
                    for bus, factor in zip(network.buses, reactive)
                )
                target_reactive = sum(
                    bus.qd_mvar * factor
                    for bus, factor in zip(network.buses, active)
                )
                active_totals.append(active_total)
                self.assertAlmostEqual(reactive_total, target_reactive, places=9)
                self.assertGreater(min(active), 0.0)
                self.assertGreater(min(reactive), 0.0)
        self.assertTrue(
            all(abs(value - active_totals[0]) <= 1e-9 for value in active_totals)
        )
        self.assertEqual(
            len(active_totals),
            self.registration["profile_grid"]["profile_count"],
        )

    def test_ac_budget_is_fixed_and_noncartesian(self):
        self.assertEqual(self.registration["profile_grid"]["profile_count"], 15)
        self.assertEqual(self.registration["ac_gate"]["taps_per_profile"], 18)
        self.assertEqual(self.registration["ac_gate"]["maximum_ac_calls"], 270)
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn(".tap_vectors(", source)
        self.assertNotIn("itertools.product", source)
        self.assertIn("GO_TWO_CANDIDATE_STRICT_ORDER2", source)

    def test_sources_are_hash_locked(self):
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )


if __name__ == "__main__":
    unittest.main()
