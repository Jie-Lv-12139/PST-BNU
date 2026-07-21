import hashlib
import json

from pst_decomp.pst_13tap_physical import ROOT


REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_13tap_benefit_certificate_preregistration.json"
)


def test_benefit_certificate_freezes_exact_original_ac_dominance_gate():
    record = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    evidence = record["frozen_M_evidence"]
    certificate = record["certificate"]

    assert record["status"] == (
        "PREREGISTERED_AFTER_FINAL_M_BEFORE_INDEPENDENT_BENEFIT_CERTIFICATE"
    )
    assert evidence["selected_tap_vector"] == [4, 0]
    assert evidence["selected_tap_angles_degrees"] == [10.0, 0.0]
    assert evidence["direct_tap_cost"] == 0.0
    assert certificate["zero_tap_vector"] == [0, 0]
    assert certificate["registered_margin"] == 100.0
    assert certificate["objective_ceiling"] == (
        evidence["selected_original_ac_upper_bound"] + 100.0
    )
    assert certificate["required_solver_status"] == (
        "OBJECTIVE_CEILING_SET_INFEASIBLE"
    )
    assert certificate["parallel_workers"] == 4
    assert certificate["solver_threads_per_worker"] == 1


def test_benefit_certificate_frozen_inputs_and_claim_boundary():
    record = json.loads(REGISTRATION.read_text(encoding="utf-8"))

    for frozen in record["frozen_inputs"].values():
        assert hashlib.sha256((ROOT / frozen["path"]).read_bytes()).hexdigest() == (
            frozen["sha256"]
        )
    prohibited = set(record["claim_boundary"]["may_not_claim"])
    assert "strict_Luo_repaired" in prohibited
    assert "integrated_Kocuk_Luo_repaired" in prohibited
    assert "final_V4_six_gate_status_retroactively_PASS" in prohibited
    runner = (
        ROOT / "experiments" / "run_case30_13tap_benefit_certificate.py"
    ).read_text(encoding="utf-8")
    assert "objective_ceiling=ceiling" in runner
    assert "bound_focus=True" in runner
    assert "build_physical_final_v4_bundle" in runner
    assert "run_pglib_publication_benchmark" not in runner
