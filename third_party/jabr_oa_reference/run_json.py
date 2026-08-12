#!/usr/bin/env python3
"""Run the independent Jabr MISOCP-NLP reproduction and emit strict JSON."""

from __future__ import annotations

import argparse
import importlib.metadata
import json
import math
import platform
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.config import MasterType, OAConfig  # noqa: E402
from src.io.matpower_parser import MatpowerParser  # noqa: E402
from src.model_builder import ModelBuilder  # noqa: E402
from src.nlp_solver.ipopt_adapter import IPOPTAdapter  # noqa: E402
from src.oa_solver import OASolver  # noqa: E402
from src.utils.diagnostics import summarize_switching  # noqa: E402


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--network", required=True)
    parser.add_argument("--supplement", required=True)
    parser.add_argument("--case-key", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--max-iter", type=int, default=20)
    parser.add_argument("--perspective-points", type=int, default=5)
    parser.add_argument("--gurobi-mipgap", type=float, default=1e-5)
    parser.add_argument("--gurobi-timelimit", type=float, default=600.0)
    parser.add_argument("--threads", type=int, default=1)
    parser.add_argument("--ipopt-tol", type=float, default=1e-8)
    parser.add_argument("--verbose", action="store_true")
    return parser.parse_args()


def _version(distribution: str) -> str:
    try:
        return importlib.metadata.version(distribution)
    except importlib.metadata.PackageNotFoundError:
        return "NOT_INSTALLED"


def _json_safe(value):
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, (tuple, list, np.ndarray)):
        return [_json_safe(item) for item in value]
    if isinstance(value, (np.floating, float)):
        numeric = float(value)
        return numeric if math.isfinite(numeric) else None
    if isinstance(value, (np.integer, int)):
        return int(value)
    if isinstance(value, (np.bool_, bool)):
        return bool(value)
    return value


def main() -> int:
    args = _parse_args()
    output = Path(args.output).resolve()
    if output.exists():
        raise FileExistsError(f"refusing to overwrite {output}")
    if args.max_iter <= 0:
        raise ValueError("max-iter must be positive")

    case = MatpowerParser().parse(
        args.network,
        supplement_path=args.supplement,
        case_key=args.case_key,
    )
    config = OAConfig(
        master_type=MasterType.MISOCP,
        max_iter=args.max_iter,
        penalty_multiplier=100.0,
        perspective_points=args.perspective_points,
        pmin_fraction=0.2,
        gurobi_mipgap=args.gurobi_mipgap,
        gurobi_timelimit=args.gurobi_timelimit,
        gurobi_threads=args.threads,
        ipopt_tol=args.ipopt_tol,
        verbose=args.verbose,
    )
    model = ModelBuilder(
        case,
        perspective_points=config.perspective_points,
    ).build()

    relaxation_started = time.perf_counter()
    relaxation = IPOPTAdapter(config).solve_relaxation(case, model)
    relaxation_wall = time.perf_counter() - relaxation_started

    oa_started = time.perf_counter()
    result = OASolver(config).solve(case, model)
    oa_wall = time.perf_counter() - oa_started
    switching = summarize_switching(case, model, result.best_y)

    # The model stores per-unit P/Q.  Reconstruct the fixed-NLP phasor state
    # for a separate implementation to audit; no state is passed to the OA
    # master itself.
    vm = model.vmap
    fixed_state = {
        "voltage_magnitude_pu": tuple(
            math.sqrt(max(0.0, math.sqrt(2.0) * float(result.best_x[vm.u_idx(i)])))
            for i in range(vm.N)
        ),
        "voltage_angle_deg": tuple(
            math.degrees(float(result.best_x[vm.theta_idx(i)]))
            for i in range(vm.N)
        ),
        "generator_active_power_mw": tuple(
            float(result.best_x[vm.Pg_idx(i)]) * case.base_mva
            for i in range(vm.G)
        ),
        "generator_reactive_power_mvar": tuple(
            float(result.best_x[vm.Qg_idx(i)]) * case.base_mva
            for i in range(vm.G)
        ),
    }
    relaxation_fractionality = max(
        (min(abs(float(value)), abs(1.0 - float(value))) for value in relaxation.y),
        default=0.0,
    )
    record = {
        "schema_version": "jabr_independent_oa_reproduction_v1",
        "method": "JABR_2025_MISOCP_NLP_OUTER_APPROXIMATION",
        "implementation_status": "INDEPENDENT_REPRODUCTION_NOT_AUTHOR_CODE",
        "global_optimality_status": "PARTIAL_HEURISTIC_OA_NO_GLOBAL_GUARANTEE",
        "network": str(Path(args.network).resolve()),
        "supplement": str(Path(args.supplement).resolve()),
        "case_key": args.case_key,
        "model_dimensions": {
            "buses": len(case.buses),
            "branches": len(case.branches),
            "generators": len(case.generators),
            "capacitor_banks": len(case.capacitors),
            "inductor_banks": len(case.inductors),
            "continuous_variables": model.vmap.num_x,
            "binary_variables": model.vmap.num_y,
            "qc_equalities": model.cidx.num_qc,
            "ac_equalities": model.cidx.num_ac,
        },
        "solver_configuration": {
            "master": "MISOCP",
            "max_iterations": config.max_iter,
            "penalty_multiplier": config.penalty_multiplier,
            "perspective_points": config.perspective_points,
            "pmin_fraction": config.pmin_fraction,
            "gurobi_mipgap": config.gurobi_mipgap,
            "gurobi_timelimit_seconds_per_master": config.gurobi_timelimit,
            "gurobi_threads": config.gurobi_threads,
            "ipopt_tolerance": config.ipopt_tol,
        },
        "continuous_nlp_relaxation_audit": {
            "status": relaxation.status,
            "objective": relaxation.obj_value,
            "maximum_binary_fractionality": relaxation_fractionality,
            "wall_seconds": relaxation_wall,
            "certificate_status": "NOT_A_GLOBAL_LOWER_BOUND_LOCAL_NLP",
        },
        "oa_result": {
            "status": result.status,
            "iterations": result.iterations,
            "fixed_nlp_objective": result.best_obj,
            "selected_configuration_master_objective": result.best_master_obj,
            "reported_oag_percent": result.oag,
            "penalty_value": result.penalty_value,
            "maximum_penalty_slack": result.max_penalty_slack,
            "switching": switching.to_dict(),
            "diagnostics": result.diagnostics,
            "history": result.history,
            "fixed_nlp_state": fixed_state,
            "runtime_seconds_excluding_relaxation_audit": oa_wall,
        },
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "numpy": _version("numpy"),
            "scipy": _version("scipy"),
            "cyipopt": _version("cyipopt"),
            "gurobipy": _version("gurobipy"),
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(_json_safe(record), indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "status": result.status,
        "iterations": result.iterations,
        "objective": _json_safe(result.best_obj),
        "switching": switching.to_dict(),
        "output": str(output),
    }, indent=2, sort_keys=True))
    return 0 if result.status in {"optimal", "feasible"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
