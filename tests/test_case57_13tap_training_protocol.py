import hashlib
import json
import unittest
from pathlib import Path

from pst_decomp.case14_congestion_protocol import (
    build_structured_pressure_profiles,
)
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "experiments/case57_13tap_training_preregistration.json"
V2_REGISTRATION = (
    ROOT / "experiments/case57_13tap_continuation_training_v2_preregistration.json"
)


class Case57ThirteenTapTrainingProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
        cls.network = load_pglib_case(
            ROOT / cls.registration["network"]["source_path"]
        )

    def test_frozen_hashes_and_physical_domain(self):
        registration = self.registration
        self.assertEqual(registration["status"], "FROZEN_BEFORE_EXECUTION")
        case_path = ROOT / registration["network"]["source_path"]
        self.assertEqual(
            hashlib.sha256(case_path.read_bytes()).hexdigest(),
            registration["network"]["source_sha256"],
        )
        runner = ROOT / registration["runner"]["path"]
        self.assertEqual(
            hashlib.sha256(runner.read_bytes()).hexdigest(),
            registration["runner"]["sha256"],
        )
        taps = tuple(registration["pst"]["tap_values"])
        self.assertEqual(taps, tuple(range(-6, 7)))
        cycle = frozenset(cycle_branch_indices(self.network))
        branches = tuple(
            registration["training_screen"]["fixed_corridor_branches"][:2]
        )
        self.assertTrue(set(branches).issubset(cycle))
        study = MatpowerPSTCase(
            network=self.network,
            pst_devices=tuple(PSTDevice(branch, taps, 2.5) for branch in branches),
        )
        self.assertEqual(study.tap_vector_count, 169)
        self.assertEqual(study.tap_cost((0, 0)), 0.0)

    def test_registered_pressure_family_is_positive_and_total_controlled(self):
        config = self.registration["training_screen"]
        profiles = build_structured_pressure_profiles(
            self.network,
            load_scales=tuple(config["load_scales"]),
            redistribution_amplitudes=tuple(config["redistribution_amplitudes"]),
            target_bus_sets=tuple(tuple(row) for row in config["target_bus_sets"]),
        )
        self.assertEqual(len(profiles), 72)
        base_total = sum(bus.pd_mw for bus in self.network.buses)
        base = tuple(bus.pd_mw for bus in self.network.buses)
        for profile in profiles:
            self.assertTrue(all(value > 0.0 for value in profile.bus_load_multipliers))
            total = sum(
                load * factor
                for load, factor in zip(base, profile.bus_load_multipliers)
            )
            self.assertAlmostEqual(total, profile.load_scale * base_total, places=8)

    def test_v2_is_a_matched_confirmation_amendment_not_a_gate_relaxation(self):
        registration = json.loads(V2_REGISTRATION.read_text(encoding="utf-8"))
        self.assertEqual(registration["status"], "FROZEN_BEFORE_EXECUTION")
        for path_key, hash_key in (
            (("network", "source_path"), ("network", "source_sha256")),
            (("v1_provenance", "result_path"), ("v1_provenance", "result_sha256")),
            (("runner", "path"), ("runner", "sha256")),
        ):
            path = ROOT / registration[path_key[0]][path_key[1]]
            expected = registration[hash_key[0]][hash_key[1]]
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected)
        self.assertEqual(
            registration["go_gate"]["far_tap_minimum_degrees"],
            self.registration["go_gate"]["far_tap_minimum_degrees"],
        )
        self.assertEqual(
            registration["go_gate"]["minimum_relative_improvement"],
            self.registration["go_gate"]["minimum_relative_improvement"],
        )
        cycle = frozenset(cycle_branch_indices(self.network))
        branches = registration["training_screen"]["pst_branch_indices"]
        self.assertEqual(len(set(branches)), 2)
        self.assertTrue(set(branches).issubset(cycle))
        self.assertEqual(
            registration["training_screen"][
                "matched_confirmation_time_limit_seconds"
            ],
            300.0,
        )


if __name__ == "__main__":
    unittest.main()
