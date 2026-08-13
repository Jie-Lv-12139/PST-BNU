"""Integrity and claim-boundary gates for the three-method Table-V artifact."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
FINAL = (
    ROOT
    / "results/experiments/jabr_nesta_table_v_three_method_comparison_v1.json"
)
REGISTRATION = (
    ROOT
    / "experiments/jabr_nesta_table_v_joint_miqcp_v1_analysis_registration.json"
)


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JabrNestaTableVThreeMethodArtifactTests(unittest.TestCase):
    def test_complete_scope_and_explicit_partial_status(self) -> None:
        record = _read(FINAL)
        self.assertTrue(record["status"].startswith("PARTIAL_"))
        self.assertEqual(len(record["rows"]), 13)
        summary = record["summary"]
        self.assertEqual(summary["feasible_cases"], 11)
        self.assertEqual(summary["matched_global_infeasible_cases"], 2)
        self.assertEqual(summary["method_m_global_certificates"], 10)
        self.assertEqual(summary["miqcp_global_certificates"], 6)
        self.assertEqual(summary["method_m_independent_ac_incumbents"], 11)
        self.assertEqual(summary["miqcp_independent_ac_incumbents"], 10)
        self.assertEqual(summary["same_method_m_miqcp_economic_objective_cases"], 8)
        self.assertEqual(summary["method_m_strictly_better_than_miqcp_cases"], 2)
        self.assertEqual(summary["miqcp_strictly_better_than_method_m_cases"], 0)

    def test_method_m_advantage_and_partial_boundaries_are_factual(self) -> None:
        rows = {row["case_key"]: row for row in _read(FINAL)["rows"]}
        self.assertGreater(
            rows["nesta_case14_ieee"]["comparison"][
                "relative_economic_difference_miqcp_minus_method_m_percent"
            ],
            0.005,
        )
        self.assertGreater(
            rows["nesta_case24_ieee_rts"]["comparison"][
                "relative_economic_difference_miqcp_minus_method_m_percent"
            ],
            0.19,
        )
        case24 = rows["nesta_case24_ieee_rts"]["joint_ac_miqcp"]
        self.assertTrue(case24["independent_original_ac_verified"])
        self.assertFalse(case24["fixed_configuration_objective_match"])
        self.assertEqual(
            case24["comparison_status"],
            "PARTIAL_AC_FEASIBLE_BUT_MIQCP_STATE_NOT_FIXED_CONFIGURATION_OPTIMAL",
        )
        case30 = rows["nesta_case30_fsr"]["joint_ac_miqcp"]
        self.assertEqual(case30["comparison_status"], "PARTIAL_TIME_LIMIT_NO_INCUMBENT")
        self.assertIsNone(case30["independent_original_ac_objective"])
        self.assertIsNone(case30["certified_ac_upper_bound_gap_percent"])

    def test_every_miqcp_feasible_comparison_uses_independent_ac(self) -> None:
        record = _read(FINAL)
        for row in record["rows"]:
            miqcp = row["joint_ac_miqcp"]
            objective = miqcp["independent_original_ac_objective"]
            if objective is None:
                self.assertFalse(miqcp["independent_original_ac_verified"])
                continue
            self.assertTrue(miqcp["independent_original_ac_verified"])
            self.assertLessEqual(
                miqcp["independent_original_ac_balance_residual_mva"], 1e-7
            )
            self.assertLessEqual(
                miqcp["independent_original_ac_max_limit_violation"], 1e-7
            )
            self.assertIsNotNone(miqcp["certified_ac_upper_bound_gap_percent"])

    def test_runtime_anomalies_are_not_hidden(self) -> None:
        summary = _read(FINAL)["summary"]
        self.assertEqual(
            summary["miqcp_solver_runtime_overrun_cases"],
            [
                "nesta_case30_fsr",
                "nesta_case30_ieee",
                "nesta_case39_epri",
            ],
        )
        self.assertEqual(
            summary["independent_ac_runtime_overrun_cases"],
            ["nesta_case30_ieee", "nesta_case39_epri"],
        )
        self.assertGreater(
            summary["sum_reported_miqcp_runtime_seconds"],
            summary["formal_matrix_wall_seconds"],
        )

    def test_frozen_hashes_and_embedded_case_artifacts_resolve(self) -> None:
        registration = _read(REGISTRATION)
        for relative, digest in registration["frozen_artifacts"].items():
            path = ROOT / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(_sha256(path), digest, relative)
        for row in _read(FINAL)["rows"]:
            artifact = row["joint_ac_miqcp"]["artifact"]
            self.assertEqual(_sha256(ROOT / artifact["path"]), artifact["sha256"])

        source_manifest = _read(
            ROOT
            / "experiments/jabr_nesta_table_v_joint_miqcp_v1_source_manifest.json"
        )
        for relative, digest in source_manifest["files"].items():
            path = ROOT / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(_sha256(path), digest, relative)

    def test_no_pst_or_speed_superiority_claim(self) -> None:
        record = _read(FINAL)
        self.assertFalse(record["scope"]["pst_devices_present"])
        conclusion = record["paper_usable_conclusion"].lower()
        self.assertIn("not speed", conclusion)
        self.assertIn("partial", conclusion)
        self.assertNotIn("strict luo superiority", conclusion)


if __name__ == "__main__":
    unittest.main()
