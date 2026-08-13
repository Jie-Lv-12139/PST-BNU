"""Integrity and claim-boundary gates for the Jabr Table-V-scope matrix."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
FINAL = (
    ROOT
    / "results/experiments/jabr_nesta_table_v_misocp_comparison_v6.json"
)
REGISTRATION = (
    ROOT
    / "experiments/jabr_nesta_table_v_misocp_v6_analysis_registration.json"
)


def _read(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JabrNestaTableVVersion6ArtifactTests(unittest.TestCase):
    def test_complete_scope_preserves_explicit_partial_rows(self) -> None:
        record = _read(FINAL)
        self.assertEqual(
            record["status"],
            "PASS_COMPLETE_13_CASE_SCOPE_WITH_EXPLICIT_PARTIAL_CERTIFICATES",
        )
        self.assertEqual(len(record["rows"]), 13)
        self.assertEqual(
            record["summary"]["independently_ac_verified_feasible_cases"],
            11,
        )
        self.assertEqual(record["summary"]["matched_global_infeasible_cases"], 2)
        self.assertGreaterEqual(record["summary"]["method_m_global_certificates"], 9)
        self.assertGreaterEqual(record["summary"]["method_m_partial_certificates"], 1)
        self.assertGreaterEqual(record["summary"]["method_m_strictly_better_incumbents"], 1)
        self.assertEqual(record["summary"]["method_m_strictly_worse_incumbents"], 0)

    def test_case29_claim_and_case30_fsr_partial_boundary(self) -> None:
        record = _read(FINAL)
        rows = {row["case_key"]: row for row in record["rows"]}
        case29 = rows["nesta_case29_edin"]
        self.assertLess(
            case29["comparison"][
                "relative_economic_difference_method_m_minus_jabr_percent"
            ],
            -0.05,
        )
        self.assertEqual(case29["method_m"]["counts"]["generators_off"], 30)
        self.assertEqual(
            case29["paper_table_iii_misocp_reference"]["go"], 30
        )
        self.assertTrue(case29["method_m"]["original_ac"]["independently_verified"])
        self.assertTrue(
            case29["jabr_reproduction"]["original_ac"]["independently_verified"]
        )

        case30 = rows["nesta_case30_fsr"]
        self.assertEqual(
            case30["method_m"]["certificate_status"],
            "PARTIAL_OPEN_INTERVAL",
        )
        self.assertGreater(case30["method_m"]["certified_gap_percent"], 0.001)

    def test_no_pst_comparison_does_not_claim_strict_luo_transfer(self) -> None:
        record = _read(FINAL)
        self.assertFalse(record["scope"]["pst_devices_present"])
        self.assertEqual(record["scope"]["direct_discrete_cost"], 0)
        self.assertNotIn("Jabr MILP OA", record["scope"]["comparator"])
        for row in record["rows"]:
            self.assertEqual(
                row["method_m"]["strict_luo_status"],
                "PARTIAL_DEVICE_SEMANTICS_NOT_PST",
            )
            self.assertEqual(
                row["method_m"]["cross_configuration_cglp_obbt_status"],
                "PARTIAL_NOT_TRANSFERRED_TO_GENERATOR_SHUNT_SELECTORS",
            )

    def test_every_frozen_artifact_and_lineage_hash_resolves(self) -> None:
        registration = _read(REGISTRATION)
        for relative, digest in registration["frozen_artifacts"].items():
            path = ROOT / relative
            self.assertTrue(path.is_file(), relative)
            self.assertEqual(_sha256(path), digest, relative)

        record = _read(FINAL)
        for row in record["rows"]:
            entries = [
                row["jabr_artifact"],
                row["method_m"]["certificate_artifact"],
                row["method_m"]["incumbent_artifact"],
                row["method_m"]["state_artifact"],
                *row["method_m"]["lineage_artifacts"],
            ]
            for artifact in entries:
                path = ROOT / artifact["path"]
                self.assertTrue(path.is_file(), artifact["path"])
                self.assertEqual(_sha256(path), artifact["sha256"])

    def test_original_ac_residual_gate_is_uniform(self) -> None:
        record = _read(FINAL)
        for row in record["rows"]:
            for method_key in ("jabr_reproduction", "method_m"):
                ac = row[method_key]["original_ac"]
                if ac["objective"] is None:
                    self.assertFalse(ac["independently_verified"])
                    continue
                self.assertTrue(ac["independently_verified"])
                self.assertLessEqual(ac["max_power_balance_residual_mva"], 1e-6)
                self.assertLessEqual(ac["max_limit_violation"], 1e-6)

    def test_author_download_matches_all_frozen_table_v_companions(self) -> None:
        record = _read(FINAL)
        validation = record["source_data_validation"]
        self.assertEqual(
            validation["status"],
            "PASS_13_OF_13_TABLE_V_DATA_FILES_BYTE_IDENTICAL",
        )
        self.assertEqual(validation["table_v_scope_file_count"], 13)
        self.assertEqual(len(validation["files"]), 13)
        self.assertEqual(
            validation["readme"]["status"],
            "PASS_TEXT_IDENTICAL_EXCEPT_VENDORED_TRAILING_NEWLINE",
        )
        artifact = validation["artifact"]
        self.assertEqual(
            _sha256(ROOT / artifact["path"]), artifact["sha256"]
        )


if __name__ == "__main__":
    unittest.main()
