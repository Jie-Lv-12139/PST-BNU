from __future__ import annotations

from .readiness_registry_types import EvidenceSpec


CORE_SPECS: tuple[EvidenceSpec, ...] = (
    EvidenceSpec(
        "Toy recourse cut validity",
        "proved",
        True,
        "results/validation/toy_validation.md",
        "Cuts match exhaustive truth on a finite toy recourse model.",
    ),
    EvidenceSpec(
        "Master-tap/subproblem bridge",
        "proved",
        True,
        "results/validation/pst_bridge_validation.md",
        "Discrete tap master agrees with fixed-tap enumeration.",
    ),
    EvidenceSpec(
        "Two-bus near-AC tap optimization",
        "proved",
        True,
        "results/validation/ac_pf_tap_validation.md",
        "Fixed tap subproblem solves nonlinear AC equations.",
    ),
    EvidenceSpec(
        "54-node data provenance and parser",
        "proved",
        True,
        "results/validation/case54_inventory.md",
        "Copied local 54-node data are parsed without changing source folders.",
    ),
    EvidenceSpec(
        "54-node near-AC tap smoke",
        "partial",
        True,
        "results/validation/case54_ac_smoke.md",
        "Large-case AC residual closes, but this is smoke-scale validation.",
    ),
    EvidenceSpec(
        "54-node BIM/SOCP master tap sweep",
        "partial",
        True,
        "results/validation/bim_socp_tap_sweep.md",
        "Finite tap master calls solver-backed BIM/SOCP subproblems and matches the near-AC best tap.",
    ),
    EvidenceSpec(
        "54-node near-AC load stress sweep",
        "partial",
        True,
        "results/validation/case54_load_stress.md",
        "Tap optimization converges across load scales; external cases remain open.",
    ),
    EvidenceSpec(
        "PST siting/sizing capacity gate",
        "partial",
        True,
        "results/validation/pst_siting_validation.md",
        "Finite site/size/tap master filters branch PST MVA violations.",
    ),
    EvidenceSpec(
        "54-node BIM/SOCP siting-sizing bridge",
        "partial",
        True,
        "results/validation/bim_socp_siting_sizing.md",
        "Small-domain site/size/tap master calls solver-backed BIM/SOCP subproblems and matches near-AC selection.",
    ),
    EvidenceSpec(
        "BIM/SOCP siting-sizing load stress sweep",
        "partial",
        True,
        "results/validation/bim_socp_siting_sizing_stress.md",
        "Solver-backed site/size/tap bridge aligns with near-AC selection across load scales.",
    ),
    EvidenceSpec(
        "BIM/SOCP siting-sizing lower-bound audit",
        "partial",
        True,
        "results/validation/bim_socp_siting_sizing_lower_bound.md",
        "Small-domain site/size/tap BIM/SOCP voltage-square optima lower-bound near-AC lifted candidate objectives.",
    ),
    EvidenceSpec(
        "BIM/SOCP siting-sizing lower-bound load stress sweep",
        "partial",
        True,
        "results/validation/bim_socp_siting_sizing_lower_bound_stress.md",
        "Small-domain BIM/SOCP lower-bound relation survives 54-node load-scale stress scenarios.",
    ),
    EvidenceSpec(
        "BIM/SOCP lower-bound finite master loop",
        "partial",
        True,
        "results/validation/bim_socp_finite_master_loop.md",
        "Finite master loop ordered by BIM/SOCP lower bounds matches the near-AC surrogate optimum while exposing weak pruning.",
    ),
    EvidenceSpec(
        "PST siting/sizing load stress sweep",
        "partial",
        True,
        "results/validation/pst_siting_stress.md",
        "Joint site/size/tap optimization is rerun across load scales.",
    ),
    EvidenceSpec(
        "Full near-AC decomposition benchmark",
        "partial",
        True,
        "results/validation/decomposition_benchmark.md",
        "Finite master/subproblem trace matches exhaustive enumeration; still needs strong branch-and-cut cuts.",
    ),
    EvidenceSpec(
        "Decomposition load stress sweep",
        "partial",
        True,
        "results/validation/decomposition_stress.md",
        "Finite decomposition trace matches exhaustive enumeration across load scales.",
    ),
)
