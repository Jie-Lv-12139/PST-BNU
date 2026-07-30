#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import experiments.run_case30_pst3_13tap_bridge_screen as screen
from pst_decomp.matpower_luo import _initial_master_cuts
from pst_decomp.matpower_luo_master import (
    FactorizedMasterWorkspace,
    solve_factorized_master,
)
from pst_decomp.pst_13tap_physical import ROOT


AMENDMENT = (
    ROOT
    / "experiments"
    / "case30_pst3_13tap_bridge_screen_execution_amendment.json"
)
INCIDENT = (
    ROOT
    / "results"
    / "experiments"
    / "case30_pst3_13tap_bridge_screen_attempt1_incident.json"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _rank_root_master_taps(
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
    excluded = [screen.ZERO]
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
    amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
    if amendment["status"] != "FROZEN_BEFORE_CORRECTED_EXECUTION":
        raise ValueError("case30 three-PST execution amendment is inactive")
    for source in amendment["source_freeze"]:
        if _sha256(ROOT / source["path"]) != source["sha256"]:
            raise ValueError(
                f"registered amendment source drifted: {source['path']}"
            )
    incident = json.loads(INCIDENT.read_text(encoding="utf-8"))
    if (
        incident["status"] != "EXECUTION_INCIDENT_NO_SCIENTIFIC_RESULT"
        or incident["result_artifact_created"]
        or incident["diagnosis"]["original_ac_call_count"] != 0
        or incident["scientific_result"] is not None
    ):
        raise ValueError("case30 three-PST incident identity drifted")
    if screen.DEFAULT_OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite bridge result: {screen.DEFAULT_OUTPUT}"
        )
    return amendment


def _patch_result(amendment: dict[str, object]) -> None:
    if not screen.DEFAULT_OUTPUT.exists():
        raise FileNotFoundError("corrected bridge result was not written")
    result = json.loads(screen.DEFAULT_OUTPUT.read_text(encoding="utf-8"))
    result["schema_version"] = (
        "case30_pst3_13tap_bridge_screen_training_v2"
    )
    result["execution_amendment"] = {
        "path": str(AMENDMENT.relative_to(ROOT)),
        "sha256": _sha256(AMENDMENT),
        "incident": str(INCIDENT.relative_to(ROOT)),
        "correction_scope": amendment["correction_scope"],
        "scientific_gates_unchanged": True,
    }
    screen.DEFAULT_OUTPUT.write_text(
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
    amendment = _verify_amendment()
    screen._production_rank_root_master_taps = _rank_root_master_taps
    return_code = screen.main()
    _patch_result(amendment)
    print(json.dumps({
        "amendment": str(AMENDMENT.relative_to(ROOT)),
        "output": str(screen.DEFAULT_OUTPUT.relative_to(ROOT)),
        "return_code": return_code,
    }, indent=2, sort_keys=True))
    return return_code


if __name__ == "__main__":
    raise SystemExit(main())
