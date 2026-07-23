import hashlib
import json
import unittest
from pathlib import Path

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _cycle_projection_rank,
    _formal_factor_record,
)
from pst_decomp.pst_13tap_physical import (
    build_preregistered_physical_bundle,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = (
    ROOT
    / "experiments/case30_13tap_alternative_placement_funnel_preregistration.json"
)
SIDECAR = REGISTRATION.with_suffix(".sha256")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Case30AlternativePlacementFunnelProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.physical = build_preregistered_physical_bundle(
            ROOT / cls.registration["base_physical_protocol"]["path"]
        )

    def test_registration_runner_and_inputs_are_hash_frozen(self):
        registration = self.registration
        self.assertEqual(registration["status"], "FROZEN_BEFORE_EXECUTION")
        self.assertEqual(
            _sha256(REGISTRATION),
            SIDECAR.read_text(encoding="utf-8").split()[0],
        )
        for item in registration["frozen_inputs"]:
            self.assertEqual(_sha256(ROOT / item["path"]), item["sha256"])
        runner = registration["runner"]
        self.assertEqual(_sha256(ROOT / runner["path"]), runner["sha256"])

    def test_candidates_follow_loading_rank_and_have_independent_cycle_action(self):
        registration = self.registration
        placement = json.loads(
            (ROOT / registration["placement_source"]["path"]).read_text(
                encoding="utf-8"
            )
        )
        ranked = [row["branch_index"] for row in placement["placement_scores"]]
        expected = []
        for branch in ranked:
            if branch == 0:
                continue
            pair = (0, branch)
            rank, _ = _cycle_projection_rank(pair, self.physical.study.network)
            if rank == 2:
                expected.append(list(pair))
            if len(expected) == 7:
                break
        self.assertEqual(registration["candidate_placements"], expected)
        for pair in registration["candidate_placements"]:
            rank, sigma = _cycle_projection_rank(
                tuple(pair), self.physical.study.network
            )
            self.assertEqual(rank, 2)
            self.assertGreater(sigma, 0.4)

    def test_physics_and_probe_are_factorized_and_far_but_not_exhaustive(self):
        physics = self.registration["frozen_physics"]
        probes = tuple(
            tuple(row) for row in self.registration["ac_screen"]["probe_tap_vectors"]
        )
        self.assertEqual(physics["tap_values"], list(range(-6, 7)))
        self.assertEqual(physics["step_degrees"], 2.5)
        self.assertEqual(physics["direct_tap_cost"], 0.0)
        self.assertEqual(physics["analytical_cartesian_count"], 169)
        self.assertEqual(physics["selector_binary_count"], 26)
        self.assertFalse(physics["materialize_cartesian_product"])
        self.assertFalse(physics["read_exhaustive_truth"])
        self.assertEqual(len(probes), 16)
        self.assertEqual(len(set(probes)), len(probes))
        self.assertNotIn((0, 0), probes)
        self.assertTrue(all(max(abs(value) for value in row) >= 4 for row in probes))

    def test_reference_preflight_keeps_the_frozen_pure_v4_path(self):
        config = self.registration["reference_preflight"]
        self.assertEqual(config["ordinary_obbt_solver"], "GUROBI_NATIVE")
        self.assertEqual(config["partition_transfer_mode"], "full")
        self.assertEqual(config["partition_reference_max_rounds"], 6)
        self.assertEqual(config["perspective_anchor_interaction_order"], 1)
        self.assertEqual(config["fractional_reanchor_interaction_order"], 1)
        self.assertTrue(config["use_leaf_parametric_cuts"])
        self.assertEqual(config["core_budget"], 4)
        self.assertEqual(config["candidate_count"], 2)
        self.assertEqual(config["maximum_combined_access_fraction"], 0.5)
        self.assertEqual(config["pareto_count_policy"], "diagnostic_only")

    def test_formal_holdout_is_fixed_but_training_values_are_firewalled(self):
        rule = self.registration["formal_holdout_rule"]
        self.assertEqual(rule["anchor_weight"], 0.95)
        self.assertEqual(
            rule["expected_factor_sha256"],
            "1ce625507dfc8f9a65e20c8559e0fab12615a3453cd42d94000cc19aa78ae039",
        )
        record = _formal_factor_record(
            self.physical,
            self.registration,
            (0, 26),
        )
        self.assertEqual(record["factor_sha256"], rule["expected_factor_sha256"])
        forbidden = " ".join(
            self.registration["information_firewall"]["formal_M_may_not_read"]
        )
        self.assertIn("training tap vectors", forbidden)
        self.assertIn("training objectives or bounds", forbidden)
        self.assertIn("reference-preflight master points or cuts", forbidden)
        self.assertEqual(
            self.registration["stopping_rule"]["no_reference_clean_candidate"],
            "freeze NO_GO and do not run formal M",
        )


if __name__ == "__main__":
    unittest.main()
