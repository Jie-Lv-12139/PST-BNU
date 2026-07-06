import unittest
from pathlib import Path

from pst_decomp.benchmark_repeats import (
    render_repeated_benchmark_report,
    run_repeated_case54_benchmarks,
)
from pst_decomp.case54 import load_case54
from pst_decomp.pst_siting import PSTSizeOption


class RepeatedBenchmarkTests(unittest.TestCase):
    def test_repeated_benchmark_records_stable_objectives(self):
        case = load_case54(Path("data/54_nodes"))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0),)

        report = run_repeated_case54_benchmarks(
            case,
            repeat_count=2,
            site_limits=(1,),
            sizes=sizes,
        )

        self.assertEqual(report.status, "PASS")
        self.assertEqual(report.repeat_count, 2)
        self.assertTrue(report.summaries)
        self.assertEqual(report.unstable_objective_count, 0)
        self.assertTrue(all(row.run_count == 2 for row in report.summaries))

    def test_repeated_benchmark_report_names_repeat_timing_scope(self):
        case = load_case54(Path("data/54_nodes"))
        sizes = (PSTSizeOption("tap-zero", (0,), 1.25, 0.0),)
        result = run_repeated_case54_benchmarks(
            case,
            repeat_count=2,
            site_limits=(1,),
            sizes=sizes,
        )
        text = render_repeated_benchmark_report(result)

        self.assertIn("repeat_timing", text)
        self.assertIn("not a rigorous performance proof", text)


if __name__ == "__main__":
    unittest.main()

