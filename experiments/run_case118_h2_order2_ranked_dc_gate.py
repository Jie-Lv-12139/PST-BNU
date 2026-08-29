#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path

from case14_dc_congestion_support import solve_dc_opf
from run_case118_h2_pressure_blind_strict_root import _pressure_study
from pst_decomp.case14_congestion_protocol import ROOT


PREREGISTRATION = (
    ROOT
    / "experiments"
    / "case118_h2_order2_ranked_dc_gate_preregistration.json"
)
OUTPUT = (
    ROOT
    / "results"
    / "experiments"
    / "case118_h2_order2_ranked_dc_gate_v1.json"
)
ZERO = (0, 0, 0, 0)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_registration() -> tuple[dict[str, object], str]:
    raw = PREREGISTRATION.read_bytes()
    registration = json.loads(raw.decode("utf-8"))
    if registration["status"] != "FROZEN_BEFORE_ORDER2_RANKED_DC_GATE":
        raise ValueError("case118 H2 order2-ranked DC gate is not frozen")
    for item in registration["source_freeze"]:
        path = ROOT / item["path"]
        if _sha256(path) != item["sha256"]:
            raise ValueError(f"case118 H2 ranked-DC source drifted: {path}")
    if _sha256(Path(__file__)) != registration["runner"]["sha256"]:
        raise ValueError("case118 H2 ranked-DC runner drifted")
    return registration, hashlib.sha256(raw).hexdigest()


def _json_safe(value):
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: _json_safe(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    return value


def _fixed_phase(branches, tap, step_degrees):
    return {
        int(branch): (
            float(step_degrees) * int(value),
            float(step_degrees) * int(value),
        )
        for branch, value in zip(branches, tap)
    }


def main() -> int:
    if OUTPUT.exists():
        raise FileExistsError("refusing to overwrite case118 H2 ranked-DC gate")
    registration, registration_sha = _load_registration()
    root_path = ROOT / registration["order2_root"]["path"]
    root_payload = json.loads(root_path.read_text(encoding="utf-8"))
    if root_payload["status"] != "GO_BLIND_ORDER2_RANKING":
        raise ValueError("case118 H2 order2 root did not admit ranking")
    limit = int(registration["selection"]["first_root_ranks"])
    ranked = tuple(
        tuple(int(value) for value in tap)
        for tap in root_payload["ranked_taps"][:limit]
    )
    if len(ranked) != limit or len(set(ranked)) != limit or ZERO in ranked:
        raise ValueError("case118 H2 order2 ranked selection drifted")
    _, study = _pressure_study(registration)
    branches = tuple(int(value) for value in registration["case"]["pst_branch_indices"])
    step_degrees = float(registration["case"]["tap_step_degrees"])
    factors = (1.0,) * len(study.network.buses)

    started = time.perf_counter()
    zero = solve_dc_opf(study.network, factors)
    rows = []
    for rank, tap in enumerate(ranked, start=1):
        result = solve_dc_opf(
            study.network,
            factors,
            phase_bounds_deg=_fixed_phase(branches, tap, step_degrees),
        )
        improvement = (
            (float(zero.objective) - float(result.objective))
            / abs(float(zero.objective))
            if zero.status == "OPTIMAL" and result.status == "OPTIMAL"
            else None
        )
        rows.append({
            "root_rank": rank,
            "tap_vector": list(tap),
            "dc_status": result.status,
            "dc_objective": result.objective,
            "dc_improvement_over_zero_fraction": improvement,
            "far": max(abs(value) for value in tap)
            >= int(registration["gate"]["minimum_far_tap_index"]),
        })
    solved = tuple(row for row in rows if row["dc_status"] == "OPTIMAL")
    best = min(
        solved,
        key=lambda row: (float(row["dc_objective"]), int(row["root_rank"])),
        default=None,
    )
    gate = registration["gate"]
    checks = {
        "zero_dc_optimal": zero.status == "OPTIMAL",
        "all_root_ranked_dc_optimal": len(solved) == limit,
        "best_root_ranked_dc_material": (
            best is not None
            and best["dc_improvement_over_zero_fraction"] is not None
            and float(best["dc_improvement_over_zero_fraction"])
            >= float(gate["minimum_dc_improvement_fraction"])
        ),
        "best_root_ranked_far": bool(best is not None and best["far"]),
        "zero_direct_tap_cost": study.tap_cost(ZERO) == 0.0,
        "cartesian_domain_not_materialized": True,
    }
    passed = all(checks.values())
    payload = _json_safe({
        "schema_version": "case118_h2_order2_ranked_dc_gate_v1",
        "status": "GO_ORIGINAL_AC_PROBE" if passed else "PARTIAL_NO_GO",
        "claim_status": "ROOT_RANKED_DC_DIAGNOSTIC_ONLY_NOT_AC_OR_CLOSURE",
        "preregistration": str(PREREGISTRATION.relative_to(ROOT)),
        "preregistration_sha256": registration_sha,
        "case": registration["case"],
        "frozen_pressure": registration["frozen_pressure"],
        "order2_root": registration["order2_root"],
        "selected_root_rank_count": limit,
        "zero_dc_status": zero.status,
        "zero_dc_objective": zero.objective,
        "ranked_rows": rows,
        "best_root_ranked_row": best,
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
        "best_root_ranked_row": best,
        "wall_seconds": payload["wall_seconds"],
    }, indent=2, sort_keys=True, allow_nan=False))
    return 0 if passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
