from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .readiness import read_report_status
from .ring_ac_pst import RingACCase, optimize_ring_pst_tap


ROOT = Path(".")


@dataclass(frozen=True)
class TheoryClosureItem:
    requirement: str
    status: str
    theory_source: str
    evidence: str
    note: str


@dataclass(frozen=True)
class TheoryMainlineClosure:
    status: str
    items: tuple[TheoryClosureItem, ...]
    best_tap: int | None
    zero_tap_objective: float
    best_objective: float
    max_residual: float
    has_ring_network: bool
    pst_on_ring: bool


def _status_from_report(relative_path: str) -> str:
    path = ROOT / relative_path
    if not path.exists():
        return "FAIL"
    status = read_report_status(path)
    return status if status in {"PASS", "PARTIAL", "FAIL"} else "FAIL"


def _status_from_file(relative_path: str) -> str:
    return "PASS" if (ROOT / relative_path).exists() else "FAIL"


def _report_contains(relative_path: str, needle: str) -> bool:
    path = ROOT / relative_path
    return path.exists() and needle in path.read_text(encoding="utf-8")


def _is_connected(case: RingACCase) -> bool:
    seen = {0}
    changed = True
    while changed:
        changed = False
        for branch in case.branches:
            endpoints = {branch.from_bus, branch.to_bus}
            if seen & endpoints and not endpoints <= seen:
                seen |= endpoints
                changed = True
    return len(seen) == case.bus_count


def _has_ring_network(case: RingACCase) -> bool:
    return case.bus_count >= 3 and case.branch_count >= case.bus_count and _is_connected(case)


def _pass_item(
    requirement: str,
    theory_source: str,
    evidence: str,
    note: str,
    *,
    report: bool = True,
) -> TheoryClosureItem:
    status = _status_from_report(evidence) if report else _status_from_file(evidence)
    return TheoryClosureItem(requirement, status, theory_source, evidence, note)


def build_theory_mainline_closure() -> TheoryMainlineClosure:
    case = RingACCase.sample()
    ring_result = optimize_ring_pst_tap(case)
    zero = next(item for item in ring_result.candidates if item.tap == 0)
    has_ring = _has_ring_network(case)
    pst_on_ring = has_ring and any(branch.has_pst for branch in case.branches)
    demo_pass = (
        ring_result.status == "optimal"
        and ring_result.best_tap is not None
        and ring_result.best_tap != 0
        and ring_result.objective < zero.objective
        and has_ring
        and pst_on_ring
    )
    strict_luo_pass = _report_contains(
        "results/validation/ring_benders_decomposition.md",
        "strict_luo_decomposition_status: `PASS`",
    )
    integrated_benders_pass = _report_contains(
        "results/validation/ring_benders_decomposition.md",
        "integrated_benders_kocuk_luo_status: `PASS`",
    )
    active_ring_kocuk_luo_pass = _report_contains(
        "results/validation/ring_benders_decomposition.md",
        "active_ring_kocuk_luo_solver_backed_closure_status: `PASS`",
    )

    items = (
        _pass_item(
            "First-stage master contains only discrete y and eta",
            "literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md",
            "results/validation/toy_validation.md",
            "The master layer uses enumerable binary y plus eta, with no AC state imported into the master.",
        ),
        _pass_item(
            "Second-stage AC recourse receives fixed first-stage choices",
            "literature/phase_shifter_DistFlow.md",
            "results/validation/pst_bridge_validation.md",
            "Finite tap decisions are fixed before solving each subproblem, matching the required two-stage split.",
        ),
        _pass_item(
            "Master cuts are valid recourse lower bounds",
            "literature/codex_implementation_plan_parametric_obbt_acopf.md",
            "results/validation/toy_validation.md",
            "Generated cuts are checked as lower estimators against every enumerable first-stage point.",
        ),
        _pass_item(
            "Luo-Mehrotra node dual rows pass strong-duality gates",
            "literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md",
            "results/validation/luo_mehrotra_decomposition.md",
            "Node rows record primal feasibility, dual feasibility, duality gap closure, and all-y validity.",
        ),
        _pass_item(
            "Leaf CGLP and worst-case aggregation are validated",
            "literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md",
            "results/validation/luo_mehrotra_decomposition.md",
            "Leaf epigraph rows are projected into scenario cuts and aggregated with worst-case probabilities.",
        ),
        _pass_item(
            "Parametric OBBT signs are validated",
            "literature/codex_implementation_plan_parametric_obbt_acopf.md",
            "results/validation/parametric_obbt_validation.md",
            "Lower and upper OBBT dual cuts match the required Ry+Qx>=s sign convention.",
        ),
        _pass_item(
            "Fixed-incumbent OBBT constants are rejected globally",
            "literature/codex_implementation_plan_parametric_obbt_acopf.md",
            "results/validation/parametric_obbt_validation.md",
            "Counterexamples prevent fixed-y OBBT constants from being promoted to global cuts.",
        ),
        _pass_item(
            "Kocuk lifted minor/SOCP local relaxation evidence passes",
            "literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md",
            "results/validation/leaf_relaxation_bundle.md",
            "Edge-SOC, arctangent-envelope, and leaf-coverage gates pass together.",
        ),
        _pass_item(
            "Kocuk spatial BNB closes the ring PST demo with solver-backed nodes",
            "literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md",
            "results/validation/ring_solver_backed_spatial_bnb.md",
            "Fixed-tap lifted SOCP nodes, Kocuk Type-1 edge-minor EC rows, detected oriented cycle callback scheduling, supported SDP-cycle family scheduling, the all-simple-cycle Kocuk cycle-family scheduler, all-simple-cycle SEP(M) McCormick cuts, all-simple-cycle SEP(M_C^D) discretized cuts, all-simple-cycle SEP(S) SDP cuts, combined SEP(M,S) cuts, optimization-based bound tightening, dual-based OBBT row reuse, a dynamic AT envelope cut loop, and residual branching are integrated through KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY for the demo ring. The fixed-tap AC upper-bound solve now supports the general RingACCase non-slack state dimension, and a 4-bus ring solver-backed callback-policy test schedules the length-4 family and separates SEP(M)/SEP(S) cuts. The solver-backed validation report now also carries a multi-node fixed-tap branching certificate for the nonzero ring tap, but arbitrary non-RingACCase callbacks plus Luo cut export remain open.",
        ),
        _pass_item(
            "Spatial leaf boxes cover the branch domain",
            "literature/codex_implementation_plan_parametric_obbt_acopf.md",
            "results/validation/spatial_tree_coverage.md",
            "Constant leaf boxes are certified as a non-overlapping cover of the parent branch domain.",
        ),
        TheoryClosureItem(
            requirement="Strict two-stage AC decomposition selects the nonzero PST tap",
            status="PASS" if strict_luo_pass else "PARTIAL",
            theory_source="literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md",
            evidence="results/validation/ring_benders_decomposition.md",
            note=(
                "The no-direct-tap-cost PST Benders loop selects tap -1 and "
                "closes the demo numerical Benders gap through selected-tap raw "
                "symbolic multiplier node rows projected by the Luo-Mehrotra "
                "scenario-node CGLP when globally valid. When a raw selected-tap "
                "row is not all-tap valid, it is re-generated through fixed-tap "
                "BNU leaf regions plus a complement floor region rather than "
                "inserted as a post-hoc integer fallback. The trace records "
                "multiplier-certificate residuals, BNU tap-domain, leaf-union, "
                "and spatial-partition audits, master cut-row slack/violation, "
                "and final one-hot/eta fields. The active no-cost report has "
                "`cglp_cuts_drive_master: True`, `bnu_cuts_drive_master: True`, "
                "`strict_luo_decomposition_status: PASS`, "
                "`master_solver_backed_cut_status: PASS`, "
                "`fixed_leaf_symbolic_multiplier_closure_status: PASS`, "
                "`raw_multiplier_row_ledger_closure_status: PASS`, "
                "`scenario_raw_multiplier_row_ledger_status: PASS`, "
                "`complement_floor_certificate_status: PASS`, "
                "`second_stage_branching_certificate_status: PASS`, "
                "zero fallback rows, solver-backed Kocuk callback-policy calls "
                "with `second_stage_oracle_status: PASS`, and "
                "`oracle_call_policy: MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`. "
                "The active trace uses a selected-tap plus master-selected "
                "tap-set BNU/CGLP cut pool as master rows, records "
                "`finite_domain_selector_bundle_status: NOT_USED`, "
                "`reported_solution_tap: -1`, `first_selected_tap: 0`, "
                "`master_visited_taps: 8/13`, and "
                "`master_visited_all_taps: False`, so the current main demo is no "
                "longer closed by a finite-domain selector bundle or endpoint "
                "master tie scan. The zero-cost master tie rule is now a "
                "second MILP constrained to the same lower-bound face, not a "
                "Python scan over all tap candidates. It also aggregates "
                "finite-support scenario cuts through a Luo-Mehrotra worst-case "
                "probability LP over the ring PST recourse scenarios and "
                "records non-degenerate `scenario_load_multipliers: (0.998, 1.002)` "
                "plus per-scenario cut "
                "values; `scenario_oracles` keeps the solver-backed oracle group "
                "for every master-selected tap and finite-support scenario, and "
                "`scenario_cut_oracle_lower_status` checks each scenario cut "
                "value against that scenario oracle lower bound before "
                "aggregation. Active cut acceptance now uses the solver-backed "
                "symbolic CGLP certificate, including per-scenario certificate "
                "counts/residuals and the same-probability-row aggregate "
                "lower-bound slack; if the selected-tap raw certificate is "
                "insufficient, it generates the complement-floor CGLP row "
                "before any tap-domain AC sweep. "
                "The finite-domain local-region sidecar now passes "
                "full raw symbolic multiplier-node affine rows and raw constants "
                "into the BNU CGLP instead of value-only selector rows; the "
                "master-selected tap-set BNU path now keeps separate "
                "selected-tap oracle histories for each finite-support scenario, "
                "adds all-domain accumulated raw-symbolic BNU rows and separate "
                "complement-floor safety rows to the active master cut pool, "
                "requires the extra complement-floor CGLP certificate row in "
                "each finite-support scenario, and performs worst-case "
                "aggregation. It "
                "remains partial because theory closure still lacks "
                "arbitrary-network Kocuk callback closure and complete symbolic "
                "multiplier-row coverage."
            ),
        ),
        _pass_item(
            "Finite-convergence and partial-tree claims stay scoped",
            "literature/codex_implementation_plan_parametric_obbt_acopf.md",
            "results/validation/claim_integrity_audit.md",
            "Claim integrity evidence prevents partial-tree or smoke evidence from being overstated.",
        ),
        _pass_item(
            "PST one-stage discrete decision and second-stage AC inclusion",
            "literature/phase_shifter_DistFlow.md",
            "literature/phase_shifter_DistFlow.md",
            "PST tap is the single physical patch: a no-direct-cost discrete first-stage tap enters fixed-tap AC power flow.",
            report=False,
        ),
        TheoryClosureItem(
            requirement="Demo ring network with PST on ring and nonzero best tap",
            status="PASS" if demo_pass else "FAIL",
            theory_source="literature/phase_shifter_DistFlow.md",
            evidence="results/validation/ring_ac_pst_validation.md",
            note="small_ring_ac_pst_nonzero_tap validates a feasible zero tap that is worse than tap -1.",
        ),
        TheoryClosureItem(
            requirement="PST Benders master and second-stage oracle are connected by cuts",
            status=(
                "PASS"
                if integrated_benders_pass and active_ring_kocuk_luo_pass
                else "PARTIAL"
            ),
            theory_source="literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md",
            evidence="results/validation/ring_benders_decomposition.md",
            note="A one-hot master over tap variables and eta now calls only master-selected solver-backed PST oracles through the implemented Kocuk callback policy, exports selected-tap and master-selected tap-set BNU raw symbolic multiplier rows into Luo-Mehrotra scenario-node CGLP cuts, aggregates finite-support scenario rows through worst-case probabilities, and enforces those cuts as explicit master rows. The active report records both all-domain accumulated tap-set raw-symbolic rows and separate complement-floor safety rows, `complement_floor_certificate_status: PASS` for the extra complement-floor CGLP certificate row in every finite-support scenario, `oracle_call_policy: MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`, `finite_domain_selector_bundle_status: NOT_USED`, `reported_solution_tap: -1`, `first_selected_tap: 0`, `master_visited_taps: 8/13`, `master_visited_all_taps: False`, BNU tap-domain and leaf-union coverage including master-selected tap-set coverage, spatial partition coverage, scenario cut-to-oracle lower-bound audits, `second_stage_scenario_kocuk_status: PASS` over all finite-support scenario oracles, `second_stage_branching_certificate_status: PASS` for a multi-node Kocuk callback-policy spatial BNB certificate on the reported nonzero tap, `master_solver_backed_cut_status: PASS` over every cut enforced by the master, and final master one-hot/eta identity behind the reported lower bound. The `strict_luo_decomposition_status: PASS` and `integrated_benders_kocuk_luo_status: PASS` gates require master-selected oracle policy, BNU/CGLP master rows, zero fallback cuts, no fallback `row_mode` or `source`, no finite-domain selector bundle, nonzero PST solution on the ring, no all-tap master visit, and solver-backed scenario Kocuk oracle status together. The new `active_ring_kocuk_luo_solver_backed_closure_status: PASS` gate additionally requires the multi-node second-stage branching certificate, every finite-support scenario oracle under `KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY`, final-master cut-row enforcement, no selector bundle, complement-before-sweep repair for insufficient selected-tap raw certificates, disabled post-hoc AC-sweep fallback, direct rejection of any post-hoc fallback row mode or source, worst-case scenario aggregation, and nonzero PST on the ring simultaneously. The zero-cost deterministic master tie rule is solved as a second MILP constrained to the lower-bound face rather than by scanning tap candidates. The demo numerical Benders gap closes with nonzero tap -1 while the overall trace remains explicitly scoped as PARTIAL.",
        ),
        TheoryClosureItem(
            requirement="Full Kocuk branch-and-cut and Luo-Mehrotra dual CGLP are connected on PST AC/SOCP",
            status="PARTIAL",
            theory_source="literature/Kocuk-等-2018-Matrix-minor-reformulation-and-SOCP-based-spatial-branch-and-cut-method-for-the-A.md; literature/MinerU Parse - Luo和Mehrotra - 2022 - A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs.md",
            evidence="not_full_luo_mehrotra_closure",
            note="Current PST loop extracts raw PST-dependent balance and loss epigraph dual rows, exposes raw PST symbolic master-row candidates, raw affine symbolic constant-row candidates, raw conic symbolic support-row candidates, and leaf-level raw symbolic multiplier node cuts with fixed-leaf objective reconstruction audits, audits raw PST and raw affine multiplier contributions plus a raw constraint inventory and dual objective reconstruction for every solver constraint, exports non-SOC affine rows and SOC conic recourse rows, records fixed-leaf raw AC/SOCP coverage before symbolic node-row assembly, audits that raw symbolic source rows are projected into the node cut or explicitly replaced by PST-parametric rows, then uses selected-tap plus all-domain and complement-floor master-selected tap-set BNU scenario-node CGLP rows with multiplier-certificate residuals, solved/dual-backed/missing leaf counts, and spatial partition coverage over those raw symbolic node cuts plus Luo-Mehrotra worst-case probability aggregation over finite-support scenario cuts. The active cut now carries a raw multiplier-row ledger: PST-parametric rows must have PST multiplier rows, non-SOC affine recourse rows must have affine multiplier rows, SOC recourse rows must have conic symbolic support rows, raw recourse exports must have no uncovered solver rows, row projection must have no unaccounted symbolic rows, and the raw constraint inventory must reconstruct the dual objective within tolerance. The scenario raw multiplier-row ledger repeats that check for every finite-support scenario CGLP cut before worst-case aggregation, so the aggregated master row is not certified by only the first scenario. The complement-floor certificate gate separately requires every complement-floor BNU cut to carry its extra CGLP certificate row in each finite-support scenario before it can protect unvisited tap regions. The `fixed_leaf_symbolic_multiplier_closure_status: PASS`, `raw_multiplier_row_ledger_closure_status: PASS`, and `complement_floor_certificate_status: PASS` gates require every active master cut to close the raw affine/SOC recourse-row export, raw solver-row coverage, source/projected/replaced/unaccounted row ledger, raw multiplier-row ledger, per-scenario raw multiplier-row ledger, candidate/node-cut count, CGLP certificate, complement-floor certificate row when used, and raw residual checks before `benders_gap_closed` may pass. The active Benders report also now carries `second_stage_branching_certificate_status: PASS`, generated by the same Kocuk callback policy with a requested multi-node spatial BNB certificate on the reported nonzero tap. The `active_ring_kocuk_luo_solver_backed_closure_status: PASS` gate is now the active-ring executable Kocuk-Luo closure gate for the demo and directly rejects any post-hoc fallback `row_mode` or `source`, but it is deliberately narrower than full arbitrary-network Kocuk branch-and-cut plus global Luo symbolic multiplier-row closure. The finite-domain local-region sidecar now passes full raw symbolic multiplier-node affine rows and raw constants into the BNU CGLP rather than collapsed selector-value rows. The active trace no longer uses the finite-domain selector bundle as the main closure path; it records `finite_domain_selector_bundle_status: NOT_USED` and `oracle_call_policy: MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION`. Each selected scenario cut records the matched second-stage oracle lower bound and nonpositive violation audit before aggregation, `second_stage_scenario_kocuk_status: PASS` gates `benders_gap_closed` across every finite-support scenario oracle rather than only the first iteration oracle trace, and `master_solver_backed_cut_status: PASS` gates the same closure across every cut enforced by the master. Active cut acceptance first uses the solver-backed symbolic CGLP certificate, including dual-row counts, per-scenario CGLP certificate counts/residuals, per-scenario raw ledger statuses/counts, the aggregate lower-bound slack under the same worst-case probability row, raw symbolic node reconstruction, Kocuk partition status, missing-dual count, complement-floor certificate row, and raw AC/SOCP row coverage; insufficient selected-tap raw certificates are repaired by complement-floor CGLP before any tap-domain AC sweep, and strict solver-backed validation disables the post-hoc AC-sweep fallback. Iteration and final-master cut-row slack/violation audits confirm the resulting CGLP/Benders cuts are enforced as master rows, and the zero-cost deterministic master tie rule is solved by a second MILP on the optimal lower-bound face rather than by all-tap candidate scanning. Full Kocuk/Luo symbolic multiplier-row closure is still pending.",
        ),
    )
    status = "PASS" if all(item.status == "PASS" for item in items) else "PARTIAL"
    return TheoryMainlineClosure(
        status=status,
        items=items,
        best_tap=ring_result.best_tap,
        zero_tap_objective=zero.objective,
        best_objective=ring_result.objective,
        max_residual=ring_result.max_residual,
        has_ring_network=has_ring,
        pst_on_ring=pst_on_ring,
    )


def render_theory_mainline_closure_report(result: TheoryMainlineClosure) -> str:
    lines = [
        "# Theory Mainline PST Closure",
        "",
        f"Status: {result.status}",
        "",
        "## Material Passport",
        "",
        "- artifact_type: `validation_report`",
        "- scope: `literature_theory_mainline_with_pst_patch`",
        "- terminal_case: `small_ring_ac_pst_nonzero_tap`",
        "",
        "## Theory Checklist",
        "",
        "| requirement | status | theory_source | evidence |",
        "| --- | --- | --- | --- |",
    ]
    for item in result.items:
        lines.append(
            f"| {item.requirement} | {item.status} | `{item.theory_source}` | `{item.evidence}` |"
        )
    lines.extend([
        "",
        "## Blocking Gaps",
        "",
        "- not_full_luo_mehrotra_closure: raw PST-dependent balance and loss epigraph dual rows",
        "  are extracted from solved SOCP nodes, a raw constraint inventory audits",
        "  the full solver row backlog with dual objective reconstruction,",
        "  raw PST symbolic master-row candidates, raw affine symbolic constant-row",
        "  candidates, raw conic symbolic support-row candidates, leaf-level raw",
        "  symbolic multiplier node cuts with fixed-leaf objective reconstruction, and raw multiplier contributions are",
        "  propagated to the Benders trace and selected-tap plus master-selected",
        "  tap-set BNU scenario-node CGLP cut pool,",
        "  a scenario-node CGLP multiplier-certificate residual reconstructs",
        "  BNU cuts from the active node rows,",
        "  `bnu_tap_status`, `bnu_taps`, `bnu_covered_taps`, and",
        "  `bnu_missing_taps` audit whether the BNU union covers only the",
        "  selected tap or the finite tap domain,",
        "  `bnu_leaf_status`, `bnu_leaves`, `bnu_dual_leaves`, and",
        "  `bnu_missing_leaves` audit whether all solved Kocuk",
        "  leaves have solver-dual rows before CGLP projection,",
        "  `bnu_partition_status`, `bnu_partition_leaves`,",
        "  `bnu_partition_gap`, and `bnu_partition_depth` carry the Kocuk",
        "  spatial leaf partition certificate into the same BNU union,",
        "  finite-domain BNU selector-bundle support remains available as an",
        "  optional acceleration path, but the active report records",
        "  `finite_domain_selector_bundle_status: NOT_USED`,",
        "  the finite-domain local-region BNU/CGLP sidecar now receives full",
        "  raw symbolic multiplier-node affine rows and raw constants rather",
        "  than collapsed selector-value rows,",
        "  master-selected tap-set BNU accumulation is scenario-local and",
        "  contributes active master rows before finite-support worst-case",
        "  probability aggregation,",
        "  `MASTER_SELECTED_TAPS_ONLY_NOT_UPFRONT_ENUMERATION` records that",
        "  the active recourse calls follow the master-selected tap sequence,",
        "  iteration and final-master cut-row slack and violation audits confirm",
        "  the generated CGLP/Benders cuts are enforced as `eta >= cut(y)` rows,",
        "  `bnu_connection_status`, `oracle_call_policy`,",
        "  `bnu_cuts_drive_master`, `cglp_cuts_drive_master`, and",
        "  `validated_fallback_cut_count` distinguish BNU/CGLP master cuts,",
        "  optional selector-bundle rows, complement-floor repairs, post-hoc fallback cuts, and",
        "  upfront finite-tap enumeration,",
        "  `master_solver_backed_cut_status` gates the Benders gap on every",
        "  actual master cut's symbolic CGLP certificate before closure is recorded,",
        "  `fixed_leaf_symbolic_multiplier_closure_status` gates the same",
        "  Benders closure on the raw affine/SOC row ledger and symbolic",
        "  multiplier-row count/residual checks for every active master cut,",
        "  `raw_multiplier_row_ledger_closure_status` gates the active cuts on",
        "  the raw multiplier-row ledger linking PST-parametric, non-SOC",
        "  affine, and SOC/conic source rows to their exported multiplier rows,",
        "  `scenario_raw_multiplier_row_ledger_status` records that every",
        "  finite-support scenario CGLP cut carries the scenario raw multiplier-row ledger",
        "  before Luo-Mehrotra worst-case aggregation,",
        "  `complement_floor_certificate_status` records that every active",
        "  complement-floor certificate for an active BNU cut carries its extra CGLP row",
        "  in each finite-support scenario before it can protect unvisited tap regions,",
        "  `strict_luo_decomposition_status` records the executable",
        "  master/recourse/cut/aggregation/final-master closure gate,",
        "  `integrated_benders_kocuk_luo_status` records the executable",
        "  no-selector, no-upfront-enumeration master-cut to Kocuk-oracle gate,",
        "  strict/integrated gates also reject fallback `row_mode` or `source`",
        "  identities, so zero fallback count alone is not accepted,",
        "  `active_ring_kocuk_luo_solver_backed_closure_status` records the",
        "  active-ring solver-backed gate tying master cuts, Kocuk scenario",
        "  oracles, the multi-node branching certificate, worst-case",
        "  aggregation, and nonzero PST topology together,",
        "  selected-tap raw cuts use complement-floor repair before any",
        "  tap-domain AC sweep and strict validation disables that fallback,",
        "  and the active gate directly rejects any post-hoc fallback `row_mode`",
        "  or `source`,",
        "  `second_stage_scenario_kocuk_status` gates the Benders gap on every",
        "  finite-support scenario oracle's solver status, spatial coverage,",
        "  implemented Kocuk callback policy, and scheduled cycle-family support,",
        "  `second_stage_branching_certificate_status` records a multi-node",
        "  Kocuk callback-policy spatial BNB certificate on the reported tap,",
        "  and final-master one-hot/eta fields identify the actual lower-bound",
        "  master solution,",
        "  non-SOC affine recourse rows and SOC/conic rows are exported as conic recourse rows,",
        "  `raw_symbolic_coverage` records that every fixed-leaf solver dual row",
        "  has a raw affine or SOC recourse-row export before node-row assembly,",
        "  row-level raw symbolic projection fields audit source, projected,",
        "  replaced, and unaccounted symbolic rows before CGLP projection,",
        "  and the active Benders validation uses",
        "  raw symbolic multiplier node cuts assembled from audited SOCP dual rows.",
        "  Finite-support scenario cuts are also aggregated through the",
        "  Luo-Mehrotra worst-case probability LP without changing the physical",
        "  PST recourse, and `scenario_cut_oracle_lower_status` audits each",
        "  scenario CGLP cut against the corresponding solver-backed recourse",
        "  lower bound before aggregation.",
        "  They are still not a complete symbolic parametric multiplier-row system",
        "  for every raw AC/SOCP constraint multiplier.",
        "- not_full_kocuk_branch_and_cut: the ring oracle now has a solver-backed",
        "  KOCUK_RING_ALL_IMPLEMENTED_CALLBACK_POLICY with",
        "  Type-1 edge-minor EC rows, detected oriented cycle scheduling,",
        "  supported SDP-cycle family scheduling,",
        "  the all-simple-cycle Kocuk cycle-family scheduler fields",
        "  `kocuk_cycle_family_scheduler`, `detected_kocuk_cycle_families`,",
        "  `scheduled_kocuk_cycle_families`, and",
        "  `unsupported_kocuk_cycle_families`,",
        "  a solver-backed length-4 cycle-family callback-policy test,",
        "  a solver-backed chorded 4-bus meshed simple-cycle callback-policy test",
        "  with `kocuk_cycle_topology_scope` reporting",
        "  `KOCUK_GENERAL_MESHED_SIMPLE_CYCLE_CALLBACK_SCHEDULER`,",
        "  an all-simple-cycle SEP(M) McCormick cut loop, an all-simple-cycle SEP(M_C^D)",
        "  discretized cut loop and an all-simple-cycle SEP(S) SDP cut loop,",
        "  a combined SEP(M,S) cut loop,",
        "  optimization-based bound tightening, dual-based OBBT row reuse, and a",
        "  dynamic AT envelope cut loop before spatial branching, plus a multi-node",
        "  solver-backed branching certificate on the nonzero ring tap that is",
        "  now also attached to the active Benders recourse report, but it still does not implement",
        "  arbitrary non-RingACCase AC network callback scheduling for every Kocuk strong cut family.",
    ])
    lines.extend([
        "",
        "## Demo Summary",
        "",
        f"- best_tap: `{result.best_tap}`",
        f"- reported_solution_tap: `{result.best_tap}`",
        f"- best_objective: `{result.best_objective:.10f}`",
        f"- zero_tap_objective: `{result.zero_tap_objective:.10f}`",
        f"- max_residual: `{result.max_residual:.3e}`",
        f"- has_ring_network: `{result.has_ring_network}`",
        f"- pst_on_ring: `{result.pst_on_ring}`",
        "",
        "## Interpretation",
        "",
        "The user-goal terminal condition is narrower than Transactions readiness:",
        "the ring demo now includes an integrated solver-backed spatial BNB",
        "oracle plus strict finite-tap/two-stage AC split, and the only",
        "physical patch is the PST tap entering AC recourse as a first-stage",
        "discrete decision.",
    ])
    return "\n".join(lines) + "\n"
