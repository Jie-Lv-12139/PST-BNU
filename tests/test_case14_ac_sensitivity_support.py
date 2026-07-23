from __future__ import annotations

import unittest

from case14_ac_sensitivity_support import solve_ac_diagnostic_task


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


if __name__ == "__main__":
    unittest.main()
