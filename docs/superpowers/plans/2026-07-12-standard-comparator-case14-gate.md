# Standard Comparator And Case14 Gate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add genuine B2 and B5 comparators, make spatial branching an active and separately measured part of M, and close a reproducible PGLib v23.07 case14 exactness gate before moving to case30 or larger systems.

**Architecture:** Immutable PGLib inputs feed a generic publication-study builder whose PST sites are selected from cycle edges using only zero-tap AC loading. B2 is one monolithic binary-selector MISOCP built from the same perspective-disaggregated root relaxation, while B5 uses the same perspective and pOBBT strengthening as M but forbids child spatial nodes. The generic benchmark records AC truth externally, keeps it out of all active cuts, and separates main-loop work from optional closure-certificate work.

**Tech Stack:** Python 3.12, frozen dataclasses, CVXPY, CLARABEL, Gurobi MISOCP/nonconvex ACOPF, SciPy HiGHS, unittest/pytest.

---

### Task 1: Immutable Standard Data And Predeclared PST Placement

**Files:**
- Modify: `data/pglib/v23.07/manifest.json`
- Create: `data/pglib/v23.07/pglib_opf_case14_ieee.m`
- Create: `data/pglib/v23.07/pglib_opf_case30_ieee.m`
- Create: `src/pst_decomp/matpower_publication_study.py`
- Create: `tests/test_matpower_publication_study.py`
- Modify: `docs/superpowers/specs/2026-07-11-trans-power-systems-experiment-design.md`

- [ ] **Step 1: Write failing provenance and placement tests**

```python
def test_case14_and_case30_are_hash_verified_pglib_v2307_inputs():
    case14 = load_pglib_case(PGLIB_DIR / "pglib_opf_case14_ieee.m")
    case30 = load_pglib_case(PGLIB_DIR / "pglib_opf_case30_ieee.m")
    assert (len(case14.buses), case14.cycle_rank) == (14, 7)
    assert (len(case30.buses), case30.cycle_rank) == (30, 12)
    assert case14.dataset_version == case30.dataset_version == "v23.07"


def test_zero_tap_loading_rule_returns_rated_nontransformer_cycle_edges():
    publication = build_publication_study(
        PGLIB_DIR / "pglib_opf_case14_ieee.m",
        pst_count=1,
        tap_values=(-1, 0, 1),
    )
    assert publication.placement.rule == "zero_tap_ac_loading"
    assert publication.baseline_ac.tap_vector == (0,)
    assert publication.study.pst_devices[0].branch_index in cycle_branch_indices(
        publication.study.network
    )
    branch = publication.study.network.branches[
        publication.study.pst_devices[0].branch_index
    ]
    assert branch.rate_a_mva > 0.0
    assert abs(branch.effective_ratio - 1.0) <= 1e-12
    assert abs(branch.angle_deg) <= 1e-12
```

- [ ] **Step 2: Run the tests and verify RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_publication_study.py -q`

Expected: collection/import failure because `matpower_publication_study` and the two immutable inputs do not exist.

- [ ] **Step 3: Add exact upstream bytes and manifest records**

Record these SHA-256 values and source paths without normalizing the upstream files:

```json
{
  "pglib_opf_case14_ieee.m": {
    "sha256": "bd5c568621de65e4b0922317010868bc7fa94173807faa10ea8fdbbe77c28106",
    "upstream_path": "pglib_opf_case14_ieee.m",
    "git_blob_sha": "2c8260fff0311c902c3d36dcabcbe861576fc97c"
  },
  "pglib_opf_case30_ieee.m": {
    "sha256": "cae3290639d989731d32428aacf30c0b918bc91db73bc54791f3aa62d3f76c70",
    "upstream_path": "pglib_opf_case30_ieee.m",
    "git_blob_sha": "d429394621c797fa3893d4e4b6d8efa220a4015a"
  }
}
```

- [ ] **Step 4: Implement immutable placement evidence**

Create frozen `PSTPlacementEvidence` and `MatpowerPublicationStudy` records. Build the candidate set from active, rated cycle branches with unity ratio and zero native phase shift. Solve the original network exactly once at the all-zero tap vector, rank candidates by `max(S_from,S_to)/RATE_A`, break ties by branch index, and select the first `pst_count` branches. Reject requests wider than the eligible set. The tap cost remains exactly zero through `MatpowerPSTCase.tap_cost`.

- [ ] **Step 5: Correct the experiment specification**

Replace the false implication that `case9` is a PGLib v23.07 case with the strict progression `case5_pjm -> case14_ieee -> case30_ieee`. Mention MATPOWER case9 only as an optional non-PGLib topology cross-check.

- [ ] **Step 6: Run GREEN and commit**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_publication_study.py tests/test_matpower_case.py tests/test_matpower_network.py -q`

Expected: all tests pass and both source hashes match the manifest.

Commit: `feat: add reproducible PGLib publication studies`

### Task 2: Genuine Direct Finite-Disjunction Comparator B2

**Files:**
- Modify: `src/pst_decomp/matpower_perspective.py`
- Create: `src/pst_decomp/matpower_direct_disjunction.py`
- Create: `tests/test_matpower_direct_disjunction.py`

- [ ] **Step 1: Write a failing solver-backed B2 test**

```python
def test_direct_disjunction_is_one_misocp_and_matches_fixed_tap_root_truth():
    study = build_case5_publication_study(tap_values=(-2, 0, 2))
    direct = solve_matpower_direct_disjunction(study)
    fixed = tuple(
        solve_matpower_kocuk_node(
            study, tap, build_matpower_root_bounds(study)
        )
        for tap in study.tap_vectors()
    )
    assert direct.status == "PASS"
    assert direct.solver_name == "GUROBI"
    assert direct.model_solve_count == 1
    assert sum(value >= 0.5 for value in direct.selector_values) == 1
    assert direct.selected_tap_vector == min(
        fixed, key=lambda row: row.lower_bound
    ).tap_vector
    assert abs(direct.lower_bound - min(row.lower_bound for row in fixed)) <= 1e-5
    assert direct.ac_upper_bound >= direct.lower_bound - 1e-6
```

- [ ] **Step 2: Run the test and verify RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_direct_disjunction.py -q`

Expected: import failure because the direct MISOCP solver does not exist.

- [ ] **Step 3: Expose a shared perspective-disjunction model builder**

The builder must create binary `y_t`, impose `sum_t y_t = 1`, retain `l y_t <= z_t <= u y_t` and `x = sum_t z_t`, and reuse the existing tap-dependent flow/balance, edge-SOC, EC, AT, thermal, generator, and convex quadratic-cost epigraph rows. It must not pre-solve any fixed tap and must expose one CVXPY problem plus selector variables.

- [ ] **Step 4: Implement and independently audit B2**

Solve the MISOCP once with Gurobi, recover the selected tap from the binary selector, solve only that tap with `solve_fixed_tap_acopf`, and report valid root LB/AC UB/gap, solver status, selector integrality residual, model solve count, runtime, and AC residuals. Optional pOBBT rows use their coupled form `x_j >= a^T y + b` or `x_j <= a^T y + b`; no spatial leaf, CGLP, or exhaustive truth rows may enter B2.

- [ ] **Step 5: Run GREEN and commit**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_direct_disjunction.py tests/test_matpower_kocuk_node.py -q`

Expected: all tests pass, `model_solve_count == 1`, and B2 matches the fixed-tap root-relaxation minimum on the three-position case5 domain.

Commit: `feat: add direct finite-disjunction comparator`

### Task 3: Root-Only B5 And Honest Spatial-Branching Metrics

**Files:**
- Modify: `src/pst_decomp/matpower_luo.py`
- Modify: `src/pst_decomp/matpower_luo_support.py`
- Modify: `tests/test_matpower_luo_decomposition.py`

- [ ] **Step 1: Write failing B5 and M-policy tests**

```python
def test_b5_keeps_pobbt_but_forbids_spatial_children():
    result = solve_matpower_luo_decomposition(
        build_case5_publication_study((-2, 0, 2)),
        method="B5",
        max_spatial_nodes=7,
    )
    assert result.integrated_kocuk_luo_status == "PASS"
    assert result.perspective_master_cut_count > 0
    assert result.parametric_obbt_cut_count > 0
    assert result.branching_certificate_status == "NOT_APPLICABLE"
    assert result.branching_oracle_count == 0
    assert all(oracle.spatial_nodes == 1 for oracle in result.oracles)
    assert all(oracle.spatial_branch_count == 0 for oracle in result.oracles)


def test_m_main_loop_uses_spatial_policy_not_first_visit_root_override():
    result = solve_matpower_luo_decomposition(
        build_case5_publication_study((-2, 0, 2)),
        method="M",
        max_spatial_nodes=7,
        require_branching_certificate=False,
    )
    assert result.main_loop_spatial_nodes >= result.master_iteration_count
    assert result.root_only_oracle_count + result.branching_oracle_count == len(
        result.oracles
    )
    assert result.certificate_spatial_nodes == 0
```

- [ ] **Step 2: Run the tests and verify RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_luo_decomposition.py -q`

Expected: `B5` validation failure and missing work-breakdown fields.

- [ ] **Step 3: Implement clean method semantics**

Use these invariant method definitions:

```text
B3 = plain SOCP root oracle
B4 = Kocuk spatial oracle without perspective/pOBBT
B5 = M-strength root oracle with perspective/pOBBT and no child nodes
M  = Kocuk spatial oracle with perspective/pOBBT
```

Remove the first-visit `max_spatial_nodes=1` override for B4 and M. B5 always passes one node. Keep the forced three-node certificate behind `require_branching_certificate=True` for the dedicated theory gate; performance runs set it false.

- [ ] **Step 4: Separate algorithm work from certificate work**

Add immutable result fields for main-loop and certificate CGLP cuts/nodes, root-only and branching oracle counts, and certificate runtime. B5 passes its integrated gate only when strict Luo, perspective, pOBBT, Kocuk root strengthening, dual reconstruction, and zero child branches all hold. M does not need an artificial split to be mathematically valid, but any claimed branching benefit must use rows with `branching_oracle_count > 0`.

- [ ] **Step 5: Run GREEN and commit**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_luo_decomposition.py tests/test_pglib_case5_benchmark.py -q`

Expected: all tests pass; existing closure mode still produces its three-node certificate, while B5 never does.

Commit: `feat: isolate root-only and spatial Luo comparators`

### Task 4: Generic B0-B5-M Publication Benchmark

**Files:**
- Create: `src/pst_decomp/pglib_publication_benchmark.py`
- Modify: `src/pst_decomp/pglib_case5_benchmark.py`
- Create: `experiments/run_pglib_small_case_matrix.py`
- Create: `tests/test_pglib_publication_benchmark.py`
- Modify: `tests/test_pglib_case5_benchmark.py`

- [ ] **Step 1: Write failing generic-matrix tests**

```python
def test_generic_case5_matrix_contains_all_required_comparators():
    result = run_pglib_publication_benchmark(
        build_case5_publication_study((-2, 0, 2)),
        methods=("B0", "B1", "B2", "B3", "B4", "B5", "M"),
        require_branching_certificate=False,
        max_spatial_nodes=7,
    )
    assert tuple(row.method for row in result.rows) == (
        "B0", "B1", "B2", "B3", "B4", "B5", "M"
    )
    assert result.direct_tap_cost == 0.0
    assert not any(
        row.active_path_uses_exhaustive_truth
        for row in result.rows
        if row.method not in {"B1"}
    )
```

- [ ] **Step 2: Run the tests and verify RED**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_pglib_publication_benchmark.py -q`

Expected: import failure because the generic runner does not exist.

- [ ] **Step 3: Extract case-independent result and renderer code**

Preserve raw JSON as the authoritative artifact. Record case hash, placement evidence, PST count/tap count, methods, tap vectors, LB/UB/gap, residuals, master iterations, unique taps, root-only/branching oracle counts, main/certificate nodes and cuts, pOBBT/OBBT/cycle cuts, runtime, solver versions, and explicit readiness limitations.

- [ ] **Step 4: Keep the case5 API as a compatibility wrapper**

`run_pglib_case5_benchmark` delegates to the generic runner and uses closure-certificate mode only when explicitly requested. Existing imports continue to work; report expectations change from five rows to the complete seven-row comparator set.

- [ ] **Step 5: Run GREEN and commit**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_pglib_publication_benchmark.py tests/test_pglib_case5_benchmark.py -q`

Expected: all tests pass and B2/B5 are distinguishable from B1/M in both raw metrics and rendered columns.

Commit: `feat: generalize PGLib comparator matrix`

### Task 5: Close Case14 Exactness Gate And Update Evidence

**Files:**
- Create: `results/experiments/pglib_case14_comparators.json`
- Create: `results/experiments/pglib_case14_comparators.md`
- Modify: `docs/current_mathematical_model.md`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `docs/superpowers/specs/2026-07-11-trans-power-systems-experiment-design.md`
- Modify: `src/pst_decomp/readiness_registry_publication.py`
- Modify: `tests/test_readiness.py`

- [ ] **Step 1: Run one untimed three-position warm-up**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_pglib_small_case_matrix.py --case case14 --taps=-1,0,1 --warm-up`

Expected: every method returns a finite bound or an explicit non-success status; no method silently falls back to exhaustive truth.

- [ ] **Step 2: Run the seven-position exactness artifact**

Run: `PYTHONPATH=src .venv/bin/python experiments/run_pglib_small_case_matrix.py --case case14 --taps=-3,-2,-1,0,1,2,3 --methods=B0,B1,B2,B3,B4,B5,M`

Expected gate: B1 selects a nonzero tap; B3/B4/B5/M agree with B1 within their declared tolerances or are honestly marked `PARTIAL`; B2 returns a valid solver-backed lower bound and AC incumbent but may retain a nonzero direct-formulation gap; AC residual and limit violation are at most `1e-6`; every LB is at most its matching UB.

- [ ] **Step 3: Run focused and regression verification**

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_publication_study.py tests/test_matpower_direct_disjunction.py tests/test_matpower_luo_decomposition.py tests/test_pglib_publication_benchmark.py tests/test_pglib_case5_benchmark.py tests/test_readiness.py -q`

Expected: all focused tests pass.

Run: `PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_*.py tests/test_pglib_*.py tests/test_ring_*.py tests/test_meshed_topology_gate.py tests/test_readiness.py -q`

Expected: no regression in the ring, mesh, PGLib parser, AC, Kocuk, or Luo gates.

- [ ] **Step 4: Update model, log, and readiness honestly**

Document the exact B2/B5 mathematics and work-breakdown fields. Mark case14 complete only if the raw gate passes. Keep Transactions readiness `PARTIAL`: case30, multi-PST, scenario/DRO risk, repeated timing, case57+, and statistical evidence remain open.

- [ ] **Step 5: Review and commit the milestone**

Run: `git diff --check`

Expected: no whitespace errors except byte-preserved upstream PGLib files covered by `.gitattributes`.

Commit: `feat: close PGLib case14 comparator gate`
