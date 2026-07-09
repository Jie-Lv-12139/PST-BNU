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
        "Parametric OBBT dual cut generation",
        "proved",
        True,
        "results/validation/parametric_obbt_validation.md",
        "Linear and SOC OBBT dual certificates generate global lower/upper Ry+Qx>=s cuts checked over all toy binary y, with fixed-y constants rejected by counterexample.",
    ),
    EvidenceSpec(
        "Luo-Mehrotra leaf CGLP aggregation",
        "proved",
        True,
        "results/validation/luo_mehrotra_decomposition.md",
        "Leaf-node affine recourse rows are projected by CGLP into scenario cuts and aggregated with worst-case probabilities.",
    ),
    EvidenceSpec(
        "Luo-Mehrotra node dual status audit",
        "proved",
        True,
        "results/validation/luo_mehrotra_decomposition.md",
        "Node cuts record primal feasibility, dual feasibility, zero duality gap, dual lower-bound value, and all-y cut validity.",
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
        "Small ring AC PST nonzero tap",
        "proved",
        True,
        "results/validation/ring_ac_pst_validation.md",
        "Three-bus ring AC power-flow enumeration selects a nonzero PST tap.",
    ),
    EvidenceSpec(
        "Ring PST Benders master-cut loop",
        "partial",
        True,
        "results/validation/ring_benders_decomposition.md",
        (
            "One-hot tap master and eta are connected to the solver-backed "
            "spatial BNB oracle with Kocuk Type-1 edge-minor EC rows, simple-"
            "cycle callback scheduling, all-simple-cycle SEP(M), optional "
            "SEP(M_C^D), SEP(S), combined SEP(M,S), OBBT hooks, and a dynamic "
            "AT envelope cut loop. The active ring validation requires the "
            "Benders-driving second-stage scenario oracles themselves to solve "
            "at least three spatial BNB nodes under "
            "KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY. The numerical "
            "Benders gap closes through selected-tap and master-selected "
            "tap-set BNU raw symbolic multiplier node rows projected by the "
            "Luo-Mehrotra scenario-node CGLP, with "
            "`strict_luo_decomposition_status: PASS`, "
            "`master_solver_backed_cut_status: PASS`, "
            "`fixed_leaf_symbolic_multiplier_closure_status: PASS`, "
            "`raw_multiplier_row_ledger_closure_status: PASS`, "
            "`scenario_raw_multiplier_row_ledger_status: PASS`, and "
            "`complement_floor_certificate_status: PASS`. However the "
            "integrated active closure is deliberately rejected: "
            "`pst_recourse_matrix_parametric_status: "
            "PST_RECOURSE_MATRIX_ROWS_EXPORTED_NOT_CGLP_INTEGRATED`, "
            "`integrated_benders_kocuk_luo_status: "
            "PST_RECOURSE_MATRIX_PARAMETRIC_FAIL`, and "
            "`active_ring_kocuk_luo_solver_backed_closure_status: "
            "INTEGRATED_KOCUK_LUO_GATE_FAIL` record that raw PST rows now "
            "export tap-domain `W(y)` coefficient snapshots, but selected-tap "
            "CGLP node cuts do not yet use those rows as valid global "
            "recourse-matrix parametric cuts. This remains PARTIAL rather than "
            "a non-enumerative active Kocuk-Luo closure. The trace still keeps "
            "direct rejection of fallback row modes/sources, a scenario-node "
            "CGLP multiplier-certificate residual, iteration/final-master "
            "cut-row slack/violation audits confirming `eta >= cut(y)`, and "
            "final-master one-hot/eta fields. raw_symbolic_coverage records "
            "fixed-leaf raw AC/SOCP solver-row export coverage before node-row "
            "assembly, and raw_symbolic_source/projected/replaced/unaccounted "
            "rows audit the row-level projection ledger before CGLP projection. "
            "Finite-support scenario cuts are aggregated through the "
            "Luo-Mehrotra worst-case probability LP, but non-enumerative active "
            "closure is not yet represented in a complete symbolic "
            "multiplier-row master-cut system."
        ),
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
        "BIM/SOCP finite master loop load stress sweep",
        "partial",
        True,
        "results/validation/bim_socp_finite_master_loop_stress.md",
        "Lower-bound finite master loop closes across 54-node load-scale scenarios while pruning remains weak.",
    ),
    EvidenceSpec(
        "BIM/SOCP finite master loop domain scaling",
        "partial",
        True,
        "results/validation/bim_socp_finite_master_loop_domain_scaling.md",
        "Lower-bound finite master loop closes for 54-node site limits 2, 3, and 6 while pruning remains weak.",
    ),
    EvidenceSpec(
        "BIM/SOCP loss-weighted finite master loop",
        "partial",
        True,
        "results/validation/bim_socp_loss_weighted_master_loop.md",
        "Scaled real-loss terms strengthen the BIM/SOCP lower bound enough to prune candidates on the 54-node finite domain.",
    ),
    EvidenceSpec(
        "BIM/SOCP loss-weighted load stress sweep",
        "partial",
        True,
        "results/validation/bim_socp_loss_weighted_load_stress.md",
        "Loss-weighted lower-bound pruning survives 54-node load stress under explicit numerical tolerance.",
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
