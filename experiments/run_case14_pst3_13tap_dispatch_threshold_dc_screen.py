#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
for search_path in (REPOSITORY_ROOT, REPOSITORY_ROOT / "src"):
    if str(search_path) not in sys.path:
        sys.path.insert(0, str(search_path))

from experiments.run_case14_pst3_13tap_bridge_compatibility_gate import (
    _sha256,
    build_bridge_study,
)
from experiments.run_case14_pst3_13tap_source_loop_pressure_screen import (
    _dc_screen,
    _retained_dc_rows,
)
from pst_decomp.pst_13tap_physical import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case14_pst3_13tap_dispatch_threshold_dc_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case14_pst3_13tap_dispatch_threshold_dc_training_v1.json"
)


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError(
            f"refusing to overwrite dispatch-threshold DC result: {OUTPUT}"
        )
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_DC_THRESHOLD_EXTENSION":
        raise ValueError("case14 dispatch-threshold registration is inactive")
    for source in registration["source_freeze"]:
        path = ROOT / source["path"]
        if _sha256(path) != source["sha256"]:
            raise ValueError(
                f"case14 dispatch-threshold source drifted: "
                f"{source['path']}"
            )

    physical = registration["physical_scope"]
    study = build_bridge_study(tuple(physical["pst_branch_indices"]))
    demand = sum(float(bus.pd_mw) for bus in study.network.buses)
    cheap = next(
        generator
        for generator in study.network.generators
        if generator.bus_id == int(physical["cheap_generator_bus"])
    )
    threshold = float(cheap.pmax_mw) / demand
    if (
        abs(demand - float(physical["base_active_demand_mw"])) > 1e-12
        or abs(
            float(cheap.pmax_mw)
            - float(physical["cheap_generator_maximum_mw"])
        )
        > 1e-12
        or abs(
            threshold
            - float(physical["cheap_generator_capacity_scale"])
        )
        > 1e-12
        or any(
            float(scale) <= threshold
            for family in registration["pressure_families"]
            for scale in family["load_scales"]
        )
    ):
        raise ValueError("case14 dispatch threshold or scale grid drifted")

    started = time.perf_counter()
    rows, solve_count = _dc_screen(registration, study.network)
    retained = _retained_dc_rows(
        rows,
        int(registration["dc_stage"]["retained_candidate_limit"]),
    )
    passing = tuple(row for row in rows if row["dc_admission_pass"])
    status = (
        "GO_PREREGISTER_STRICT_ROOT_ORIGINAL_AC"
        if retained
        else "NO_GO_PARTIAL_NOT_CLOSURE"
    )
    result = {
        "schema_version": (
            "case14_pst3_13tap_dispatch_threshold_dc_training_v1"
        ),
        "status": status,
        "claim_scope": (
            "TRAINING_ONLY_DC_CASE_DESIGN_NOT_AC_NOT_KOCUK_LUO_CLOSURE"
        ),
        "research_question": registration["research_question"],
        "physical_scope": physical,
        "pst": registration["pst"],
        "pressure_families": registration["pressure_families"],
        "dc_profile_records": list(rows),
        "dc_solve_count": solve_count,
        "dc_passing_count": len(passing),
        "retained_dc_profiles": [
            {
                "profile_id": row["profile_id"],
                "family_id": row["family_id"],
                "factor_sha256": row["factor_sha256"],
                "bus_load_multipliers": row["bus_load_multipliers"],
                "dc_admission_mode": row["dc_admission_mode"],
                "best_fixed_tap": row["best_fixed_tap"],
                "best_fixed_dc_relative_improvement": row[
                    "best_fixed_dc_relative_improvement"
                ],
                "best_fixed_dc_maximum_loading_ratio": row[
                    "best_fixed_dc_maximum_loading_ratio"
                ],
                "role": "ROOT_AC_GATE_TRAINING_ONLY_NOT_MASTER_INPUT",
            }
            for row in retained
        ],
        "strict_root_call_count": 0,
        "original_ac_call_count": 0,
        "master_call_count": 0,
        "b2_call_count": 0,
        "cartesian_domain_materialized": False,
        "information_firewall": registration["information_firewall"],
        "claim_status": "PARTIAL_NOT_COMPLETE",
        "runtime_seconds": time.perf_counter() - started,
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": hashlib.sha256(raw).hexdigest(),
        "next_action": (
            registration["decision_gate"]["go"]
            if retained
            else registration["decision_gate"]["no_go"]
        ),
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": status,
        "capacity_scale": threshold,
        "profile_count": len(rows),
        "dc_solve_count": solve_count,
        "dc_passing_count": len(passing),
        "retained_dc_profiles": result["retained_dc_profiles"],
        "runtime_seconds": result["runtime_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if retained else 2


if __name__ == "__main__":
    raise SystemExit(main())
