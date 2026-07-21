from __future__ import annotations

import datetime as dt
import hashlib
import importlib.metadata
import json
import os
import platform
import subprocess
from dataclasses import dataclass
from pathlib import Path

import gurobipy as gp


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "results/experiments/tpwrs_reproducibility_manifest_v1.json"
EVIDENCE_FREEZE_COMMIT = "fe1c58d5b941d765f059eb45cf084d3987efc202"


@dataclass(frozen=True)
class FrozenFile:
    evidence_id: str
    path: str
    sha256: str
    role: str
    claim_tier: str


FROZEN_FILES = (
    FrozenFile(
        "E1",
        "results/experiments/pglib_case14_pst4_matched_cut_transfer_matrix_"
        "order2-face3-i19-r6-certificate-core4-native-current-3600s.json",
        "65f3d0ddce308278b3d4c3fafe2202f0d2b3a01601b1ecfe41c1751aa41d1663",
        "primary deterministic four-PST Kocuk-Luo certificate",
        "CORE_EPSILON_GLOBAL_PASS",
    ),
    FrozenFile(
        "E2",
        "results/experiments/"
        "pglib_case14_pst4_direct_discrete_acopf_comparator_zero_start_v1.json",
        "f76fb3738433991b0853609c1bb28244241007dc5edce639c6ba226f58c0d7cb",
        "zero-start independent global discrete-AC comparator",
        "CORE_COMPARATOR_PASS",
    ),
    FrozenFile(
        "E3",
        "results/experiments/pglib_case14_pst4_pure_transfer_ablation.json",
        "8c6a9d3521ce1bdfe83babc50b4083183dc46b3a6fd37d6ea739bd967695fe32",
        "baseline, Pareto, fractional, and full transfer ablation",
        "MECHANISM_PASS",
    ),
    FrozenFile(
        "E4a",
        "results/experiments/pglib_case14_pst4_comparators_"
        "transfer-multiscenario3-combined-certificate-core4.json",
        "b352e178f64c080decfcfa2ef5984d53a966a5232ce205948bcb5c8cdb15a8f9",
        "three-scenario nonzero-radius Kocuk-Luo certificate",
        "CORE_EPSILON_GLOBAL_PASS",
    ),
    FrozenFile(
        "E4b",
        "results/experiments/frozen_case14_multiscenario3_repeatability_v1.json",
        "46cc0602fb9fb2c0ec12f2a00631d16da1c0621c94eec7239bdf979c90bc1c2b",
        "three-run deterministic repeatability aggregate",
        "REPRODUCIBILITY_PASS_N3",
    ),
    FrozenFile(
        "E5",
        "results/experiments/pglib_case30_pst2_comparators_"
        "complete-recourse-2f0d43b-b1-m-core2-1200s.json",
        "9e81265d53d3e119d6f73acf1b354e6c1d6fc11612af095a3212e205b16a5b8e",
        "case30 two-PST exactness but enumerative boundary",
        "CORRECTNESS_PASS_ENUMERATIVE",
    ),
    FrozenFile(
        "E8a",
        "results/experiments/"
        "pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111.json",
        "8f910c4969135228e66564174eaec333d2fc4024e785c12b54cc83b11e95e283",
        "formal disjoint calibration and held-out policy result",
        "PHYSICAL_POLICY_PASS_LIMITED_SCOPE",
    ),
    FrozenFile(
        "E8b",
        "results/experiments/"
        "pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111_checkpoint.json",
        "c9d7fa35cff482fff05e197f21805d65f2ea6334d2da2e3506af2c4c21625697",
        "held-out row-level AC audit checkpoint",
        "SUPPORTING_RAW_ROWS",
    ),
    FrozenFile(
        "E8c",
        "results/experiments/"
        "pglib_case30_pst2_dro_stress_formal-v1-s2111-s3111_scenario_manifest.json",
        "3da28e832e927bff802362176bc1b7d0f2b6b12634534f279f2c99592405d46d",
        "held-out scenario-factor manifest",
        "SUPPORTING_SPLIT_FIREWALL",
    ),
    FrozenFile(
        "E9",
        "results/experiments/frozen_case14_wider_tap_validation_v1.json",
        "10dbc9bb53d7ab6bacdab52152272faa612e359198536c9ea8f8feee13370317",
        "five-level wider-domain boundary aggregate",
        "PARTIAL_BOUNDARY_EVIDENCE",
    ),
    FrozenFile(
        "E10",
        "results/experiments/frozen_case14_pst5_one_percent_validation_v1.json",
        "5b66716cd7785e4d3c4d265010d6c664fd57bee1161f4d0e13a25d71543f2c75",
        "five-PST one-percent publication benchmark",
        "BENCHMARK_PASS_PARTIAL_EPSILON_GLOBAL",
    ),
    FrozenFile(
        "E11",
        "results/experiments/frozen_solver_case_validation_matrix_v1.json",
        "fae05dcf899ac17a2503c0a63d69eb1ce057d1c6dd033da50a4368d052b6c03f",
        "case14, case30, and case57 positive/negative boundary matrix",
        "PARTIAL_BROADER_CASE_CLOSURE",
    ),
    FrozenFile(
        "E11b",
        "results/experiments/pglib_case57_pst4_comparators_"
        "case57-pst4-tap3-eps1pct-complete-cert1200s-core4.json",
        "87a68a69c131f1bb550f90531b6c7302967f5be97971e86f7b939db02b80d2e2",
        "case57 four-PST complete requested-epsilon Kocuk-Luo certificate",
        "ADDITIONAL_NETWORK_EPSILON_GLOBAL_PASS",
    ),
    FrozenFile(
        "E11c",
        "results/experiments/"
        "pglib_case57_pst4_direct_discrete_acopf_comparator_b3start_gap0p5_v1.json",
        "b243d3a547fbd369f40db771de4b8f6a0538bfde95b5bb5081c3b0f923b8bc1e",
        "case57 independent nonconvex discrete-AC comparator",
        "ADDITIONAL_NETWORK_COMPARATOR_PASS",
    ),
    FrozenFile(
        "E11d",
        "results/experiments/pglib_case57_pst4_pure_transfer_ablation_v1.json",
        "511892c0ca1bd90fd92d5c0bf27651d873cc7227e08339e88e68f4d95fc58032",
        "case57 matched baseline, Pareto, fractional, and full ablation",
        "ADDITIONAL_NETWORK_TRANSFER_ABLATION_PASS",
    ),
    FrozenFile(
        "E11e",
        "results/experiments/pglib_case57_pst4_comparators_"
        "case57-pst4-tap3-eps1pct-ablation-baseline-matched-cert1200s-"
        "core4.json",
        "ed2a96103a8a73de147acb2d25d63c190724d71bbc03c2e3f9ae069074bb5f32",
        "case57 matched no-transfer baseline row",
        "SUPPORTING_MATCHED_ABLATION_ROW",
    ),
    FrozenFile(
        "E11f",
        "results/experiments/pglib_case57_pst4_comparators_"
        "case57-pst4-tap3-eps1pct-ablation-pareto-matched-cert1200s-"
        "core4.json",
        "1bb64cdddc81e9e8c669eeb98cee0579a2bc19000595555582188c56999bd180",
        "case57 matched native Pareto transfer row",
        "SUPPORTING_MATCHED_ABLATION_ROW",
    ),
    FrozenFile(
        "E11g",
        "results/experiments/pglib_case57_pst4_comparators_"
        "case57-pst4-tap3-eps1pct-ablation-fractional-matched-cert1200s-"
        "core4.json",
        "a83f6c13e18f8edd88051b81e225639d6103f81274ab5f54863919b2441195b3",
        "case57 matched exact fractional transfer row",
        "SUPPORTING_MATCHED_ABLATION_ROW",
    ),
    FrozenFile(
        "E11h",
        "results/experiments/"
        "pglib_case57_pst4_multiscenario3_requested_epsilon_closure_v1.json",
        "38a256b25c0bd647a30ff799b8b2d3cec8ee6c6d30c76630b36dd3720ea4bee9",
        "case57 three-scenario one-degree M closure and B2 interval aggregate",
        "ROBUST_THEORY_CLOSURE_PASS_PARTIAL_STRICT_COMPARATOR",
    ),
    FrozenFile(
        "E11i",
        "results/experiments/pglib_case57_pst4_comparators_"
        "case57-multiscenario3-rho0p1-eps1pct-full-ac300-cert7200s-"
        "core4-recovery-v1.json",
        "8008cd6dfa055d627f7f2dd63eded841ec47ebb9a6d65ac3f3dd2403378e98f9",
        "case57 three-scenario requested-epsilon Kocuk-Luo M source row",
        "ROBUST_M_EPSILON_GLOBAL_PASS",
    ),
    FrozenFile(
        "E11j",
        "results/experiments/pglib_case57_pst4_comparators_"
        "case57-multiscenario3-rho0p1-b2-oa-gap1pct-pobbt1800-misocp1800-"
        "ac300-core4-v1.json",
        "269981f0c76f039568cf28055a504947b2a365b309a951fa82293ec8e2216b93",
        "case57 independent robust requested-epsilon B2 interval source row",
        "ROBUST_B2_INTERVAL_PASS_STRICT_STATUS_PARTIAL",
    ),
    FrozenFile(
        "E11k",
        "results/experiments/"
        "pglib_case57_pst4_multiscenario3_two_candidate_ac_screen_v1.json",
        "f24b628804c071a87f626d84624f1ce2cfc88426f4d2a175de3a119849b231a2",
        "firewalled zero-feasible physical compute-authorization screen",
        "SUPPORTING_PHYSICAL_PRESCREEN",
    ),
    FrozenFile(
        "E11l",
        "results/experiments/pglib_case57_pst4_comparators_"
        "case57-multiscenario3-rho0p1-eps1pct-full-cert3600s-core4-v1.json",
        "27a517bc4816f17edf9b96c506f52d3435a87bc2e8ad5b532f7c8c1a8bc9f37d",
        "case57 first-run AC-recovery budget boundary",
        "SUPPORTING_PARTIAL_SOLVER_BUDGET_BOUNDARY",
    ),
    FrozenFile(
        "E12",
        "results/experiments/pglib_case14_pst4_physical_interpretation_v1.json",
        "6e9538cfb20f4126d9af6a2adb5723dccb0673299f88f1194a391f28e922f95b",
        "zero-versus-selected fixed-tap AC loss and loop-flow interpretation",
        "PHYSICAL_INTERPRETATION_PASS",
    ),
    FrozenFile(
        "E14a",
        "results/experiments/pst_13tap_physical_final_m_v4.json",
        "0bac567ad58f3ed8cdf8d99128086bcbd8b03cf2ff638abefb186e04774eb673",
        "two-PST 13-position factorized V4 M evidence",
        "REALISTIC_RANGE_M_PARTIAL_STRICT_CLOSURE",
    ),
    FrozenFile(
        "E14b",
        "results/experiments/pst_13tap_physical_final_b2_v4.json",
        "03c7b3e654feb0d26ecc335caffd9073abb25764ba6c059dec4bccd345d3669c",
        "firewalled independent 13-position factorized B2 evidence",
        "REALISTIC_RANGE_B2_PARTIAL_INFEASIBLE_POLICY",
    ),
    FrozenFile(
        "E14c",
        "results/experiments/pst_13tap_physical_final_v4.json",
        "f7c1a6b7fb6c4a45828d258f501f3864eff0fe6362661e183491606d425fc3ae",
        "13-position six-gate final aggregate with multi-tap AC audit",
        "REALISTIC_RANGE_FINAL_PARTIAL",
    ),
    FrozenFile(
        "E14d",
        "results/experiments/case30_13tap_original_ac_benefit_certificate_v1.json",
        "48115badf5f8c6ab763b9a13f8691ecf2bc77de33e2c026c6a803120e46359e0",
        "post-M original-AC objective-ceiling benefit certificate",
        "REALISTIC_RANGE_PHYSICAL_BENEFIT_PASS",
    ),
)

SUPPORT_FILES = (
    FrozenFile(
        "S1",
        "requirements-conic.txt",
        "4aabc66f07275516f3c689381e0e6bbfa914f18fceeb779213bfb5d4e2e3f50f",
        "exact Python dependency pins",
        "SOFTWARE_INPUT",
    ),
    FrozenFile(
        "S2",
        "data/pglib/v23.07/pglib_opf_case14_ieee.m",
        "bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106",
        "PGLib-OPF v23.07 case14 input",
        "DATA_INPUT",
    ),
    FrozenFile(
        "S3",
        "data/pglib/v23.07/pglib_opf_case30_ieee.m",
        "cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70",
        "PGLib-OPF v23.07 case30 input",
        "DATA_INPUT",
    ),
    FrozenFile(
        "S4",
        "experiments/pglib_case30_stress_protocol.json",
        "0ee987e2f403c0047c919c3f15e46116431bce02f0e96dea2455669b91ce65c4",
        "preregistered case30 stress protocol",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "S5",
        "data/pglib/v23.07/pglib_opf_case57_ieee.m",
        "aa3b48f7cbaade2afd69cb3790ef72be981db8494dcef9277bee460f754bdb22",
        "PGLib-OPF v23.07 case57 input",
        "DATA_INPUT",
    ),
    FrozenFile(
        "S6",
        "experiments/pst_13tap_physical_final_v4_preregistration.json",
        "63bbe1790725bb0404ba2635ec21e1c6fdecb51b484e8d3dc09ae153f4a09962",
        "preregistered final pure-V4 13-position protocol",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "S7",
        "experiments/case30_13tap_benefit_certificate_preregistration.json",
        "7981ae08ff290afd1fd445e9626bfe74f1b345f864b3b524f54fd000338090a7",
        "post-M original-AC benefit-certificate preregistration",
        "PROTOCOL_INPUT",
    ),
    FrozenFile(
        "S8",
        "experiments/run_case30_13tap_benefit_certificate.py",
        "d5f408598d30e7746e4e2a2e589e5ca304bf7ed2171930259c166061fcac7e12",
        "post-M original-AC benefit-certificate runner",
        "REPRODUCTION_ENTRYPOINT",
    ),
    FrozenFile(
        "S9",
        "experiments/pst_13tap_physical_final_v4_erratum_v1.json",
        "11048ef07339f819c9e379357a0b07e27696b5b72ab912635499e0afeb72df43",
        "hash-sealed finalizer release erratum",
        "RELEASE_ERRATUM",
    ),
    FrozenFile(
        "S10",
        "experiments/finalize_pst_13tap_physical_final_v4_erratum.py",
        "b7c61b51bfdd05954621bfe7a8a5722d82c8675c4c8c79f8a2fa67f928e31e72",
        "corrected multi-tap TRUTH finalizer entrypoint",
        "REPRODUCTION_ENTRYPOINT",
    ),
)


def main() -> None:
    evidence_rows, evidence_payloads = _load_frozen_files(FROZEN_FILES)
    support_rows, support_payloads = _load_frozen_files(SUPPORT_FILES)
    requirements = _parse_requirements(ROOT / "requirements-conic.txt")
    installed = {
        name: importlib.metadata.version(name) for name in requirements
    }
    software_pins_match = installed == requirements

    primary = evidence_payloads["E1"]
    direct = evidence_payloads["E2"]
    ablation = evidence_payloads["E3"]
    robust = evidence_payloads["E4a"]
    repeatability = evidence_payloads["E4b"]
    held_out = evidence_payloads["E8a"]
    wider = evidence_payloads["E9"]
    five_pst = evidence_payloads["E10"]
    broader = evidence_payloads["E11"]
    case57_m = evidence_payloads["E11b"]
    case57_direct = evidence_payloads["E11c"]
    case57_ablation = evidence_payloads["E11d"]
    case57_robust = evidence_payloads["E11h"]
    physical = evidence_payloads["E12"]
    physical13_m = evidence_payloads["E14a"]
    physical13_b2 = evidence_payloads["E14b"]
    physical13_final = evidence_payloads["E14c"]
    physical13_benefit = evidence_payloads["E14d"]
    stress_protocol = support_payloads["S4"]
    physical13_erratum = support_payloads["S9"]

    semantic_checks = {
        "primary_all_certificates_pass": _primary_pass(primary),
        "direct_global_comparator_pass": _direct_pass(direct),
        "pure_transfer_ablation_pass": _ablation_pass(ablation),
        "robust_certificate_pass": _robust_pass(robust),
        "repeatability_n3_pass": _repeatability_pass(repeatability),
        "held_out_limited_scope_pass": _held_out_pass(held_out),
        "wider_boundary_remains_partial": (
            wider["status"] == "PARTIAL_WIDER_DOMAIN_SCALING"
        ),
        "five_pst_tiered_status_exact": five_pst["status"] == (
            "PASS_PUBLICATION_BENCHMARK_AT_1PCT__"
            "PARTIAL_EPSILON_GLOBAL_M_CLOSURE"
        ),
        "broader_case_boundary_remains_partial": (
            broader["status"] == "PARTIAL_BROADER_CASE_CLOSURE"
        ),
        "case57_requested_epsilon_certificate_pass": _case57_epsilon_pass(
            case57_m,
            case57_direct,
        ),
        "case57_transfer_ablation_pass": _case57_transfer_ablation_pass(
            case57_ablation,
        ),
        "case57_robust_theory_closure_pass": (
            _case57_robust_theory_closure_pass(case57_robust)
        ),
        "physical_interpretation_pass": (
            physical["status"] == "PASS_PHYSICAL_INTERPRETATION"
            and all(physical["checks"].values())
        ),
        "realistic_13_position_split_scope_exact": (
            _physical13_split_scope_pass(
                physical13_m,
                physical13_b2,
                physical13_final,
                physical13_benefit,
            )
        ),
        "finalizer_release_erratum_pass": (
            physical13_erratum["status"]
            == "PASS_RELEASE_ERRATUM_REPRODUCIBLE_ENTRYPOINT"
            and physical13_erratum["claim_boundary"][
                "changes_theory_or_solver_architecture"
            ]
            is False
            and physical13_erratum["claim_boundary"][
                "changes_the_original_six_gate_status"
            ]
            is False
        ),
    }
    environment_checks = {
        "python_version_matches_runs": platform.python_version() == "3.12.7",
        "arm64_machine": platform.machine() == "arm64",
        "logical_cpu_count_matches": os.cpu_count() == 10,
        "gurobi_version_matches_runs": list(gp.gurobi.version()) == [13, 0, 2],
        "dependency_pins_match": software_pins_match,
        "freeze_commit_exists": _git_commit_exists(EVIDENCE_FREEZE_COMMIT),
    }
    hashes_pass = all(
        row["hash_verified"] for row in evidence_rows + support_rows
    )
    technical_pass = (
        hashes_pass
        and all(semantic_checks.values())
        and all(environment_checks.values())
    )
    record = {
        "schema_version": "tpwrs_reproducibility_manifest_v1",
        "status": (
            "PASS_TECHNICAL_REPRODUCIBILITY_PACKAGE__"
            "PARTIAL_PUBLIC_RELEASE_METADATA"
            if technical_pass
            else "PARTIAL_TECHNICAL_REPRODUCIBILITY_PACKAGE"
        ),
        "generated_at_utc": _git_commit_timestamp_utc(
            EVIDENCE_FREEZE_COMMIT
        ),
        "evidence_freeze_commit": EVIDENCE_FREEZE_COMMIT,
        "claim_boundary": {
            "technical_evidence_package": (
                "PASS" if technical_pass else "PARTIAL"
            ),
            "public_repository_url": None,
            "author_affiliation_and_funding_metadata": "PENDING_USER",
            "realistic_far_tap_physical_evidence": (
                "PASS_PHYSICAL_BENEFIT_AND_NONENUMERATION__"
                "PARTIAL_STRICT_METHOD_CLOSURE"
            ),
            "submission_ready": False,
            "reason": (
                "all technical evidence, inputs, versions, seeds, tolerances, "
                "and hashes are frozen; one-degree case57 rows are theory-only; "
                "the 13-position row certifies physical benefit and "
                "nonenumeration but retains partial strict method closure; "
                "public release metadata remain pending"
            ),
        },
        "hardware": {
            "model": "MacBook Air (Mac16,12)",
            "processor": "Apple M4",
            "cpu_cores": 10,
            "performance_cores": 4,
            "efficiency_cores": 6,
            "memory_gib": 24,
            "declared_experiment_core_budget": 4,
            "architecture": "arm64",
            "operating_system": "macOS 26.5.2",
            "record_scope": (
                "non-identifying fields from system_profiler on 2026-07-20"
            ),
        },
        "software": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "gurobi": ".".join(str(value) for value in gp.gurobi.version()),
            "requirements_file": "requirements-conic.txt",
            "requirements_sha256": SUPPORT_FILES[0].sha256,
            "required_versions": requirements,
            "installed_versions_at_freeze": installed,
            "all_dependency_pins_match": software_pins_match,
        },
        "solver_architecture": {
            "factorized_master_and_cglp": "SCIPY_MILP_LP",
            "kocuk_spatial_nodes": "CVXPY_CLARABEL",
            "leaf_parametric_dual_rows": "CVXPY_CLARABEL",
            "luo_aggregation": "CLARABEL_PATH_AND_EXACT_TV_LP",
            "ordinary_obbt": "GUROBI_NATIVE_REUSED_CONVEX_QCP",
            "fixed_tap_ac_and_global_comparator": "GUROBI_NONCONVEX_QCP_MIQCP",
            "frozen_boundary": (
                "Gurobi accelerates ordinary OBBT and independent comparators; "
                "it does not replace Clarabel spatial or leaf-dual paths"
            ),
        },
        "random_seeds": {
            "direct_miqcp": direct["configuration"]["gurobi_seed"],
            "stress_training": stress_protocol["training_seed"],
            "stress_calibration": stress_protocol["calibration_seed"],
            "stress_held_out_test": stress_protocol["test_seed"],
            "case14_three_scenario": (
                "deterministic load multipliers; no random draw"
            ),
        },
        "numerical_protocol": {
            "primary_outer_relative_gap_tolerance": 1e-8,
            "primary_fixed_tap_ac_time_limit_seconds": 60.0,
            "primary_spatial_node_cap": 127,
            "primary_max_master_iterations": 19,
            "primary_max_wall_seconds": 3600.0,
            "primary_perspective_order": 2,
            "primary_fractional_reanchor_order": 3,
            "primary_reference_rounds": 6,
            "original_ac_physical_tolerance": 1e-6,
            "primary_direct_miqcp_gap_tolerance": direct["configuration"][
                "relative_gap_tolerance"
            ],
            "five_pst_extension_benchmark_gap_threshold": five_pst["criterion"][
                "benchmark_gap_threshold_fraction"
            ],
            "case57_outer_and_spatial_relative_gap_tolerance": 0.01,
            "case57_direct_miqcp_gap_tolerance": case57_direct[
                "configuration"
            ]["relative_gap_tolerance"],
            "case57_robust_outer_and_spatial_relative_gap_tolerance": 0.01,
            "case57_robust_direct_relative_gap_tolerance": 0.01,
            "case57_robust_ac_recovery_seconds": 300.0,
            "case57_robust_claim_scope": (
                "ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY"
            ),
            "held_out_initial_retry_tail_ac_seconds": [
                stress_protocol["initial_ac_time_limit_seconds"],
                stress_protocol["retry_ac_time_limit_seconds"],
                stress_protocol["tail_ac_time_limit_seconds"],
            ],
            "held_out_confidence_level": stress_protocol["confidence_level"],
            "held_out_cvar_level": stress_protocol["cvar_level"],
            "held_out_global_cost_certification_required": False,
            "physical13_tap_step_degrees": 2.5,
            "physical13_tap_range_degrees": [-15.0, 15.0],
            "physical13_outer_relative_gap_tolerance": 0.01,
            "physical13_benefit_margin": 100.0,
            "physical13_pareto_row_count_policy": "DIAGNOSTIC_ONLY",
        },
        "evidence_files": evidence_rows,
        "support_files": support_rows,
        "semantic_checks": semantic_checks,
        "environment_checks": environment_checks,
        "all_file_hashes_verified": hashes_pass,
        "paper_metrics": {
            "primary": {
                "tap": primary["best_tap_vector"],
                "lower_bound": primary["lower_bound"],
                "upper_bound": primary["upper_bound"],
                "relative_gap": primary["relative_gap"],
                "full_oracle_taps": primary["full_oracle_distinct_tap_count"],
                "combined_taps": primary[
                    "full_oracle_and_reference_distinct_tap_count"
                ],
                "wall_seconds": primary["wall_seconds"],
            },
            "robust_three_scenario": repeatability["identical_algorithm_outputs"],
            "five_pst": {
                "status": five_pst["status"],
                "m_method": five_pst["m_method"],
                "direct_miqcp": five_pst["independent_direct_miqcp"],
            },
            "case57": {
                "m_method": {
                    key: case57_m["rows"][0][key]
                    for key in (
                        "tap_vector",
                        "lower_bound",
                        "upper_bound",
                        "gap_percent",
                        "unique_tap_vectors_evaluated",
                        "full_oracle_and_reference_distinct_taps",
                        "strict_luo_status",
                        "integrated_kocuk_luo_status",
                        "certificate_spatial_nodes",
                        "ac_balance_residual",
                        "max_limit_violation",
                        "wall_seconds",
                    )
                },
                "direct_miqcp": {
                    key: case57_direct["direct_comparator_result"][key]
                    for key in (
                        "tap_vector",
                        "lower_bound",
                        "objective",
                        "relative_gap",
                        "runtime_seconds",
                        "node_count",
                        "max_power_balance_residual_mva",
                        "max_limit_violation",
                    )
                },
                "exact_tap_agreement": False,
                "certified_intervals_overlap": True,
            },
            "case57_transfer_ablation": {
                "status": case57_ablation["status"],
                "baseline_full_oracles": case57_ablation[
                    "baseline_full_oracle_count"
                ],
                "pareto_full_oracles": case57_ablation[
                    "pareto_full_oracle_count"
                ],
                "fractional_full_oracles": case57_ablation[
                    "fractional_full_oracle_count"
                ],
                "full_method_full_oracles": case57_ablation[
                    "full_method_full_oracle_count"
                ],
                "combined_taps_all_modes": case57_ablation[
                    "combined_distinct_tap_count_all_modes"
                ],
                "pareto_oracle_reduction_fraction": case57_ablation[
                    "pareto_full_oracle_reduction_fraction"
                ],
                "full_oracle_reduction_fraction": case57_ablation[
                    "full_method_full_oracle_reduction_fraction"
                ],
                "credited_family": case57_ablation[
                    "case57_credited_family"
                ],
                "cross_network_family_complementarity_status": (
                    case57_ablation[
                        "cross_network_family_complementarity_status"
                    ]
                ),
            },
            "case57_robust_three_scenario": {
                "status": case57_robust["status"],
                "claim_scope": case57_robust["claim_scope"],
                "physical_publication_status": case57_robust[
                    "physical_publication_status"
                ],
                "m_method": case57_robust["m"],
                "b2_interval": case57_robust["b2"],
                "comparison": case57_robust["comparison"],
                "strict_b2_row_pass": case57_robust["checks"][
                    "strict_b2_row_pass"
                ],
                "b1_truth_available": case57_robust["checks"][
                    "b1_truth_available"
                ],
            },
            "held_out_policy": {
                "saa_tap": held_out["policies"]["saa_rho0"]["tap_vector"],
                "dro_tap": held_out["policies"]["dro_rho0p2"]["tap_vector"],
                "test_batch_count": held_out["test_summary"]["batch_count"],
                "scenarios_per_batch": held_out["test_summary"][
                    "scenarios_per_batch"
                ],
                "paired_cvar": held_out["test_summary"][
                    "paired_conditional_cvar_comparison"
                ],
                "mean_cost_increase_fraction": held_out["test_summary"][
                    "candidate_mean_cost_increase_fraction"
                ],
                "global_cost_certification_complete": held_out["test_summary"][
                    "global_cost_certification_complete"
                ],
            },
            "physical_interpretation": physical["comparison"],
            "realistic_13_position": {
                "status": physical13_final["status"],
                "m_tap": physical13_final["m_tap_vector"],
                "b2_tap": physical13_final["b2_tap_vector"],
                "m_lower_bound": physical13_m["benchmark"]["rows"][0][
                    "lower_bound"
                ],
                "m_upper_bound": physical13_m["benchmark"]["rows"][0][
                    "upper_bound"
                ],
                "m_combined_taps": physical13_m["benchmark"]["rows"][0][
                    "full_oracle_and_reference_distinct_taps"
                ],
                "tap_vector_count": 169,
                "strict_luo_status": physical13_m["benchmark"]["rows"][0][
                    "strict_luo_status"
                ],
                "integrated_kocuk_luo_status": physical13_m["benchmark"][
                    "rows"
                ][0]["integrated_kocuk_luo_status"],
                "benefit_certificate_status": physical13_benefit["status"],
                "benefit_lower_bound": physical13_benefit[
                    "certified_benefit"
                ]["lower_bound"],
                "benefit_to_m_width_ratio": physical13_benefit[
                    "certified_benefit"
                ]["benefit_to_M_width_ratio"],
            },
        },
        "reproduction_entrypoints": {
            "primary": (
                "experiments/run_pglib_case14_pst4_matched_cut_transfer_matrix.py"
            ),
            "transfer_ablation": (
                "experiments/run_pglib_case14_pst4_transfer_mode_ablation.py"
            ),
            "case57_transfer_ablation_aggregate": (
                "experiments/"
                "build_pglib_case57_pst4_pure_transfer_ablation.py"
            ),
            "case57_robust_closure_aggregate": (
                "experiments/build_pglib_case57_multiscenario3_closure.py"
            ),
            "direct_global_comparator": (
                "experiments/run_discrete_acopf_comparator.py"
            ),
            "held_out_protocol": (
                "experiments/run_pglib_case30_stress_protocol.py"
            ),
            "physical_interpretation": (
                "experiments/run_case14_physical_interpretation.py"
            ),
            "physical13_m": (
                "experiments/run_pst_13tap_physical_final_m_v4.py"
            ),
            "physical13_b2": (
                "experiments/run_pst_13tap_physical_final_b2_v4.py"
            ),
            "physical13_finalizer_erratum": (
                "experiments/finalize_pst_13tap_physical_final_v4_erratum.py"
            ),
            "physical13_benefit_certificate": (
                "experiments/run_case30_13tap_benefit_certificate.py"
            ),
        },
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    OUTPUT.with_suffix(".md").write_text(
        _render(record, digest),
        encoding="utf-8",
    )
    print(json.dumps({
        "status": record["status"],
        "evidence_file_count": len(evidence_rows),
        "support_file_count": len(support_rows),
        "json": str(OUTPUT),
        "sha256": digest,
    }))


def _load_frozen_files(specs):
    rows = []
    payloads = {}
    for spec in specs:
        path = ROOT / spec.path
        raw = path.read_bytes()
        actual = hashlib.sha256(raw).hexdigest()
        payload = json.loads(raw.decode("utf-8")) if path.suffix == ".json" else None
        rows.append({
            "evidence_id": spec.evidence_id,
            "path": spec.path,
            "sha256": actual,
            "expected_sha256": spec.sha256,
            "hash_verified": actual == spec.sha256,
            "role": spec.role,
            "claim_tier": spec.claim_tier,
            "reported_status": (
                None
                if payload is None
                else payload.get(
                    "status",
                    payload.get(
                        "claim_status",
                        payload.get("execution_status", "HASHED_SUPPORT"),
                    ),
                )
            ),
        })
        if payload is not None:
            payloads[spec.evidence_id] = payload
    return rows, payloads


def _parse_requirements(path):
    rows = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        name, version = line.split("==", 1)
        rows[name] = version
    return rows


def _primary_pass(row):
    return (
        row["status"] == "PASS"
        and row["algorithm_status"] == "PASS"
        and row["strict_luo_status"] == "PASS"
        and row["integrated_kocuk_luo_status"] == "PASS"
        and row["branching_certificate_status"] == "PASS"
        and row["selected_tap_ac_status"] == "PASS"
        and row["matches_independent_truth"]
        and any(row["best_tap_vector"])
        and row["tap_cost"] == 0.0
        and not row["active_path_materialized_tap_vectors"]
        and not row["active_path_uses_exhaustive_truth"]
    )


def _direct_pass(row):
    return (
        row["claim_status"] == "PASS_GLOBAL_DISCRETE_AC_COMPARATOR"
        and row["configuration"]["warm_start_tap"] == [0, 0, 0, 0]
        and all(row["checks"].values())
    )


def _ablation_pass(row):
    return (
        row["status"] == "PASS"
        and row["hybrid_status"] == "NOT_RUN_THEORY_PURITY"
        and row["fractional_positive_unvisited_count"]
        == row["unvisited_target_count"]
        and row["baseline_oracle_reduction_status"] == "PASS"
    )


def _robust_pass(row):
    method = next(item for item in row["rows"] if item["method"] == "M")
    return (
        row["status"] == "PASS"
        and method["status"] == "PASS"
        and method["strict_luo_status"] == "PASS"
        and method["integrated_kocuk_luo_status"] == "PASS"
        and method["certificate_spatial_nodes"] >= 9
        and method["ac_balance_residual"] <= 1e-6
        and method["max_limit_violation"] <= 1e-6
        and method["tap_vector"] == row["truth_tap_vector"]
        and abs(method["objective"] - row["truth_objective"]) <= 1e-6
        and not method["active_path_materialized_tap_vectors"]
        and not method["active_path_uses_exhaustive_truth"]
    )


def _repeatability_pass(row):
    return (
        row["status"] == "PASS_REPRODUCIBILITY_N3"
        and row["sample_count"] == 3
        and all(row["checks"].values())
    )


def _held_out_pass(row):
    summary = row["test_summary"]
    comparison = summary["paired_conditional_cvar_comparison"]
    return (
        row["status"] == "PASS"
        and summary["status"] == "PASS"
        and summary["physical_complete"]
        and summary["quality_complete"]
        and not summary["global_cost_certification_complete"]
        and comparison["confidence_interval_upper"] < 0.0
    )


def _case57_epsilon_pass(m_record, direct_record):
    method, = m_record["rows"]
    direct = direct_record["direct_comparator_result"]
    intervals_overlap = (
        max(method["lower_bound"], direct["lower_bound"])
        <= min(method["upper_bound"], direct["objective"])
    )
    objective_difference = abs(method["objective"] - direct["objective"])
    return (
        m_record["status"] == "PARTIAL"
        and m_record["run_configuration"]["luo_relative_gap_tolerance"] == 0.01
        and method["status"] == "PASS"
        and method["strict_luo_status"] == "PASS"
        and method["integrated_kocuk_luo_status"] == "PASS"
        and method["certificate_spatial_nodes"] >= 3
        and method["branching_oracles"] >= 1
        and method["gap_percent"] <= 1.0
        and method["missing_dual_leaves"] == 0
        and method["ac_balance_residual"] <= 1e-6
        and method["max_limit_violation"] <= 1e-6
        and any(method["tap_vector"])
        and method["tap_cost"] == 0.0
        and not method["active_path_materialized_tap_vectors"]
        and method["full_oracle_and_reference_distinct_taps"] == 3
        and direct_record["claim_status"]
        == "PASS_GLOBAL_DISCRETE_AC_COMPARATOR"
        and all(direct_record["checks"].values())
        and direct["relative_gap"] <= 0.005
        and direct["tap_vector"] != method["tap_vector"]
        and intervals_overlap
        and objective_difference / abs(direct["objective"]) < 0.001
    )


def _case57_robust_theory_closure_pass(row):
    m = row["m"]
    b2 = row["b2"]
    checks = row["checks"]
    return (
        row["status"]
        == (
            "PASS_M_CLOSURE_AND_REQUESTED_EPSILON_COMPARATOR_INTERVAL__"
            "PARTIAL_STRICT_B2_AC_STATUS"
        )
        and row["claim_scope"] == "ONE_DEGREE_TAP_THEORY_CLOSURE_ONLY"
        and row["physical_publication_status"]
        == "NOT_FAR_TAP_PHYSICAL_EVIDENCE"
        and row["tap_cost"] == 0.0
        and row["pst_on_cycle"]
        and checks["m_algorithm_closure_pass"]
        and checks["b2_requested_epsilon_physical_interval_pass"]
        and checks["certified_intervals_overlap"]
        and checks["no_cartesian_materialization"]
        and checks["no_exhaustive_truth_use"]
        and not checks["strict_b2_row_pass"]
        and not checks["b1_truth_available"]
        and m["status"] == "PASS"
        and m["strict_luo_status"] == "PASS"
        and m["integrated_kocuk_luo_status"] == "PASS"
        and m["gap_percent"] <= 1.0
        and m["certificate_spatial_nodes"] >= 9
        and m["branching_oracles"] >= 3
        and m["missing_dual_leaves"] == 0
        and not m["leaf_parametric_failures"]
        and m["ac_balance_residual"] <= 1e-6
        and m["max_limit_violation"] <= 1e-6
        and m["full_oracle_and_reference_distinct_taps"] == 1
        and b2["status"] == "PARTIAL"
        and b2["gap_percent"] <= 1.0
        and b2["ac_balance_residual"] <= 1e-6
        and b2["max_limit_violation"] <= 1e-6
        and row["comparison"]["objective_difference_below_0p1_percent"]
        and not row["comparison"]["tap_vectors_match"]
    )


def _case57_transfer_ablation_pass(row):
    modes = {item["mode"]: item for item in row["rows"]}
    return (
        row["status"] == "PASS"
        and row["publication_scale_status"]
        == "PASS_CASE57_PST4_MATCHED_PURE_TRANSFER_ABLATION"
        and row["hybrid_status"] == "NOT_RUN_THEORY_PURITY"
        and row["tap_cost"] == 0.0
        and row["pst_on_cycle"]
        and row["baseline_full_oracle_count"] == 3
        and row["pareto_full_oracle_count"] == 2
        and row["fractional_full_oracle_count"] == 3
        and row["full_method_full_oracle_count"] == 2
        and row["combined_distinct_tap_count_all_modes"] == 3
        and row["combined_touch_reduction_status"]
        == "NO_REDUCTION_ALL_MODES_TOUCH_3"
        and row["case57_credited_family"] == "NATIVE_CURRENT_CORE_PARETO"
        and row["cross_network_family_complementarity_status"] == "PASS"
        and all(item["algorithm_status"] == "PASS" for item in modes.values())
        and all(item["strict_luo_status"] == "PASS" for item in modes.values())
        and all(
            item["integrated_kocuk_luo_status"] == "PASS"
            for item in modes.values()
        )
        and modes["baseline"]["partition_pareto_cut_count"] == 0
        and modes["baseline"]["partition_fractional_cut_count"] == 0
        and modes["pareto"]["partition_pareto_cut_count"] > 0
        and modes["pareto"]["partition_fractional_cut_count"] == 0
        and modes["fractional"]["partition_pareto_cut_count"] == 0
        and modes["fractional"]["partition_fractional_cut_count"] > 0
        and modes["full"]["partition_pareto_cut_count"] > 0
        and modes["full"]["partition_fractional_cut_count"] > 0
    )


def _physical13_split_scope_pass(m_record, b2_record, final, benefit):
    m, = m_record["benchmark"]["rows"]
    b2, = b2_record["benchmark"]["rows"]
    final_checks = final["scientific_checks"]
    return (
        m_record["status"] == "PARTIAL_FINAL_M_V4"
        and m["status"] == "PARTIAL"
        and m["tap_vector"] == [4, 0]
        and m["tap_cost"] == 0.0
        and m["strict_luo_status"] == "PARTIAL"
        and m["integrated_kocuk_luo_status"] == "PARTIAL"
        and m["branching_certificate_status"] == "PASS"
        and m["full_oracle_and_reference_distinct_taps"] == 38
        and m["selector_encoding"] == "factorized_per_pst_one_hot"
        and not m["active_path_materialized_tap_vectors"]
        and not m["active_path_uses_exhaustive_truth"]
        and m["ac_balance_residual"] <= 1e-6
        and m["max_limit_violation"] <= 1e-6
        and b2_record["status"] == "PARTIAL_FINAL_B2_V4"
        and b2["status"] == "PARTIAL"
        and b2["tap_vector"] == [4, -5]
        and b2["tap_cost"] == 0.0
        and b2["upper_bound"] is None
        and b2["selector_encoding"] == "factorized_per_pst_one_hot"
        and not b2["active_path_materialized_tap_vectors"]
        and not b2["active_path_uses_exhaustive_truth"]
        and final["status"]
        == "PARTIAL_13TAP_FINAL_PHYSICAL_V4_EVIDENCE"
        and final["m_tap_vector"] == [4, 0]
        and final["b2_tap_vector"] == [4, -5]
        and final["fresh_original_ac_audit"]["audit_kind"] == "TRUTH"
        and final_checks["far_tap_selection"]
        and final_checks["factorized_nonenumeration"]
        and not final_checks["original_ac"]
        and not final_checks["strict_luo"]
        and not final_checks["integrated_kocuk_luo"]
        and not final_checks["benefit_exceeds_certified_gap"]
        and benefit["status"]
        == "PASS_CASE30_13TAP_ORIGINAL_AC_BENEFIT_CERTIFICATE"
        and benefit["selected_tap_vector"] == [4, 0]
        and all(benefit["scientific_checks"].values())
        and benefit["certified_benefit"]["lower_bound"] == 100.0
        and benefit["certified_benefit"]["benefit_to_M_width_ratio"]
        > 500000.0
    )


def _git_commit_exists(commit):
    return subprocess.run(
        ("git", "cat-file", "-e", f"{commit}^{{commit}}"),
        cwd=ROOT,
        capture_output=True,
    ).returncode == 0


def _git_commit_timestamp_utc(commit):
    result = subprocess.run(
        ("git", "show", "-s", "--format=%ct", commit),
        cwd=ROOT,
        capture_output=True,
        check=True,
        text=True,
    )
    return dt.datetime.fromtimestamp(
        int(result.stdout.strip()),
        tz=dt.timezone.utc,
    ).isoformat()


def _render(record, digest):
    lines = [
        "# TPWRS Reproducibility Manifest",
        "",
        f"Status: **{record['status']}**",
        f"Evidence freeze commit: `{record['evidence_freeze_commit']}`",
        f"Manifest JSON SHA-256: `{digest}`",
        "",
        "## Environment",
        "",
        f"- Hardware: {record['hardware']['model']}, "
        f"{record['hardware']['processor']}, {record['hardware']['cpu_cores']} "
        f"cores, {record['hardware']['memory_gib']} GiB; experiments use at most "
        f"{record['hardware']['declared_experiment_core_budget']} cores.",
        f"- OS/Python: {record['hardware']['operating_system']} / "
        f"{record['software']['python']}.",
        f"- Gurobi/CVXPY/Clarabel/SciPy: {record['software']['gurobi']} / "
        f"{record['software']['required_versions']['cvxpy']} / "
        f"{record['software']['required_versions']['clarabel']} / "
        f"{record['software']['required_versions']['scipy']}.",
        "",
        "## Frozen Evidence",
        "",
        "| ID | Tier | Status | SHA-256 verified | Role |",
        "|---|---|---|---|---|",
    ]
    for row in record["evidence_files"]:
        lines.append(
            f"| {row['evidence_id']} | {row['claim_tier']} | "
            f"{row['reported_status']} | "
            f"{'PASS' if row['hash_verified'] else 'FAIL'} | {row['role']} |"
        )
    lines.extend((
        "",
        "## Claim Boundary",
        "",
        "The technical package is frozen and hash verified. The public repository "
        "URL and author, affiliation, and funding metadata remain pending user "
        "inputs, so this record does not label the manuscript submission ready.",
        "",
    ))
    return "\n".join(lines)


if __name__ == "__main__":
    main()
