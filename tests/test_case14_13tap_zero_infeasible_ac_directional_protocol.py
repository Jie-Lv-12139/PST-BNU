import hashlib
import json
import unittest

from pst_decomp.case14_congestion_protocol import ROOT, case14_cycle_branches


REGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_ac_directional_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case14_13tap_zero_infeasible_ac_directional_screen.py"
)


class Case14ZeroInfeasibleACDirectionalProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    def test_budget_and_physical_scope_are_frozen(self):
        gate = self.registration["ac_gate"]
        self.assertEqual(gate["maximum_boundary_calls"], 3)
        self.assertEqual(gate["maximum_direction_calls"], 76)
        self.assertEqual(gate["maximum_combination_calls"], 24)
        self.assertEqual(gate["maximum_total_calls"], 103)
        physical = self.registration["physical_scope"]
        self.assertFalse(physical["zero_tap_feasibility_required"])
        self.assertEqual(physical["pst_direct_cost"], 0.0)
        self.assertEqual(physical["positions_per_pst"], 13)
        self.assertEqual(physical["step_degrees"], 2.5)
        self.assertTrue(
            physical["placement_selected_only_from_cycle_branches"]
        )

    def test_sources_and_parent_result_are_hash_locked(self):
        rows = (
            self.registration["source_freeze"]
            + [self.registration["source_result"]]
        )
        for source in rows:
            path = ROOT / source["path"]
            self.assertEqual(
                hashlib.sha256(path.read_bytes()).hexdigest(),
                source["sha256"],
            )

    def test_runner_is_noncartesian_and_does_not_repeat_dc_search(self):
        source = RUNNER.read_text(encoding="utf-8")
        self.assertNotIn(".tap_vectors(", source)
        self.assertNotIn("itertools.product", source)
        self.assertNotIn("solve_dc_opf", source)
        self.assertIn("GO_STRICT_ORDER2_ROOT", source)

    def test_profile_and_filler_selection_are_deterministic(self):
        source_path = ROOT / self.registration["source_result"]["path"]
        source = json.loads(source_path.read_text(encoding="utf-8"))
        unique = {}
        for row in source["candidate_records"]:
            key = tuple(row["active_load_multipliers"])
            unique.setdefault(key, row)
        profile = min(unique.values(), key=lambda row: (
            row["positive_active_multiplier_ratio"],
            tuple(row["recipient_buses"]),
            row["transfer_share"],
            tuple(row["active_load_multipliers"]),
        ))
        self.assertAlmostEqual(
            profile["positive_active_multiplier_ratio"],
            7.169221209610603,
        )
        self.assertEqual(profile["recipient_buses"], [5, 6, 11, 12, 13, 14])
        cycle = tuple(case14_cycle_branches())
        branch = cycle[-1]
        fillers = tuple(value for value in cycle if value != branch)[:3]
        placement = (branch, *fillers)
        self.assertEqual(len(placement), 4)
        self.assertEqual(len(set(placement)), 4)
        self.assertTrue(set(placement).issubset(set(cycle)))


if __name__ == "__main__":
    unittest.main()
