import hashlib
import json
import unittest

from experiments.run_case57_pst4_13tap_congestion_migration_ac_screen import (
    OUTPUT,
    PREREGISTRATION,
    _profiles,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_case import load_pglib_case
from pst_decomp.matpower_network import (
    MatpowerPSTCase,
    PSTDevice,
    cycle_branch_indices,
)


RESULT_SHA256 = (
    "31328d762a42dffc7c0c5599c6679dde244f8399fd0a063f43a310072c687bf7"
)


class Case57PST4CongestionMigrationACScreenProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(
            PREREGISTRATION.read_text(encoding="utf-8")
        )
        cls.network = load_pglib_case(
            ROOT / cls.registration["network"]["source_path"]
        )

    def test_registration_sources_and_network_are_frozen(self):
        self.assertEqual(
            self.registration["status"],
            "FROZEN_BEFORE_ORIGINAL_AC_SCREEN",
        )
        for source in self.registration["source_freeze"]:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )
        self.assertFalse(self.registration["network"]["line_parameters_changed"])
        self.assertFalse(self.registration["network"]["generator_costs_changed"])
        self.assertFalse(self.registration["network"]["topology_changed"])

    def test_four_pst_realistic_domain_is_cycle_only_and_not_expanded(self):
        pst = self.registration["pst"]
        taps = tuple(pst["tap_values"])
        branches = tuple(pst["branch_indices"])
        self.assertEqual(branches, (7, 6, 10, 8))
        self.assertTrue(
            set(branches).issubset(cycle_branch_indices(self.network))
        )
        study = MatpowerPSTCase(
            network=self.network,
            pst_devices=tuple(
                PSTDevice(branch, taps, pst["step_degrees"])
                for branch in branches
            ),
        )
        self.assertEqual(study.tap_vector_count, 28561)
        self.assertEqual(study.tap_cost((0, 0, 0, 0)), 0.0)
        self.assertFalse(pst["cartesian_domain_may_be_expanded"])
        self.assertEqual(
            self.registration["dc_design_firewall"]["candidate_count"],
            6,
        )

    def test_pressure_ladder_is_total_controlled_and_precomputed(self):
        profiles = _profiles(self.registration, self.network)
        self.assertEqual(len(profiles), 3)
        base_total = sum(bus.pd_mw for bus in self.network.buses)
        amplitudes = []
        for profile, spec in zip(
            profiles,
            self.registration["pressure_ladder"],
        ):
            total = sum(
                bus.pd_mw * factor
                for bus, factor in zip(
                    self.network.buses,
                    profile["bus_load_multipliers"],
                )
            )
            self.assertAlmostEqual(
                total,
                profile["load_scale"] * base_total,
                places=8,
            )
            self.assertEqual(profile["factor_sha256"], spec["factor_sha256"])
            self.assertGreater(
                spec["dc_design_evidence"][
                    "primary_candidate_relative_improvement"
                ],
                0.05,
            )
            amplitudes.append(profile["redistribution_amplitude"])
        self.assertEqual(amplitudes, [1.25, 1.3, 1.35])

    def test_call_budget_and_information_firewall_are_closed(self):
        solver = self.registration["solver"]
        self.assertEqual(solver["maximum_screen_calls"], 9)
        self.assertEqual(solver["maximum_confirmation_calls"], 6)
        self.assertEqual(solver["maximum_original_ac_calls"], 15)
        firewall = self.registration["information_firewall"]
        self.assertFalse(firewall["master_may_run"])
        self.assertFalse(firewall["b2_may_run"])
        self.assertFalse(firewall["finalizer_may_run"])
        self.assertFalse(firewall["cartesian_tap_domain_may_be_expanded"])
        self.assertFalse(
            firewall[
                "screened_tap_objective_bound_or_ac_state_may_enter_future_root_or_master"
            ]
        )

    def test_result_obeys_protocol_when_present(self):
        if not OUTPUT.is_file():
            self.skipTest("case57 congestion-migration AC screen has not run")
        result = json.loads(OUTPUT.read_text(encoding="utf-8"))
        self.assertEqual(
            hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),
            RESULT_SHA256,
        )
        self.assertLessEqual(result["original_ac_call_count"], 15)
        self.assertEqual(result["cartesian_tap_vectors_evaluated"], 0)
        self.assertEqual(result["worker_failure_count"], 0)
        self.assertIn(
            result["status"],
            ("GO_ROOT_PREREGISTRATION", "NO_GO_PARTIAL_NOT_CLOSURE"),
        )
        self.assertEqual(result["status"], "NO_GO_PARTIAL_NOT_CLOSURE")
        self.assertEqual(result["original_ac_call_count"], 7)
        self.assertEqual(result["released_profile_ids"], [])
        self.assertEqual(result["confirmation_rows"], [])
        self.assertEqual(
            [
                row["physical_status"] for row in result["screen_zero_rows"]
            ],
            ["PASS", "PASS", "PARTIAL"],
        )
        self.assertTrue(all(
            row["physical_status"] == "PARTIAL"
            for rows in result["screen_candidate_rows"]
            for row in rows
        ))
        if result["screen_result"] == "GO":
            selected = result["selected_candidate"]
            self.assertGreaterEqual(
                selected["apparent_relative_improvement"],
                self.registration["go_gate"]["minimum_relative_improvement"],
            )
            self.assertGreaterEqual(
                selected["certified_relative_advantage"],
                self.registration["go_gate"][
                    "minimum_certified_relative_advantage"
                ],
            )
            self.assertGreaterEqual(
                max(abs(value) for value in selected["tap_vector"]),
                self.registration["go_gate"]["far_tap_minimum_index"],
            )


if __name__ == "__main__":
    unittest.main()
