from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Sequence

import gurobipy as gp
from gurobipy import GRB

if __package__:
    from experiments.case5_13tap_ac_support import build_case5_13tap_study
else:
    from case5_13tap_ac_support import build_case5_13tap_study


PLACEMENT = (5, 2, 0, 1)
TAP_VALUES = tuple(range(-6, 7))
CYCLE_MATRIX = (
    (0, 0, 1, -1),
    (1, -1, 0, 1),
)


@dataclass(frozen=True)
class CanonicalSignature:
    signature: tuple[int, int]
    tap_vector: tuple[int, int, int, int]
    minimum_linf: int
    minimum_l1: int


def cycle_signature(tap_vector: Sequence[int]) -> tuple[int, int]:
    taps = tuple(int(value) for value in tap_vector)
    if len(taps) != 4:
        raise ValueError("case5 cycle signature requires four taps")
    return tuple(
        sum(coefficient * tap for coefficient, tap in zip(row, taps))
        for row in CYCLE_MATRIX
    )


def canonical_cycle_signatures() -> tuple[CanonicalSignature, ...]:
    rows = []
    for signature_1 in range(-12, 13):
        for signature_2 in range(-18, 19):
            best = None
            for tap_4 in TAP_VALUES:
                tap_3 = signature_1 + tap_4
                if tap_3 not in TAP_VALUES:
                    continue
                for tap_2 in TAP_VALUES:
                    tap_1 = signature_2 - tap_4 + tap_2
                    if tap_1 not in TAP_VALUES:
                        continue
                    taps = (tap_1, tap_2, tap_3, tap_4)
                    rank = (
                        max(abs(value) for value in taps),
                        sum(abs(value) for value in taps),
                        taps,
                    )
                    if best is None or rank < best[0]:
                        best = (rank, taps)
            if best is None:
                continue
            rank, taps = best
            rows.append(
                CanonicalSignature(
                    signature=(signature_1, signature_2),
                    tap_vector=taps,
                    minimum_linf=rank[0],
                    minimum_l1=rank[1],
                )
            )
    return tuple(rows)


def load_profile(
    *,
    total_scale: float,
    bus_4_share: float,
    bus_2_fraction_of_remainder: float,
) -> dict:
    scale = float(total_scale)
    share_4 = float(bus_4_share)
    fraction_2 = float(bus_2_fraction_of_remainder)
    if not 0.0 < scale:
        raise ValueError("total load scale must be positive")
    if not 0.0 < share_4 < 1.0:
        raise ValueError("bus-4 share must lie in (0,1)")
    if not 0.0 < fraction_2 < 1.0:
        raise ValueError("bus-2 remainder fraction must lie in (0,1)")
    remainder = 1.0 - share_4
    shares = {
        2: remainder * fraction_2,
        3: remainder * (1.0 - fraction_2),
        4: share_4,
    }
    total_mw = 1000.0 * scale
    return {
        "profile_id": (
            f"s{scale:.2f}-b4{share_4:.2f}-b2r{fraction_2:.2f}"
        ),
        "total_scale": scale,
        "total_load_mw": total_mw,
        "load_shares": {str(bus_id): share for bus_id, share in shares.items()},
        "load_mw": {
            str(bus_id): total_mw * share for bus_id, share in shares.items()
        },
    }


class Case5PersistentDCOPF:
    def __init__(self) -> None:
        self.study = build_case5_13tap_study(PLACEMENT)
        self.network = self.study.network
        self.model = gp.Model("case5_cycle_signature_dc")
        self.model.Params.OutputFlag = 0
        self.model.Params.Threads = 1
        self.model.Params.Method = 1
        self.model.Params.LPWarmStart = 2
        self.model.Params.DualReductions = 0

        self.bus_positions = {
            bus.bus_id: index for index, bus in enumerate(self.network.buses)
        }
        self.theta = tuple(
            self.model.addVar(
                lb=-GRB.INFINITY,
                ub=GRB.INFINITY,
                name=f"theta_{bus.bus_id}",
            )
            for bus in self.network.buses
        )
        self.pg = tuple(
            self.model.addVar(
                lb=generator.pmin_mw,
                ub=generator.pmax_mw,
                name=f"pg_{index}",
            )
            for index, generator in enumerate(self.network.generators)
        )
        self.flow = tuple(
            self.model.addVar(
                lb=-branch.rate_a_mva,
                ub=branch.rate_a_mva,
                name=f"flow_{index}",
            )
            for index, branch in enumerate(self.network.branches)
        )
        reference = self.bus_positions[self.network.reference_bus_id]
        self.model.addConstr(self.theta[reference] == 0.0, name="reference")

        self.flow_rows = []
        self.angle_upper_rows = []
        self.angle_lower_rows = []
        for branch_index, branch in enumerate(self.network.branches):
            from_index = self.bus_positions[branch.from_bus]
            to_index = self.bus_positions[branch.to_bus]
            coefficient = (
                self.network.base_mva
                / (branch.x_pu * branch.effective_ratio)
            )
            self.flow_rows.append(
                self.model.addConstr(
                    self.flow[branch_index]
                    - coefficient * self.theta[from_index]
                    + coefficient * self.theta[to_index]
                    == 0.0,
                    name=f"flow_definition_{branch_index}",
                )
            )
            self.angle_upper_rows.append(
                self.model.addConstr(
                    self.theta[from_index] - self.theta[to_index]
                    <= math.radians(branch.angle_max_deg),
                    name=f"angle_upper_{branch_index}",
                )
            )
            self.angle_lower_rows.append(
                self.model.addConstr(
                    self.theta[from_index] - self.theta[to_index]
                    >= math.radians(branch.angle_min_deg),
                    name=f"angle_lower_{branch_index}",
                )
            )

        self.balance_rows = []
        for bus in self.network.buses:
            generation = gp.quicksum(
                self.pg[index]
                for index, generator in enumerate(self.network.generators)
                if generator.status > 0 and generator.bus_id == bus.bus_id
            )
            net_export = gp.quicksum(
                self.flow[index]
                for index, branch in enumerate(self.network.branches)
                if branch.status > 0 and branch.from_bus == bus.bus_id
            ) - gp.quicksum(
                self.flow[index]
                for index, branch in enumerate(self.network.branches)
                if branch.status > 0 and branch.to_bus == bus.bus_id
            )
            self.balance_rows.append(
                self.model.addConstr(
                    generation - net_export == bus.pd_mw,
                    name=f"balance_{bus.bus_id}",
                )
            )

        objective = gp.QuadExpr()
        for variable, cost in zip(self.pg, self.network.generator_costs):
            if cost.model != 2 or len(cost.coefficients) != 3:
                raise ValueError("case5 DC screen requires quadratic polynomial costs")
            quadratic, linear, constant = cost.coefficients
            objective += quadratic * variable * variable
            objective += linear * variable + constant
        self.model.setObjective(objective, GRB.MINIMIZE)
        self.model.update()

    def set_profile(self, profile: dict) -> None:
        loads = {
            int(bus_id): float(value)
            for bus_id, value in profile["load_mw"].items()
        }
        for bus, row in zip(self.network.buses, self.balance_rows):
            row.RHS = loads.get(bus.bus_id, 0.0)
        self.model.update()

    def solve(self, signature: CanonicalSignature) -> dict:
        tap_vector = signature.tap_vector
        for branch_index, branch in enumerate(self.network.branches):
            shift = math.radians(
                self.study.branch_shift_deg(branch_index, tap_vector)
            )
            coefficient = (
                self.network.base_mva
                / (branch.x_pu * branch.effective_ratio)
            )
            self.flow_rows[branch_index].RHS = -coefficient * shift
            self.angle_upper_rows[branch_index].RHS = (
                math.radians(branch.angle_max_deg) + shift
            )
            self.angle_lower_rows[branch_index].RHS = (
                math.radians(branch.angle_min_deg) + shift
            )
        self.model.update()
        self.model.optimize()
        if self.model.Status != GRB.OPTIMAL:
            return {
                "signature": list(signature.signature),
                "canonical_tap_vector": list(signature.tap_vector),
                "canonical_minimum_linf": signature.minimum_linf,
                "canonical_minimum_l1": signature.minimum_l1,
                "status": int(self.model.Status),
                "objective": None,
                "maximum_loading_ratio": None,
            }
        maximum_loading = max(
            abs(variable.X) / branch.rate_a_mva
            for variable, branch in zip(self.flow, self.network.branches)
            if branch.status > 0 and branch.rate_a_mva > 0.0
        )
        return {
            "signature": list(signature.signature),
            "canonical_tap_vector": list(signature.tap_vector),
            "canonical_minimum_linf": signature.minimum_linf,
            "canonical_minimum_l1": signature.minimum_l1,
            "status": int(self.model.Status),
            "objective": float(self.model.ObjVal),
            "maximum_loading_ratio": float(maximum_loading),
        }


_WORKER_SOLVER = None
_WORKER_SIGNATURES = None


def solve_profile_task(task) -> dict:
    global _WORKER_SOLVER, _WORKER_SIGNATURES
    profile, gate = task
    if _WORKER_SOLVER is None:
        _WORKER_SOLVER = Case5PersistentDCOPF()
        _WORKER_SIGNATURES = canonical_cycle_signatures()
    _WORKER_SOLVER.set_profile(profile)
    records = [
        _WORKER_SOLVER.solve(signature) for signature in _WORKER_SIGNATURES
    ]
    feasible = [row for row in records if row["objective"] is not None]
    near = [row for row in feasible if row["canonical_minimum_linf"] < 4]
    far = [row for row in feasible if row["canonical_minimum_linf"] >= 4]
    rank = lambda row: (
        float(row["objective"]),
        row["canonical_minimum_linf"],
        tuple(row["signature"]),
    )
    zero = next(
        row for row in records if tuple(row["signature"]) == (0, 0)
    )
    best_overall = min(feasible, key=rank, default=None)
    best_near = min(near, key=rank, default=None)
    best_far = min(far, key=rank, default=None)
    zero_improvement = (
        (zero["objective"] - best_far["objective"]) / zero["objective"]
        if zero["objective"] is not None and best_far is not None
        else None
    )
    far_advantage = (
        (best_near["objective"] - best_far["objective"])
        / best_near["objective"]
        if best_near is not None and best_far is not None
        else None
    )
    passed = (
        zero_improvement is not None
        and zero_improvement >= float(gate["minimum_zero_improvement"])
        and far_advantage is not None
        and far_advantage >= float(gate["minimum_far_over_near_advantage"])
        and best_far["maximum_loading_ratio"]
        >= float(gate["minimum_loading_ratio"])
    )
    return {
        **profile,
        "signature_count": len(records),
        "feasible_signature_count": len(feasible),
        "zero": zero,
        "best_overall": best_overall,
        "best_near": best_near,
        "best_far": best_far,
        "zero_to_best_far_improvement": zero_improvement,
        "best_far_over_best_near_advantage": far_advantage,
        "top_near": sorted(near, key=rank)[:5],
        "top_far": sorted(far, key=rank)[:5],
        "dc_gate_pass": passed,
    }
