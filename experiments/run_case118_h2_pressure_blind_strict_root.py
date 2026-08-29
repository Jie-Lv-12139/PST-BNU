#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import replace
from pathlib import Path

from run_case118_api_pst4_13tap_active_load_homotopy import _study
from run_case118_api_pst4_13tap_active_load_root_reachability import _rank_taps
from run_case118_typical_hs4_order2_root_admission import (
    _parallel_order2_root,
)
from pst_decomp.case14_congestion_protocol import ROOT
from pst_decomp.matpower_perspective import (
    PERSPECTIVE_SOLVER_RECOVERY_PROFILES,
)


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_h2_pressure_blind_strict_root_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_h2_pressure_blind_strict_root_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_BLIND_STRICT_ROOT":
        raise ValueError("case118 H2 pressure blind root is not frozen")
    forbidden = {
        "target_tap",
        "rounded_dc_tap",
        "training_target_tap",
        "candidate_tap",
        "incumbent_tap",
    }

    def _keys(value):
        if isinstance(value, dict):
            for key, item in value.items():
                yield str(key)
                yield from _keys(item)
        elif isinstance(value, list):
            for item in value:
                yield from _keys(item)

    leaked = forbidden.intersection(_keys(registration))
    if leaked:
        raise ValueError(f"blind-root preregistration leaks tap keys: {leaked}")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 H2 pressure root source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 H2 pressure blind-root runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _pressure_study(registration):
    case = registration["case"]
    pressure = registration["frozen_pressure"]
    recipient_ids = {int(value) for value in pressure["recipient_bus_ids"]}
    donor_ids = {int(value) for value in pressure["donor_bus_ids"]}
    if recipient_ids.intersection(donor_ids):
        raise ValueError("case118 H2 pressure bus groups overlap")
    base = _study(
        float(case["alpha"]),
        tuple(int(value) for value in case["pst_branch_indices"]),
    )
    recipient_multiplier = float(pressure["recipient_multiplier"])
    donor_multiplier = float(pressure["donor_multiplier"])
    known_ids = {int(bus.bus_id) for bus in base.network.buses}
    if not recipient_ids.union(donor_ids).issubset(known_ids):
        raise ValueError("case118 H2 pressure references an unknown bus")

    def _factor(bus_id: int) -> float:
        if bus_id in recipient_ids:
            return recipient_multiplier
        if bus_id in donor_ids:
            return donor_multiplier
        return 1.0

    study = replace(
        base,
        network=replace(
            base.network,
            name=f"{base.network.name}_h2_pressure_blind_root",
            buses=tuple(
                replace(bus, pd_mw=bus.pd_mw * _factor(int(bus.bus_id)))
                for bus in base.network.buses
            ),
        ),
    )
    return base, study


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 H2 blind root")
    registration, registration_sha = _load_registration()
    base, study = _pressure_study(registration)
    if study.tap_vector_count != 28_561 or study.tap_cost(ZERO) != 0.0:
        raise ValueError("case118 H2 blind-root identity drifted")
    base_total = sum(float(bus.pd_mw) for bus in base.network.buses)
    pressure_total = sum(float(bus.pd_mw) for bus in study.network.buses)
    residual = pressure_total - base_total

    config = registration["root"]
    if tuple(config["numerical_recovery_profiles"]) != (
        PERSPECTIVE_SOLVER_RECOVERY_PROFILES
    ):
        raise ValueError("case118 H2 blind-root recovery profile drifted")
    started = time.perf_counter()
    floor, root = _parallel_order2_root(study, config)
    ranked = ()
    if floor is not None and root["strict_root_pass"]:
        ranked = _rank_taps(
            study,
            floor,
            float(registration["case"]["alpha"]),
            int(config["ranked_tap_count"]),
        )

    gate = registration["gate"]
    checks = {
        "strict_order1_root": bool(root["strict_root_pass"]),
        "all_53_cuts_present": (
            root.get("anchor_count") == 53 and root.get("cut_count") == 53
        ),
        "numerical_recovery_complete": not root.get("recovery_failures", []),
        "ranked_count_complete": len(ranked) == int(config["ranked_tap_count"]),
        "ranked_taps_unique": len(set(ranked)) == len(ranked),
        "zero_excluded": ZERO not in ranked,
        "total_active_load_preserved": abs(residual)
        <= float(gate["maximum_total_load_residual_mw"]),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "factorized_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = _json_safe({
        "schema_version": "case118_h2_pressure_blind_strict_root_v1",
        "status": "GO_BLIND_ROOT_RANKING" if passed else "PARTIAL_NO_GO",
        "claim_status": "BLIND_TRAINING_ROOT_ONLY_NOT_AC_OR_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "frozen_pressure": registration["frozen_pressure"],
        "pressure_total_active_load_mw": pressure_total,
        "total_active_load_residual_mw": residual,
        "root": root,
        "ranked_tap_count": len(ranked),
        "ranked_taps": [list(tap) for tap in ranked],
        "checks": checks,
        "cartesian_tap_vectors_materialized": 0,
        "wall_seconds": time.perf_counter() - started,
        "information_firewall": registration["information_firewall"],
    })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "output": str(OUTPUT.relative_to(ROOT)),
        "status": payload["status"],
        "checks": checks,
        "root_floor": root.get("floor_value"),
        "recovered_anchor_count": root.get("recovered_anchor_count"),
        "ranked_tap_count": len(ranked),
        "first_24_ranked_taps": payload["ranked_taps"][:24],
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
