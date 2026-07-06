import unittest

from pst_decomp.conic_solver_availability import (
    SolverCandidate,
    audit_solver_candidates,
    render_conic_solver_availability_report,
)


class ConicSolverAvailabilityTests(unittest.TestCase):
    def test_marks_missing_when_no_candidate_imports(self):
        candidates = (SolverCandidate("cvxpy", ("cvxpy",)),)
        audit = audit_solver_candidates(candidates, importer=lambda _name: False)

        self.assertEqual(audit.status, "MISSING")
        self.assertEqual(audit.available_candidate_count, 0)

    def test_marks_pass_when_a_candidate_imports(self):
        candidates = (
            SolverCandidate("cvxpy+clarabel", ("cvxpy", "clarabel")),
            SolverCandidate("gurobipy", ("gurobipy",)),
        )
        audit = audit_solver_candidates(
            candidates,
            importer=lambda name: name in {"cvxpy", "clarabel"},
        )

        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.available_candidate_count, 1)

    def test_report_names_scope_and_limitation(self):
        audit = audit_solver_candidates(
            (SolverCandidate("cvxpy", ("cvxpy",)),),
            importer=lambda _name: False,
        )
        text = render_conic_solver_availability_report(audit)

        self.assertIn("solver_dependency_gate", text)
        self.assertIn("does not install dependencies", text)


if __name__ == "__main__":
    unittest.main()
