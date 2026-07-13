# Factorized Multi-PST Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replace every active Cartesian tap-vector selector in B2-B5/M with an exact per-PST one-hot interface, then prove two-PST closure and non-enumeration before running case30.

**Architecture:** A frozen selector layout flattens independent PST one-hot blocks into one additive-width vector. The perspective/direct recourse copies only the four lifted variables on each PST branch, while the fixed-tap Kocuk oracle remains unchanged except for evaluating pOBBT rows at the factorized pure point. Luo uses product-simplex CGLP regions and a block-one-hot MILP master without materializing the Cartesian tap product.

**Tech Stack:** Python 3.13, frozen dataclasses, NumPy, SciPy `milp`/`linprog`, CVXPY with CLARABEL and GUROBI, pytest/unittest, PGLib-OPF v23.07.

**Execution Status:** Tasks 1-7 and Task 8 Steps 1-6 are verified and recorded.
The two release suites passed `70` tests plus `242` subtests and `93` tests;
selector and region coverage are `91.74%` and `95.85%`. Task 8 Step 7 and
case30 remain open because the `300 s` zero-tap placement baseline returned
`TIME_LIMIT_WITH_SOLUTION` rather than the required `OPTIMAL` status.

---

## File Map

- Modify `src/pst_decomp/matpower_network.py`: selector layout and study accessors.
- Modify `src/pst_decomp/matpower_cglp.py`: product-simplex CGLP regions.
- Modify `src/pst_decomp/matpower_perspective.py`: factorized local-copy recourse, anchors, dual cuts, pOBBT, and B2 model.
- Modify `src/pst_decomp/matpower_direct_disjunction.py`: factorized decoding and evidence.
- Modify `src/pst_decomp/matpower_kocuk.py`: factorized pOBBT evaluation at fixed taps.
- Modify `src/pst_decomp/matpower_luo.py`: factorized master, BNU/CGLP handoff, stopping, and result evidence.
- Modify `src/pst_decomp/pglib_publication_benchmark.py`: remove product-sized iteration budget and expose encoding evidence.
- Modify `src/pst_decomp/pglib_small_case_matrix.py`: preserve evidence in generated JSON/Markdown.
- Modify `docs/current_mathematical_model.md`: replace Cartesian active-path equations with the implemented factorized model.
- Modify `docs/project_log/2026-07-06-evidence-and-roadmap.md`: record implementation and numerical gates.
- Create `tests/test_matpower_factorized_selector.py`: selector and scaling unit tests.
- Create `tests/test_matpower_factorized_cglp.py`: product-simplex and complement tests.
- Create `tests/test_matpower_factorized_perspective.py`: pure-point recourse, anchor, and pOBBT tests.
- Modify `tests/test_matpower_direct_disjunction.py`: two-PST B2 and no-product tests.
- Modify `tests/test_matpower_luo_decomposition.py`: factorized master and two-PST closure tests.
- Modify `tests/test_matpower_kocuk_node.py`: factorized pOBBT injection test.
- Modify `tests/test_pglib_publication_benchmark.py`: result-schema evidence tests.
- Modify `tests/test_pglib_experiment_artifacts.py`: regenerated-artifact gates.

### Task 1: Factorized Selector Layout

**Files:**
- Create: `tests/test_matpower_factorized_selector.py`
- Modify: `src/pst_decomp/matpower_network.py`

- [x] **Step 1: Write failing selector tests**

```python
import itertools
import unittest

from pst_decomp.matpower_network import PSTSelectorLayout


class PSTSelectorLayoutTests(unittest.TestCase):
    def test_heterogeneous_blocks_encode_decode_bijectively(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (-2, 0, 2, 4)))
        self.assertEqual(layout.block_sizes, (3, 4))
        self.assertEqual(layout.width, 7)
        for taps in itertools.product(*layout.tap_values_by_device):
            encoded = layout.encode(taps)
            self.assertEqual(layout.decode(encoded), taps)
            self.assertEqual(sum(encoded[:3]), 1)
            self.assertEqual(sum(encoded[3:]), 1)

    def test_four_thirteen_tap_devices_use_additive_width(self):
        domain = tuple(range(-6, 7))
        layout = PSTSelectorLayout((domain,) * 4)
        self.assertEqual(layout.width, 52)
        self.assertEqual(layout.cartesian_point_count, 28_561)

    def test_decode_rejects_fractional_or_wrong_width_points(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (-1, 0, 1)))
        with self.assertRaisesRegex(ValueError, "selector width"):
            layout.decode((1, 0, 0))
        with self.assertRaisesRegex(ValueError, "integral one-hot"):
            layout.decode((0.5, 0.5, 0, 1, 0, 0))
```

- [x] **Step 2: Run the selector tests and verify RED**

Run:

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_selector.py -q
```

Expected: collection fails because `PSTSelectorLayout` does not exist.

- [x] **Step 3: Implement the immutable layout and study accessor**

Add this public shape to `matpower_network.py`:

```python
@dataclass(frozen=True)
class PSTSelectorLayout:
    tap_values_by_device: tuple[tuple[int, ...], ...]

    def __post_init__(self) -> None:
        if not self.tap_values_by_device or any(not block for block in self.tap_values_by_device):
            raise ValueError("selector layout requires nonempty PST tap blocks")

    @property
    def block_sizes(self) -> tuple[int, ...]:
        return tuple(len(block) for block in self.tap_values_by_device)

    @property
    def width(self) -> int:
        return sum(self.block_sizes)

    @property
    def cartesian_point_count(self) -> int:
        return math.prod(self.block_sizes)

    def block_slice(self, device_index: int) -> slice:
        if device_index < 0 or device_index >= len(self.block_sizes):
            raise ValueError("PST selector device index is outside the layout")
        start = sum(self.block_sizes[:device_index])
        return slice(start, start + self.block_sizes[device_index])

    def encode(self, tap_vector: Sequence[int]) -> tuple[int, ...]:
        taps = tuple(int(value) for value in tap_vector)
        if len(taps) != len(self.tap_values_by_device):
            raise ValueError("tap vector width does not match the PST selector layout")
        if any(selected not in block for block, selected in zip(self.tap_values_by_device, taps)):
            raise ValueError("tap vector contains a value outside its PST selector block")
        return tuple(
            int(local_tap == selected)
            for block, selected in zip(self.tap_values_by_device, taps)
            for local_tap in block
        )

    def decode(self, selector: Sequence[int | float], tolerance: float = 1e-7) -> tuple[int, ...]:
        values = tuple(float(value) for value in selector)
        if len(values) != self.width:
            raise ValueError("selector width does not match the PST selector layout")
        taps = []
        for device_index, block in enumerate(self.tap_values_by_device):
            local = values[self.block_slice(device_index)]
            selected = max(range(len(block)), key=local.__getitem__)
            if local[selected] < 1.0 - tolerance or any(
                value > tolerance for index, value in enumerate(local) if index != selected
            ):
                raise ValueError("selector must be an integral one-hot point in every PST block")
            taps.append(block[selected])
        return tuple(taps)
```

Add `MatpowerPSTCase.selector_layout` and make `tap_vector_count` delegate only to `cartesian_point_count`; do not call `tap_vectors()`.

- [x] **Step 4: Run selector and existing network tests**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_selector.py tests/test_matpower_network.py -q
```

Expected: all tests pass.

- [x] **Step 5: Commit the selector milestone**

```bash
git add src/pst_decomp/matpower_network.py tests/test_matpower_factorized_selector.py
git commit -m "feat: add factorized PST selector layout"
```

### Task 2: Product-Simplex CGLP Regions

**Files:**
- Create: `tests/test_matpower_factorized_cglp.py`
- Modify: `src/pst_decomp/matpower_cglp.py`

- [x] **Step 1: Write failing region tests**

```python
import itertools
import unittest

from pst_decomp.matpower_cglp import (
    fixed_product_selector_region,
    product_selector_complement_region,
    product_simplex_region,
)
from pst_decomp.matpower_network import PSTSelectorLayout


class FactorizedCGLPRegionTests(unittest.TestCase):
    def test_singleton_complement_excludes_only_selected_pure_point(self):
        layout = PSTSelectorLayout(((-1, 0, 1), (-2, 0, 2, 4)))
        selected_taps = (0, 2)
        selected = layout.encode(selected_taps)
        selected_indices = tuple(index for index, value in enumerate(selected) if value)
        fixed = fixed_product_selector_region(layout.block_sizes, selected_indices)
        complement = product_selector_complement_region(layout.block_sizes, selected_indices)
        for taps in itertools.product(*layout.tap_values_by_device):
            y = layout.encode(taps)
            self.assertEqual(fixed.contains(y), taps == selected_taps)
            self.assertEqual(complement.contains(y), taps != selected_taps)

    def test_product_simplex_requires_one_unit_per_block(self):
        region = product_simplex_region((3, 2))
        self.assertTrue(region.contains((0, 1, 0, 1, 0)))
        self.assertFalse(region.contains((0, 1, 0, 0, 0)))
```

- [x] **Step 2: Run the CGLP tests and verify RED**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_cglp.py -q
```

Expected: imports fail for the three product-selector region functions.

- [x] **Step 3: Implement block equalities and singleton complement**

Use `FirstStageRegion` rows in the existing `F y >= a` convention:

```python
def product_simplex_region(block_sizes: Sequence[int]) -> FirstStageRegion:
    sizes = tuple(int(value) for value in block_sizes)
    if not sizes or any(value <= 0 for value in sizes):
        raise ValueError("product-simplex block sizes must be positive")
    width = sum(sizes)
    rows = ()
    rhs = ()
    offset = 0
    for size in sizes:
        row = tuple(1.0 if offset <= index < offset + size else 0.0 for index in range(width))
        rows += (row, tuple(-value for value in row))
        rhs += (1.0, -1.0)
        offset += size
    return FirstStageRegion(rows, rhs)

def fixed_product_selector_region(block_sizes, selected_indices) -> FirstStageRegion:
    base = product_simplex_region(block_sizes)
    selected = _selected_indicator(block_sizes, selected_indices)
    return FirstStageRegion(
        base.f_matrix + (selected, tuple(-value for value in selected)),
        base.a_vector + (float(len(tuple(block_sizes))), -float(len(tuple(block_sizes)))),
    )

def product_selector_complement_region(block_sizes, selected_indices) -> FirstStageRegion:
    base = product_simplex_region(block_sizes)
    selected = _selected_indicator(block_sizes, selected_indices)
    return FirstStageRegion(
        base.f_matrix + (tuple(-value for value in selected),),
        base.a_vector + (1.0 - float(len(tuple(block_sizes))),),
    )

def _selected_indicator(block_sizes, selected_indices):
    sizes = tuple(int(value) for value in block_sizes)
    indices = tuple(int(value) for value in selected_indices)
    if len(indices) != len(sizes):
        raise ValueError("one selected selector index is required per PST block")
    width = sum(sizes)
    offset = 0
    indicator = [0.0] * width
    for size, selected in zip(sizes, indices):
        if selected < offset or selected >= offset + size:
            raise ValueError("selected selector index is outside its PST block")
        indicator[selected] = 1.0
        offset += size
    return tuple(indicator)
```

Retain the old one-block functions as wrappers around these functions.

- [x] **Step 4: Run region and existing decomposition tests**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_cglp.py tests/test_luo_mehrotra_decomposition.py -q
```

Expected: all tests pass.

- [x] **Step 5: Commit the CGLP milestone**

```bash
git add src/pst_decomp/matpower_cglp.py tests/test_matpower_factorized_cglp.py
git commit -m "feat: add product-simplex CGLP regions"
```

### Task 3: Factorized Perspective Recourse And Anchors

**Files:**
- Create: `tests/test_matpower_factorized_perspective.py`
- Modify: `src/pst_decomp/matpower_perspective.py`

- [x] **Step 1: Write RED tests for additive dimensions and pure-point exactness**

Build a case5 study with PSTs on branches 5 and 2, each using `(-1, 0, 1)`. Assert:

```python
layout = study.selector_layout
floor = build_matpower_perspective_root_floor(study, core_weight=0.9)
self.assertEqual(floor.selector_width, 6)
self.assertEqual(floor.selector_block_sizes, (3, 3))
self.assertEqual(floor.anchor_count, 7)
self.assertEqual(floor.local_copy_count, 24)

for taps in study.tap_vectors():
    y = layout.encode(taps)
    perspective = solve_matpower_perspective_recourse_cut(study, y)
    fixed = solve_matpower_kocuk_node(study, taps, build_matpower_root_bounds(study))
    self.assertAlmostEqual(perspective.primal_objective, fixed.lower_bound, delta=5e-4)
```

Add a structural test that patches `MatpowerPSTCase.tap_vectors` to raise while `build_matpower_perspective_root_floor` and `build_matpower_perspective_obbt_pool` still complete.

- [x] **Step 2: Run the perspective tests and verify RED**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_perspective.py -q
```

Expected: root-floor evidence fields are absent and the patched `tap_vectors()` call fails.

- [x] **Step 3: Replace Cartesian anchors with product-simplex anchors**

Implement `_normalise_anchor(study, y_anchor)` using every selector block and replace `_core_anchors` with:

```python
def _factorized_anchors(layout, core_weight):
    uniform = tuple(
        1.0 / size
        for size in layout.block_sizes
        for _ in range(size)
    )
    anchors = (uniform,)
    for device_index, size in enumerate(layout.block_sizes):
        if size == 1:
            continue
        if not 1.0 / size < core_weight < 1.0:
            raise ValueError("core weight must lie between local uniform and one")
        for local_index in range(size):
            values = list(uniform)
            block = layout.block_slice(device_index)
            residual = (1.0 - core_weight) / (size - 1)
            values[block] = [
                core_weight if index == local_index else residual
                for index in range(size)
            ]
            anchors += (tuple(values),)
    return anchors
```

- [x] **Step 4: Replace full-state `z` with branch-local copy blocks**

Change `_PerspectiveVariables.z` to a tuple of CVXPY matrices, one of shape `(K_p, 4)` per PST. For each device, add bound links to `(v_i, v_j, c_b, s_b)` and an aggregate equality. Build one branch-flow tuple per network branch: use summed local-tap expressions on PST branches and direct shared-state expressions elsewhere. Keep balances, thermal SOCs, EC, AT, generator, and cost rows on the shared state.

Record each link with its four lower/upper bounds so `_link_gradient` returns one coefficient per flattened local selector:

```python
gradient = tuple(
    float(np.dot(np.asarray(link.lower.dual_value).ravel(), link.lower_bounds)
          - np.dot(np.asarray(link.upper.dual_value).ravel(), link.upper_bounds))
    for link in model.links
)
```

- [x] **Step 5: Compute a floor without pure-point enumeration**

Solve `min eta` over continuous product-simplex rows with `eta >= cut_j(y)` using SciPy `linprog`. Store `selector_width`, `selector_block_sizes`, `anchor_count`, and `local_copy_count` in `MatpowerPerspectiveRootFloor`; remove its Cartesian `tap_vectors` field.

- [x] **Step 6: Run perspective, Kocuk-root, and dual tests**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_perspective.py tests/test_matpower_kocuk_node.py tests/test_parametric_obbt.py -q
```

Expected: all tests pass, including pure-point objective agreement.

- [x] **Step 7: Commit the perspective milestone**

```bash
git add src/pst_decomp/matpower_perspective.py tests/test_matpower_factorized_perspective.py
git commit -m "feat: factorize PST perspective recourse"
```

### Task 4: Factorized pOBBT Injection

**Files:**
- Modify: `src/pst_decomp/matpower_kocuk.py`
- Modify: `tests/test_matpower_factorized_perspective.py`
- Modify: `tests/test_matpower_kocuk_node.py`

- [x] **Step 1: Add RED tests for cut width, validity, and solver activity**

For every pure two-PST tap vector, encode with `study.selector_layout.encode`, solve each pOBBT variable's fixed-tap root model, and assert every lower/upper cut is satisfied within `1e-5`. Solve one Kocuk node with the pool and assert `parametric_obbt_cut_count == len(pool.cuts)` and the dual inventory includes the same number of `parametric_obbt` rows.

- [x] **Step 2: Run the pOBBT tests and verify RED**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_perspective.py tests/test_matpower_kocuk_node.py -q
```

Expected: Kocuk rejects factorized cut width because it still creates a Cartesian selector.

- [x] **Step 3: Evaluate pOBBT rows at factorized pure points**

Replace the Cartesian lookup in `_add_parametric_obbt_constraints` with:

```python
y = study.selector_layout.encode(study.validate_tap_vector(taps))
```

Do not change the fixed-tap Kocuk branch-flow, spatial boxes, EC/AT, or cycle-cut logic.

- [x] **Step 4: Run pOBBT and spatial-node tests**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_perspective.py tests/test_matpower_kocuk_node.py tests/test_ring_solver_backed_spatial_bnb.py tests/test_spatial_branching.py -q
```

Expected: all tests pass.

- [x] **Step 5: Commit the pOBBT milestone**

```bash
git add src/pst_decomp/matpower_kocuk.py tests/test_matpower_factorized_perspective.py tests/test_matpower_kocuk_node.py
git commit -m "feat: inject factorized pOBBT into Kocuk nodes"
```

### Task 5: Factorized B2 Direct MISOCP

**Files:**
- Modify: `src/pst_decomp/matpower_perspective.py`
- Modify: `src/pst_decomp/matpower_direct_disjunction.py`
- Modify: `tests/test_matpower_direct_disjunction.py`

- [x] **Step 1: Add a two-PST RED test and structural no-product test**

Compute exhaustive fixed-tap Kocuk root truth before patching. Then patch `MatpowerPSTCase.tap_vectors` to raise and call B2. Assert:

```python
self.assertEqual(direct.selector_encoding, "factorized_per_pst_one_hot")
self.assertEqual(direct.selector_binary_count, 6)
self.assertEqual(direct.cartesian_tap_vector_count, 9)
self.assertFalse(direct.active_path_materialized_tap_vectors)
self.assertEqual(direct.selected_tap_vector, fixed_best.tap_vector)
self.assertAlmostEqual(direct.lower_bound, fixed_best.lower_bound, delta=5e-4)
self.assertEqual(sum(value >= 0.5 for value in direct.selector_values[:3]), 1)
self.assertEqual(sum(value >= 0.5 for value in direct.selector_values[3:]), 1)
```

- [x] **Step 2: Run the B2 tests and verify RED**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_direct_disjunction.py -q
```

Expected: the patched Cartesian tap-vector call fails.

- [x] **Step 3: Add one binary equality per selector block**

In `build_matpower_direct_disjunction_model`, create `selector = cp.Variable(layout.width, boolean=True)` and add `cp.sum(selector[block]) == 1.0` for every block. Reuse the factorized local-copy recourse from Task 3 and apply factorized pOBBT coefficients directly.

- [x] **Step 4: Decode the solver selector without Cartesian lookup**

Use `study.selector_layout.decode(selector_values)` and add the four evidence fields from Step 1 to `MatpowerDirectDisjunctionResult`. Keep one GUROBI solve and one AC recovery call.

- [x] **Step 5: Run B2 and benchmark comparator tests**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_direct_disjunction.py tests/test_pglib_publication_benchmark.py -q
```

Expected: all tests pass.

- [x] **Step 6: Commit the B2 milestone**

```bash
git add src/pst_decomp/matpower_perspective.py src/pst_decomp/matpower_direct_disjunction.py tests/test_matpower_direct_disjunction.py
git commit -m "feat: factorize direct PST disjunction"
```

### Task 6: Factorized Luo Master And BNU/CGLP Loop

**Files:**
- Modify: `src/pst_decomp/matpower_luo.py`
- Modify: `tests/test_matpower_luo_decomposition.py`

- [x] **Step 1: Add RED tests for master width and active-path non-enumeration**

Add a two-PST B3 test that patches `MatpowerPSTCase.tap_vectors` to raise during `solve_matpower_luo_decomposition`. Assert the result has selector width 6, Cartesian analytical count 9, `active_path_materialized_tap_vectors is False`, and every master cut coefficient has width 6.

Add a direct `_solve_master` test with two one-hot blocks and affine cuts whose optimum is known, asserting decoding returns the intended tap vector without a Cartesian list.

- [x] **Step 2: Run Luo tests and verify RED**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_luo_decomposition.py -q
```

Expected: active master calls `tap_vectors()` and fails.

- [x] **Step 3: Replace master rows and decoding**

Build one equality row per `layout.block_slice(device_index)`, set integrality on all `layout.width` selectors, and append `eta`. Decode with `layout.decode`; construct returned integral `y` with `layout.encode`. Use additive tie coefficients based on each local tap's absolute value and local order.

- [x] **Step 4: Replace CGLP selected-index arguments**

Pass `layout.block_sizes` and the flat selected indices from `layout.encode(tap_vector)` into `fixed_product_selector_region` and `product_selector_complement_region`. Create zero node coefficients with `layout.width`. Use the factorized pure point as `y_current` and in branching-certificate aggregation.

- [x] **Step 5: Remove product-based floors and iteration limits**

Use the factorized perspective LP floor from each scenario. Add an optional positive `max_wall_seconds` argument and replace the `tap_vector_count + 2` default loop with gap, explicit `max_iterations`, explicit wall time, and `repeated_master_point_no_progress` termination. Add `termination_reason` and `repeated_master_point_count`; preserve the pre-certificate stop token, then decide `PASS` from the final solver-backed certificate gap/status so a later valid certificate can close an iteration-, wall-, or repeat-stopped run.

- [x] **Step 6: Add structural evidence to `MatpowerLuoResult`**

Add:

```python
selector_encoding: str
selector_binary_count: int
cartesian_tap_vector_count: int
active_path_materialized_tap_vectors: bool
perspective_local_copy_count: int
perspective_anchor_count: int
termination_reason: str
repeated_master_point_count: int
```

Set encoding to `factorized_per_pst_one_hot` and materialization to false from executed structure, not from an option.

- [x] **Step 7: Run Luo unit and integration tests**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_luo_decomposition.py tests/test_matpower_factorized_cglp.py tests/test_matpower_factorized_perspective.py -q
```

Expected: all tests pass.

- [x] **Step 8: Commit the Luo milestone**

```bash
git add src/pst_decomp/matpower_luo.py tests/test_matpower_luo_decomposition.py
git commit -m "feat: factorize Luo PST master"
```

### Task 7: Publication Evidence And Two-PST Numerical Gate

**Files:**
- Modify: `src/pst_decomp/pglib_publication_benchmark.py`
- Modify: `src/pst_decomp/pglib_small_case_matrix.py`
- Modify: `tests/test_pglib_publication_benchmark.py`
- Modify: `tests/test_pglib_experiment_artifacts.py`
- Regenerate: `results/experiments/pglib_case5_pst2_comparators.json`
- Regenerate: `results/experiments/pglib_case5_pst2_comparators.md`

- [x] **Step 1: Add RED result-schema tests**

Require B2-B5/M rows to expose factorized encoding, selector count 6, Cartesian analytical count 9, no active materialization, and termination reason. Keep B1 explicitly exhaustive.

- [x] **Step 2: Remove the benchmark's product-sized Luo iteration argument**

Delete `max_iterations=study.tap_vector_count + 2` from `_run_method`. Thread the new evidence fields through comparator rows and JSON/Markdown rendering.

- [x] **Step 3: Run the focused two-PST matrix**

```bash
env PYTHONPATH=src .venv/bin/python experiments/run_pglib_small_case_matrix.py --case case5 --pst-count 2 --taps=-1,0,1
```

Expected physical gates:

- PST branches remain `(5, 2)` and both are cycle edges;
- zero direct tap cost;
- B1 and B3/B4/B5/M select `(-1, 1)`;
- B2 is one factorized MISOCP;
- AC balance residual and maximum limit violation are at most `1e-6`;
- every B2-B5/M row reports six selector binaries and no Cartesian materialization.

- [x] **Step 4: Run artifact and benchmark tests**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_pglib_publication_benchmark.py tests/test_pglib_experiment_artifacts.py -q
```

Expected: all tests pass and the regenerated artifact status remains honest if any method stalls.

- [x] **Step 5: Commit the numerical gate**

```bash
git add src/pst_decomp/pglib_publication_benchmark.py src/pst_decomp/pglib_small_case_matrix.py tests/test_pglib_publication_benchmark.py tests/test_pglib_experiment_artifacts.py results/experiments/pglib_case5_pst2_comparators.json results/experiments/pglib_case5_pst2_comparators.md
git commit -m "feat: close factorized two-PST gate"
```

### Task 8: Regression, Documentation, And Case30 Release Gate

**Files:**
- Modify: `docs/current_mathematical_model.md`
- Modify: `docs/project_log/2026-07-06-evidence-and-roadmap.md`
- Modify: `docs/superpowers/specs/2026-07-11-trans-power-systems-experiment-design.md`
- Modify: `src/pst_decomp/readiness_registry_publication.py`

- [x] **Step 1: Run the focused factorization suite**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_matpower_factorized_selector.py tests/test_matpower_factorized_cglp.py tests/test_matpower_factorized_perspective.py tests/test_matpower_direct_disjunction.py tests/test_matpower_luo_decomposition.py tests/test_matpower_kocuk_node.py tests/test_pglib_publication_benchmark.py tests/test_pglib_experiment_artifacts.py -q
```

Expected: all tests pass.

Observed: `70 passed, 242 subtests passed in 692.03s`.

- [x] **Step 2: Run ring, mesh, case5, and case14 regressions**

```bash
env PYTHONPATH=src .venv/bin/python -m pytest tests/test_ring_ac_pst.py tests/test_ring_solver_backed_spatial_bnb.py tests/test_ring_benders_decomposition.py tests/test_ring_cycle_topology.py tests/test_ring_parametric_perspective.py tests/test_meshed_topology_gate.py tests/test_pglib_case5_benchmark.py tests/test_pglib_small_case_matrix.py -q
```

Expected: all selected tests pass; known CLARABEL `optimal_inaccurate` warnings remain warnings only.

Observed: `93 passed, 8 warnings in 566.81s`.

- [x] **Step 3: Measure coverage for new selector/region code**

```bash
env PYTHONPATH=src .venv/bin/python -m trace --count --summary --missing --ignore-dir="$PWD/.venv" --coverdir=/tmp/pst-factorized-coverage-task8-20260712-184336 --module pytest tests/test_matpower_factorized_selector.py tests/test_matpower_factorized_cglp.py -q
```

Expected: the trace summary reports at least 80 percent executable-line coverage for the introduced selector and region paths.

Observed: `15 passed, 68 subtests passed in 1.29s`; selector path
`100/109 = 91.74%`, CGLP region module `231/241 = 95.85%`.

- [x] **Step 4: Update the mathematical model and project log**

Document the factorized master, local perspective links, dual/pOBBT coefficients, singleton-complement CGLP, stopping conditions, evidence fields, exact test commands, numerical results, and remaining publication gaps. Mark case30 as authorized only when Tasks 1-7 and regression Step 2 pass.

- [x] **Step 5: Run static verification**

```bash
env PYTHONPATH=src .venv/bin/python -m compileall -q src tests experiments
git diff --check
git status --short
```

Expected: compile and whitespace checks succeed; status contains only intended milestone files plus the user-owned untracked `ring_pst_final_certificate.md`.

- [x] **Step 6: Commit the documentation and release gate**

```bash
git add docs/current_mathematical_model.md docs/project_log/2026-07-06-evidence-and-roadmap.md docs/superpowers/specs/2026-07-11-trans-power-systems-experiment-design.md docs/superpowers/specs/2026-07-12-factorized-pst-selector-design.md docs/superpowers/plans/2026-07-12-factorized-multi-pst-implementation.md src/pst_decomp/readiness_registry_publication.py tests/test_readiness.py tests/test_theory_mainline_closure.py
git commit -m "docs: record factorized Kocuk Luo gate"
```

- [x] **Step 7a: Record the budgeted case30 B0+B2 pilot**

The immutable pilot is stored at
`results/experiments/pglib_case30_pst2_comparators_pilot.json/.md`. Its
configured `300 s` placement solve returned `TIME_LIMIT_WITH_SOLUTION`; the
physically audited feasible incumbent ranks cycle branches `0` and `17` but is
not global placement truth. B0 reuses that solve without an extra model solve,
with UB `8208.515471225433` and LB `8198.369446346713`. B2 is one factorized
model with width `6` versus analytical domain `9`, `24` local copies, `7`
anchors, and `56` pOBBT cuts; its LB is `6662.150917039288` and time-limited AC
recovery gives UB `8208.515471225433`, leaving a `PARTIAL` row at `18.838541%`.
The recorded zero tap is not an optimal or nonzero-tap claim. Thus strict
case30 exactness and B1 remain open, and the pilot is negative scale evidence.

The follow-on referenced B5 anytime artifact is stored at
`results/experiments/pglib_case30_pst2_comparators_referenced-b5.json/.md`.
It evaluates six root-only oracles without Cartesian materialization and
selects nonzero feasible tap `(1,-1)` with AC UB `8013.706667091434`, LB
`6658.844322714258`, and `16.906812%` gap. It records `12` numerical OBBT
failures out of `984` auxiliary solves; those failures keep the original valid
bounds. This advances Step 7a anytime evidence but does not close Step 7b.
It is not an exactness claim.

The first strict B1 sweep is stored at
`results/experiments/pglib_case30_pst2_comparators_referenced-b1-60s.json/.md`.
Nine physically valid per-tap AC rows give best feasible `(1,-1)`, UB
`8013.706667091434`, global LB `7997.908006444755`, and `0.197145%` gap. This
does not meet the declared `0.1%` objective threshold, so top-level truth
remains null. Bound dominance leaves only the three `(+1,*)` taps for Step 7b
refinement.

The `300 s` candidate-only refinement at
`results/experiments/pglib_case30_pst2_truth_refinement_300s.json/.md` reuses
the six excluded parent bounds and improves the combined full-domain LB to
`8003.141655940064`. The resulting `0.131837%` gap remains above the `0.1%`
Step 7b objective threshold. All three `(+1,*)` taps also remain strict
identity survivors because the rival LBs do not exceed the best UB. Exactness
therefore remains open on both the continuous-value and discrete-tap gates.

- [ ] **Step 7b: Close strict case30 exactness**

Require an `OPTIMAL`, physically audited placement baseline and a strict B1
truth audit before labeling case30 complete or running the full B0-B5-M matrix.

## Completion Rule

This plan is complete only when the implementation passes Tasks 1-8, the two-PST artifact is regenerated from the factorized active path, and the mathematical model and project log match the executed code. It does not complete the TPWRS publication program: case30, case57+, DRO, ablation, repetitions, statistics, and reviewer simulation remain subsequent experiment milestones.
