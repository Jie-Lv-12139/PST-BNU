#!/usr/bin/env python3
"""Recompute the remaining-space certificate for numerically suspect v4 rows."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import time
from dataclasses import asdict
from pathlib import Path

from pst_decomp.jabr_joint_root import (
    rank_jabr_joint_selector_taps,
    solve_jabr_joint_misocp,
    solve_jabr_joint_root_cycle_sdp_loop,
)
from pst_decomp.jabr_public_case import (
    build_jabr_selector_study,
    load_jabr_inputs,
)


ROOT = Path(__file__).resolve().parents[1]
REGISTRATION = ROOT / "experiments/jabr_nesta_v5e_numerical_certificate_audit_preregistration.json"
CONTROLS = ROOT / "data/jabr/2024/table_v_discrete_controls.json"
MANIFEST = ROOT / "data/jabr/2024/manifest.json"
CASE_KEYS = (
    "nesta_case6_ww",
    "nesta_case9_wscc",
    "nesta_case24_ieee_rts",
    "nesta_case30_as",
    "nesta_case30_ieee",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _safe(value):
    if isinstance(value, dict):
        return {str(key): _safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [_safe(item) for item in value]
    if isinstance(value, float):
        return value if math.isfinite(value) else None
    return value


def _gap(upper: float, lower: float) -> float:
    if not (math.isfinite(upper) and math.isfinite(lower)):
        return float("inf")
    return max(0.0, upper - lower) / max(abs(upper), 1.0)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--case-key", required=True, choices=CASE_KEYS)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    markdown = output.with_suffix(".md")
    if output.exists() or markdown.exists():
        raise FileExistsError("refusing to overwrite formal v5e evidence")
    registration = json.loads(REGISTRATION.read_text(encoding="utf-8"))
    for relative, digest in registration["frozen_sources"].items():
        if _sha256(ROOT / relative) != digest:
            raise ValueError(f"frozen v5e source drifted: {relative}")
    parent_path = ROOT / registration["parents"][args.case_key]["path"]
    if _sha256(parent_path) != registration["parents"][args.case_key]["sha256"]:
        raise ValueError("v4 parent drifted")
    parent = json.loads(parent_path.read_text(encoding="utf-8"))
    method = parent["method_m"]
    network, controls = load_jabr_inputs(
        ROOT / f"data/nesta/v0.7.0/{args.case_key}.m",
        CONTROLS,
        MANIFEST,
        case_key=args.case_key,
    )
    selector_study = build_jabr_selector_study(network, controls)
    started = time.perf_counter()

    incumbent = method["incumbent"]
    upper = float(incumbent["original_ac"]["objective"])
    excluded = []
    partitions = []
    for visit in method["visits"]:
        tap = visit.get("selector_tap")
        if tap is None or visit.get("kocuk") is None:
            continue
        kocuk = visit["kocuk"]
        violation = float(kocuk.get("maximum_constraint_violation", float("inf")))
        lower = kocuk.get("certified_lower_bound")
        if violation > float(registration["constraint_violation_gate"]):
            raise ValueError("parent fixed partition violates numerical gate")
        if not isinstance(lower, (int, float)) or not math.isfinite(float(lower)):
            raise ValueError("parent fixed partition has no finite certified bound")
        tap_tuple = tuple(int(value) for value in tap)
        excluded.append(tap_tuple)
        partitions.append({
            "selector_tap": tap_tuple,
            "certified_lower_bound": float(lower),
            "maximum_constraint_violation": violation,
            "source": "v4_dual_audited_fixed_kocuk_partition",
        })

    root, cuts = solve_jabr_joint_root_cycle_sdp_loop(
        network,
        controls,
        time_limit_seconds=float(registration["budgets"]["joint_root_seconds"]),
        max_cut_rounds=8,
        cut_tolerance=1e-7,
        excluded_selector_taps=excluded,
    )
    ranked = rank_jabr_joint_selector_taps(
        selector_study,
        root.selector_values,
        excluded_selector_taps=excluded,
        maximum_candidates=8,
    ) if root.selector_values else ()
    master = solve_jabr_joint_misocp(
        network,
        controls,
        time_limit_seconds=float(registration["budgets"]["misocp_seconds"]),
        relative_gap_tolerance=1e-5,
        threads=1,
        excluded_selector_taps=excluded,
        cycle_sdp_cuts=cuts,
        mip_focus="bound",
        initial_selector_tap=ranked[0] if ranked else None,
    )
    remaining = max(
        float(root.certified_lower_bound),
        float(master.certified_best_bound),
    )
    if not math.isfinite(remaining):
        raise RuntimeError("no numerically audited remaining-space bound")
    partition_floor = min(
        (float(row["certified_lower_bound"]) for row in partitions),
        default=float("inf"),
    )
    lower = min(partition_floor, remaining)
    relative_gap = _gap(upper, lower)
    tolerance = float(registration["closure_tolerance_relative"])
    certificate = (
        "PASS_GLOBAL_GAP_TOLERANCE"
        if relative_gap <= tolerance else "PARTIAL_OPEN_INTERVAL"
    )
    record = {
        "schema_version": "jabr_nesta_v5e_numerical_certificate_audit_v1",
        "status": (
            "PASS_NUMERICALLY_AUDITED_CERTIFICATE"
            if certificate.startswith("PASS") else "PARTIAL_NUMERICALLY_AUDITED_CERTIFICATE"
        ),
        "case_key": args.case_key,
        "finished_at_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "certificate_status": certificate,
        "upper_bound": upper,
        "global_lower_bound": lower,
        "relative_gap": relative_gap,
        "retained_partitions": partitions,
        "remaining_space_certified_lower_bound": remaining,
        "joint_root": asdict(root),
        "root_cycle_sdp_cut_count": len(cuts),
        "misocp": asdict(master),
        "incumbent": incumbent,
        "information_firewall": {
            "jabr_result_read": False,
            "enumeration_result_read": False,
            "only_parent_method_m_and_own_solver_states_used": True,
        },
        "provenance": {
            "preregistration": {
                "path": str(REGISTRATION.relative_to(ROOT)),
                "sha256": _sha256(REGISTRATION),
            },
            "parent": {
                "path": str(parent_path.relative_to(ROOT)),
                "sha256": _sha256(parent_path),
            },
        },
        "wall_seconds": time.perf_counter() - started,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    digest = _sha256(output)
    markdown.write_text(
        "\n".join((
            f"# {args.case_key} numerical certificate audit v5e",
            "",
            f"Status: **{record['status']}**",
            f"Certificate: {certificate}",
            f"AC upper bound: {upper}",
            f"Certified lower bound: {lower}",
            f"Relative gap: {100.0 * relative_gap}%",
            f"MISOCP maximum violation: {master.maximum_constraint_violation}",
            f"JSON SHA-256: {digest}",
            "",
        )),
        encoding="utf-8",
    )
    print(json.dumps({
        "case_key": args.case_key,
        "status": record["status"],
        "certificate": certificate,
        "gap_percent": 100.0 * relative_gap,
        "misocp_violation": master.maximum_constraint_violation,
        "output": str(output),
        "sha256": digest,
    }, indent=2, sort_keys=True))
    return 0 if certificate.startswith("PASS") else 2


if __name__ == "__main__":
    raise SystemExit(main())
