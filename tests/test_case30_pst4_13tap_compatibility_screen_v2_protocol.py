import hashlib
import json
from pathlib import Path

from experiments.run_case30_13tap_alternative_placement_funnel import (
    _cycle_projection_rank,
)
from pst_decomp.matpower_network import cycle_branch_indices
from pst_decomp.pst_13tap_physical import (
    ROOT,
    build_preregistered_physical_bundle,
)


V1_REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_preregistration.json"
)
REGISTRATION = (
    ROOT
    / "experiments"
    / "case30_pst4_13tap_compatibility_screen_v2_preregistration.json"
)
RUNNER = (
    ROOT
    / "experiments"
    / "run_case30_pst4_13tap_compatibility_screen_v2.py"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def test_v2_changes_only_the_candidate_and_firewall_metadata():
    v1 = _read(V1_REGISTRATION)
    v2 = _read(REGISTRATION)
    assert v2["inherited_protocol"]["sha256"] == _sha256(V1_REGISTRATION)
    for field in v2["unchanged_protocol_fields"]:
        assert field in v1
    assert v2["unchanged_protocol_fields"] == [
        "physical_scope",
        "training_scenario",
        "pst",
        "root_order_stage",
        "original_ac_stage",
        "decision_gate",
    ]


def test_final_candidate_is_full_rank_and_cycle_valid():
    candidate = _read(REGISTRATION)["candidate_placement"]
    branches = tuple(candidate["pst_branch_indices"])
    network = build_preregistered_physical_bundle().study.network
    rank, minimum_singular_value = _cycle_projection_rank(branches, network)
    assert branches == (0, 2, 4, 17)
    assert set(branches) <= set(cycle_branch_indices(network))
    assert rank == candidate["cycle_projection_rank"] == 4
    assert abs(
        minimum_singular_value
        - candidate["cycle_projection_minimum_singular_value"]
    ) <= 1e-12


def test_v1_stop_is_hash_bound_and_no_ac_was_opened():
    v2 = _read(REGISTRATION)
    provenance = v2["v1_stop_provenance"]
    path = ROOT / provenance["path"]
    assert _sha256(path) == provenance["sha256"]
    v1_result = _read(path)
    assert v1_result["screen_result"] == "NO_GO"
    assert v1_result["candidate_record"]["root"]["status"] == (
        "SOLVER_WARNING"
    )
    assert v1_result["candidate_record"]["ac_rows"] == []


def test_v2_no_go_is_the_registered_end_of_placement_search():
    registration = _read(REGISTRATION)
    rationale = registration["scientific_rationale"]
    assert "final case30 placement screen" in rationale["anti_search_rule"]
    assert "No V3 selector" in rationale["anti_search_rule"]
    firewall = registration["information_firewall"]
    assert not firewall["training_truth_may_enter_formal_master"]
    assert not firewall["master_called"]
    assert not firewall["b2_called"]
    assert not firewall["cartesian_tap_domain_materialized"]


def test_all_v2_frozen_sources_and_runner_hashes_match():
    registration = _read(REGISTRATION)
    frozen = {
        row["path"]: row["sha256"]
        for row in registration["source_freeze"]
    }
    runner_relative = str(RUNNER.relative_to(ROOT))
    assert frozen[runner_relative] == _sha256(RUNNER)
    for relative, expected in frozen.items():
        assert _sha256(ROOT / relative) == expected


def test_v2_runner_reuses_v1_evaluation_without_heavy_entry_point():
    text = RUNNER.read_text(encoding="utf-8")
    assert "v1._evaluate" in text
    assert "run_pglib_publication_benchmark" not in text
    assert "itertools.product" not in text
    assert "V2 NO_GO ends this placement-screen series" in text
