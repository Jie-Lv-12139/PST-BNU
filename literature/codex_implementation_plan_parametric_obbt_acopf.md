# 实施计划书：参数化 OBBT + 空间分支析取的两阶段分布鲁棒 AC-OPF 分解框架

> 面向 Codex 的工程实施说明。本文档既给出可执行的软件架构，也包含数学自审结论。默认实现目标是“先做一个可验证的研究原型”，而不是一开始就追求大规模工业级性能。

---

## 0. 项目目标

实现一个两阶段分布鲁棒优化原型：

- 第一阶段主问题只包含离散决策变量 `y` 和 recourse 上图变量 `eta`。
- 第二阶段情景子问题是含环网 AC 潮流的非凸 recourse 问题。
- 第二阶段通过矩阵子式 SOCP 松弛、环割平面、参数化 OBBT 割和空间分支定界生成有效下界。
- 子问题信息不直接把 `x, c, s, theta` 放入主问题，而是通过情景最优性割和分布鲁棒聚合割进入主问题。
- 算法支持两种模式：
  - `exact_oracle=True`：每个 incumbent `y^k` 下的二阶段子问题求到全局最优，理论上可继承有限收敛型结论。
  - `exact_oracle=False`：只做根节点或部分空间分支，生成的主问题割仍然有效，但通常不在当前 `y^k` 处紧；这是 practical anytime 版本。

---

## 1. 数学框架

### 1.1 第一阶段主问题

令第一阶段变量为

```math
y \in \mathcal Y \subseteq \{0,1\}^{n_y}.
```

情景集合为

```math
\Omega=\{1,\ldots,N_\omega\}.
```

分布模糊集为

```math
\mathcal P \subseteq \Delta_\Omega
=\left\{p\in\mathbb R_+^{N_\omega}:\sum_{\omega\in\Omega}p_\omega=1\right\}.
```

目标问题为

```math
\min_{y\in\mathcal Y}
\left\{
 d^\top y+
 \max_{p\in\mathcal P}\sum_{\omega\in\Omega}p_\omega Q_\omega(y)
\right\}.
```

主问题第 `k` 轮写成

```math
\begin{aligned}
\min_{y,\eta}\quad & d^\top y+\eta\\
\text{s.t.}\quad
& y\in\mathcal Y,\\
& \eta \geq a^\ell{}^\top y+b^\ell,
\qquad \ell=1,\ldots,k-1.
\end{aligned}
```

其中每条主问题割来自一次子问题求解和最坏分布聚合。

---

### 1.2 第二阶段 AC recourse 问题

对每个情景 `omega`，第二阶段变量包括

```math
x^\omega=(p^{g,\omega},q^{g,\omega},c^\omega,s^\omega,\theta^\omega,\ldots).
```

其中

```math
c_{ij}^\omega = \Re(X_{ij}^\omega),
\qquad
s_{ij}^\omega = -\Im(X_{ij}^\omega).
```

真实 recourse 函数为

```math
Q_\omega(y)
=
\min_{x^\omega}
\left\{
q_\omega^\top x^\omega:
 x^\omega\in\mathcal F_\omega^{AC}(y)
\right\}.
```

`F_omega^AC(y)` 是真实非凸 AC 潮流可行域，包含：

- 功率平衡；
- 电压幅值上下界；
- 发电上下界；
- 线路容量；
- 相角差界；
- rank-one / minor 约束；
- 环网相位一致性。

矩阵子式思想中，rank-one 约束可以通过所有 `2 x 2` 子式为零刻画。Type 1 对应边，Type 2/3 对应 3-环和 4-环，也对应环路相角一致性。

---

### 1.3 SOCP 外近似

构造 SOCP 外近似集合

```math
\mathcal F_\omega^{AC}(y)
\subseteq
\mathcal R_\omega(y).
```

`R_omega(y)` 包括：

```math
c_{ij}^2+s_{ij}^2\leq c_{ii}c_{jj},
```

边割平面 `EC`，反正切包络 `AT`，环割平面，变量界，功率平衡，线路容量和其他线性/SOCP 约束。

为便于对偶推导，把一个节点或根节点的松弛抽象为

```math
\mathcal R(y)=\{x: A x \succeq_K b-B y\}.
```

等价地，

```math
Ax+By-b\in K.
```

---

## 2. 参数化 OBBT 割

### 2.1 普通 OBBT 的问题

普通 OBBT 在固定 incumbent `y^k` 下求

```math
\underline z_j(y^k)=\min\{e_j^\top x:x\in\mathcal R(y^k)\},
```

```math
\bar z_j(y^k)=\max\{e_j^\top x:x\in\mathcal R(y^k)\}.
```

这只给当前 `y^k` 下的常数界。除非证明该常数界对所有 `y in Y` 有效，否则不能把它作为全局主问题割的一部分。

---

### 2.2 参数化下界 OBBT 割

对变量

```math
z_j=e_j^\top x
```

求值函数

```math
\underline z_j(y)=
\min\{e_j^\top x:Ax\succeq_K b-By\}.
```

若存在对偶可行解

```math
\lambda\in K^*,
\qquad
A^\top\lambda=e_j,
```

则对所有满足 `Ax >=_K b-By` 的 `x` 都有

```math
e_j^\top x
=\lambda^\top A x
\geq
\lambda^\top(b-By).
```

因此得到参数化下界割：

```math
\boxed{
z_j\geq \lambda^\top b-\lambda^\top B y.
}
```

写成标准形式：

```math
\boxed{
z_j\geq \alpha_j^\top y+\beta_j,
}
```

其中

```math
\alpha_j=-B^\top\lambda,
\qquad
\beta_j=\lambda^\top b.
```

---

### 2.3 参数化上界 OBBT 割

上界通过最小化 `-z_j` 得到。若存在

```math
\mu\in K^*,
\qquad
A^\top\mu=-e_j,
```

则

```math
-e_j^\top x
=\mu^\top A x
\geq
\mu^\top(b-By).
```

因此

```math
\boxed{
z_j\leq -\mu^\top b+\mu^\top B y.
}
```

写成标准形式：

```math
\boxed{
z_j\leq \bar\alpha_j^\top y+\bar\beta_j.
}
```

其中

```math
\bar\alpha_j=B^\top\mu,
\qquad
\bar\beta_j=-\mu^\top b.
```

---

### 2.4 参数化 OBBT 割的统一形式

所有 pOBBT 割都要统一成

```math
R y+Q x\geq s.
```

例如

```math
z_j\geq \alpha_j^\top y+\beta_j
```

等价于

```math
e_j^\top x-\alpha_j^\top y\geq \beta_j.
```

而

```math
z_j\leq \bar\alpha_j^\top y+\bar\beta_j
```

等价于

```math
-e_j^\top x+\bar\alpha_j^\top y\geq -\bar\beta_j.
```

这些割可以进入二阶段节点松弛，并通过节点对偶乘子影响最终主问题割。

---

## 3. 空间分支和叶节点析取

### 3.1 分支变量

空间分支只在 `c_ij` 或 `s_ij` 上做二分。

给定节点盒子

```math
B=[\ell,u],
```

若对变量 `z_j` 二分，取

```math
m=\frac{\ell_j+u_j}{2}.
```

生成两个子盒：

```math
B_1=B\cap\{z_j\leq m\},
\qquad
B_2=B\cap\{z_j\geq m\}.
```

它们满足

```math
B=B_1\cup B_2.
```

因此真实 AC 可行域被完整覆盖：

```math
\mathcal F_\omega^{AC}(y)\cap B
=
\left(\mathcal F_\omega^{AC}(y)\cap B_1\right)
\cup
\left(\mathcal F_\omega^{AC}(y)\cap B_2\right).
```

注意：这是对真实 AC 可行域的析取覆盖，不是对父节点 SOCP 松弛域的覆盖。

---

### 3.2 叶节点集合

对 incumbent `y^k` 和情景 `omega`，空间分支树叶节点集合为

```math
\mathcal L(y^k,\omega).
```

每个叶节点 `v` 对应一个 `c,s` 变量盒

```math
B_v^{k\omega}.
```

要求：

```math
B^\omega=\bigcup_{v\in\mathcal L(y^k,\omega)}B_v^{k\omega}.
```

因此

```math
\mathcal F_\omega^{AC}(y)
=
\bigcup_{v\in\mathcal L(y^k,\omega)}
\left(\mathcal F_\omega^{AC}(y)\cap B_v^{k\omega}\right).
```

---

### 3.3 叶节点局部 SOCP 松弛

每个叶节点构造

```math
\mathcal R_{v\omega}^k(y)
```

并要求

```math
\boxed{
\mathcal F_\omega^{AC}(y)\cap B_v^{k\omega}
\subseteq
\mathcal R_{v\omega}^k(y),
\qquad \forall y\in\mathcal Y.
}
```

节点松弛可以包含：

- 基础 AC SOCP 松弛；
- 节点常数盒子 `B_v^{komega}`；
- 基于该盒子重新计算的 `EC` 和 `AT`；
- 对该节点有效的环割平面；
- 全局或节点局部的参数化 OBBT 割；
- 其他对该节点真实 AC 析取项有效的割。

---

## 4. 节点对偶下界和情景析取割

### 4.1 节点值函数

定义节点 SOCP 松弛值函数

```math
\phi_{v\omega}^k(y)
=
\min\{q_\omega^\top x^\omega:x^\omega\in\mathcal R_{v\omega}^k(y)\}.
```

由于 `R` 是外近似，

```math
\phi_{v\omega}^k(y)
\leq
\min\{q_\omega^\top x^\omega:x^\omega\in\mathcal F_\omega^{AC}(y)\cap B_v^{k\omega}\}.
```

如果节点 SOCP 满足强对偶，则对偶解给出仿射下界

```math
\boxed{
\phi_{v\omega}^k(y)
\geq R_v^{k\omega\top}y+S_v^{k\omega}.
}
```

---

### 4.2 叶节点上图集合

对每个叶节点定义

```math
E_v^{k\omega}
=
\left\{(\eta^\omega,y):
\eta^\omega\geq R_v^{k\omega\top}y+S_v^{k\omega},
\ y\in\mathcal V'
\right\},
```

其中

```math
\mathcal V'=\{y: Fy\geq a,\ 0\leq y\leq 1\}.
```

令

```math
\Pi^{k\omega}
=
\bigcup_{v\in\mathcal L(y^k,\omega)}E_v^{k\omega}.
```

只要

```math
\eta^\omega\geq Q_\omega(y),
```

则

```math
(\eta^\omega,y)\in\Pi^{k\omega}.
```

因此，任意对 `conv(Pi^{komega})` 有效的线性不等式都是情景 recourse 的有效下界。

---

### 4.3 CGLP 生成情景割

生成情景割

```math
\boxed{
\eta^\omega\geq \lambda^{k\omega\top}y+\zeta^{k\omega}.
}
```

使用以下 CGLP：

```math
\begin{aligned}
\max_{\lambda,\zeta,\{\sigma_v,\gamma_v\}}
\quad & \lambda^\top y^k+\zeta\\
\text{s.t.}\quad
& \lambda-R_v^{k\omega}+F^\top\sigma_v-\gamma_v\leq 0,
\qquad \forall v,\\
& \zeta-\sigma_v^\top a-S_v^{k\omega}+\gamma_v^\top\mathbf 1\leq 0,
\qquad \forall v,\\
& \sigma_v\geq0,
\quad
\gamma_v\geq0.
\end{aligned}
```

输出 `lambda^{komega}, zeta^{komega}`。

---

## 5. 分布鲁棒聚合割

当前情景割为

```math
Q_\omega(y)
\geq
\lambda^{k\omega\top}y+\zeta^{k\omega}.
```

求当前最坏分布

```math
p^k\in
\arg\max_{p\in\mathcal P}
\sum_{\omega\in\Omega}p_\omega
\left(\lambda^{k\omega\top}y^k+\zeta^{k\omega}\right).
```

加入主问题聚合割：

```math
\boxed{
\eta
\geq
\sum_{\omega\in\Omega}p_\omega^k\lambda^{k\omega\top}y
+
\sum_{\omega\in\Omega}p_\omega^k\zeta^{k\omega}.
}
```

该割只含 `y` 和 `eta`，不含二阶段 AC 变量。

---

## 6. 代码架构建议

### 6.1 目录结构

```text
project/
  README.md
  requirements.txt
  configs/
    default.yaml
    small_test.yaml
  src/
    main.py
    data/
      ac_case_loader.py
      scenario_builder.py
    master/
      master_model.py
      ambiguity.py
      cuts.py
    subproblem/
      ac_socp_model.py
      root_relaxation.py
      spatial_tree.py
      node_relaxation.py
      obbt.py
      parametric_obbt.py
      cycle_cuts.py
      dual_extract.py
    disjunction/
      cglp.py
      epigraph.py
    algorithm/
      decomposition.py
      budget_policy.py
    utils/
      logging.py
      numerics.py
      validation.py
  tests/
    test_parametric_obbt_signs.py
    test_cglp_two_leaf.py
    test_leaf_coverage.py
    test_master_cut_validity_small_enum.py
    test_no_fixed_y_bounds_in_global_cuts.py
```

---

### 6.2 核心数据结构

```python
@dataclass
class MasterCut:
    alpha: np.ndarray   # coefficient of y
    beta: float         # constant
    source: str         # e.g. "aggregated_scenario_cut"
    metadata: dict
```

```python
@dataclass
class ParametricOBBTCut:
    sense: Literal[">=", "<="]
    var_name: str
    y_coeff: np.ndarray
    rhs_const: float
    scope: Literal["global", "node"]
    scenario: int
    node_id: Optional[int]
    source_dual_status: str
```

```python
@dataclass
class SpatialNode:
    node_id: int
    parent_id: Optional[int]
    bounds: dict[str, tuple[float, float]]  # for c_ij, s_ij
    ec_at_updated: bool
    local_cuts: list
    parametric_obbt_cuts: list[ParametricOBBTCut]
    lb_at_yk: Optional[float]
    dual_cut_R: Optional[np.ndarray]
    dual_cut_S: Optional[float]
    status: str
```

```python
@dataclass
class ScenarioCut:
    omega: int
    lam: np.ndarray
    zeta: float
    leaf_count: int
    exact: bool
    diagnostics: dict
```

---

## 7. 实施阶段

### Phase 0：最小可运行骨架

目标：跑通分解框架，不接入完整 ACOPF。

任务：

1. 实现 `MasterModel`：
   - 输入 `Y` 约束和已有 `MasterCut`。
   - 输出 incumbent `y^k, eta^k`。

2. 实现 toy recourse oracle：
   - 小型 SOCP/LP recourse。
   - 手工生成两个叶节点。
   - 手工生成节点仿射下界。

3. 实现 CGLP：
   - 输入多个 `(R_v, S_v)`。
   - 输出 `(lambda, zeta)`。

4. 实现 ambiguity oracle：
   - 支持 nominal distribution。
   - 支持 total variation ambiguity set。

验收：

- 小型两阶段问题可枚举全部 `y` 验证最优性。
- 主问题割对所有枚举 `y` 有效。

---

### Phase 1：参数化 OBBT 割模块

目标：实现 pOBBT 的对偶割生成。

任务：

1. 设计抽象 conic relaxation 接口：

```python
class ConicRelaxation:
    def solve_obbt_min(self, var_name, y_fixed) -> OBBTResult: ...
    def solve_obbt_max(self, var_name, y_fixed) -> OBBTResult: ...
    def extract_dual_for_param_cut(self, result) -> ParametricOBBTCut: ...
```

2. 对 LP/SOCP 测试模型验证符号：

下界割：

```math
z_j\geq \lambda^\top b-\lambda^\top B y.
```

上界割：

```math
z_j\leq -\mu^\top b+\mu^\top B y.
```

3. 只把 `ParametricOBBTCut` 加入子问题，不要把固定 `y^k` 下的常数 OBBT 界加入全局 master cut。

验收：

- `test_parametric_obbt_signs.py` 通过。
- 枚举多个 `y`，检查 pOBBT 割不切掉真实可行点。

---

### Phase 2：AC SOCP 根节点

目标：实现 Kocuk-Dey-Sun 风格的 root SOCP 松弛。

任务：

1. 从 MATPOWER/PGLib case 构建：
   - bus set `B`；
   - line set `L`；
   - generator set `G`；
   - admittance data；
   - voltage bounds；
   - thermal limits；
   - angle bounds。

2. 构建变量：
   - `p_g[i]`, `q_g[i]`；
   - `c_ii[i]`；
   - `c_ij[i,j]`, `s_ij[i,j]`；
   - `theta[i]`。

3. 加入约束：
   - active/reactive power balance；
   - voltage bounds；
   - generator bounds；
   - line flow SOCP；
   - edge SOCP；
   - EC；
   - AT；
   - angle difference bounds；
   - existing cycle cuts；
   - pOBBT cuts。

4. 输出：
   - objective lower bound；
   - primal relaxation solution；
   - duals needed for node affine recourse cuts。

验收：

- 在小型 case 上 root SOCP 可解。
- 输出 `c,s,theta` 并计算最大相角残差。

---

### Phase 3：环割平面模块

目标：实现简单版环割，先支持有限环集合。

任务：

1. 构造 cycle basis。
2. 对每个 cycle 构造 McCormick relaxation `M_C`。
3. 实现 separation oracle：
   - MVP 可以先只检查预生成线性割；
   - 之后实现 `SEP(M_C^D)` 或 SDP cycle separation。
4. 新割存入节点 `local_cuts`。

验收：

- 给定违反点，可以生成 `alpha^T[c;s] >= beta`。
- 割只依赖 `c,s`，并标记适用的 node box。

---

### Phase 4：空间分支树

目标：实现 budgeted spatial branch-and-cut 子问题 oracle。

分支规则：

```math
(i,j)=\arg\max_{(i,j)\in\mathcal L}
\left|
\theta_j-\theta_i-\arctan(s_{ij}/c_{ij})
\right|.
```

在 `c_ij` 和 `s_ij` 中选择离边界较远者二分。

节点选择：

```math
v=\arg\min_{u\in\text{open list}} LB_u.
```

任务：

1. 实现 `SpatialTree`。
2. 每个节点保存：
   - constant branch bounds；
   - EC/AT update data；
   - local valid cuts；
   - node relaxation solution；
   - node dual affine cut `(R_v,S_v)`。
3. 支持节点预算：
   - `max_nodes`；
   - `max_depth`；
   - `time_limit`；
   - `gap_target`。
4. 重要：即使某个节点因 `LB >= incumbent_UB` 被当前 `y^k` 子问题剪枝，也要作为 terminal leaf 记录其 box 和 dual lower-bound information。不要从 CGLP 的 leaf list 中直接删除。

验收：

- 叶节点 boxes 覆盖初始 box。
- `test_leaf_coverage.py` 通过。
- partial tree 也能输出 scenario cut。

---

### Phase 5：叶节点 CGLP 和情景割

目标：将叶节点 `(R_v,S_v)` 变成情景割。

任务：

1. 对每个叶节点构造

```math
E_v^{k\omega}=
\{(\eta^\omega,y):\eta^\omega\geq R_v^\top y+S_v,
\ y\in\mathcal V'\}.
```

2. 实现 CGLP：

```math
\max \lambda^\top y^k+\zeta
```

subject to

```math
\lambda-R_v+F^\top\sigma_v-\gamma_v\leq0,
```

```math
\zeta-\sigma_v^\top a-S_v+\gamma_v^\top\mathbf 1\leq0.
```

3. 输出 `ScenarioCut(omega, lam, zeta, leaf_count, exact)`。

验收：

- two-leaf toy example 可复现手工结果。
- 枚举小规模 `Y` 验证 `lambda^T y+zeta <= Q_omega(y)`。

---

### Phase 6：最坏分布和主问题聚合割

任务：

1. 实现 ambiguity set：
   - nominal；
   - total variation；
   - Wasserstein LP 版本可后置。

2. 给定情景 cut 值

```math
v_\omega^k=\lambda^{k\omega\top}y^k+\zeta^{k\omega},
```

求

```math
p^k\in\arg\max_{p\in\mathcal P}\sum_\omega p_\omega v_\omega^k.
```

3. 聚合主问题割：

```math
\eta\geq
\sum_\omega p_\omega^k\lambda^{k\omega\top}y
+
\sum_\omega p_\omega^k\zeta^{k\omega}.
```

验收：

- `p^k` 满足 ambiguity constraints。
- 聚合割对枚举 `Y` 有效。

---

### Phase 7：完整 outer loop

伪代码：

```python
cuts = []
for k in range(max_iters):
    yk, etak, LB = solve_master(cuts)

    scenario_cuts = []
    feasible_costs = []

    for omega in active_scenarios(yk):
        root_result = solve_root_socp(yk, omega)
        pobbt_cuts = generate_selective_parametric_obbt(yk, omega, root_result)
        tree = solve_budgeted_spatial_tree(yk, omega, pobbt_cuts)
        scen_cut = generate_scenario_cut_by_cglp(yk, omega, tree.leaves)
        scenario_cuts.append(scen_cut)
        feasible_costs.append(tree.best_feasible_cost)

    pk = solve_worst_case_distribution(yk, scenario_cuts)
    master_cut = aggregate_scenario_cuts(pk, scenario_cuts)
    cuts.append(master_cut)

    UB = update_upper_bound(yk, pk, feasible_costs)
    if (UB - LB) / max(1.0, abs(UB)) <= tolerance:
        break
```

---

## 8. 性能策略

### 8.1 不要全量 pOBBT

只对候选变量集合做 pOBBT：

```math
\mathcal J_{k\omega}
\subseteq
\{c_{ij}^\omega,s_{ij}^\omega:(i,j)\in\mathcal L\}.
```

推荐 score：

```math
\operatorname{score}_{ij}^{k\omega}
=
p_\omega^k
\cdot
\left|
\theta_j-\theta_i-\arctan(s_{ij}/c_{ij})
\right|
\cdot
\left[(\bar c_{ij}-\underline c_{ij})+(\bar s_{ij}-\underline s_{ij})\right].
```

只选 top `B_OBBT`。

---

### 8.2 不要所有情景都深度空间分支

定义 active scenarios：

```math
\Omega_k^{active}
=\{\omega:p_\omega^k>\tau_p\}
\cup
\{\omega:g_{root,\omega}^k>\tau_g\}
\cup
\{\omega:r_{angle,\omega}^k>\tau_r\}.
```

active 情景做 deeper branch，其他只做 root 或 shallow tree。

---

### 8.3 partial tree 仍然有效

只要 partial tree 的 leaves 覆盖初始变量盒，由 leaves 生成的情景割仍然有效。

区别：

```math
\lambda^{k\omega\top}y^k+\zeta^{k\omega}
\leq Q_\omega(y^k)
```

可能严格小于，不一定 tight。

---

### 8.4 cut reuse

pOBBT 割若对所有 `y in Y` 有效，则跨迭代复用。

维护：

```python
pobbt_cut_pool[omega].append(cut)
```

新一轮子问题先加载已有全局 pOBBT cuts，再生成 violated/new cuts。

---

## 9. 数学自审：必须满足的条件

### 9.1 主问题割方向

问题是最小化。

主问题割必须是 recourse 的下估计：

```math
\eta\geq \text{valid lower bound of worst-case recourse}.
```

不能加入上估计型割。

---

### 9.2 pOBBT 割符号

若松弛写成

```math
Ax\succeq_K b-By,
```

则：

下界割：

```math
A^\top\lambda=e_j,
\lambda\in K^*
\quad\Rightarrow\quad
z_j\geq \lambda^\top b-\lambda^\top B y.
```

上界割：

```math
A^\top\mu=-e_j,
\mu\in K^*
\quad\Rightarrow\quad
z_j\leq -\mu^\top b+\mu^\top B y.
```

这是最容易写反的地方。

---

### 9.3 固定 `y^k` 的 OBBT 常数界不能直接进入主问题

危险写法：

```math
c_{ij}\geq 0.95
```

如果这个界只在 `y=y^k` 下成立，就不能作为对所有 `y` 有效的 cut。

安全写法：

```math
c_{ij}\geq \alpha^\top y+\beta.
```

或者只把固定界用于当前子问题求解，不参与全局 CGLP/主问题割生成。

---

### 9.4 叶节点 boxes 必须覆盖真实 AC 可行域

CGLP 使用的 leaf list 必须满足：

```math
B^\omega=\bigcup_{v\in\mathcal L}B_v^{k\omega}.
```

不能只保留“看起来有希望”的节点，否则析取割可能无效。

---

### 9.5 被当前 `y^k` 剪枝的节点不能随便丢掉

如果节点因为当前 incumbent 下的 `LB_v >= UB` 被剪枝，它仍然是空间 partition 的一部分。

处理方式：

- 仍将其记录为 terminal leaf；
- 保存其节点对偶下界；
- 让它参与 CGLP。

否则对其他 `y` 可能漏掉真实 recourse 解。

---

### 9.6 节点不可行问题

若某节点在固定 `y^k` 下 infeasible，不能自动认为对所有 `y` infeasible。

可选解决方案：

1. 引入高惩罚 load shedding / slack，保证 complete recourse 和节点可行。
2. 若要生成 feasibility cut，必须证明 infeasibility 对所有 `y` 有效。
3. 对没有可用对偶的 infeasible node，不能直接用于 CGLP。

建议 MVP 使用 slack 保证子问题始终可行有界。

---

### 9.7 强对偶条件

节点 SOCP 需要强对偶才能可靠提取仿射下界。

实现上：

- 检查 solver dual status。
- 对数值不稳定的节点不生成 cut。
- 可加入人工 slack 保证 Slater-like 条件。

---

### 9.8 第一阶段变量进入子问题的方式必须是仿射的

安全形式：

```math
Ax\succeq_K b-By.
```

危险形式：

```math
y_i c_{ij},
\quad
y_i s_{ij},
\quad
y_i p_i^g.
```

若出现乘积，必须先 reformulate：

- big-M；
- indicator；
- perspective；
- 额外析取；
- 或其他 MISOCP-safe 表述。

不要直接把双线性 `y*x` 放进 pOBBT 对偶推导。

---

### 9.9 EC/AT 更新的有效性

在节点盒子 `B_v` 上重新计算 `EC` 和 `AT` 是安全的，因为它们是该盒子上对真实 minor/arctangent 关系的有效外近似。

但前提是：

- 节点盒子是常数 box；
- 不依赖固定 `y^k` 的非全局 OBBT 常数界；
- 若使用 pOBBT 给出的仿射变量界，不要直接代入 EC/AT 公式生成非线性系数，除非另行证明有效。

MVP 建议：

- EC/AT 使用 constant branch bounds；
- pOBBT 作为额外线性割单独加入。

---

### 9.10 finite convergence 的表述

只有在以下条件同时成立时，才声称有限收敛：

1. 第一阶段 `Y` 是有限二进制集合；
2. 每个 incumbent `y^k` 下每个情景子问题求到全局最优；
3. 每个节点 SOCP 对偶下界有效且 strong duality 成立；
4. 最坏分布问题可精确求解；
5. 生成的情景割在 `y^k` 处 tight。

如果使用 partial spatial tree，只能声称：

```text
valid anytime lower-bounding decomposition;
more branching yields stronger cuts;
finite convergence proof does not directly apply.
```

---

## 10. 最小实验计划

### Experiment A：toy conic recourse

目的：验证主问题、pOBBT、CGLP、ambiguity aggregation。

- 2 个 binary first-stage variables。
- 2 到 4 个 scenarios。
- 每个 scenario 有一个小 LP/SOCP recourse。
- 枚举所有 `y` 得到真值。

验收：

- cut 对所有 `y` 有效。
- exact oracle 下 finite termination。

---

### Experiment B：单情景小型 ACOPF root-only

目的：验证 AC SOCP root relaxation 和 dual cut extraction。

- 小型 3-bus 或 5-bus case。
- 固定 `y`。
- 只求 root SOCP。

验收：

- root lower bound 正常。
- 相角残差可计算。
- 若有局部可行 AC 解，可报告 gap。

---

### Experiment C：单情景小型 ACOPF partial spatial tree

目的：验证空间分支、叶节点覆盖和 CGLP。

- 限制 `max_nodes=5` 或 `max_depth=2`。
- 输出 leaf boxes。
- 生成 scenario cut。

验收：

- leaf coverage test 通过。
- cut 生成成功。
- partial cut 有效但不一定 tight。

---

### Experiment D：多情景 DR-ACOPF prototype

目的：跑通完整流程。

- 2 到 5 个 scenarios。
- 2 到 5 个 binary `y`。
- TV ambiguity set。
- root-only / partial-tree 两种模式比较。

报告：

- master iterations；
- scenario time percentage；
- number of pOBBT cuts；
- number of spatial nodes；
- lower bound / upper bound / gap；
- active scenario set。

---

## 11. 需要 Codex 特别避免的错误

1. 不要把固定 `y^k` 下的 OBBT 常数界当成全局 cut。
2. 不要删除空间树中被 bound 剪枝的 terminal node；它仍然是 partition leaf。
3. 不要用不完整 leaf set 做 CGLP，除非能证明剩余区域不含任何真实可行解。
4. 不要从 infeasible 或 dual infeasible 的节点提取 cut。
5. 不要把 pOBBT cut 的上下界符号写反。
6. 不要声称 partial-tree 版本有限收敛。
7. 不要让第一阶段变量与 AC 连续变量直接相乘，除非有专门 reformulation。
8. 不要把节点局部 pOBBT cut 当成 global pOBBT cut 复用到所有节点。
9. 不要用 EC/AT 的 fixed-y tightened bounds 更新全局 CGLP 节点模型。
10. 不要忘记用实际可行 recourse 解更新 upper bound；SOCP lower bound 不能作为 UB。

---

## 12. 推荐实现顺序

1. `MasterModel` + `MasterCut`。
2. `AmbiguityOracle`。
3. toy scenario oracle。
4. CGLP module。
5. pOBBT sign unit tests。
6. AC root SOCP。
7. pOBBT on AC variables `c,s`。
8. spatial tree partial branching。
9. leaf-based scenario CGLP。
10. complete outer loop。
11. budget policy。
12. logging and diagnostics。

---

## 13. 日志和诊断指标

每轮主问题记录：

```text
iteration, LB, UB, gap, y, eta, master_time
```

每个情景记录：

```text
omega, p_weight, root_LB, best_feasible_UB, root_gap,
max_angle_residual, num_pobbt_cuts, num_nodes, num_leaves,
scenario_cut_value_at_yk, exact_oracle_flag, subproblem_time
```

每个节点记录：

```text
node_id, parent_id, depth, branch_var, bounds, LB,
max_angle_residual, num_local_cuts, num_pobbt_cuts,
solver_status, dual_status
```

---

## 14. 研究论文中可写的贡献点

1. 提出 AC recourse 的参数化 OBBT 割：

```math
c_{ij}^\omega\geq \alpha^\top y+\beta,
\quad
c_{ij}^\omega\leq \bar\alpha^\top y+\bar\beta,
```

```math
s_{ij}^\omega\geq \gamma^\top y+\delta,
\quad
s_{ij}^\omega\leq \bar\gamma^\top y+\bar\delta.
```

2. 将 Kocuk-Dey-Sun 的 minor-SOCP 空间分支树解释为第二阶段 AC 可行域的空间析取覆盖。
3. 将 leaf-node SOCP dual cuts 嵌入 Luo-Mehrotra 型情景上图析取 CGLP。
4. 给出 partial-tree 仍有效但不 tight 的 anytime 理论。
5. 提出 active-scenario + selective-pOBBT + budgeted-spatial-branching 的计算策略。

---

## 15. 数学自审结论

当前方案在数学上可以自洽，但必须采用以下精确表述：

```text
本方法不把父节点 SOCP 松弛域做析取；它对真实 AC 可行域所在的 c,s 变量盒做完整空间析取，并在每个析取项上构造有效 SOCP 外近似。参数化 OBBT 割作为 (y,x)-空间全局有效或节点局部有效不等式进入二阶段节点模型；随后通过节点对偶、叶节点上图并集和 CGLP 生成情景 recourse 下界，再由最坏分布聚合为主问题最优性割。
```

必须特别注意：

```text
固定 y^k 下的非参数化 OBBT 界不能直接进入全局 master cut；
空间分支树的 leaf list 必须覆盖原始 c,s 变量盒；
partial tree cut 有效但不保证 tight；
有限收敛只在 exact oracle 条件下声明。
```

如果实现严格遵守这些限制，则数学上没有明显硬伤。最容易被攻击的点不是有效性，而是计算速度。因此实现必须从一开始支持 budgeted / anytime 策略。
