#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import experiments.run_case14_13tap_zero_infeasible_root_compatibility_atlas as v1
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_luo import _initial_master_cuts
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    solve_factorized_master,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_compatibility_atlas_v2_preregistration.json"
)
INHERITED_PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_13tap_zero_infeasible_root_compatibility_atlas_preregistration.json"
)
DEFAULT_OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_13tap_zero_infeasible_root_compatibility_atlas_training_v2.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _production_rank_root_master_taps(
    study,
    floor,
    count: int,
) -> tuple[tuple[int, ...], ...]:
    context = SimpleNamespace(
        name="training_boundary",
        perspective=floor,
        floor=float(floor.floor_value),
    )
    global_floor, cuts = _initial_master_cuts(
        study,
        (context,),
        (1.0,),
        0.0,
    )
    excluded = [v1.ZERO]
    ranked: list[tuple[int, ...]] = []
    workspace = FactorizedMasterWorkspace(study, global_floor)
    for _ in range(count):
        solution = solve_factorized_master(
            study,
            cuts,
            global_floor,
            excluded_tap_vectors=tuple(excluded),
            workspace=workspace,
        )
        if solution.status != "optimal":
            raise ValueError("production root-order master became infeasible")
        tap = tuple(int(value) for value in solution.selected_tap_vector)
        if tap in excluded:
            raise ValueError("production root-order master repeated an exclusion")
        ranked.append(tap)
        excluded.append(tap)
    return tuple(ranked)


def _verify_amendment() -> dict[str, object]:
    registration = json.loads(PREREGISTRATION.read_text(encoding="utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ROOT_ATLAS_V2":
        raise ValueError("case14 root-atlas V2 registration is inactive")
    for source in registration["source_freeze"]:
        source_path = ROOT / source["path"]
        if _sha256(source_path) != source["sha256"]:
            raise ValueError(f"registered V2 source drifted: {source['path']}")
    incident = json.loads(
        (ROOT / registration["incident"]["path"]).read_text(encoding="utf-8")
    )
    if (
        incident["status"] != "EXECUTION_INCIDENT_NO_SCIENTIFIC_RESULT"
        or incident["result_artifact_created"]
        or incident["diagnosis"]["production_path_check"][
            "persistent_master_status"
        ]
        != "optimal"
    ):
        raise ValueError("case14 root-atlas incident identity drifted")
    return registration


def _patch_v2_result(registration: dict[str, object]) -> None:
    if not DEFAULT_OUTPUT.exists():
        raise FileNotFoundError("case14 root-atlas V2 result was not written")
    result = json.loads(DEFAULT_OUTPUT.read_text(encoding="utf-8"))
    result["schema_version"] = (
        "case14_13tap_zero_infeasible_root_compatibility_atlas_training_v2"
    )
    result["execution_amendment"] = {
        "scope": registration["correction_scope"],
        "incident": registration["incident"],
        "inherited_protocol": registration["inherited_protocol"],
        "root_cut_conversion": "production_initial_master_cuts",
        "all_scientific_gates_unchanged": True,
    }
    result["preregistration"] = str(PREREGISTRATION.relative_to(ROOT))
    result["preregistration_sha256"] = _sha256(PREREGISTRATION)
    DEFAULT_OUTPUT.write_text(
        json.dumps(
            result,
            indent=2,
            sort_keys=True,
            allow_nan=False,
        )
        + "\n",
        encoding="utf-8",
    )
def main() -> int:
    registration = _verify_amendment()
    if DEFAULT_OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite root-atlas V2 result: {DEFAULT_OUTPUT}"
        )
    v1.PREREGISTRATION = INHERITED_PREREGISTRATION
    v1.DEFAULT_OUTPUT = DEFAULT_OUTPUT
    v1._rank_root_master_taps = _production_rank_root_master_taps
    return_code = v1.main()
    _patch_v2_result(registration)
    print(json.dumps({
        "v2_output": str(DEFAULT_OUTPUT.relative_to(ROOT)),
        "v2_preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "return_code": return_code,
    }, indent=2, sort_keys=True))
    return return_code


if __name__ == "__main__":
    raise SystemExit(main())
