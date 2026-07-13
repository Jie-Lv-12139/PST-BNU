import math
import unittest
from types import SimpleNamespace

from pst_decomp.pglib_truth_audit import (
    build_pglib_ac_truth_audit,
    pglib_truth_audit_comparator_values,
    render_pglib_ac_truth_audit,
)


def _result(
    tap_vector,
    *,
    status="TIME_LIMIT_WITH_SOLUTION",
    objective,
    lower_bound,
    runtime_seconds=10.0,
    balance=0.0,
    violation=0.0,
):
    return SimpleNamespace(
        tap_vector=tap_vector,
        status=status,
        objective=objective,
        lower_bound=lower_bound,
        runtime_seconds=runtime_seconds,
        max_power_balance_residual_mva=balance,
        max_limit_violation=violation,
    )


class PGLibTruthAuditTests(unittest.TestCase):
    def test_time_limited_sweep_keeps_candidate_but_withholds_truth(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result((-1, -1), objective=90.0, lower_bound=75.0),
                _result((0, 0), objective=100.0, lower_bound=79.0),
                _result((1, -1), objective=80.0, lower_bound=70.0),
            ),
            global_gap_tolerance=1e-6,
        )

        self.assertEqual(audit.status, "PARTIAL")
        self.assertEqual(audit.best_feasible_tap_vector, (1, -1))
        self.assertIsNone(audit.certified_truth_tap_vector)
        self.assertEqual(audit.upper_bound, 80.0)
        self.assertEqual(audit.lower_bound, 70.0)
        self.assertEqual(audit.gap_percent, 12.5)
        self.assertEqual(audit.termination_reason, "global_gap_open")
        self.assertEqual(len(audit.tap_rows), 3)

    def test_time_limited_bounds_can_certify_truth_when_global_gap_closes(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result((-1,), objective=90.0, lower_bound=85.0),
                _result((1,), objective=80.0, lower_bound=79.99995),
            ),
            global_gap_tolerance=1e-6,
        )

        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.certified_truth_tap_vector, (1,))
        self.assertEqual(audit.certified_truth_objective, 80.0)
        self.assertLessEqual(audit.relative_gap, 1e-6)
        self.assertEqual(audit.termination_reason, "global_gap_tolerance")

    def test_missing_incumbent_or_bound_prevents_false_truth(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result(
                    (-1,),
                    status="GUROBI_STATUS_9",
                    objective=math.inf,
                    lower_bound=-math.inf,
                    balance=math.inf,
                    violation=math.inf,
                ),
                _result((1,), objective=80.0, lower_bound=79.99999),
            ),
            global_gap_tolerance=1e-6,
        )

        self.assertEqual(audit.status, "PARTIAL")
        self.assertIsNone(audit.certified_truth_tap_vector)
        self.assertEqual(audit.lower_bound, -math.inf)
        self.assertEqual(audit.termination_reason, "incomplete_tap_coverage")
        self.assertEqual(audit.tap_rows[0].physical_status, "NO_FEASIBLE_INCUMBENT")

    def test_unsupported_solver_exit_cannot_certify_domain_coverage(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result(
                    (-1,),
                    status="GUROBI_STATUS_12",
                    objective=math.inf,
                    lower_bound=79.99999,
                    balance=math.inf,
                    violation=math.inf,
                ),
                _result((1,), objective=80.0, lower_bound=79.99999),
            ),
            global_gap_tolerance=1e-6,
        )

        self.assertEqual(audit.status, "PARTIAL")
        self.assertEqual(audit.lower_bound, -math.inf)
        self.assertEqual(audit.termination_reason, "incomplete_tap_coverage")

    def test_comparator_uses_best_physically_feasible_tap_result(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result(
                    (-1,),
                    objective=80.0,
                    lower_bound=80.0,
                    balance=1e-3,
                ),
                _result((1,), objective=80.0, lower_bound=80.0),
            )
        )

        best, values = pglib_truth_audit_comparator_values(audit)

        self.assertEqual(audit.status, "PASS")
        self.assertEqual(best.tap_vector, (1,))
        self.assertEqual(values["tap_vector"], (1,))
        self.assertEqual(best.max_power_balance_residual_mva, 0.0)

    def test_rendered_truth_audit_exposes_declared_tolerances(self):
        audit = build_pglib_ac_truth_audit(
            (_result((1,), objective=80.0, lower_bound=79.99995),),
            global_gap_tolerance=1e-6,
            physical_tolerance=1e-7,
        )

        report = "\n".join(render_pglib_ac_truth_audit(audit))

        self.assertIn("global gap tolerance: `1e-06`", report)
        self.assertIn("physical tolerance: `1e-07`", report)


if __name__ == "__main__":
    unittest.main()
