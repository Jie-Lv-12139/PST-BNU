import hashlib
import json
import unittest
from pathlib import Path

from pglib_artifact_test_support import benchmark_result_from_record
from pst_decomp.pglib_publication_benchmark import (
    render_pglib_publication_benchmark_report,
)


RESULTS = Path("results/experiments")
PREFIX = "pglib_case118_pst4_comparators_scale-pst4-tap13-"
STEMS = {
    "placement": f"{PREFIX}placement60s",
    "B2": f"{PREFIX}b2-pobbt75-misocp165-ac60-budget300s",
    "B4": f"{PREFIX}b4-strict-budget25-300s",
    "B5": f"{PREFIX}b5-strict-budget25-rho25-300s",
    "M": f"{PREFIX}m-strict-budget25-rho25-300s",
}
SHA256 = {
    "placement": "c30836323bff384ea639e30864901c6fade5afcd4066ba67b497f7c83a6afbda",
    "B2": "5246c98ce80646df10c27d46b5223645b7f6e7f5d2ee523102622e6dd699c58b",
    "B4": "9f274811ef6da4b306fdbd63895cabb71a5488eae9aeb9204688ef043a7a8a16",
    "B5": "c42b317e40463350503110ad84e1e1ba5a9424f649c59ff6d2d6b9b3924ab5b2",
    "M": "fedaf0885647b22b4205e45bab919e5d35c9fc703799c30c5415291ec48009b3",
}


def _load(label):
    stem = STEMS[label]
    raw_path = RESULTS / f"{stem}.json"
    report_path = RESULTS / f"{stem}.md"
    return json.loads(raw_path.read_text()), report_path.read_text()


def _assert_artifact(test, label, raw, report):
    stem = STEMS[label]
    test.assertEqual(
        hashlib.sha256((RESULTS / f"{stem}.json").read_bytes()).hexdigest(),
        SHA256[label],
    )
    test.assertEqual(
        report,
        render_pglib_publication_benchmark_report(
            benchmark_result_from_record(raw)
        ),
    )


class PGLibCase118ComparatorArtifactTests(unittest.TestCase):
    def test_zero_tap_pilot_freezes_audited_cycle_placement(self):
        raw, report = _load("placement")
        row, = raw["rows"]

        self.assertEqual(raw["status"], "PARTIAL")
        self.assertEqual(raw["case"], "pglib_opf_case118_ieee")
        self.assertEqual(raw["dataset_version"], "v23.07")
        self.assertEqual(
            raw["source_sha256"],
            "b1af0833849040c04babc3700631cff0d9afa66b79c5d3e13ae79bdf516cec78",
        )
        self.assertEqual(raw["pst_branch_indices"], [105, 162, 104, 154])
        self.assertEqual(
            raw["pst_endpoints"],
            [[49, 69], [100, 103], [47, 69], [94, 100]],
        )
        self.assertTrue(raw["pst_on_cycle"])
        self.assertEqual(raw["direct_tap_cost"], 0.0)
        self.assertEqual(
            raw["placement_rule"],
            "zero_tap_ac_loading_feasible_incumbent_pilot",
        )
        self.assertIn("physical_audit=PASS", raw["placement_information_scope"])
        self.assertIn(
            "zero_tap_ac_feasible_incumbent_not_global_truth",
            raw["placement_information_scope"],
        )
        self.assertEqual(row["method"], "B0")
        self.assertEqual(row["tap_vector"], [0, 0, 0, 0])
        self.assertEqual(row["tap_cost"], 0.0)
        self.assertEqual(row["cartesian_tap_vector_count"], 28_561)
        self.assertEqual(row["status"], "PASS")
        self.assertLessEqual(row["ac_balance_residual"], 1e-6)
        self.assertEqual(row["max_limit_violation"], 0.0)
        _assert_artifact(self, "placement", raw, report)

    def test_controlled_300s_rows_reject_a_single_scenario_scale_crossover(self):
        artifacts = {label: _load(label) for label in ("B2", "B4", "B5", "M")}
        rows = {}
        for label, (raw, report) in artifacts.items():
            with self.subTest(method=label):
                row, = raw["rows"]
                rows[label] = row
                self.assertEqual(raw["status"], "PARTIAL")
                self.assertEqual(raw["case"], "pglib_opf_case118_ieee")
                self.assertEqual(raw["direct_tap_cost"], 0.0)
                self.assertEqual(raw["pst_branch_indices"], [105, 162, 104, 154])
                self.assertTrue(raw["pst_on_cycle"])
                self.assertEqual(row["method"], label)
                self.assertEqual(row["tap_cost"], 0.0)
                self.assertEqual(row["selector_binary_count"], 52)
                self.assertEqual(row["cartesian_tap_vector_count"], 28_561)
                self.assertFalse(row["active_path_materialized_tap_vectors"])
                self.assertEqual(row["status"], "PARTIAL")
                self.assertLessEqual(row["ac_balance_residual"], 1e-6)
                self.assertEqual(row["max_limit_violation"], 0.0)
                _assert_artifact(self, label, raw, report)

        b2 = rows["B2"]
        b4 = rows["B4"]
        b5 = rows["B5"]
        proposed = rows["M"]
        b2_config = artifacts["B2"][0]["run_configuration"]

        self.assertEqual(b2_config["direct_pobbt_time_limit_seconds"], 75.0)
        self.assertEqual(b2_config["direct_time_limit_seconds"], 165.0)
        self.assertEqual(b2_config["direct_ac_time_limit_seconds"], 60.0)
        self.assertEqual(
            b2_config["fixed_budget_eligibility"],
            "ELIGIBLE_CONTROLLED_BUDGET",
        )
        self.assertEqual(b2["tap_vector"], [-6, 4, -6, -3])
        self.assertTrue(any(tap != 0 for tap in b2["tap_vector"]))
        self.assertEqual(b2["termination_reason"], "optimal")
        self.assertLess(b2["wall_seconds"], 300.0)

        self.assertEqual(b4["tap_vector"], [0, 0, 0, 0])
        self.assertEqual(b4["lower_bound"], 0.0)
        self.assertEqual(b4["branching_oracles"], 1)
        self.assertEqual(b4["main_loop_spatial_nodes"], 5)
        self.assertEqual(b4["cuts_by_family"]["parametric_obbt"], 0)
        self.assertEqual(b4["strict_luo_status"], "PASS")
        self.assertEqual(b4["integrated_kocuk_luo_status"], "PARTIAL")

        self.assertEqual(b5["tap_vector"], [-6, 6, 6, -6])
        self.assertEqual(proposed["tap_vector"], b5["tap_vector"])
        self.assertEqual(proposed["lower_bound"], b5["lower_bound"])
        self.assertEqual(proposed["upper_bound"], b5["upper_bound"])
        self.assertEqual(proposed["gap_percent"], b5["gap_percent"])
        for row in (b5, proposed):
            self.assertEqual(row["root_only_oracles"], 1)
            self.assertEqual(row["branching_oracles"], 0)
            self.assertEqual(row["main_loop_spatial_nodes"], 1)
            self.assertEqual(row["strict_luo_status"], "PARTIAL")
            self.assertEqual(row["integrated_kocuk_luo_status"], "PARTIAL")
            self.assertEqual(row["termination_reason"], "wall_time_limit")

        for decomposition in (b5, proposed):
            self.assertLess(b2["upper_bound"], decomposition["upper_bound"])
            self.assertGreater(b2["lower_bound"], decomposition["lower_bound"])
            self.assertLess(b2["gap_percent"], decomposition["gap_percent"])
            self.assertLess(b2["wall_seconds"], decomposition["wall_seconds"])


if __name__ == "__main__":
    unittest.main()
