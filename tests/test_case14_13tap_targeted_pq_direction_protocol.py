import hashlib
import json
import unittest

from experiments.run_case14_13tap_targeted_pq_direction import (
    _profile,
    targeted_direction,
)
from pst_decomp.case14_congestion_protocol import ROOT, load_case14_network


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_targeted_pq_direction_preregistration.json"
)
RUNNER = (
    ROOT / "experiments" / "run_case14_13tap_targeted_pq_direction.py"
)
RESULT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_targeted_pq_direction_training_v1.json"
)
RESULT_SHA256 = "5516f35f1f6037649be9f1f2de3809b42df0ab0de1912c1847f2b03f3a0ec312"


class Case14TargetedPQDirectionProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.anchor_payload = json.loads(
            (
                ROOT / cls.registration["active_anchor_source"]["path"]
            ).read_text(encoding="utf-8")
        )

    def test_direction_is_exactly_total_pq_preserving(self):
        network = load_case14_network()
        active, reactive, removed_mw = targeted_direction(
            network,
            self.registration,
        )
        self.assertAlmostEqual(
            sum(bus.pd_mw * value for bus, value in zip(network.buses, active)),
            0.0,
            places=10,
        )
        self.assertAlmostEqual(
            sum(bus.qd_mvar * value for bus, value in zip(network.buses, reactive)),
            0.0,
            places=10,
        )
        self.assertAlmostEqual(removed_mw, 29.711, places=9)
        positions = {bus.bus_id: index for index, bus in enumerate(network.buses)}
        self.assertLess(active[positions[4]], 0.0)
        self.assertLess(active[positions[14]], 0.0)
        for bus_id in (6, 9, 13):
            self.assertGreater(active[positions[bus_id]], 0.0)
            self.assertEqual(reactive[positions[bus_id]], 0.0)

    def test_every_profile_stays_positive_and_preserves_totals(self):
        network = load_case14_network()
        active_delta, reactive_delta, _removed = targeted_direction(
            network,
            self.registration,
        )
        anchor = self.anchor_payload["selected_candidate"]["profile"][
            "bus_load_multipliers"
        ]
        grid = self.registration["profile_grid"]
        for alpha in grid["active_contrast_alphas"]:
            control = _profile(
                network,
                anchor,
                grid["active_center_multiplier"],
                alpha,
                0.0,
                active_delta,
                reactive_delta,
            )
            for scale in grid["direction_scales"]:
                row = _profile(
                    network,
                    anchor,
                    grid["active_center_multiplier"],
                    alpha,
                    scale,
                    active_delta,
                    reactive_delta,
                )
                self.assertGreater(min(row["active_load_multipliers"]), 0.0)
                self.assertGreater(min(row["reactive_load_multipliers"]), 0.0)
                self.assertAlmostEqual(
                    row["active_load_mw"],
                    control["active_load_mw"],
                    places=9,
                )
                self.assertAlmostEqual(
                    row["reactive_load_mvar"],
                    control["reactive_load_mvar"],
                    places=9,
                )

    def test_scope_budget_and_noncartesian_rule_are_frozen(self):
        scope = self.registration["physical_scope"]
        self.assertFalse(scope["zero_tap_feasibility_required"])
        self.assertTrue(scope["total_active_demand_preserved"])
        self.assertTrue(scope["total_reactive_demand_preserved"])
        self.assertEqual(scope["pst_direct_cost"], 0.0)
        self.assertEqual(self.registration["profile_grid"]["profile_count"], 8)
        self.assertEqual(self.registration["ac_gate"]["maximum_ac_calls"], 144)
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


class Case14TargetedPQDirectionArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(RESULT.read_text(encoding="utf-8"))

    def test_result_is_frozen_noncartesian_no_go(self):
        self.assertEqual(hashlib.sha256(RESULT.read_bytes()).hexdigest(), RESULT_SHA256)
        self.assertEqual(self.result["status"], "NO_GO")
        self.assertEqual(self.result["profile_count"], 8)
        self.assertEqual(self.result["ac_call_count"], 144)
        self.assertEqual(self.result["worker_failure_count"], 0)
        self.assertEqual(self.result["selected_for_root"], [])

    def test_only_zero_direction_controls_pass(self):
        records = self.result["records"]
        passing = [row for row in records if row["passed"]]
        self.assertEqual(len(passing), 2)
        self.assertTrue(all(row["direction_scale"] == 0.0 for row in passing))
        changed = [row for row in records if row["direction_scale"] > 0.0]
        self.assertEqual(len(changed), 6)
        self.assertTrue(all(not row["eligible_for_root"] for row in changed))
        self.assertTrue(
            all(row["zero_to_far_improvement"] < 0.019 for row in changed)
        )
        self.assertTrue(
            all(row["far_over_best_early_advantage"] < 0.013 for row in changed)
        )


if __name__ == "__main__":
    unittest.main()
