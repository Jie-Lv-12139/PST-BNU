import unittest

from experiments import (
    summarize_case14_root_feasibility_cut_short_comparison_v1 as comparison,
)


class Case14RootFeasibilityCutComparisonTests(unittest.TestCase):
    def test_frozen_inputs_form_the_declared_matched_pair(self):
        records = comparison._read_inputs()
        comparison._validate(records)
        result = comparison._build_record(records)

        self.assertEqual(
            result["status"],
            "PARTIAL_ROOT_FEASIBILITY_CUT_NOT_EFFECTIVE",
        )
        enabled = result["rows"]["exploratory_cap30_600s"]
        control = result["rows"]["matched_no_root_600s"]
        self.assertEqual(enabled["tap_vector"], control["tap_vector"])
        self.assertEqual(enabled["upper_bound"], control["upper_bound"])
        self.assertEqual(enabled["root_cuts_accepted"], 0)
        self.assertEqual(control["root_cut_attempts"], 0)
        self.assertGreater(
            result["matched_600s_delta"]["lower_bound"],
            0.0,
        )
        self.assertLess(
            result["matched_600s_delta"]["gap_percentage_points"],
            0.0,
        )
        self.assertEqual(
            result["cap_diagnostic"]["time_only_failure_hypothesis"],
            "REJECTED",
        )
        self.assertFalse(
            result["cap_diagnostic"][
                "cap30_completed_attempts_exclude_anchor"
            ]
        )


if __name__ == "__main__":
    unittest.main()
