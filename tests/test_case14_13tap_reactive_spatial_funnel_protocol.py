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
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_reactive_spatial_funnel_training_v1.json"
)
RESULT_SHA256 = "fd7cf1a6a5bd11112692c7115cef45249096cad10b1911c5b38aa446e009b183"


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


class Case14ReactiveSpatialFunnelArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(RESULT.read_text(encoding="utf-8"))

    def test_result_is_frozen_noncartesian_no_go(self):
        self.assertEqual(hashlib.sha256(RESULT.read_bytes()).hexdigest(), RESULT_SHA256)
        self.assertEqual(self.result["status"], "NO_GO")
        self.assertEqual(self.result["profile_count"], 15)
        self.assertEqual(self.result["ac_call_count"], 270)
        self.assertEqual(self.result["worker_failure_count"], 0)
        self.assertEqual(self.result["selected_for_root"], [])

    def test_only_unchanged_pq_controls_pass(self):
        records = self.result["records"]
        passing = [row for row in records if row["passed"]]
        self.assertEqual(len(passing), 3)
        self.assertTrue(
            all(row["reactive_spatial_elasticity"] == 1.0 for row in passing)
        )
        self.assertTrue(all(not row["eligible_for_root"] for row in records))
        smoothed = [
            row
            for row in records
            if row["reactive_spatial_elasticity"] < 1.0
        ]
        self.assertEqual(len(smoothed), 12)
        self.assertTrue(
            all(row["zero_to_far_improvement"] < 0.001 for row in smoothed)
        )
        self.assertTrue(
            all(row["far_over_best_early_advantage"] < 0.00001 for row in smoothed)
        )


if __name__ == "__main__":
    unittest.main()
