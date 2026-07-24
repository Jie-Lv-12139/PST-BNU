from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = (
    ROOT
    / "experiments"
    / "case30_certified_optimal_cut_separation_development_preregistration.json"
)
PROTOCOL_HASH_PATH = PROTOCOL_PATH.with_suffix(".sha256")
OUTPUT_PATH = (
    ROOT
    / "results"
    / "experiments"
    / "case30_certified_optimal_cut_separation_development_v1.json"
)
CANDIDATE_PATHS = (
    "results/experiments/case30_13tap_fractional_only_preflight_v1.json",
    "results/experiments/case30_13tap_fractional_only_preflight_v1.checkpoint.json",
    "results/experiments/case30_13tap_dual_recipient_reference_lexicographic_v7_formal_v1.json",
    "results/experiments/case30_13tap_dual_recipient_reference_lexicographic_v7_formal_v1.checkpoint.json",
    "results/experiments/case30_13tap_dual_recipient_v7_later_round_trace_v1.json",
    "results/experiments/case30_13tap_dual_recipient_v7_later_round_trace_v1.checkpoint.json",
)


def main() -> None:
    protocol = json.loads(PROTOCOL_PATH.read_text())
    recorded_hash = PROTOCOL_HASH_PATH.read_text().split()[0]
    actual_hash = _sha256(PROTOCOL_PATH)
    if recorded_hash != actual_hash:
        raise RuntimeError("optimal-separation protocol hash mismatch")

    source = ROOT / protocol["source_evidence"]["result_path"]
    if _sha256(source) != protocol["source_evidence"]["result_sha256"]:
        raise RuntimeError("fractional-only source result hash mismatch")
    source_payload = json.loads(source.read_text())
    final_iteration = source_payload["m_result"]["iterations"][-1]
    frozen = protocol["frozen_point"]
    observed = {
        "final_iteration": final_iteration["iteration"],
        "challenger_tap_vector": final_iteration["selected_tap_vector"],
        "master_envelope": source_payload["m_result"]["lower_bound"],
        "fixed_y_spatial_lower_bound": (
            final_iteration["scenario_lower_bounds"][0]
        ),
    }
    expected = {
        "final_iteration": 20,
        "challenger_tap_vector": frozen["challenger_tap_vector"],
        "master_envelope": frozen["current_master_envelope_e"],
        "fixed_y_spatial_lower_bound": (
            frozen["fixed_y_spatial_lower_bound_l_sp"]
        ),
    }
    if observed != expected:
        raise RuntimeError(
            "historical result does not match the frozen challenger facts"
        )

    audits = tuple(_audit_candidate(ROOT / relative) for relative in CANDIDATE_PATHS)
    snapshot_records = sum(
        audit["complete_partition_record_count"] for audit in audits
    )
    snapshot_found = snapshot_records > 0
    if snapshot_found:
        status = "READY_EXACT_PARTITION_SNAPSHOT_FOUND"
        blocker = None
    else:
        status = (
            "PARTIAL_NUMERICAL_BLOCKER_MISSING_INHERITED_PARTITION"
        )
        blocker = (
            "The frozen historical artifacts retain iteration-level bounds "
            "and counts but no complete leaf record containing leaf_id, "
            "partition_bounds, production cut, and required local rows. "
            "The preregistration forbids a fixed-y Kocuk rerun merely to "
            "reconstruct that state."
        )
    result = {
        "schema_version": (
            "case30-certified-optimal-cut-separation-development-result-v1"
        ),
        "status": status,
        "claim_scope": (
            "input-retention gate for pointwise certified optimal separation; "
            "no family-strength conclusion"
        ),
        "observed_at_utc": datetime.now(timezone.utc).isoformat(),
        "protocol": {
            "path": str(PROTOCOL_PATH.relative_to(ROOT)),
            "sha256": actual_hash,
        },
        "frozen_facts_verified": observed,
        "partition_snapshot_found": snapshot_found,
        "complete_partition_record_count": snapshot_records,
        "candidate_artifact_audit": audits,
        "solver_execution": {
            "leaf_conic_solve_launched": False,
            "cglp_solve_launched": False,
            "fixed_y_kocuk_rerun_launched": False,
            "b2_global_lb_launched": False,
            "new_case_launched": False,
            "tap_cartesian_product_materialized": False,
        },
        "required_ablation": {
            "production_partition_cglp_support_s_old": None,
            "s_star_lower_bound": None,
            "s_star_upper_bound": None,
            "certified_lift_lower_bound": None,
            "certified_lift_upper_bound": None,
            "current_master_envelope_e": (
                frozen["current_master_envelope_e"]
            ),
            "certified_master_lift_lower_bound": None,
            "certified_master_lift_upper_bound": None,
            "master_envelope_non_decrease": None,
            "cut_strength_increased": None,
        },
        "required_certificates": {
            "optimality_gap": None,
            "stationarity_residual": None,
            "cone_residual": None,
            "source_weak_duality_residual": None,
            "cglp_residual": None,
            "globally_valid_all_y": None,
            "expressivity_loss_interval": None,
            "implementation_separation_loss_interval": None,
        },
        "classification": {
            "family_sufficient_at_challenger": None,
            "family_structurally_insufficient_at_challenger": None,
            "implementation_separation_problem": None,
            "theory_conclusion_allowed": False,
            "case_complete": False,
            "project_complete": False,
        },
        "blocker": blocker,
        "next_authorized_action": (
            "load an already-existing exact snapshot if one is supplied; "
            "do not reconstruct it with a fixed-y rerun"
        ),
    }
    OUTPUT_PATH.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n"
    )
    print(json.dumps({
        "status": status,
        "output": str(OUTPUT_PATH.relative_to(ROOT)),
        "snapshot_found": snapshot_found,
        "solver_launched": False,
    }, sort_keys=True))


def _audit_candidate(path: Path) -> dict[str, object]:
    if not path.exists():
        return {
            "path": str(path.relative_to(ROOT)),
            "exists": False,
            "sha256": None,
            "complete_partition_record_count": 0,
            "partition_related_key_paths": [],
        }
    payload = json.loads(path.read_text())
    related_paths: list[str] = []
    complete_records = 0
    for key_path, value in _walk(payload):
        final_key = key_path[-1] if key_path else ""
        if final_key in {
            "partition_bounds",
            "leaf_parametric_bundle",
            "leaf_partition_snapshot",
            "inherited_partition_snapshot",
        }:
            related_paths.append(".".join(key_path))
        if (
            isinstance(value, dict)
            and "leaf_id" in value
            and "partition_bounds" in value
            and "cut" in value
        ):
            complete_records += 1
    return {
        "path": str(path.relative_to(ROOT)),
        "exists": True,
        "sha256": _sha256(path),
        "complete_partition_record_count": complete_records,
        "partition_related_key_paths": related_paths,
    }


def _walk(value, path=()):
    yield path, value
    if isinstance(value, dict):
        for key, nested in value.items():
            yield from _walk(nested, path + (str(key),))
    elif isinstance(value, list):
        for index, nested in enumerate(value):
            yield from _walk(nested, path + (str(index),))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


if __name__ == "__main__":
    main()
