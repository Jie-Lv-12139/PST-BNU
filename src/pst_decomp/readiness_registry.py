from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class EvidenceSpec:
    requirement: str
    state: str
    blocking: bool
    evidence_path: str
    note: str


READINESS_SPECS: tuple[EvidenceSpec, ...] = (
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
    EvidenceSpec(
        "Kocuk SOCP branch-and-cut migration map",
        "partial",
        True,
        "results/validation/kocuk_migration_audit.md",
        "Upstream PST/SOCP/spatial-B&C components are mapped; solver-backed strong cuts are not ported.",
    ),
    EvidenceSpec(
        "BIM/SOCP lifted AC diagnostic",
        "partial",
        True,
        "results/validation/socp_diagnostics.md",
        "AC voltage states satisfy lifted edge-SOC checks; no SOCP lower-bound proof yet.",
    ),
    EvidenceSpec(
        "Kocuk spatial branching kernel",
        "partial",
        True,
        "results/validation/spatial_branching_probe.md",
        "Branch rule and immutable box split are ported; no SOCP node lower bounds yet.",
    ),
    EvidenceSpec(
        "Spatial tree leaf coverage certificate",
        "partial",
        True,
        "results/validation/spatial_tree_coverage.md",
        "Leaf boxes cover the constant parent box; no SOCP leaf relaxation proof yet.",
    ),
    EvidenceSpec(
        "Leaf AT/EC envelope input validity",
        "partial",
        True,
        "results/validation/leaf_envelope_validity.md",
        "Leaf bounds are safe for local AT/EC recomputation; cuts are not implemented yet.",
    ),
    EvidenceSpec(
        "Sampled AT envelope construction",
        "partial",
        True,
        "results/validation/at_envelope_sampling.md",
        "Local arctangent envelope planes pass sampled checks; no SOCP node dual cuts yet.",
    ),
    EvidenceSpec(
        "Dense AT envelope stress sweep",
        "partial",
        True,
        "results/validation/at_envelope_dense.md",
        "Arctangent envelope planes pass a denser grid on all case54 leaf boxes.",
    ),
    EvidenceSpec(
        "Analytic AT envelope candidate audit",
        "partial",
        True,
        "results/validation/at_envelope_analytic.md",
        "AT planes pass finite corner and stationary-point candidate checks.",
    ),
    EvidenceSpec(
        "Sampled Edge-SOC leaf diagnostics",
        "partial",
        True,
        "results/validation/edge_soc_sampling.md",
        "Leaf boxes are sampled for SOC violations; edge cuts are not implemented yet.",
    ),
    EvidenceSpec(
        "Edge-SOC separating cut sanity",
        "partial",
        True,
        "results/validation/edge_soc_cut_sanity.md",
        "A separating plane is validated on samples; it is not solver-integrated yet.",
    ),
    EvidenceSpec(
        "Sampled Edge-SOC cut loop closure",
        "partial",
        True,
        "results/validation/edge_soc_cut_loop.md",
        "A finite sampled separation loop closes; full solver integration remains open.",
    ),
    EvidenceSpec(
        "Analytic Edge-SOC box worst-point cuts",
        "partial",
        True,
        "results/validation/edge_soc_box_cuts.md",
        "Per-box analytic worst points are cut closed; node lower bounds remain open.",
    ),
    EvidenceSpec(
        "Edge-SOC cut-loop validity audit",
        "partial",
        True,
        "results/validation/edge_soc_cut_validity.md",
        "Generated cuts are source-separating and sampled-valid on rank-one AC points.",
    ),
    EvidenceSpec(
        "Edge-SOC leaf-box vertex coverage",
        "partial",
        True,
        "results/validation/edge_soc_vertex_coverage.md",
        "All finite leaf-edge box vertices are cut closed; solver lower bounds remain open.",
    ),
    EvidenceSpec(
        "Edge-SOC LP vertex gap audit",
        "partial",
        True,
        "results/validation/edge_soc_lp_audit.md",
        "LP-relaxation vertices still expose residual after current cuts.",
    ),
    EvidenceSpec(
        "Edge-SOC LP vertex strengthening loop",
        "partial",
        True,
        "results/validation/edge_soc_lp_strengthening.md",
        "Finite LP-vertex separation reduces but does not close the residual gap.",
    ),
    EvidenceSpec(
        "Edge-SOC LP batch strengthening loop",
        "partial",
        True,
        "results/validation/edge_soc_lp_batch.md",
        "Per-box LP-vertex separation lowers the finite residual gap further.",
    ),
    EvidenceSpec(
        "Edge-SOC LP node-bound audit",
        "partial",
        True,
        "results/validation/edge_soc_node_bound.md",
        "Batch cuts improve a finite LP lower-bound surrogate; no conic solver proof yet.",
    ),
    EvidenceSpec(
        "Edge-SOC conic support gap audit",
        "partial",
        True,
        "results/validation/edge_soc_conic_gap.md",
        "Strengthened LP bound nearly reaches an analytic local Edge-SOC support bound.",
    ),
    EvidenceSpec(
        "Edge-SOC conic support sweep",
        "partial",
        True,
        "results/validation/edge_soc_conic_sweep.md",
        "All case54 leaf-edge boxes close against local analytic support bounds.",
    ),
    EvidenceSpec(
        "Leaf relaxation evidence bundle",
        "partial",
        True,
        "results/validation/leaf_relaxation_bundle.md",
        "Coverage, analytic AT, and Edge-SOC local gates pass together.",
    ),
    EvidenceSpec(
        "Baseline, scalability, and ablation benchmark",
        "partial",
        True,
        "results/validation/case54_benchmarks.md",
        "Has no-PST, fixed-site, ablation, and site-limit scaling rows; needs broader cases and repeat timing.",
    ),
    EvidenceSpec(
        "Repeated case54 benchmark timing",
        "partial",
        True,
        "results/validation/case54_repeat_timing.md",
        "Repeated runs show objective stability; broader external cases remain open.",
    ),
    EvidenceSpec(
        "Manuscript claim/reference integrity gate",
        "partial",
        True,
        "results/validation/claim_integrity_audit.md",
        "Pre-manuscript claim registry binds internal claims to PASS reports; final draft still needs reference audit.",
    ),
)
