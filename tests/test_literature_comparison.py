from __future__ import annotations

import hashlib
import json
import math
import unittest
from pathlib import Path

from pst_decomp.case14_congestion_protocol import build_case14_study
from pst_decomp.literature_comparison import (
    cycle_metrics,
    lifted_branch_flows,
    phasor_branch_flows,
)
from pst_decomp.matpower_perspective import build_matpower_direct_disjunction_model


ROOT = Path(__file__).resolve().parents[1]


class LiteratureComparisonTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.study = build_case14_study((0, 2, 5, 9))

    def test_lifted_and_phasor_branch_flows_match_on_rank_one_state(self):
        study = self.study
        vm = tuple(1.0 + 0.001 * index for index, _ in enumerate(study.network.buses))
        va_deg = tuple(-0.4 * index for index, _ in enumerate(study.network.buses))
        taps = (1, -2, 3, -1)
        positions = {bus.bus_id: index for index, bus in enumerate(study.network.buses)}
        v_sq = tuple(value * value for value in vm)
        c_values = []
        s_values = []
        theta = tuple(math.radians(value) for value in va_deg)
        for branch in study.network.branches:
            left = positions[branch.from_bus]
            right = positions[branch.to_bus]
            product = vm[left] * vm[right]
            delta = theta[left] - theta[right]
            c_values.append(product * math.cos(delta))
            s_values.append(product * math.sin(delta))
        phasor = phasor_branch_flows(study, taps, vm, va_deg)
        lifted = lifted_branch_flows(study, taps, v_sq, c_values, s_values)
        self.assertLess(
            max(
                abs(left - right)
                for left_pair, right_pair in zip(phasor, lifted)
                for left, right in zip(left_pair, right_pair)
            ),
            1e-9,
        )
        cycle = cycle_metrics(study, c_values, s_values, theta)
        self.assertEqual(cycle["fundamental_cycle_count"], study.network.cycle_rank)
        self.assertLess(cycle["maximum_recovered_atan_cycle_residual_deg"], 1e-10)
        self.assertLess(cycle["maximum_explicit_theta_cycle_residual_deg"], 1e-10)

    def test_direct_model_accepts_only_registered_angle_envelopes(self):
        default_model = build_matpower_direct_disjunction_model(self.study)
        explicit_default = build_matpower_direct_disjunction_model(
            self.study,
            angle_envelope_method="kocuk_at",
        )
        self.assertEqual(len(default_model.constraints), len(explicit_default.constraints))
        model = build_matpower_direct_disjunction_model(
            self.study,
            angle_envelope_method="chowdhury_cyclic",
        )
        self.assertGreater(len(model.constraints), 0)
        with self.assertRaisesRegex(ValueError, "angle envelope method"):
            build_matpower_direct_disjunction_model(
                self.study,
                angle_envelope_method="unsupported",
            )


class LiteratureComparisonArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = ROOT / "results/experiments/case14_literature_comparison_v2.json"
        cls.record = json.loads(cls.path.read_text(encoding="utf-8"))

    def test_v2_preserves_raw_solver_provenance_and_marks_partial_items(self):
        record = self.record
        source = ROOT / record["source_v1_path"]
        self.assertEqual(
            hashlib.sha256(source.read_bytes()).hexdigest(),
            record["source_v1_sha256"],
        )
        self.assertEqual(record["completion_classification"], "COMPLETE")
        self.assertEqual(record["metric_completeness"], "PARTIAL")
        statuses = {row["status"] for row in record["partial_items"]}
        self.assertIn("PARTIAL_NOT_EXPOSED_BY_SOLVER", statuses)
        self.assertIn("PARTIAL_AC_INFEASIBLE", statuses)
        self.assertIn("PARTIAL_TIME_LIMIT", statuses)

    def test_each_comparator_has_real_solver_and_original_ac_evidence(self):
        record = self.record
        m = record["group_a"]["proposed_method"]
        a = record["group_a"]["baseline"]
        b = record["group_b"]["baseline"]
        self.assertEqual(tuple(m["tap_vector"]), (2, -6, 5, 1))
        self.assertEqual(tuple(a["tap_vector"]), (3, -1, 0, 1))
        self.assertEqual(tuple(b["tap_vector"]), (2, -3, 1, 1))
        self.assertEqual(m["fresh_independent_ac"]["status"], "OPTIMAL")
        self.assertEqual(a["fresh_independent_ac"]["status"], "INFEASIBLE")
        self.assertEqual(b["fresh_independent_ac"]["status"], "OPTIMAL")
        self.assertGreater(a["wall_seconds"], 0.0)
        self.assertGreater(b["runtime_seconds"], 899.0)

    def test_no_baseline_incumbent_count_is_mislabeled_as_tap_visits(self):
        a = self.record["group_a"]["baseline"]
        b = self.record["group_b"]["baseline"]
        for row in (a, b):
            self.assertIsNone(row["distinct_complete_tap_vectors_visited"])
            self.assertEqual(
                row["tap_visit_metric_status"],
                "PARTIAL_NOT_EXPOSED_BY_SOLVER",
            )
        self.assertEqual(b["solution_count"], 4)
        self.assertEqual(b["node_count"], 69370.0)

    def test_preregistered_advantage_is_material_but_narrow(self):
        record = self.record
        m = record["group_a"]["proposed_method"]
        a = record["group_a"]["baseline"]
        b = record["group_b"]["baseline"]
        self.assertGreater(
            a["cycle_metrics"]["maximum_recovered_atan_cycle_residual_deg"],
            4.0,
        )
        self.assertLess(a["soc_metrics"]["maximum_slack"], 1e-8)
        self.assertAlmostEqual(
            100.0 * b["independent_ac_relative_economic_difference"],
            0.8290808236115088,
        )
        self.assertLess(b["gap_percent"], m["gap_percent"])
        self.assertGreater(b["lower_bound"], m["lower_bound"])


if __name__ == "__main__":
    unittest.main()
