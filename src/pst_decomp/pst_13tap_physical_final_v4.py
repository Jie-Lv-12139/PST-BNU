from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

from .pst_13tap_physical import (
    ROOT,
    PhysicalStudyBundle,
    build_preregistered_physical_bundle,
)


DEFAULT_FINAL_V4_REGISTRATION = (
    ROOT
    / "experiments"
    / "pst_13tap_physical_final_v4_preregistration.json"
)


@dataclass(frozen=True)
class PhysicalFinalV4Bundle:
    registration: dict[str, object]
    registration_path: Path
    registration_sha256: str
    physical: PhysicalStudyBundle


def load_physical_final_v4_preregistration(
    path: str | Path = DEFAULT_FINAL_V4_REGISTRATION,
) -> tuple[dict[str, object], Path, str]:
    registration_path = Path(path)
    raw = registration_path.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    if payload.get("schema_version") != (
        "pst_13tap_physical_final_v4_preregistration_v1"
    ):
        raise ValueError("13-position final V4 schema mismatch")
    if payload.get("status") != "PREREGISTERED_BEFORE_FINAL_M_B2_OR_FINALIZER":
        raise ValueError("13-position final V4 protocol is not frozen")
    return payload, registration_path, hashlib.sha256(raw).hexdigest()


def build_physical_final_v4_bundle(
    path: str | Path = DEFAULT_FINAL_V4_REGISTRATION,
    *,
    verify_source_freeze: bool = True,
) -> PhysicalFinalV4Bundle:
    payload, registration_path, registration_sha256 = (
        load_physical_final_v4_preregistration(path)
    )
    base = payload["base_physical_protocol"]
    _verify_hash(base["path"], base["sha256"])
    if verify_source_freeze:
        for source in payload["source_freeze"]:
            _verify_hash(source["path"], source["sha256"])
    physical = build_preregistered_physical_bundle(ROOT / base["path"])
    _validate_final_v4_controls(payload, physical)
    return PhysicalFinalV4Bundle(
        registration=payload,
        registration_path=registration_path,
        registration_sha256=registration_sha256,
        physical=physical,
    )


def _validate_final_v4_controls(payload, physical) -> None:
    invariants = payload["frozen_invariants"]
    main = payload["final_m"]
    comparator = payload["independent_b2"]
    acceptance = payload["scientific_acceptance"]
    if invariants["architecture"] != "pure_factorized_kocuk_luo_v4_path":
        raise ValueError("final V4 architecture drift")
    if invariants["direct_tap_cost"] != 0.0:
        raise ValueError("final V4 PST taps must have zero direct cost")
    if physical.study.selector_layout.block_sizes != (13, 13):
        raise ValueError("final V4 selector must remain 13 by 13")
    if physical.study.tap_vector_count != 169:
        raise ValueError("final V4 analytical tap count must remain 169")
    if physical.scenarios.fingerprint != invariants["scenario_set_fingerprint"]:
        raise ValueError("final V4 scenario fingerprint mismatch")
    if main["partition_transfer_mode"] != "full":
        raise ValueError("final V4 M must retain the full V4 transfer path")
    if main["partition_reference_max_rounds"] != 6:
        raise ValueError("final V4 M must retain six reference rounds")
    if main["initial_tap_policy"] != "zero_tap_then_master":
        raise ValueError("final V4 M must retain the zero-first policy")
    if main["ordinary_obbt_solver"] != "GUROBI_NATIVE":
        raise ValueError("final V4 ordinary OBBT solver drift")
    if main["scenario_parallel_workers"] != 4:
        raise ValueError("final V4 M must use four scenario workers")
    if not main["use_leaf_parametric_cuts"]:
        raise ValueError("final V4 M must retain leaf-parametric recourse")
    if comparator["reads_m_artifact"]:
        raise ValueError("independent B2 may not read the M artifact")
    expected_gates = (
        "far_tap_selection",
        "original_ac",
        "strict_luo",
        "integrated_kocuk_luo",
        "factorized_nonenumeration",
        "benefit_exceeds_certified_gap",
    )
    if tuple(acceptance["hard_gates"]) != expected_gates:
        raise ValueError("final V4 scientific gate set drift")
    if acceptance["pareto_row_count_policy"] != "diagnostic_only":
        raise ValueError("final V4 Pareto count must remain diagnostic only")


def _verify_hash(relative_path: str, expected_sha256: str) -> None:
    path = ROOT / relative_path
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected_sha256:
        raise ValueError(f"final V4 input hash mismatch: {relative_path}")
