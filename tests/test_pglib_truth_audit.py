import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from pst_decomp.matpower_acopf import MatpowerACOPFResult
from pst_decomp.pglib_truth_audit import (
    PGLibTapLowerBoundCertificate,
    apply_pglib_tap_bound_certificates,
    build_pglib_ac_truth_audit,
    build_kocuk_root_native_bound_certificate,
    build_kocuk_spatial_bound_certificate,
    pglib_truth_audit_comparator_values,
    render_pglib_ac_truth_audit,
)
from pst_decomp.pglib_truth_reference import load_precomputed_pglib_truth_audit
import pst_decomp.pglib_truth_reference as truth_reference_module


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
    relative_gap = (
        max(0.0, objective - lower_bound) / max(abs(objective), 1.0)
        if math.isfinite(objective) and math.isfinite(lower_bound)
        else math.inf
    )
    return MatpowerACOPFResult(
        tap_vector=tap_vector,
        status=status,
        objective=objective,
        lower_bound=lower_bound,
        relative_gap=relative_gap,
        runtime_seconds=runtime_seconds,
        pg_mw=(),
        qg_mvar=(),
        vm=(),
        va_deg=(),
        branch_from_mva=(),
        branch_to_mva=(),
        max_power_balance_residual_mva=balance,
        max_limit_violation=violation,
        solver_status_code=-1,
    )


class PGLibTruthAuditTests(unittest.TestCase):
    def test_scheme_a_reference_loader_reconstructs_strict_truth(self):
        path = Path(
            "results/experiments/"
            "pglib_case30_pst2_truth_closure_scheme-a.json"
        )

        reference = load_precomputed_pglib_truth_audit(path)

        self.assertEqual(reference.artifact_path, str(path))
        self.assertEqual(len(reference.artifact_sha256), 64)
        self.assertEqual(reference.network_name, "pglib_opf_case30_ieee")
        self.assertEqual(reference.pst_branch_indices, (0, 17))
        self.assertEqual(reference.tap_domains, ((-1, 0, 1), (-1, 0, 1)))
        self.assertEqual(reference.tap_cost, 0.0)
        self.assertEqual(reference.audit.status, "PASS")
        self.assertEqual(reference.audit.coverage_status, "COMPLETE")
        self.assertTrue(reference.audit.objective_gap_closed)
        self.assertTrue(reference.audit.tap_identity_certified)
        self.assertEqual(reference.audit.certified_truth_tap_vector, (1, -1))
        self.assertAlmostEqual(
            reference.audit.certified_truth_objective,
            8013.706667091434,
        )
        self.assertEqual(len(reference.audit.results), 9)

    def test_robust_b1_reference_loader_reconstructs_frozen_truth(self):
        path = Path(
            "results/experiments/"
            "pglib_case14_pst4_comparators_"
            "transfer-multiscenario3-b1-truth-core8.json"
        )

        reference = load_precomputed_pglib_truth_audit(path)

        self.assertEqual(
            reference.claim_scope,
            "STRICT_ROBUST_B1_AC_TRUTH_CLOSURE",
        )
        self.assertEqual(reference.audit.status, "PASS")
        self.assertEqual(
            reference.audit.certified_truth_tap_vector,
            (-1, -1, 1, 1),
        )
        self.assertAlmostEqual(
            reference.audit.certified_truth_objective,
            2180.813754348476,
        )
        self.assertEqual(reference.scenario_load_multipliers, (0.98, 1.0, 1.02))
        self.assertEqual(reference.nominal_probabilities, (0.25, 0.5, 0.25))
        self.assertEqual(reference.total_variation_radius, 0.1)

        payload = json.loads(path.read_text(encoding="utf-8"))
        payload["truth_tap_audit"]["tap_rows"][0]["scenario_rows"][0][
            "lower_bound"
        ] -= 1.0
        with tempfile.TemporaryDirectory() as directory:
            tampered = Path(directory) / "tampered-robust-truth.json"
            tampered.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "internally inconsistent"):
                load_precomputed_pglib_truth_audit(tampered)

    def test_scheme_a_reference_rejects_tampered_bound_arithmetic(self):
        path = Path(
            "results/experiments/"
            "pglib_case30_pst2_truth_closure_scheme-a.json"
        )
        payload = json.loads(path.read_text(encoding="utf-8"))
        reference = load_precomputed_pglib_truth_audit(path)
        invalid_payloads = {}
        for label, field, value in (
            ("raw", "raw_lower_bound", 9000.0),
            ("margin", "safety_margin", 1.0),
            ("certified", "certified_lower_bound", 7000.0),
        ):
            changed = copy.deepcopy(payload)
            changed["kocuk_bound_certificates"][0][field] = value
            invalid_payloads[label] = changed
        changed = copy.deepcopy(payload)
        changed["native_bound_safety_margin"] = 1.0
        invalid_payloads["global_margin"] = changed

        for label, invalid in invalid_payloads.items():
            with self.subTest(label=label):
                with self.assertRaisesRegex(ValueError, "truth reference"):
                    truth_reference_module._validate_kocuk_provenance(
                        invalid,
                        reference.audit,
                    )

    def test_kocuk_native_certificate_uses_gurobi_global_bound(self):
        loop = SimpleNamespace(
            node=SimpleNamespace(
                tap_vector=(1, 0),
                solver_name="GUROBI",
                solver_status="optimal",
                objective_mode="generation_cost",
                primal_objective_value=8014.988570848097,
                native_bound_available=True,
                native_lower_bound=8014.7,
                native_solver_status_code=2,
                dual_objective_gap=3.9e-8,
                max_constraint_violation=6.2e-9,
            ),
            solve_count=9,
            cycle_mccormick_cut_count=0,
            cycle_discretized_mccormick_cut_count=0,
            cycle_sdp_cut_count=71,
            min_cycle_sdp_eigenvalue=1e-8,
        )

        certificate = build_kocuk_root_native_bound_certificate(
            loop,
            runtime_seconds=18.4,
            safety_margin=0.1,
        )

        self.assertEqual(certificate.tap_vector, (1, 0))
        self.assertAlmostEqual(certificate.certified_lower_bound, 8014.6)
        self.assertEqual(
            certificate.source,
            "KOCUK_ROOT_CUT_LOOP_GUROBI_OBJBOUND",
        )
        self.assertEqual(certificate.cycle_sdp_cut_count, 71)

        uncertified = SimpleNamespace(
            **{**vars(loop), "cycle_mccormick_cut_count": 1}
        )
        with self.assertRaisesRegex(ValueError, "uncertified McCormick"):
            build_kocuk_root_native_bound_certificate(
                uncertified,
                runtime_seconds=18.4,
            )

    def test_kocuk_certificate_rejects_missing_native_bound(self):
        loop = SimpleNamespace(
            node=SimpleNamespace(
                tap_vector=(1, 0),
                solver_name="CLARABEL",
                solver_status="optimal",
                objective_mode="generation_cost",
                primal_objective_value=8014.0,
                native_bound_available=False,
                native_lower_bound=-math.inf,
                native_solver_status_code=-1,
                dual_objective_gap=0.0,
                max_constraint_violation=0.0,
            ),
            solve_count=1,
            cycle_mccormick_cut_count=0,
            cycle_discretized_mccormick_cut_count=0,
            cycle_sdp_cut_count=0,
            min_cycle_sdp_eigenvalue=math.inf,
        )

        with self.assertRaisesRegex(ValueError, "native Gurobi"):
            build_kocuk_root_native_bound_certificate(loop, runtime_seconds=1.0)

    def test_kocuk_spatial_certificate_requires_coverage_and_native_leaves(self):
        optimal_leaf = SimpleNamespace(
            node=SimpleNamespace(
                solver_name="GUROBI",
                solver_status="optimal",
                native_bound_available=True,
                native_lower_bound=8014.3,
                native_solver_status_code=2,
                dual_objective_gap=0.1,
                max_constraint_violation=3e-5,
            )
        )
        infeasible_leaf = SimpleNamespace(
            node=SimpleNamespace(
                solver_name="GUROBI",
                solver_status="infeasible",
                native_bound_available=False,
                native_lower_bound=-math.inf,
                native_solver_status_code=3,
                dual_objective_gap=math.inf,
                max_constraint_violation=math.inf,
            )
        )
        result = SimpleNamespace(
            tap_vector=(1, 0),
            status="NODE_LIMIT_OR_STALLED",
            lower_bound=8014.3,
            upper_bound=8015.0,
            solved_nodes=3,
            leaves=(optimal_leaf, infeasible_leaf),
            coverage=SimpleNamespace(status="PASS"),
            cycle_cut_count=252,
            min_cycle_sdp_eigenvalue=1e-8,
            cycle_mccormick_cut_count=0,
            cycle_discretized_mccormick_cut_count=0,
            cycle_sdp_cut_count=252,
        )

        certificate = build_kocuk_spatial_bound_certificate(
            result,
            runtime_seconds=57.0,
        )

        self.assertEqual(certificate.certified_lower_bound, 8014.3)
        self.assertEqual(
            certificate.source,
            "KOCUK_SPATIAL_BNB_GUROBI_OBJBOUND",
        )
        self.assertEqual(certificate.solve_count, 3)
        self.assertEqual(certificate.cycle_sdp_cut_count, 252)

        incomplete = SimpleNamespace(
            **{**vars(result), "coverage": SimpleNamespace(status="PARTIAL")}
        )
        with self.assertRaisesRegex(ValueError, "coverage"):
            build_kocuk_spatial_bound_certificate(
                incomplete,
                runtime_seconds=57.0,
            )

    def test_certified_bounds_refine_but_do_not_replace_ac_incumbents(self):
        results = (
            _result((-1,), objective=80.0, lower_bound=70.0),
            _result((1,), objective=90.0, lower_bound=75.0),
        )
        certificates = (
            PGLibTapLowerBoundCertificate(
                tap_vector=(-1,),
                source="KOCUK_ROOT_CUT_LOOP_GUROBI_OBJBOUND",
                solver_status="optimal",
                raw_lower_bound=79.95,
                safety_margin=0.0,
                certified_lower_bound=79.95,
                runtime_seconds=2.0,
                dual_gap=1e-8,
                max_constraint_violation=1e-9,
                solve_count=2,
                cycle_mccormick_cut_count=1,
                cycle_discretized_mccormick_cut_count=1,
                cycle_sdp_cut_count=3,
                min_cycle_sdp_eigenvalue=1e-8,
            ),
            PGLibTapLowerBoundCertificate(
                tap_vector=(1,),
                source="KOCUK_ROOT_CUT_LOOP_GUROBI_OBJBOUND",
                solver_status="optimal",
                raw_lower_bound=82.0,
                safety_margin=0.0,
                certified_lower_bound=82.0,
                runtime_seconds=3.0,
                dual_gap=1e-8,
                max_constraint_violation=1e-9,
                solve_count=2,
                cycle_mccormick_cut_count=1,
                cycle_discretized_mccormick_cut_count=1,
                cycle_sdp_cut_count=3,
                min_cycle_sdp_eigenvalue=1e-8,
            ),
        )

        refined = apply_pglib_tap_bound_certificates(results, certificates)
        audit = build_pglib_ac_truth_audit(
            refined,
            global_gap_tolerance=1e-3,
        )

        self.assertEqual(refined[0].status, "TIME_LIMIT_WITH_SOLUTION")
        self.assertEqual(refined[0].objective, 80.0)
        self.assertEqual(refined[0].lower_bound, 79.95)
        self.assertEqual(refined[0].runtime_seconds, 12.0)
        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.certified_truth_tap_vector, (-1,))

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

    def test_epsilon_objective_gap_does_not_certify_unresolved_tap_identity(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result((-1,), objective=100.02, lower_bound=99.95),
                _result((1,), objective=100.0, lower_bound=99.96),
            ),
            global_gap_tolerance=1e-3,
        )

        self.assertTrue(audit.objective_gap_closed)
        self.assertFalse(audit.tap_identity_certified)
        self.assertEqual(audit.surviving_tap_vectors, ((-1,), (1,)))
        self.assertEqual(audit.status, "PARTIAL")
        self.assertIsNone(audit.certified_truth_tap_vector)
        self.assertIsNone(audit.certified_truth_objective)
        self.assertEqual(audit.termination_reason, "tap_identity_open")
        record = audit.to_record()
        self.assertTrue(record["objective_gap_closed"])
        self.assertFalse(record["tap_identity_certified"])
        self.assertEqual(record["surviving_tap_vectors"], [[-1], [1]])

    def test_equal_rival_lower_bound_cannot_certify_unique_tap(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result((-1,), objective=101.0, lower_bound=100.0),
                _result((1,), objective=100.0, lower_bound=100.0),
            ),
            global_gap_tolerance=0.0,
            tap_separation_tolerance=0.0,
        )

        self.assertTrue(audit.objective_gap_closed)
        self.assertFalse(audit.tap_identity_certified)
        self.assertEqual(audit.surviving_tap_vectors, ((-1,), (1,)))
        self.assertIsNone(audit.certified_truth_tap_vector)

    def test_rival_dominance_can_certify_tap_before_winner_value_closes(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result((-1,), objective=90.0, lower_bound=85.0),
                _result((1,), objective=80.0, lower_bound=70.0),
            ),
            global_gap_tolerance=1e-6,
        )

        self.assertFalse(audit.objective_gap_closed)
        self.assertTrue(audit.tap_identity_certified)
        self.assertEqual(audit.surviving_tap_vectors, ((1,),))
        self.assertEqual(audit.eliminated_tap_vectors, ((-1,),))
        self.assertEqual(audit.winner_dominance_margin, 5.0)
        self.assertEqual(audit.winner_self_gap, 10.0)
        self.assertEqual(audit.status, "PARTIAL")
        self.assertIsNone(audit.certified_truth_tap_vector)
        self.assertEqual(audit.termination_reason, "global_gap_open")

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

    def test_bound_target_exit_without_incumbent_still_certifies_rival_bound(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result(
                    (-1,),
                    status="BOUND_TARGET_REACHED_NO_SOLUTION",
                    objective=math.inf,
                    lower_bound=85.0,
                    balance=math.inf,
                    violation=math.inf,
                ),
                _result((1,), objective=80.0, lower_bound=79.99995),
            ),
            global_gap_tolerance=1e-6,
        )

        self.assertEqual(audit.coverage_status, "COMPLETE")
        self.assertTrue(audit.objective_gap_closed)
        self.assertTrue(audit.tap_identity_certified)
        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.certified_truth_tap_vector, (1,))

    def test_bound_target_exit_with_incumbent_is_physically_audited(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result((-1,), objective=90.0, lower_bound=85.0),
                _result(
                    (1,),
                    status="BOUND_TARGET_REACHED_WITH_SOLUTION",
                    objective=80.0,
                    lower_bound=79.99995,
                ),
            ),
            global_gap_tolerance=1e-6,
        )

        self.assertEqual(audit.tap_rows[1].physical_status, "PASS")
        self.assertEqual(audit.status, "PASS")
        self.assertEqual(audit.certified_truth_tap_vector, (1,))

    def test_objective_cutoff_proof_certifies_rival_domain_bound(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result(
                    (-1,),
                    status="CUTOFF_PROVEN_NO_BETTER_SOLUTION",
                    objective=math.inf,
                    lower_bound=80.000002,
                    balance=math.inf,
                    violation=math.inf,
                ),
                _result((1,), objective=80.0, lower_bound=79.99995),
            ),
            global_gap_tolerance=1e-6,
            tap_separation_tolerance=1e-6,
        )

        self.assertEqual(audit.coverage_status, "COMPLETE")
        self.assertTrue(audit.tap_identity_certified)
        self.assertEqual(audit.status, "PASS")

    def test_objective_ceiling_infeasibility_certifies_rival_domain_bound(self):
        audit = build_pglib_ac_truth_audit(
            (
                _result(
                    (-1,),
                    status="OBJECTIVE_CEILING_SET_INFEASIBLE",
                    objective=math.inf,
                    lower_bound=80.000002,
                    balance=math.inf,
                    violation=math.inf,
                ),
                _result((1,), objective=80.0, lower_bound=79.99995),
            ),
            global_gap_tolerance=1e-6,
            tap_separation_tolerance=1e-6,
        )

        self.assertEqual(audit.coverage_status, "COMPLETE")
        self.assertTrue(audit.tap_identity_certified)
        self.assertEqual(audit.status, "PASS")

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

        self.assertEqual(audit.status, "PARTIAL")
        self.assertIsNone(audit.certified_truth_tap_vector)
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
