from __future__ import annotations

import json
import unittest
from pathlib import Path

from case14_ac_sensitivity_support import solve_ac_diagnostic_task
from case14_qv_direction_support import build_qv_directed_profiles
from pst_decomp.case14_congestion_protocol import load_case14_network


class Case14ACSensitivitySupportTests(unittest.TestCase):
    def test_diagnostic_task_preserves_voltage_and_physical_audit_fields(self):
        row = solve_ac_diagnostic_task((
            "base",
            (1.0,) * 14,
            (0, 1, 2, 7),
            (0, 0, 0, 0),
            60.0,
            0.02,
        ))

        self.assertIsNone(row["worker_error"])
        self.assertEqual(row["physical_status"], "PASS")
        self.assertEqual(len(row["vm"]), 14)
        self.assertEqual(len(row["va_deg"]), 14)
        self.assertEqual(len(row["qg_mvar"]), 5)
        self.assertEqual(len(row["branch_from_mva"]), 20)
        self.assertLessEqual(row["max_limit_violation"], 1e-6)

    def test_qv_directed_profiles_preserve_active_load_and_registered_count(self):
        root = Path(__file__).resolve().parents[1]
        source = json.loads(
            (
                root / "results" / "experiments"
                / "case14_13tap_qv_sensitivity_training_v1.json"
            ).read_text(encoding="utf-8")
        )
        base = next(
            row for row in source["profile_records"]
            if row["profile_name"] == "base"
        )
        network = load_case14_network()
        anchor = tuple(base["bus_load_multipliers"])
        profiles = build_qv_directed_profiles(
            network,
            anchor,
            bus14_reductions=(0.1, 0.2, 0.3),
            bus4_reductions=(0.1, 0.2, 0.3),
            bus6_targets=(0.35, 0.45, 0.55),
        )
        anchor_total = sum(
            bus.pd_mw * factor
            for bus, factor in zip(network.buses, anchor)
        )

        self.assertEqual(len(profiles), 27)
        for profile, _controls in profiles:
            total = sum(
                bus.pd_mw * factor
                for bus, factor in zip(
                    network.buses,
                    profile.bus_load_multipliers,
                )
            )
            self.assertAlmostEqual(total, anchor_total, places=9)
            self.assertGreater(min(profile.bus_load_multipliers), 0.0)


if __name__ == "__main__":
    unittest.main()
