import math
import unittest

from experiments.run_case14_root_feasibility_cut_30m import (
    _json_safe,
    _selector_coverage_audit,
)
from pst_decomp.case14_congestion_protocol import build_case14_study
from pst_decomp.matpower_luo_master import MatpowerMasterFeasibilityCut


class Case14RootFeasibilityCutRunnerTests(unittest.TestCase):
    def test_json_safe_maps_nested_nonfinite_values_to_null(self):
        self.assertEqual(
            _json_safe({"value": math.inf, "rows": (1.0, -math.inf)}),
            {"value": None, "rows": (1.0, None)},
        )

    def test_post_run_selector_audit_counts_multi_tap_exclusion(self):
        study = build_case14_study((0, 2, 5, 9))
        layout = study.selector_layout
        zero_index = layout.block_slice(0).start + 6
        coefficients = [0.0] * layout.width
        coefficients[zero_index] = 1.0
        cut = MatpowerMasterFeasibilityCut(
            coefficients=tuple(coefficients),
            constant=0.0,
            source="test",
            selected_tap_vector=(0, 0, 0, 0),
            scenario_name="test",
            primal_slack=1.0,
            dual_objective=1.0,
            dual_objective_gap=0.0,
            dual_relative_gap=0.0,
            anchor_margin=1.0,
            numerical_profile="default",
        )

        audit = _selector_coverage_audit(
            study,
            (cut,),
            selected_tap=(1, 0, 0, 0),
            reference_tap=(-1, 0, 0, 0),
        )

        self.assertEqual(audit["individual_excluded_counts"], [13 ** 3])
        self.assertEqual(audit["union_excluded_count"], 13 ** 3)
        self.assertEqual(audit["multi_tap_cut_count"], 1)
        self.assertEqual(audit["selected_tap_max_cut_value"], 0.0)
        self.assertEqual(audit["prior_ac_feasible_tap_max_cut_value"], 0.0)


if __name__ == "__main__":
    unittest.main()
