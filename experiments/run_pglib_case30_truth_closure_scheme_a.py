import hashlib
import json
import math
import subprocess
import time
from pathlib import Path

from pst_decomp.matpower_acopf import MatpowerACOPFResult
from pst_decomp.matpower_bounds import build_matpower_root_bounds
from pst_decomp.matpower_kocuk import solve_matpower_kocuk_root_cut_loop
from pst_decomp.matpower_spatial_bnb import solve_matpower_fixed_tap_spatial_bnb
from pst_decomp.pglib_small_case_matrix import build_named_publication_study
from pst_decomp.pglib_truth_audit import (
    apply_pglib_tap_bound_certificates,
    build_kocuk_root_native_bound_certificate,
    build_kocuk_spatial_bound_certificate,
    build_pglib_ac_truth_audit,
    render_pglib_ac_truth_audit,
)


PARENT_PATH = Path(
    "results/experiments/"
    "pglib_case30_pst2_comparators_referenced-b1-60s.json"
)
PLACEMENT_PATH = Path(
    "results/experiments/pglib_case30_pst2_comparators_pilot.json"
)
OUTPUT_JSON = Path(
    "results/experiments/pglib_case30_pst2_truth_closure_scheme-a.json"
)
OUTPUT_MD = OUTPUT_JSON.with_suffix(".md")
NATIVE_BOUND_SAFETY_MARGIN = 0.0
TAP_SEPARATION_TOLERANCE = 1e-6


def _load_json(path: Path) -> tuple[dict[str, object], str]:
    raw = path.read_bytes()
    payload = json.loads(raw.decode("utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"experiment artifact must contain an object: {path}")
    return payload, hashlib.sha256(raw).hexdigest()


def _finite_number(record: dict[str, object], key: str) -> float:
    value = record.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"parent tap row {key} must be numeric")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"parent tap row {key} must be finite")
    return numeric


def _parent_ac_results(payload: dict[str, object]) -> tuple[MatpowerACOPFResult, ...]:
    if payload.get("case") != "pglib_opf_case30_ieee":
        raise ValueError("parent truth audit must be the case30 benchmark")
    if payload.get("pst_count") != 2 or payload.get("direct_tap_cost") != 0.0:
        raise ValueError("parent truth audit must use two cost-free PST devices")
    if payload.get("tap_domains") != [[-1, 0, 1], [-1, 0, 1]]:
        raise ValueError("parent truth audit must declare the exact tap domains")
    audit = payload.get("truth_tap_audit")
    if not isinstance(audit, dict) or not isinstance(audit.get("tap_rows"), list):
        raise ValueError("parent artifact must include truth tap rows")

    results: tuple[MatpowerACOPFResult, ...] = ()
    for raw_row in audit["tap_rows"]:
        if not isinstance(raw_row, dict):
            raise ValueError("parent truth tap row must be an object")
        raw_tap = raw_row.get("tap_vector")
        if (
            not isinstance(raw_tap, list)
            or len(raw_tap) != 2
            or any(not isinstance(value, int) or isinstance(value, bool) for value in raw_tap)
        ):
            raise ValueError("parent truth tap vector must have two entries")
        tap = tuple(raw_tap)
        objective = _finite_number(raw_row, "upper_bound")
        lower_bound = _finite_number(raw_row, "lower_bound")
        results += (
            MatpowerACOPFResult(
                status=str(raw_row.get("solver_status")),
                tap_vector=tap,
                objective=objective,
                lower_bound=lower_bound,
                relative_gap=max(0.0, objective - lower_bound)
                / max(abs(objective), 1.0),
                runtime_seconds=_finite_number(raw_row, "runtime_seconds"),
                pg_mw=(),
                qg_mvar=(),
                vm=(),
                va_deg=(),
                branch_from_mva=(),
                branch_to_mva=(),
                max_power_balance_residual_mva=_finite_number(
                    raw_row, "ac_balance_residual"
                ),
                max_limit_violation=_finite_number(
                    raw_row, "max_limit_violation"
                ),
                solver_status_code=-1,
            ),
        )
    expected_domain = frozenset(
        (first, second)
        for first in (-1, 0, 1)
        for second in (-1, 0, 1)
    )
    if frozenset(result.tap_vector for result in results) != expected_domain:
        raise ValueError("parent truth audit must cover the exact nine-vector tap domain")
    return results


def _surviving_taps(
    results: tuple[MatpowerACOPFResult, ...],
) -> tuple[tuple[int, ...], ...]:
    upper_bound = min(result.objective for result in results)
    cutoff = upper_bound + TAP_SEPARATION_TOLERANCE
    return tuple(
        result.tap_vector
        for result in results
        if result.objective == upper_bound or result.lower_bound <= cutoff
    )


def _certificate_record(certificate) -> dict[str, object]:
    return certificate.to_record()


def _render_report(payload: dict[str, object], audit) -> str:
    lines = (
        "# PGLib case30 Scheme-A B1 truth closure",
        "",
        f"Status: {payload['status']}",
        "",
        f"- status: `{payload['status']}`",
        f"- baseline commit: `{payload['baseline_commit']}`",
        f"- parent AC audit: `{payload['parent_ac_audit']}`",
        f"- placement reference: `{payload['placement_reference']}`",
        f"- tap cost: `{payload['tap_cost']}`",
        f"- Kocuk native-bound safety margin: "
        f"`{payload['native_bound_safety_margin']}`",
        "- certificate composition: AC feasible incumbents and full-domain "
        "bounds, strengthened only on surviving taps by Kocuk root cut-loop "
        "native Gurobi objective bounds",
        "- diagnostic note: dual gap and recovered-primal violation are "
        "reported but are not bound-acceptance conditions; certification uses "
        "native Gurobi ObjBound, PSD-valid SEP(S), and normalized box coverage",
        "",
        "## Kocuk Native-Bound Certificates",
        "",
        "| Tap | Status | Gurobi ObjBound | Safety margin | Certified LB | "
        "Dual gap | Violation | Min PSD eig | Nodes/solves | Cycle cuts | Time (s) |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    )
    certificate_rows = tuple(
        f"| {tuple(row['tap_vector'])} | {row['solver_status']} | "
        f"{row['raw_lower_bound']:.9f} | {row['safety_margin']:.3f} | "
        f"{row['certified_lower_bound']:.9f} | {row['dual_gap']:.3e} | "
        f"{row['max_constraint_violation']:.3e} | "
        f"{row['min_cycle_sdp_eigenvalue']:.3e} | {row['solve_count']} | "
        f"{row['cycle_sdp_cut_count']} | {row['runtime_seconds']:.3f} |"
        for row in payload["kocuk_bound_certificates"]
    )
    return "\n".join(lines + certificate_rows + ("",) + render_pglib_ac_truth_audit(audit))


def main() -> None:
    parent, parent_sha256 = _load_json(PARENT_PATH)
    _placement, placement_sha256 = _load_json(PLACEMENT_PATH)
    ac_results = _parent_ac_results(parent)
    survivors = _surviving_taps(ac_results)
    if survivors != ((1, -1), (1, 0), (1, 1)):
        raise ValueError(f"unexpected parent survivor set: {survivors}")

    named = build_named_publication_study(
        "case30",
        pst_count=2,
        tap_values=(-1, 0, 1),
        placement_reference_artifact=PLACEMENT_PATH,
    )
    certificates = ()
    for tap in survivors:
        start = time.perf_counter()
        if tap == (1, 0):
            spatial = solve_matpower_fixed_tap_spatial_bnb(
                named.study,
                tap,
                relative_gap_tolerance=0.0,
                angle_tolerance=0.0,
                max_nodes=7,
                use_kocuk_callback_policy=False,
                use_edge_minor_cuts=True,
                use_angle_envelopes=True,
                use_cycle_mccormick=False,
                use_cycle_discretized_mccormick=False,
                use_cycle_sdp=True,
                max_cut_rounds=5,
                ac_time_limit_seconds=1.0,
                solver_name="GUROBI",
            )
            certificate = build_kocuk_spatial_bound_certificate(
                spatial,
                runtime_seconds=time.perf_counter() - start,
                safety_margin=NATIVE_BOUND_SAFETY_MARGIN,
            )
        else:
            cut_loop = solve_matpower_kocuk_root_cut_loop(
                named.study,
                tap,
                build_matpower_root_bounds(named.study),
                max_cut_rounds=5,
                solver_name="GUROBI",
                use_cycle_mccormick=False,
                use_cycle_discretized_mccormick=False,
            )
            certificate = build_kocuk_root_native_bound_certificate(
                cut_loop,
                runtime_seconds=time.perf_counter() - start,
                safety_margin=NATIVE_BOUND_SAFETY_MARGIN,
            )
        certificates += (certificate,)

    refined_results = apply_pglib_tap_bound_certificates(
        ac_results,
        certificates,
    )
    audit = build_pglib_ac_truth_audit(
        refined_results,
        global_gap_tolerance=1e-3,
        physical_tolerance=1e-6,
        tap_separation_tolerance=TAP_SEPARATION_TOLERANCE,
    )
    if audit.status != "PASS" or audit.certified_truth_tap_vector != (1, -1):
        raise RuntimeError("Scheme-A case30 truth certificate did not close")

    baseline_commit = subprocess.check_output(
        ("git", "rev-parse", "HEAD"),
        text=True,
    ).strip()
    payload = {
        "status": audit.status,
        "claim_scope": "STRICT_B1_AC_KOCUK_TRUTH_CLOSURE",
        "certificate_acceptance_rule": (
            "native_gurobi_objbound_plus_psd_sep_s_plus_normalized_coverage"
        ),
        "certificate_diagnostics_not_used_as_bounds": [
            "dual_gap",
            "max_constraint_violation",
        ],
        "baseline_commit": baseline_commit,
        "case": named.study.network.name,
        "dataset_version": named.study.network.dataset_version,
        "source_sha256": named.study.network.source_sha256,
        "parent_ac_audit": str(PARENT_PATH),
        "parent_ac_audit_sha256": parent_sha256,
        "placement_reference": str(PLACEMENT_PATH),
        "placement_reference_sha256": placement_sha256,
        "pst_branch_indices": [device.branch_index for device in named.study.pst_devices],
        "tap_domains": [list(device.tap_values) for device in named.study.pst_devices],
        "tap_steps_deg": [device.step_deg for device in named.study.pst_devices],
        "tap_cost": 0.0,
        "parent_surviving_tap_vectors": [list(tap) for tap in survivors],
        "native_bound_safety_margin": NATIVE_BOUND_SAFETY_MARGIN,
        "kocuk_bound_certificates": [
            _certificate_record(certificate) for certificate in certificates
        ],
        "truth_tap_audit": audit.to_record(),
    }
    OUTPUT_JSON.write_text(
        json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    OUTPUT_MD.write_text(_render_report(payload, audit) + "\n", encoding="utf-8")
    print(OUTPUT_JSON)
    print(OUTPUT_MD)


if __name__ == "__main__":
    main()
