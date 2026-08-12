"""Integrity gates for the frozen Jabr/NESTA IEEE-14 comparison artifacts."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT / "results/experiments/jabr_nesta_case14_table_v_style_v1.json"
SOURCE_MANIFEST = ROOT / "third_party/jabr_oa_reference/SOURCE_MANIFEST.json"


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JabrNestaCase14ArtifactTests(unittest.TestCase):
    def test_final_comparison_passes_narrow_publication_gates(self) -> None:
        record = _read_json(FINAL)
        self.assertEqual(
            record["status"],
            "PASS_PUBLISHABLE_NARROW_COMPARISON_PARTIAL_CERTIFICATE",
        )
        self.assertTrue(record["checks"]["same_returned_physical_configuration"])
        self.assertTrue(record["checks"]["same_independent_ac_objective"])
        self.assertTrue(record["checks"]["jabr_original_ac_verified"])
        self.assertTrue(record["checks"]["method_original_ac_verified"])
        self.assertTrue(record["checks"]["method_joint_root_certified"])
        self.assertFalse(record["checks"]["method_strict_luo_complete"])
        self.assertFalse(record["reporting_boundary"]["milp_comparator_included"])
        self.assertEqual(len(record["paper_ready_rows"]), 2)

        jabr, method_m = record["paper_ready_rows"]
        self.assertAlmostEqual(
            jabr["independent_ac_objective"],
            method_m["independent_ac_objective"],
            places=8,
        )
        self.assertIsNone(jabr["lower_bound"])
        self.assertAlmostEqual(method_m["gap_percent"], 0.1208781315, places=8)

    def test_final_sources_match_recorded_hashes(self) -> None:
        record = _read_json(FINAL)
        for source in record["source_artifacts"].values():
            path = ROOT / source["path"]
            self.assertTrue(path.is_file(), source["path"])
            self.assertEqual(_sha256(path), source["sha256"], source["path"])

    def test_vendored_reproduction_sources_match_manifest(self) -> None:
        manifest = _read_json(SOURCE_MANIFEST)
        base = SOURCE_MANIFEST.parent
        self.assertEqual(
            manifest["implementation_kind"],
            "independent reproduction, not author-supplied source",
        )
        overlays = {
            row["path"]: row["current_sha256"]
            for row in manifest["runtime_instrumentation_overlays"]
        }
        for relative, copied in manifest["copied_source_sha256"].items():
            path = base / relative
            self.assertTrue(path.is_file(), relative)
            expected = overlays.get(relative, copied)
            self.assertEqual(_sha256(path), expected, relative)


if __name__ == "__main__":
    unittest.main()
