import hashlib
import json
import unittest

from experiments.run_case39_pst3_13tap_dc_admission import (
    OUTPUT,
    PREREGISTRATION,
    _placement_condition,
    _profiles,
    _target_sets,
    _cycle_projection,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import cycle_branch_indices


class Case39PST3DCAdmissionProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.network = load_pglib_case(
            ROOT / cls.registration["network"]["source_path"]
        )

    def test_official_network_and_runner_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_DC_ADMISSION",
        )
        self.assertEqual(self.network.dataset_version, "v23.07")
        self.assertEqual(self.network.cycle_rank, 8)
        self.assertEqual(len(self.network.buses), 39)
        self.assertEqual(len(self.network.branches), 46)
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_realistic_three_pst_domain_is_not_expanded(self):
        pst = self.registration["pst"]
        self.assertEqual(pst["count"], 3)
        self.assertEqual(pst["tap_values"], list(range(-6, 7)))
        self.assertEqual(pst["step_degrees"], 2.5)
        self.assertEqual(pst["range_degrees"], [-15.0, 15.0])
        self.assertEqual(pst["direct_tap_cost"], 0.0)
        self.assertEqual(pst["cartesian_size_metadata_only"], 2197)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertGreater(len(cycle_branch_indices(self.network)), 3)

    def test_profile_family_is_deterministic_and_total_preserving(self):
        targets = _target_sets(self.network, self.registration)
        profiles = _profiles(self.network, self.registration)
        self.assertEqual(len(targets), 21)
        self.assertGreater(len(profiles), 300)
        self.assertEqual(
            len({row["factor_sha256"] for row in profiles}),
            len(profiles),
        )
        base_total = self.network.total_load_mw
        for row in profiles:
            total = sum(
                bus.pd_mw * factor
                for bus, factor in zip(
                    self.network.buses,
                    row["bus_load_multipliers"],
                )
            )
            self.assertAlmostEqual(
                total,
                row["load_scale"] * base_total,
                places=7,
            )

    def test_information_firewall_closes_ac_root_and_master(self):
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["original_ac_may_run_before_dc_go"])
        self.assertFalse(firewall["strict_root_may_run"])
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])

    def test_cycle_projection_can_identify_three_controls(self):
        projection = _cycle_projection(self.network)
        eligible = cycle_branch_indices(self.network)
        found = False
        for left in range(len(eligible)):
            for middle in range(left + 1, len(eligible)):
                for right in range(middle + 1, len(eligible)):
                    rank, sigma = _placement_condition(
                        projection,
                        (
                            eligible[left],
                            eligible[middle],
                            eligible[right],
                        ),
                    )
                    if rank == 3 and sigma >= 0.15:
                        found = True
                        break
                if found:
                    break
            if found:
                break
        self.assertTrue(found)

    def test_result_remains_training_only_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case39 DC admission has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertIn(
            result["status"],
            (
                "GO_PREREGISTER_ORIGINAL_AC",
                "NO_GO_PARTIAL_NOT_CLOSURE",
            ),
        )
        self.assertFalse(result["cartesian_tap_domain_expanded"])
        self.assertEqual(result["original_ac_call_count"], 0)
        self.assertEqual(result["strict_root_call_count"], 0)
        self.assertEqual(result["master_call_count"], 0)
        self.assertIn("TRAINING_ONLY_DC", result["scientific_scope"])
        for row in result["retained_candidates"]:
            self.assertEqual(row["cycle_projection_rank"], 3)
            self.assertGreaterEqual(
                row["cycle_projection_minimum_singular_value"],
                self.registration["dc_screen"][
                    "minimum_cycle_projection_singular_value"
                ],
            )
            self.assertGreaterEqual(
                max(abs(value) for value in row["far_tap_vector"]),
                self.registration["dc_screen"]["far_tap_minimum_index"],
            )
            self.assertGreaterEqual(
                row["fixed_dc_relative_improvement"],
                self.registration["dc_screen"][
                    "minimum_fixed_dc_relative_improvement"
                ],
            )


if __name__ == "__main__":
    unittest.main()
