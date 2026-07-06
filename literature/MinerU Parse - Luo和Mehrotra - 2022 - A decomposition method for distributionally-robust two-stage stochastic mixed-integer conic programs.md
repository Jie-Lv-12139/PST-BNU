FULL LENGTH PAPER Series B

![](images/bc101cbd2d4a13c615bed93c3b59ceafacbc4cb31464c090270b422fe3611485.jpg)

# A decomposition method for distributionally-robust two-stage stochastic mixed-integer conic programs

Fengqiao Luo1 · Sanjay Mehrotra1

Received: 11 November 2019 / Accepted: 11 March 2021 / Published online: 5 June 2021   
© Springer-Verlag GmbH Germany, part of Springer Nature and Mathematical Optimization Society 2021

## Abstract

We develop a decomposition algorithm for distributionally-robust two-stage stochastic mixed-integer convex conic programs, and its important special case of distributionallyrobust two-stage stochastic mixed-integer second order conic programs. This generalizes the algorithm proposed by Sen and Sherali [Mathematical Programming 106(2): 203–223, 2006]. We show that the proposed algorithm is finitely convergent if the second-stage problems are solved to optimality at incumbent first stage solutions, and solution to an optimization problem to identify worst-case probability distribution is available. The second stage problems can be solved using a branch and cut algorithm, or a parametric cuts based algorithm presented in this paper. The decomposition algorithm is illustrated with an example. Computational results on a stochastic programming generalization of a facility location problem show significant solution time improvements from the proposed approach. Solutions for many models that are intractable for an extensive form formulation become possible. Computational results also show that for the same amount of computational effort the optimality gaps for distributionally robust instances and their stochastic programming counterpart are similar.

Keywords Distributionally robust optimization Two-stage stochastic mixed-integer second-order-cone programming Two-stage stochastic mixed-integer conic programming Disjunctive programming Stochastic facility location

Mathematics Subject Classification 90C10 90C11 90C15 90C17 90C22 90C90

## 1 Introduction

We consider the following distributionally robust two-stage stochastic mixed-integer conic program:

$$
\begin{array} { r l } & { \underset { y } { \operatorname* { m i n } } c ^ { \top } y + \underset { P \in \mathcal { P } } { \operatorname* { m a x } } \mathbb { E } _ { P } [ Q ( y , \xi ) ] } \\ & { } \\ & { \mathrm { s . t . } F y \geq a , } \\ & { \qquad y \in \mathcal { K } _ { 1 } \cap \mathcal { B } , } \end{array}\tag{DR-TSS-MICP}
$$

where y are the first-stage decision variables that are pure-binary, i.e., $B : = \{ 0 , 1 \} ^ { l _ { 0 } }$ and $\mathcal { K } _ { 1 } \subseteq \mathbb { R } ^ { l _ { 0 } }$ is a convex cone in the Euclidian space, $\boldsymbol { F } \in \mathbb { R } ^ { m \times l _ { 0 } }$ is a matrix, and $a \in \mathbb { R } ^ { m }$ is a vector. We let $\mathcal { V } = \{ y \mid F y \geq a , 0 \leq y _ { j } \leq 1 , y \in \mathcal { K } _ { 1 } \}$ . The random parameters $\xi$ are assumed to have a finite support ${ \cal E } : = \{ \xi ^ { \omega } \vert \omega \in \varOmega \}$ , where $\varOmega$ is a finite set of scenarios. The probability distribution P followed by ξ is only partially specified through an ambiguity set $\mathcal { P }$ of probability distributions. Note that since $\varOmega$ is a finite set, an element in $\mathcal { P }$ can be represented as a Ω dimensional vector of probabilities. The ambiguity set $\mathcal { P }$ is allowed to be any convex set on $\mathbb { R } ^ { | \varOmega | }$ . However, we assume that the max over $\mathcal { P }$ in (DR-TSS-MICP) is attained. The recourse function $Q ( y , \xi ^ { \omega } )$ is given by the following second-stage mixed-integer conic programs:

$$
\begin{array} { r l r } {  { Q ( y , \xi ^ { \omega } ) = \operatorname* { m i n } _ { x ^ { \omega } } q ^ { \omega \top } x ^ { \omega } } } \\ & { } & { \mathrm { s . t . } \ W ^ { \omega } x ^ { \omega } \geq r ^ { \omega } - T ^ { \omega } y ^ { k } , } \\ & { } & { x _ { i } ^ { \omega } \in [ z _ { i } ^ { L \omega } , \ z _ { i } ^ { U \omega } ] \qquad \forall i \in [ l _ { 1 } + l _ { 2 } ] , } \\ & { } & { x ^ { \omega } \in { \mathcal K } _ { 2 } , \ x ^ { \omega } \in { \mathbb Z } ^ { l _ { 1 } } \times { \mathbb R } ^ { l _ { 2 } } , } \end{array}\tag{1}
$$

where $\mathcal { K } _ { 2 } \subseteq \mathbb { R } ^ { l _ { 1 } + l _ { 2 } }$ is a convex cone in the Euclidian space. The constants $z _ { i } ^ { L \omega }$ and $z _ { i } ^ { U \omega }$ are lower and upper bounds on $x _ { i } ^ { \omega }$ at scenario $\omega$ . Also, $\xi ^ { \omega } : = ( W ^ { \omega } , T ^ { \omega } , r ^ { \omega } )$ is the full representation of the random vector $\xi ^ { \omega }$ , and $W ^ { \omega } , T ^ { \omega } , r ^ { \omega }$ are appropriate matrices and vectors that are used to define the second-stage recourse problem (1). An important special case of (1) is the distributionally-robust two-stage stochastic mixed-integer second-order-cone program:

$$
\operatorname* { m i n } _ { y \in \mathcal { V } \cap \mathcal { B } } \ c ^ { \top } y + \operatorname* { m a x } _ { P \in \mathcal { P } } \mathbb { E } _ { P } [ Q ( y , \xi ^ { \omega } ) ] .\tag{DR-TSS-MISOCP}
$$

For (DR-TSS-MISOCP) the set $\mathcal { V }$ is defined by linear and second-order-cone constraints as follows:

$$
\mathcal { V } =   y \in \mathbb { R } ^ { n } |  F y \geq a , \ \| f _ { i } ^ { \top } y + g _ { i } \| _ { 2 } \leq h _ { i } ^ { \top } y + e _ { i } \ \forall i \in [ m _ { 1 } ] ,  .\tag{2}
$$

The recourse function $Q ( y , \xi ^ { \omega } )$ in case of (DR-TSS-MISOCP) is defined by the following mixed-integer second-order-cone program (MISOCP):

$$
\begin{array} { r l r } { Q ( y , \xi ^ { \omega } ) = \displaystyle { \operatorname* { m i n } _ { x ^ { \omega } } ~ q ^ { \omega \top } x ^ { \omega } } } \\ { \mathrm { s . t . } ~ \| A _ { i } ^ { \omega } x ^ { \omega } + B _ { i } ^ { \omega } y + b _ { i } ^ { \omega } \| _ { 2 } \leq g _ { i } ^ { \omega \top } x ^ { \omega } + d _ { i } ^ { \omega } } & { \forall i \in [ m ] , } \\ { W ^ { \omega } x ^ { \omega } \geq r ^ { \omega } - T ^ { \omega } y , ~ x ^ { \omega } \in \mathbb { Z } ^ { l _ { 1 } } \times { \mathbb R } ^ { l _ { 2 } } , } & \\ { x _ { i } ^ { \omega } \in [ z _ { i } ^ { L \omega } , ~ z _ { i } ^ { U \omega } ] } & { \forall i \in [ l _ { 1 } + l _ { 2 } ] , } \end{array}\tag{3}
$$

where $x ^ { \omega }$ are the second-stage decision variables for scenario $\omega$ with $l _ { 1 }$ integral and $l _ { 2 }$ continuous variables, $T ^ { \omega }$ is the technology matrix, and $W ^ { \omega }$ is the recourse matrix corresponding to scenario $\omega .$ . The algorithm developed in this paper was motivated from a distributionally-robust generalization of a service center location problem with decision-dependent customer utilities studied in our recent work [1]. This model will be considered in our computational study. However, the method developed in this paper may have wider applicability for problems that admit (DR-TSS-MISOCP) or (DR-TSS-MICP) formulations. The (DR-TSS-MISOCP) and (DR-TSS-MICP) models have the following preliminary reformulation:

$$
\begin{array} { r l } & { \underset { y \in \mathcal { Y } \cap B , \eta \in \mathbb { R } } { \operatorname* { m i n } } \ c ^ { \top } y + \eta } \\ & { \mathrm { s . t . } \quad \eta \geq \underset { P \in \mathcal { P } } { \operatorname* { m a x } } \mathbb { E } _ { P } [ Q ( y , \xi ^ { \omega } ) ] , } \end{array}\tag{4}
$$

where $\eta$ is an auxiliary variable that is used to write the recourse cost function as a constraint. Since the sample space $\varOmega$ is a finite set, (4) has the form:

$$
\begin{array} { r l } & { \displaystyle \operatorname* { m i n } _ { y \in \mathcal { Y } \cap \mathcal { B } , \eta \in \mathbb { R } } \ c ^ { \top } y + \eta } \\ & { \displaystyle \mathrm { s . t . } \quad \eta \geq \operatorname* { m a x } _ { P \in \mathcal { P } } \sum _ { \omega \in \Omega } p _ { \omega } \varrho ( y , \xi ^ { \omega } ) , } \end{array}\tag{5}
$$

where $p _ { \omega }$ is the probability of scenario $\omega .$

## 1.1 Literature review

Numerical methods have been developed for solving two-stage stochastic mixedinteger linear (TS-SMIP) and two-stage stochastic second-order-conic programs (TS-SMISOCP) over the years. For the two-stage stochastic linear programs (TS-SLP) with continuous second-stage variables, the recourse objective function is a piecewiselinear convex function of the first-stage variables. Benders’ decomposition technique has been used to generate a piecewise-linear approximation of the convex recourse function for this problem [2,3]. The technique decomposes the problem as a master problem (a linear program) and multiple scenario problems (linear programs) at each iteration. Optimality and feasibility cuts derived based on the solution of the scenario problems are added to the master problem [4].

For TS-SMIP with mixed-integer second-stage variables, the objective function of the recourse problem is not convex [5,6]. Consequently, solving TS-SMIP becomes much more challenging. Some early methods were proposed in [7–9] for solving TS-SMIP with mixed-integer second-stage variables. For example, Carøe and Tind [7,8] suggest a conceptual algorithm based on integer programming duality. The decomposition concept is similar to the one used in Benders’ decomposition algorithm, but the algorithm uses mixed-integer price functions. The master problem in this method results in nonlinear constraints, and becomes computationally challenging. Laporte and Louveaux [9] suggested the use of a branch and cut algorithm that adds valid cuts to approximate the non-convex recourse function, but this algorithm is not guaranteed to find an optimal solution. In the recent years, more systematic methods are proposed for solving two-stage stochastic mixed-integer programs with mixed-integer second-stage variables. These methods are based on two main ideas. The first idea uses parametric Gomory cuts that sequentially convexify the feasible set [10,11]. Gade et al. [10] show finite-convergence of their algorithm for solving TS-SMIPs with pure-binary first-stage variables and pure-integer second-stage variables based on generating Gomory cuts that are parameterized by the first-stage solution. This approach is generalized by Zhang and Küçükyavuz [11] for solving TS-SMIP with pure-integer variables in both stages. Recent work has also provided insights into developing tighter formulations by identifying globally valid parametric inequalities (see [12], and references therein). Specifically, Bansal and Zhang [13] have developed nonlinear sparse cuts for tightening the second-stage formulation of a class of two-stage stochastic p-order conic mixed-integer programs by extending the results of [14] on convexifying a simple polyhedral conic mixed-integer set.

The second idea is based on solving a mixed-integer linear program in the second stage using a branch and cut technique [15]. This idea has merit because in practice algorithms that are only based on cutting planes may not be efficient in finding an optimal solution of a mixed binary or mixed-integer program. The algorithm developed by Sen and Sherali [15] allows for using the branch and cut method when solving the second stage scenario problems. Sen and Sherali [15] showed finite convergence of their algorithm for linear problems with pure-binary first-stage variables and mixedbinary second-stage variables. The decomposition branch and cut algorithm of [15] uses the branch and cut method in solving the second-stage problems for given first stage solutions. A union of the sets represented by the leaf nodes generated during the branch and cut process is taken to generate a valid optimality constraint at the current first-stage solution. A disjunctive programming formulation is used for the generation of this optimality constraint [16–19]. The decomposition branch and cut algorithm is enhanced in [20] to solve TS-SMIP with mixed-integer variables in both stages. A recent tutorial on two-stage stochastic mixed-integer programming can be found in Küçükyavuz and Sen [21].

The Benders’ decomposition algorithms developed for two-stage stochastic programs with binary first stage variables and mixed-binary second stage variables can be modified to solve distributionally-robust two-stage stochastic programs [22]. This analysis is extended further to stochastic disjunctive programs [23]. The algorithms retain their finite-convergence property if the ambiguity set is polyhedral representable [22], or more generally when a separation oracle for the unknown probability distribution is available [23].

The work in this paper is most closely related to [15], while it benefits from the observations in [22,23]. It makes the following contributions. It shows that the algorithmic framework of Sen and Sherali [15] can be generalized to solve two-stage stochastic mixed-integer second order cone and convex conic programs, and their distributionally robust counterparts (DR-TSS-MISOCP), (DR-TSS-MICP) to optimality in a finite number of iterations, and/or generating a finite number of cuts. Specifically, it is shown that it can be achieved when the second stage problems are solved using a branch and bound approach augmented by adding linear cuts to accelerate the convergence in practice. It is also shown that, under an assumption on the availability of supporting linear inequalities at an optimal solution of a convex conic sub-problem, a pure cutting plane approach based on generating parametric cuts is also possible. This approach is shown to achieve convergence after adding a finite number of cuts in a pure cutting plane framework. The assumption on the availability of supporting inequalities is satisfied for the second order cone programs. The parametric cuts are obtained from single scenario sub-problems. The branch and bound and the cutting plane frameworks result in a decomposition algorithm for the problems under consideration. The paper also discusses the computational performance of the proposed algorithm in the context of a facility location problem, which is formulated as a distributionally robust two-stage mixed-integer second-order-cone program. The results show that the solution times of the decomposition algorithm are significantly better than those required to solve an extended formulation of the problem.

This paper is organized as follows. In Sect. 2 our algorithm for solving (DR-TSS-MISOCP) based on the branch and cut approach is developed. A generalization of this branch and cut algorithm for (DR-TSS-MICP) is given in Sect. 3. A cutting plane algorithm based on generating parametric cuts is developed in Sect. 4. Section 5 discusses computational results on instances of a facility location model. This is followed by some concluding remarks in Sect. 6. An oracle for generating parametric cuts for two-stage single scenario problem with mixed-integer second stage variables, with a proof for its finite convergence, is given in Appendix C. Detailed proofs of main results are provided in Appendix B. An example illustrating the branch and bound algorithm is given in Sect. D. Additional computational results are provided in Appendix F.

## 2 An algorithm for distributionally robust two-stage stochastic mixed-integer second order cone programs

## 2.1 Structure of the branch and cut algorithm

The algorithm presented in this section solves the first-stage SOCP using any approach. The second-stage mixed-integer SOCPs, for a fixed first stage solution, are solved using a branch and cut approach. The algorithm generates an aggregated optimality constraint that is valid for the first-stageproblem:

$$
\begin{array} { r l } & { \underset { y , \eta } { \operatorname* { m i n } } \ c ^ { \top } y + \eta } \\ & { \mathrm { s . t . } \ \eta \ge h ^ { l } - ( f ^ { l } ) ^ { \top } y \qquad \forall l \in [ k - 1 ] , } \\ & { \qquad y \in \mathcal { V } \cap \mathcal { B } , \ \eta \in \mathbb { R } , } \end{array}\tag{6}
$$

where $k - 1$ is the number of iterations that have been completed. The constraint $\eta \geq h ^ { l } - ( f ^ { l } ) ^ { \top } y$ is called an optimality constraint. The overall algorithm is described below:

1. Solve the current first-stage master problem (6).

2. Fixing the first stage solution from Step 1, solve second-stage problems (3) for each scenario using a branch and cut algorithm.

3. For each scenario and each leaf node of the branch and cut tree for a scenario, generate a constraint for a scenario node using Proposition 2.1 in Sect. 2.2.

4. For each scenario, generate a valid optimality constraint (11) by taking the union of the epigraphs defined by the scenario node constraints in Step 2 and using a lift-and-project technique by solving the linear program (13) specified in Sect. 2.3.

5. Generate an optimality constraint given in (15) by aggregating over the probability distribution of the scenarios identified by solving (14). Add this inequality to the first-stage problem (Sect. 2.4).

6. Go to Step 1 and repeat the process until the termination criteria is satisfied.

A pseudo-code for the algorithm is provided in Algorithm 1.

## 2.2 Scenario-node based optimality constraint

In the $k ^ { \mathrm { t h } }$ (main) iteration, we solve the first-stage problem (6) to optimality and obtain the current optimal solution $y ^ { k }$ . Then we fix the first-stage solution $y ^ { k }$ into the secondstage problem (3) for each $\omega \in \mathcal { D }$ . We use $\operatorname { S u b } ( y ^ { k } , \omega )$ to denote the second-stage problem (3) for the first-stage solution $y ^ { k }$ and scenario $\omega .$ . After solving $\operatorname { S u b } ( y ^ { k } , \omega )$ using the branch and cut method, we obtain a branch and cut tree corresponding to this sub-problem. A major challenge is in showing how to incorporate information from this branch and cut tree to make progress in the algorithm. Specifically, we want to generate optimality constraints for the master problem using information in the branch and cut tree nodes to achieve finite termination. We show that it is possible to achieve this result using the dual multipliers available from solving the second-stage second-order cone program. The feasible sets associated with the relaxation of the terminal nodes of a branch and bound tree form a partition of the feasible set of the second-stage problems for each scenario. Let $\mathcal { L } ( y ^ { k } , \omega )$ be the set of leaf nodes of the tree. Consider a node $v \in \mathcal { L } ( y ^ { k } , \omega )$ and let the SOCP relaxation associated with this node be:

$$
\begin{array} { r l r l } & { \displaystyle \operatorname* { m i n } _ { x } ~ q ^ { \omega \top } x ^ { \omega } } & & { \mathrm { d u a l ~ m u l t i p l i e r s } } \\ & { \mathrm { s . t . } ~ \| A _ { i } ^ { \omega } x ^ { \omega } + B _ { i } ^ { \omega } y ^ { k } + b _ { i } ^ { \omega } \| _ { 2 } \leq g _ { i } ^ { \omega \top } x ^ { \omega } + d _ { i } ^ { \omega } } & { \forall i \in [ m ] , } & { [ \lambda _ { i } ^ { k \omega \upsilon } , ~ \theta _ { i } ^ { k \omega \upsilon } ] \in \mathrm { S O C } } \\ & { } & & { W ^ { \omega } x ^ { \omega } \geq r ^ { \omega } - T ^ { \omega } y ^ { k } , } & { \gamma _ { 1 } ^ { k \omega \upsilon } } \\ & { X _ { \upsilon } ^ { \omega } x ^ { \omega } \geq t _ { \upsilon } ^ { \omega } , } & { \gamma _ { 2 } ^ { k \omega \upsilon } } \\ & { x ^ { \omega } \geq z _ { \upsilon } ^ { L \omega } , } & { \tau _ { L } ^ { k \omega \upsilon } , } \end{array}\tag{7}
$$

where $z _ { v } ^ { L \omega }$ and $z _ { v } ^ { U \omega }$ are the lower and upper bound vectors of $x ^ { \omega }$ associated with node v. For the continuous entries of $x ^ { \omega }$ , the corresponding entries of $z _ { v } ^ { L \omega }$ and $z _ { v } ^ { U \omega }$ are given by $z _ { v , i } ^ { L \omega } : = z _ { i } ^ { L \omega }$ and $z _ { v , i } ^ { U \omega } : = z _ { i } ^ { U \omega }$ for all $i \in [ l _ { 1 } ] . \mathrm { I f } z _ { v } ^ { L \omega }$ and $z _ { v } ^ { U \omega }$ corresponding to an integer variable of x in the node v are equal, the corresponding variables are fixed. If $z _ { v , i } ^ { L \omega } = z _ { v , i } ^ { U \omega }$ for some integer component $i \in [ l _ { 1 } ]$ at the node v, we will replace the inequality constraints $x _ { i } ^ { \omega } \geq z _ { v , i } ^ { L \omega }$ and $x _ { i } ^ { \omega } \leq z _ { v , i } ^ { U \omega }$ with an equality constraint $x _ { i } ^ { \omega } = z _ { v , i } ^ { L \omega }$ in (7). The constraints $X _ { v } ^ { \omega } X ^ { \omega } \geq t _ { v } ^ { \omega }$ are additional cuts used to tighten the secondstage formulation that is associated with node v. If no such cuts are generated for tightening the second-stage reformulation, the constraints $X _ { v } ^ { \omega } X ^ { \omega } \geq t _ { v } ^ { \omega }$ are not present in (7). Note that these cuts have coefficients for x-space variables only, i.e., they are not parameterized by $y .$ . Let $( \lambda _ { i } ^ { k \omega v } , \ \theta _ { i } ^ { k \omega v } )$ for $i \in \hat { [ m ] } , \gamma _ { 1 } ^ { k \omega v } , \gamma _ { 2 } ^ { k \omega v } , \tau _ { L } ^ { k \omega v }$ and $\tau _ { U } ^ { k \stackrel { \cdot } { \omega } v }$ be the dual multipliers associated with the SOCP constraint, the recourse constraint, the additional constraints, and the lower and upper bounding constraints, respectively. We make the following assumptions when considering (DR-TSS-MISOCP).

Assumption 1 (a) For every first-stage feasible binary solution of (DR-TSS-MISOCP), the second stage scenario problems are feasible and bounded.

(b) For any first-stage feasible solution y, any scenario $\omega \in \Omega$ , and any solution $x ^ { 1 } \in \mathbb { Z } ^ { l _ { 1 } }$ satisfying $x _ { i } ^ { 1 } \in [ z _ { i } ^ { L \omega } , z _ { i } ^ { U \omega } ]$ for the second-stage variable, there exists $x ^ { 2 } \in \mathbb { R } ^ { l _ { 2 } }$ such that the solution $x = ( x ^ { 1 } ; x ^ { 2 } )$ satisfies the following strict inequality condition:

$$
\begin{array} { r l } & { \| A _ { i } ^ { \omega } x + B _ { i } ^ { \omega } y + b _ { i } ^ { \omega } \| _ { 2 } > g _ { i } ^ { \omega \top } x + d _ { i } ^ { \omega } \quad \forall i \in [ m ] , } \\ & { W ^ { \omega } x > r ^ { \omega } - T ^ { \omega } y . } \end{array}
$$

Assumption 1(b) ensures that strong duality holds for every node relaxation SOCP (see Appendix A). We can introduce artificial variables in the problem to ensure that Assumption 1 is satisfied. The conic dual of (7) is given as:

$$
\begin{array} { r l } { \operatorname* { m a x } } & { \Bigg [ \displaystyle \sum _ { i = 1 } ^ { m } ( \theta _ { i } ^ { k \omega v } ) ^ { \top } B _ { i } ^ { \omega } - ( \gamma _ { 1 } ^ { k \omega v } ) ^ { \top } T ^ { \omega } \Bigg ] y ^ { k } + \displaystyle \sum _ { i = 1 } ^ { m } \bigg ( b _ { i } ^ { \omega \top } \theta _ { i } ^ { k \omega v } - d _ { i } ^ { \omega } \lambda _ { i } ^ { k \omega v } \bigg ) } \\ & { \quad + r ^ { \omega \top } \gamma _ { 1 } ^ { k \omega v } + t _ { v } ^ { \top } \gamma _ { 2 } ^ { k \omega v } + z _ { v } ^ { L \omega \top } \tau _ { L } ^ { k \omega v } - z _ { v } ^ { l \omega \top } \tau _ { U } ^ { k \omega v } } \\ { \mathrm { s . t . } } & { \displaystyle \sum _ { i = 1 } ^ { m } ( g _ { i } ^ { \omega } \lambda _ { i } ^ { k \omega v } - A _ { i } ^ { \omega \top } \theta _ { i } ^ { k \omega v } ) + W ^ { \omega \top } \gamma _ { 1 } ^ { k \omega v } + X _ { v } ^ { \omega \top } \gamma _ { 2 } ^ { k \omega v } + \tau _ { L } ^ { k \omega v } - \tau _ { U } ^ { k \omega v } = q ^ { \omega } , } \\ & { \| \theta _ { i } ^ { k \omega v } \| _ { 2 } \leq \lambda _ { i } ^ { k \omega v } \qquad i \in [ m ] , } \\ & { \gamma _ { 1 } ^ { k \omega v } \geq 0 , ~ \gamma _ { 2 } ^ { k \omega v } \geq 0 , ~ \tau _ { L } ^ { k \omega v } \geq 0 , ~ \tau _ { U } ^ { k \omega v } \geq 0 , ~ \lambda _ { i } ^ { k \omega v } \geq 0 \forall i \in [ m ] . } \end{array}\tag{8}
$$

Proposition 2.1 Let Assumption 1 be satisfied. Let $y ^ { * }$ be an optimal solution of (DR-TSS-MISOCP), and $x ^ { \omega * }$ be an optimal second-stage solution of $S u b ( y ^ { * } , \omega )$ . Let $( \lambda _ { i } ^ { k \omega v } , ~ \theta _ { i } ^ { k \omega v } )$ for $i \ \in \ [ m ] , \ \gamma _ { 1 } ^ { k \omega v } , \ \gamma _ { 2 } ^ { \bar { k \omega } v } , \ \tau _ { L } ^ { k \omega v }$ and $\tau _ { U } ^ { k \omega v }$ be the dual variable values determined by solving (7) corresponding to node v of $S u b ( y ^ { k } , \omega ) . ~ I f ~ x ^ { \omega * }$ satisfies $z _ { v } ^ { L \omega } \leq x ^ { \omega * } \leq \bar { z } _ { v } ^ { U \omega }$ , then the following inequality holds:

$$
\begin{array} { r l } & { \displaystyle Q ( y ^ { * } , \xi ^ { \omega } ) \geq \left[ \sum _ { i = 1 } ^ { m } ( \theta _ { i } ^ { k \omega v } ) ^ { \top } B _ { i } ^ { \omega } - ( \gamma _ { 1 } ^ { k \omega v } ) ^ { \top } T ^ { \omega } \right] y ^ { * } + \sum _ { i = 1 } ^ { m } \left( b _ { i } ^ { \omega \top } \theta _ { i } ^ { k \omega v } - d _ { i } ^ { \omega } \lambda _ { i } ^ { k \omega v } \right) } \\ & { \quad \quad \quad + r ^ { \omega \top } \gamma _ { 1 } ^ { k \omega v } + t _ { v } ^ { \top } \gamma _ { 2 } ^ { k \omega v } + z _ { v } ^ { L \omega \top } \tau _ { L } ^ { k \omega v } - z _ { v } ^ { U \omega \top } \tau _ { U } ^ { k \omega v } . } \end{array}\tag{9}
$$

<sup>Remark 2.1</sup> Proposition 2.1 is an intermediate result. It provides a valid inequality for the node at which $x ^ { \omega * }$ is feasible. The assumption that $\begin{array} { r } { \dot { z } _ { v } ^ { L \omega } \leq x ^ { \omega * } \leq z _ { v } ^ { U \omega } } \end{array}$ holds at a leaf node of the branch and bound tree. This is because the feasible subsets associated with all the leaf nodes of the branch and bound tree form a partition of the feasible region of the second-stage problem.

## 2.3 Scenario based optimality constraint

It is clear that the second-stage optimal solution $x ^ { \omega * }$ is in the set:

$$
\mathcal { Z } ^ { \omega } = \left\{ x \in \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } \Big | z _ { i } ^ { L \omega } \leq x _ { i } \leq z _ { i } ^ { U \omega } , \forall i \in [ l _ { 1 } + l _ { 2 } ] \right\} .
$$

The hyper-rectangle specified by node v of $\operatorname { S u b } ( y ^ { k } , \omega )$ is

$$
\mathcal { Z } _ { v } ^ { \omega } = \left\{ x \in \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } \Big | z _ { v , i } ^ { L \omega } \leq x _ { i } \leq z _ { v , i } ^ { U \omega } , \forall i \in [ l _ { 1 } + l _ { 2 } ] \right\} .
$$

Assumption 1(a) implies that $\mathcal { Z } ^ { \omega } = \cup _ { v \in \mathcal { L } ( y ^ { k } , \omega ) } \mathcal { Z } _ { v } ^ { \omega }$ , i.e., the set of leaf nodes form a partition of ${ \mathcal { Z } } ^ { \omega }$ . Therefore, the second-stage optimal solutions $x ^ { \omega * }$ are feasible at some node in $\mathcal { L } ( y ^ { k } , \omega )$ . Based on this property, we can generate a valid scenario based optimality constraint that is independent of the node of $\operatorname { S u b } ( y ^ { k } , \omega )$ that contains $x ^ { \omega * }$ using the disjunctive programming technique [16,17]. To generate this disjunctive programming based optimality constraint we consider the following epigraphs:

$$
\begin{array} { r } { E _ { v } ^ { k \omega } = \Big \{ ( \eta ^ { \omega } , y ) \in \mathbb { R } \times \mathbb { R } ^ { n } \Big | \eta ^ { \omega } \geq R ^ { k \omega v \top } y + S ^ { k \omega v } , \ y \in \mathcal { V } ^ { \prime } \Big \} , } \end{array}\tag{10}
$$

where $\mathcal { V } ^ { \prime }$ is a polytope defined as $\mathcal { V } ^ { \prime } = \left\{ y \in \mathbb { R } ^ { n } \ : \middle | \ : F y \geq a , \ : 0 \leq y _ { j } \leq 1 \ : \ : \forall j \in [ n ] \right\}$ $R ^ { k \omega v }$ and $S ^ { k \omega v }$ are the coefficient vector of $y ^ { * }$ and the constant in the right-side

expression of (9), respectively. Specifically, they are given as:

$$
\begin{array} { r l } & { R ^ { k \omega v } = \displaystyle \sum _ { i = 1 } ^ { m } ( \theta _ { i } ^ { k \omega v } ) ^ { \top } B _ { i } ^ { \omega } - ( \gamma _ { 1 } ^ { k \omega v } ) ^ { \top } T ^ { \omega } , } \\ & { S ^ { k \omega v } = \displaystyle \sum _ { i = 1 } ^ { m } \left( b _ { i } ^ { \omega \top } \theta _ { i } ^ { k \omega v } - d _ { i } ^ { \omega } \lambda _ { i } ^ { k \omega v } \right) + r ^ { \omega \top } \gamma _ { 1 } ^ { k \omega v } + t _ { v } ^ { \top } \gamma _ { 2 } ^ { k \omega v } + z _ { v } ^ { L \omega \top } \tau _ { L } ^ { k \omega v } - z _ { v } ^ { U \omega \top } \tau _ { U } ^ { k \omega v } . } \end{array}
$$

We are interested in the union polytope $\scriptstyle { \Pi ^ { k \omega } }$ defined as $\Pi ^ { k \omega } ~ = ~ \cup _ { v \in \mathcal { L } ( y ^ { k } , \omega ) } E _ { v } ^ { k \omega }$ Proposition 2.2 gives a property of $\scriptstyle { \Pi ^ { k \omega } }$

Proposition 2.2 Let y be any feasible solution of (DR-TSS-MISOCP). Suppose that the point $( \eta ^ { \omega } , y ) \in \mathbb { R } \times \mathcal { V }$ satisfies $\eta ^ { \omega } \geq Q ( y , \xi ^ { \omega } )$ . Then $( \eta ^ { \omega } , y ) \in \varPi ^ { k \omega }$

Based on Proposition 2.2, we now construct a valid inequality using the lift-andproject technique [17,24]. Using Theorem 2.1 of [17], the convex hull of $\scriptstyle { \Pi ^ { k \omega } }$ can be represented as:

$$
\begin{array} { r } { \mathrm { c o n v } ( T ^ { k \omega } ) = \mathrm { P r o j } _ { y , \eta ^ { \omega } } \left\{ \begin{array} { l l } { \eta ^ { \omega } = \displaystyle \sum _ { v \in \mathcal { L } ( y ^ { k } , \omega ) } \eta _ { v } ^ { \omega } , } \\ { } \\ \\ { \displaystyle y = \displaystyle \sum _ { v \in \mathcal { L } ( y ^ { k } , \omega ) } y _ { v } , } \\ { \displaystyle \eta _ { v } ^ { \omega } , \alpha _ { v } , } \\ { \displaystyle \forall v \in \mathcal { L } ( y ^ { k } , \omega ) } \end{array} \right. } \end{array}
$$

Based on the above representation and using Theorem 3.1 of [17], a valid inequality of conv $( \boldsymbol { \Pi } ^ { k \omega } )$ can be written as:

$$
\eta ^ { \omega } \geq \lambda ^ { k \omega \top } y + \zeta ^ { k \omega } ,\tag{11}
$$

if and only if $( \lambda ^ { \omega } , \zeta ^ { \omega } ) \in \operatorname { P r o j } _ { \lambda , \zeta } V ^ { k \omega }$ , where $V ^ { k \omega }$ is the polyhedron defined as follows:

$$
V ^ { k \omega } = \left\{ \begin{array} { l } { \lambda , \zeta , \sigma _ { v } , \gamma _ { v } } \\  \forall v \in \mathcal { L } ( x ^ { k } , \omega ) \left| \begin{array} { l } { \lambda - R ^ { k \omega v } + F ^ { \top } \sigma _ { v } - \gamma _ { v } \leq 0 \forall v \in \mathcal { L } ( x ^ { k } , \omega ) , } \\ { \zeta - \sigma _ { v } ^ { \top } a - S ^ { k \omega v } + \gamma _ { v } ^ { \top } \mathbf { 1 } \leq 0 \forall v \in \mathcal { L } ( x ^ { k } , \omega ) , } \\ { \sigma _ { v } \geq 0 , \gamma _ { v } \geq 0 } \end{array} \right. \right\} . \end{array}\tag{12}
$$

The inequality (11) becomes a scenario based optimality constraint if we choose the coefficients $( \lambda ^ { k \omega } , \zeta ^ { k \omega } )$ in (11) to be the optimal solution of the linear program

LP(y<sup>k</sup> , ω):

$$
\begin{array} { r l } & { \operatorname* { m a x } \ \lambda ^ { \top } y ^ { k } + \zeta } \\ & { \mathrm { s . t . } \ \{ \lambda , \zeta , \sigma _ { v } , \gamma _ { v } \ \forall v \in \mathcal { L } ( y ^ { k } , \omega ) \} \in V ^ { k \omega } . } \end{array}\tag{13}
$$

Note that the scenario based inequality (11) does not depend on node indices. Proposition 2.3 shows that the optimal value of linear program (13) is bounded.

Proposition 2.3 The linear program (13) is feasible. It has a finite optimal value, and an extreme-point optimal solution.

As a consequence of Proposition 2.3 a valid inequality (11) is available from an optimal vertex solution of (13).

## 2.4 Aggregated optimality constraint

We determine the unknown probability distribution P as a worst-case (risk-averse) distribution $p ^ { k } : = \{ p _ { \omega } ^ { k } | \omega \in \overline { { \Omega } } \}$ based on the current first-stage solution $y ^ { k }$ . Specifically, let $\pmb { p } ^ { k }$ be an optimal solution of the optimization problem:

$$
\operatorname* { m a x } _ { p \in \mathcal { P } } \sum _ { \omega \in \Omega } p _ { \omega } \left( \lambda ^ { k \omega ^ { \top } } y ^ { k } + \zeta ^ { k \omega } \right) ,\tag{14}
$$

where $y ^ { k }$ is the current first-stage solution, and $\lambda ^ { k \omega }$ and $\zeta ^ { k \omega }$ are determined by the linear program (13). We aggregate inequality (11) over all scenarios using $\pmb { p } ^ { k }$ . The aggregated optimality constraint is given by:

$$
\eta \ge \sum _ { \omega \in \Omega } p _ { \omega } ^ { k } \lambda ^ { k \omega \top } y + \sum _ { \omega \in \Omega } p _ { \omega } ^ { k } \zeta ^ { k \omega } .\tag{15}
$$

The constraint (15) is added to (3) at the end of iteration $k .$

Proposition 2.4 The aggregated constraint (15) is valid for (5).

## 2.5 A decomposition branch and cut algorithm and its convergence

The decomposition branch and cut (DBC) algorithm for solving

(DR-TSS-MISOCP) is given as Algorithm 1. This algorithm uses a branch and cut tree for each first-stage binary solution to generate the aggregated optimality constraints from Sects. 2.2–2.4. The finite convergence of Algorithm 1 is shown in Theorem 2.1. We need the following two intermediate results. A proof for Proposition 2.5 is given in Appendix B.

Proposition 2.5 Let $\mathcal { V } ^ { \prime } = \left\{ y \in \mathbb { R } ^ { n } \ \middle | \ F y \geq a , \ 0 \leq y _ { j } \leq 1 \ \forall j \in [ l _ { 0 } ] \right\}$ be a polytope. Let $y ^ { k }$ be an optimal solution of the first-stage problem (6) at the kth iteration. Then $y ^ { k }$ is an extreme point of $\mathcal { V } ^ { \prime }$ defined below (10).

Lemma 2.1 Let $y ^ { k }$ be a first-stage feasible solution at the $k ^ { t h }$ iteration, and $\omega \in \mathcal { D }$ be a scenario. Suppose the second-stage problem $\operatorname { S u b } ( y ^ { k } , \omega )$ is solved to optimality using a branch and cut algorithm, and $\mathcal { L } ( y ^ { k } , \omega )$ be the set of leaf nodes of the branch and cut tree available at termination of the branch and cut algorithm. Then we have $Q ( y ^ { k } , \xi ^ { \omega } ) = \lambda ^ { k \omega * \top } y ^ { k } + \xi ^ { k \omega * }$ , where the coefficients $\lambda ^ { k \omega * }$ and $\zeta ^ { k \omega * }$ are the optimal solution of (13).

Remark 2.2 <sub>Suppose</sub> $y ^ { k }$ is an optimal solution of the master problem at the $k ^ { \mathrm { { t h } } }$ iteration. If $y ^ { k }$ is not an optimal solution of (DR-TSS-MISOCP), Lemma 2.1 implies that at a later iteration $k ^ { \prime } \left( k ^ { \prime } > k \right)$ , we must have $y ^ { k ^ { \prime } } \neq y ^ { k }$ . Otherwise, the master problem at Iteration $k ^ { \prime }$ (a relaxation of (DR-TSS-MISOCP)) will return a lower bound that is no smaller than the upper bound value provided at iteration $k .$ It means that if $y ^ { k }$ is not an optimal solution of (DR-TSS-MISOCP), it will be cut by the constraint (15). A formal analysis to explain this implication is given in the proof of Theorem 2.1.

Theorem 2.1 Suppose that in Algorithm 1 the second-stage problems $\operatorname { S u b } ( y ^ { k } , \omega )$ are solved to optimality using a branch and cut algorithm. Then Algorithm 1 returns an optimal solution of (DR-TSS-MISOCP) after finitely many iterations.

<sup>Remark 2.3</sup> Algorithm 1 terminates after generating finitely many optimality constraints, even though the set $\mathcal { P }$ is any convex set and the second-stage problems are second-order-cone programs, both of which allow to have infinitely many extreme point solutions. We also note that in practice one may explore generation of optimality constraints without solving the second-stage scenario problems to optimality. The inequality generated from using leaf nodes available from a partial enumeration (e.g., to a certain depth) of the branch and bound tree remains valid. We used such a strategy for the computational results discussed in Sect. 5, where leaf nodes available after reaching a certain threshold were used to generate the inequality. In our computational results we set this threshold to be 100 nodes. However, our finite convergence proof in Theorem 2.1 requires that all second-stage scenario problems are solved to optimality.

## 3 Generalization of the decomposition method for DR-TSS mixed-integer conic programs

The decomposition method from the previous section can be generalized for solving DR-TSS mixed-integer convex conic programs (DR-TSS-MICP). These models allow more general cone representable problems such as those having semidefinite cones, and the exponential cones [25] by using the corresponding definition for $\kappa .$ The main difference in the algorithm presented in this section from that in the previous section is that here we use the convex conic dual at each leaf node relaxation in the secondstage problem of DR-TSS-MICP, which is a generalization of the SOCP dual for DR-TSS-MISOCP. We make the following assumption on (DR-TSS-MICP) which is counterpart to Assumption 1 for (DR-TSS-MICP):

Assumption 2 (a) For every first-stage feasible binary solution of (DR-TSS-MICP), the second stage scenario problems are feasible and bounded.

```latex
Algorithm 1 A decomposition branch and cut algorithm for solving
(DR-TSS-MISOCP)
Initialization: $\overline { { L  \infty , U  \infty , k  1 } } .$
while $U - L > \epsilon$ do
Solve the first-stage problem (6) to optimality. Let $( \eta ^ { k } , y ^ { k } )$ be the optimal solution.
Update the lower bound as $L \gets$ current optimal value of the master problem.
Set the current best solution as $y ^ { * } \gets y ^ { k }$
for $\omega \in \varOmega \colon$ do
Solve every second-stage problem $\operatorname { S u b } ( y ^ { k } , \omega )$ for ω $\in \varOmega$ to a suitable accuracy
using the branch and cut method.
Let $x ^ { k \omega }$ be the best feasible solution identified in solving $\operatorname { S u b } ( y ^ { k } , \omega )$
Derive the scenario based optimality constraint (11) by solving (13).
end for
Solve the optimization (14) to get the current worst-case probability distribution $p ^ { k }$
Aggregate the inequalities (11) to get the inequality (15).
Add the aggregated optimality constraint (15) to the first-stage problem (6).
Update the upper bound as $\dot { U _ { \mathrm { ~ \scriptsize ~  ~ } } }$ min U, $\begin{array} { r } { \tilde { \mathbf { \Xi } } ^ { \top } y ^ { k } + \sum _ { \omega \in \Omega } p _ { \omega } ^ { \check { k } } q ^ { \tilde { \omega } \top } x ^ { k \omega } \} } \end{array}$
$k \gets k + 1 .$
end while
Return $y ^ { * } .$
```

(b) For any first-stage feasible solution $y ,$ any scenario $\omega \in \Omega$ , and any $x ^ { 1 } \in \mathbb { Z } ^ { l _ { 1 } }$ satisfying $x _ { i } ^ { 1 } \in \overline { { [ } } z _ { i } ^ { L \omega } , z _ { i } ^ { U \omega } ]$ for the second-stage variable, there exists $x ^ { 2 } \in \mathbb { R } ^ { l _ { 2 } }$ such that the solution $x \overset { \cdot } { = } ( x ^ { 1 } ; x ^ { 2 } )$ satisfies the following condition:

$$
\begin{array} { l } { { W ^ { \omega } x > r ^ { \omega } - T ^ { \omega } y , } } \\ { { x \in i n t ( { \cal K } _ { 2 } ) . } } \end{array}
$$

For a given first-stage solution $y ^ { k }$ , we solve the second-stage problem (1) using the branch and cut method. We use $\mathrm { C S u b } ( y ^ { k } , \omega )$ to denote the second-stage problem (1) associated with $y ^ { k }$ and $\omega ,$ , and use $\mathcal { L } ( y ^ { k } , \omega )$ to denote the set of leaf nodes when solving $\mathrm { C S u b } ( y ^ { k } , \omega )$ . The relaxation of $\mathrm { C S u b } ( y ^ { k } , \omega )$ at a node $v \in \mathcal { L } ( y ^ { k } , \omega )$ is given by:

$$
\begin{array} { r l r } { \underset { x ^ { \omega } } { \mathrm { m i n } } ~ q ^ { \omega ^ { \top } } x ^ { \omega } } & { \quad } & { \mathrm { d u a l ~ v a r i a b l e s } } \\ { \mathrm { s . t . } ~ W ^ { \omega } x ^ { \omega } \geq r ^ { \omega } - T ^ { \omega } y ^ { k } , } & { \quad } & { \gamma ^ { k \omega v } } \\ { x ^ { \omega } \geq z _ { v } ^ { L \omega } , ~ x ^ { \omega } \leq z _ { v } ^ { U \omega } , } & { \quad } & { \tau _ { L } ^ { k \omega v } , ~ \tau _ { U } ^ { k \omega v } } \\ { x ^ { \omega } \in \mathcal { K } _ { 2 } , } & { \quad } & { s ^ { \omega } \in \mathcal { K } _ { 2 } ^ { * } , } \end{array}\tag{16}
$$

where ${ \boldsymbol { \kappa } } _ { \scriptscriptstyle 2 } ^ { * }$ is the dual cone of $\displaystyle \kappa _ { 2 }$ defined as

$\mathcal { K } _ { 2 } ^ { * } = \left\{ \widetilde { s } \in \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } \ : \middle | \ : \langle s , x \rangle \geq 0 \forall x \in \mathcal { K } _ { 2 } \right\}$ . We dualize (16) using the conic duality theory [26]. The conic dual problem of (16) is by:

$$
\begin{array} { r l } & { \operatorname* { m a x } \ \gamma ^ { k \omega v \top } ( r ^ { \omega } - T ^ { \omega } y ^ { k } ) + \tau _ { L } ^ { k \omega v \top } z _ { v } ^ { L \omega } - \tau _ { U } ^ { k \omega v \top } z _ { v } ^ { U \omega } , } \\ & { \mathrm { s . t . } \ q ^ { \omega } - s ^ { \omega } - W ^ { \omega \top } \gamma ^ { k \omega v } + \tau _ { U } ^ { k \omega v } - \tau _ { L } ^ { k \omega v } \in { \mathscr K } _ { 2 } ^ { * } , } \\ & { \gamma ^ { k \omega v } , \ \tau ^ { k \omega v } , \ \tau _ { U } ^ { k \omega v } \geq 0 , \ s ^ { \omega } \in { \mathscr K } _ { 2 } ^ { * } . } \end{array}\tag{17}
$$

Moreover, the optimal objective value of (17) is equal to the optimal value of (16) (see Appendix A). The following proposition is the counterpart of Proposition 2.1 for the case of general cones. A proof of this proposition is given in Appendix B.

Proposition 3.1 Let $y ^ { * }$ be an optimal solution of $( D R { \cdot } T S S { \cdot } M I C P ) ,$ and let $x ^ { \omega * }$ be an optimal second-stage solution of CSub $( \boldsymbol { y } ^ { * } , \omega )$ . Let $\gamma ^ { k \omega v } , \tau ^ { k \omega v } , \tau _ { U } ^ { k \omega v }$ , and s be the dual variable values determined by solving the relaxation problem of CSub(y<sup>k</sup> , ω) at node v. $I f z _ { v } ^ { L \omega } \leq x ^ { \omega * } \leq z _ { v } ^ { U \omega }$ , then the following inequality holds:

$$
\begin{array} { r } { Q ( y ^ { * } , \xi ^ { \omega } ) \geq - \gamma ^ { k \omega v \top } T ^ { \omega } y ^ { * } + \gamma ^ { k \omega v \top } r ^ { \omega } + \tau _ { L } ^ { k \omega v \top } z _ { v } ^ { L \omega } - \tau _ { U } ^ { k \omega v \top } z _ { v } ^ { U \omega } : = \psi ( y ^ { * } ) . } \end{array}\tag{18}
$$

Due to Proposition 3.1, as in (10), we construct an epigraph for each node $v \in$ $\mathcal { L } ( y ^ { k } , \omega )$ as follows:

$$
\begin{array} { r } { E _ { v } ^ { k \omega } = \Big \{ ( \eta ^ { \omega } , y ) \in \mathbb { R } \times \mathbb { R } ^ { n } \Big | \eta ^ { \omega } \geq R ^ { k \omega v \top } y + S ^ { k \omega v } , \ y \in \mathcal { V } ^ { \prime } \Big \} , } \end{array}\tag{19}
$$

where $R ^ { k \omega v }$ and $S ^ { k \omega v }$ are the coefficient vector of $y ^ { * }$ and the constant in the right-side expression of (18), i.e.,

$$
\begin{array} { r l } & { R ^ { k \omega v } = - T ^ { \omega \top } \gamma ^ { k \omega v } } \\ & { S ^ { k \omega v } = \gamma ^ { k \omega v \top } r ^ { \omega } + \tau _ { L } ^ { k \omega v \top } z _ { v } ^ { L \omega } - \tau _ { U } ^ { k \omega v \top } z _ { v } ^ { U \omega } . } \end{array}\tag{20}
$$

The set $\mathcal { V } ^ { \prime }$ is a polytope defined as $\mathcal { V } ^ { \prime } = \left\{ y \in \mathbb { R } ^ { n } \ \middle | \ F y \geq a , \ 0 \leq y _ { j } \leq 1 \ \forall j \in [ n ] \right\}$ The scenario based optimality constraint in this case is the same as (11), with coefficients being the optimal solution to the linear program (14), where the coefficients $R ^ { k \omega v } , S ^ { k \omega v }$ are given in (20). The scenario based optimality constraint in this case is

$$
\eta ^ { \omega } \geq \lambda ^ { k \omega \top } y + \zeta ^ { k \omega } ,\tag{21}
$$

where the coefficients $\lambda ^ { k \omega } , \zeta ^ { k \omega }$ are the optimal solution of the linear program:

$$
\begin{array} { r l } & { \operatorname* { m a x } \ \lambda ^ { \top } y ^ { k } + \zeta } \\ & { \mathrm { s . t . } \ \{ \lambda , \zeta , \sigma _ { v } , \gamma _ { v } \ \forall v \in \mathcal { L } ( y ^ { k } , \omega ) \} \in V ^ { k \omega } , } \end{array}\tag{22}
$$

$V ^ { k \omega }$ in (22) is defined as follows:

$$
V ^ { k \omega } = \left\{ \begin{array} { l } { \lambda , \zeta , \sigma _ { v } , \gamma _ { v } } \\  \forall v \in \mathcal { L } ( x ^ { k } , \omega ) \left| \begin{array} { l } { \lambda - R ^ { k \omega v } + F ^ { \top } \sigma _ { v } - \gamma _ { v } \leq 0 \forall v \in \mathcal { L } ( x ^ { k } , \omega ) , } \\ { \zeta - \sigma _ { v } ^ { \top } a - S ^ { k \omega v } + \gamma _ { v } ^ { \top } \mathbf { 1 } \leq 0 \forall v \in \mathcal { L } ( x ^ { k } , \omega ) , } \\ { \sigma _ { v } \geq 0 , \gamma _ { v } \geq 0 } \end{array} \right. \right\} , \end{array}\tag{23}
$$

where the coefficients $R ^ { k \omega v }$ and $S ^ { k \omega v }$ are given in (20), and 1 is a vector of all ones. The worst-case probability distribution based on the current first-stage solution $y ^ { k }$ is

determined via the optimization problem (14). The aggregated constraint in this case is

$$
\eta \ge \sum _ { \omega \in \Omega } p _ { \omega } \lambda ^ { k \omega \top } y + \zeta ^ { k \omega } ,\tag{24}
$$

where the probabilities $p _ { \omega }$ are given by the optimal solution of:

$$
\operatorname* { m a x } _ { p \in \mathcal { P } } \sum _ { \omega \in \Omega } p _ { \omega } ( \lambda ^ { k \omega \top } y ^ { k } + \zeta ^ { k \omega } ) .\tag{25}
$$

Algorithm 2 to solve (DR-TSS-MICP) is analogous to Algorithm 1. The master problem of (DR-TSS-MICP) at Iteration k is as follows:

$$
\begin{array} { r l } & { \underset { y , \eta } { \operatorname* { m i n } } c ^ { \top } y + \eta } \\ & { \mathrm { s . t . } \eta \geq h ^ { l } - ( f ^ { l } ) ^ { \top } y \forall l \in [ k - 1 ] , } \\ & { \qquad F y \geq a , \quad y \in { \mathcal K } _ { 1 } \cap \{ 0 , 1 \} ^ { n } . } \end{array}\tag{26}
$$

Theorem 3.1 states that Algorithm 2 can solve (DR-TSS-MICP) to optimality in finitely many iterations. A proof of Theorem 3.1 is analogous to that of Theorem 2.1.

Theorem 3.1 Suppose there exists an integer N such that after N iterations in Algorithm 1, each second-stage problem $\mathrm { C S u b } ( y ^ { k } , \omega )$ with k > N is solved to optimality using a branch and cut algorithm. Then Algorithm 1 returns an optimal solution of (DR-TSS-MICP) after finitely many iterations.

```latex
Algorithm 2 A decomposition branch and cut algorithm for solving (DR-TSS-MICP).
Initialization: $\overline { { L  \infty , U  \infty , k  1 } } .$
while U L >  do
Solve the first-stage problem (26) to optimality. Let $( \eta ^ { k } , y ^ { k } )$ be the optimal solution.
Update the lower bound as $L \gets$ current optimal value of the master problem.
Set the current best solution as $y ^ { * }  y ^ { k }$
for ω Ω do
Solve every second-stage problem CSub(y<sup>k</sup> , ω) for $\omega \in \mathcal { D }$ to some accuracy
using the branch and cut method.
Let $x ^ { k \bar { \omega } }$ be the best feasible solution identified in solving $\mathrm { C S u b } ( y ^ { k } , \omega )$
Derive the scenario based optimality constraint (21) by solving (22).
end for
Solve the optimization (25) to obtain the current worst-case probabilities $p ^ { k }$
Aggregate the inequalities (21) to obtain the inequality (24).
Add the aggregated optimality constraint (24) to the first-stage problem (26).
Update the upper bound as $\begin{array} { r } { \bar { \boldsymbol { U ^ { * } } }  \operatorname* { m i n } \{ \boldsymbol { U } , \boldsymbol { \mathrm { \Pi } } c ^ { \top } \boldsymbol { y } ^ { k } + \sum _ { \omega \in \Omega } p _ { \omega } ^ { \top } q ^ { \omega \top } \boldsymbol { x } ^ { k \omega } \} . } \end{array}$
$k \gets k + 1 .$
end while
Return $y ^ { * }$
```

## 4 A cutting plane algorithm for two-stage conic programs

The algorithms and analysis in the previous sections assumed that the second stage problems are solved to optimality using a branch and cut approach. Any second stage cuts generated in this algorithm are not globally valid. In this section we develop a pure cutting plane algorithm for solving (DR-TSS-MICP). A feature of this algorithm is generation of parametric inequalities that are globally valid for the two stage problem. The parametric inequalities are generated for each scenario towards finding a secondstage mixed-integer solution corresponding to an incumbent first stage binary solution obtained from solving the master problem. The resulting cuts are subsequently used to generate optimality constraints for the first-stage master problem. The algorithm proceeds by solving a sequence of master problems that generate binary solutions. An oracle for solving a mixed-integer conic program using a finite number of inequalities is given in [27, Algorithm 2]. For a solution $\hat { y } ~ = ~ y ^ { k }$ of the master problem, the algorithm for the two-stage conic problem uses a second oracle for solving a single scenario two-stage linear mixed-integer program:

$$
\operatorname* { m i n } \ q ^ { \top } { \boldsymbol x } \quad s . t . \ W { \boldsymbol x } \geq r - T \hat { \boldsymbol y } , \quad { \boldsymbol x } \in \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 2 } } ,\tag{27}
$$

using parametric cuts generated in the (y, x)-space that are valid for (27). This oracle (with a proof) is given in Appendix C. This oracle is combined with a modification of [27, Algorithm 2] to solve

$$
\begin{array} { r } { Q ( \widehat { \boldsymbol { y } } ) : = \operatorname* { m i n } \_ { \boldsymbol { q } } ^ { \top } \boldsymbol { x } \quad \mathrm { s . t . } \ : W \boldsymbol { x } \geq r - T \widehat { \boldsymbol { y } } , \quad \boldsymbol { x } \in { \mathcal { K } } _ { 2 } , \ \boldsymbol { x } \in { \mathbb { Z } } ^ { l _ { 1 } } \times { \mathbb { R } } ^ { l _ { 2 } } , } \end{array}\tag{28}
$$

using parametric cuts and supporting inequalities for $\displaystyle \kappa _ { 2 }$ . Specifically, let

$$
\mathcal { Z } : = \Big \{ ( y , x ) \in \{ 0 , 1 \} ^ { l _ { 0 } } \times \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 2 } } \Big | F y \geq a , W x + T y \geq r , y \in K _ { 1 } , x \in K _ { 2 } \Big \} .\tag{29}
$$

The parametric cuts and supporting inequalities valid for conv( ) have the form:

$$
R y + Q x \ge s , ~ C x \le 0 .\tag{30}
$$

Inequalities (30) are such that the optimal value and corresponding solution of (28) is equal to the optimal value and corresponding solution of the linear program:

$$
\operatorname* { m i n } \ q ^ { \top } x \quad \mathrm { s . t . } \ W x \geq r - T \hat { y } , \ Q x \geq s - R \hat { y } , \ C x \leq 0 , \quad x \in \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } .\tag{31}
$$

After adding the parametric cuts and supporting inequalities, optimality constraints are generated for the master problem. The algorithm iterates by solving the master problem again to identify a new binary solution. The algorithm stops when the known lower bound equals the upper bound. We now provide a detailed description of the algorithm, and show that such an algorithm terminates after generating a finite number of inequalities within a cutting plane framework.

## 4.1 Parametric cuts and solutions of second stage problems

Let us consider (27). A pseudo-code of our parametric cut generation algorithm for solving (27) is given in Algorithm 3. This algorithm is modified from [27, Algorithm 2]. The modifications and main steps are described below:

1. In Step 1 (Line 1), we solve the initial relaxation problem:

$$
\operatorname* { m i n } \ q ^ { \top } x \ \mathrm { ~ s . t . ~ } W x \geq r - T \hat { y } , \ x \in \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 2 } }\tag{32}
$$

using a finite cutting plane algorithm for mixed-integer linear programs, e.g., using the algorithm in [28].

2. Let $x ^ { ( n ) }$ be an incumbent mixed-integer solution to an outer approximation

$$
\begin{array} { r l } & { \underset { x \in \mathbb Z ^ { l _ { 1 } } \times \mathbb R ^ { l _ { 2 } } } { \operatorname* { m i n } } q ^ { \top } x \quad \mathrm { s . t . } W x \geq r - T \hat { y } , \ Q ^ { ( k ) } x \geq s ^ { ( k ) } - R ^ { ( k ) } \hat { y } , } \\ & { \qquad C ^ { ( k ) } x \leq 0 , \ \forall k \in [ n ] . } \end{array}\tag{33}
$$

Assume that $x ^ { ( n ) } \notin \mathcal { K } _ { 2 }$ . In Step 2, Line 5-6 of Algorithm 3, we solve the projection problem for the second stage variables:

$$
\operatorname* { m i n } \ \left\| z - x ^ { ( n ) } \right\| _ { 2 } ^ { 2 } \quad \mathrm { s . t . } z \in { \mathcal { K } } _ { 2 } .\tag{34}
$$

Let $z ^ { ( n + 1 ) }$ be the solution of (34). We add the separating inequality

$$
( x ^ { ( n ) } - z ^ { ( n + 1 ) } ) ^ { \top } x \le 0\tag{35}
$$

to the second stage feasible set (33). For simplicity, let $\{ C ^ { ( n ) } x \leq 0 \} : = \{ C ^ { ( n ) } x \leq$ $0 \} \cap \ \{ ( x ^ { ( n ) } - z ^ { ( { \bar { n } } + 1 ) } ) ^ { \top } x \ \leq \ 0 \}$ . In Step 2 (Lines 7) we use the oracle given by Theorem C.1 to solve the mixed-integer linear program:

min $q ^ { \top } x$

$$
\begin{array} { r } { \mathrm { s . t . } W x \geq r - T \hat { y } , \ Q ^ { ( k ) } x \geq s ^ { ( k ) } - R ^ { ( k ) } \hat { y } , C ^ { ( k ) } x \leq 0 , \ \forall k \in [ n ] , \ x \in \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 1 } } , } \end{array}\tag{36}
$$

by generating parametric inequalities $R ^ { ( n + 1 ) } y + Q ^ { ( n + 1 ) } x \geq s ^ { ( n + 1 ) }$ . Let us consider

min $q ^ { \top } x$

$$
\begin{array} { r l } & { \mathrm { s . t . ~ } W x \geq r - T \hat { y } , ~ Q ^ { ( k ) } x \geq s ^ { ( k ) } - R ^ { ( k ) } \hat { y } , ~ k \in [ n + 1 ] } \\ & { ~ C ^ { ( k ) } x \leq 0 , ~ \forall k \in [ n ] , ~ x \in \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } , } \end{array}\tag{37}
$$

where $R ^ { ( k ) } y + Q ^ { ( k ) } x \geq s ^ { ( k ) } , k \in [ n + 1 ]$ is valid for conv( ). Let $x ^ { ( n + 1 ) }$ be an optimal solution of (37) such that $x _ { j } ^ { ( n + 1 ) } \in \mathbb { Z } , j \in [ l _ { 1 } ]$

## 3. In Step 3 (Lines 9-10) of Algorithm 3, we consider

$$
\operatorname* { m i n } { q ^ { \top } x } \quad \mathrm { s . t . } W x \geq r - T \hat { y } , x _ { j } = x _ { j } ^ { ( n + 1 ) } , j \in [ l _ { 1 } ] , x \in K _ { 2 } .\tag{38}
$$

If (38) has a solution $\bar { x } ^ { ( n + 1 ) }$ on the boundary of $\mathcal { K } _ { 2 } , b d ( \mathcal { K } _ { 2 } )$ , and assume that the solver returns such a solution, then we add supporting inequalities ${ \cal C } ^ { ( n + 1 ) } x \le 0$ to (38) that pass through $\bar { x } ^ { ( n + 1 ) }$ and ensure that the optimal value of (38) is equal to the optimal value of

$$
\operatorname* { m i n } \ q ^ { \top } x \quad \mathrm { s . t . } \ W x \geq r - T \hat { y } , \ C ^ { ( n + 1 ) } x \leq 0 , \ x _ { j } = x _ { j } ^ { ( n + 1 ) } , \ j \in [ l _ { 1 } ] .\tag{39}
$$

Algorithm 3 An Algorithm for generating parametric and supporting inequalities   
mixed-integer conic program.   
1: Step 1: Set $n \gets 1 ,$ and $\mathcal { T } ^ { ( n ) }  \emptyset .$ Solve (32) using the oracle from [28]   
2: Let ${ \bf { \bar { \rho } } } _ { x } ( n )$ be the solution of the above initial relaxation.   
3: while ${ x ^ { ( n ) } \notin \mathcal { K } }$ do   
4: (Starting iteration $n + 1 . )$   
5: Step 2: Solve the projection problem (34).   
6: $\mathrm { L e t } \hat { z } ^ { ( n + 1 ) }$ be the optimal solution of (34). Add the cut (35) to (28).   
7: Solve (37) using the oracle in Sect. C.   
8: Let $x ^ { ( \overset { } { n } + \overset { . } { 1 } ) }$ and $\overset { \vartriangle } { \boldsymbol { L } } ^ { ( n + 1 ) }$ be an optimal solution and the optimal value of (37).   
9: Step $\mathfrak { Z } \colon \mathrm { L e t } \ x ^ { ( n + 1 ) } = ( x _ { Z } ^ { ( n + 1 ) } , x _ { R } ^ { ( n + 1 ) } ) , x _ { Z } ^ { ( n + 1 ) } \in \mathbb { Z } ^ { l _ { 1 } } , \overset { \circ } { x } _ { R } ^ { ( n + 1 ) } \in \mathbb { R } ^ { l _ { 2 } } .$   
10: Solve the continuous conic program (38).   
11: if (38) is feasible then   
12: Let $U ^ { ( n + 1 ) }$ be the optimal value of (38).   
13: if $L ^ { ( n + 1 ) } = { U } ^ { { ( n + 1 ) } ^ { \bullet } }$ then   
14: Stop and return the optimal solution of (38).   
15: end if   
16: if (38) has a solution that is in bd( ) then   
17: Find such an optimal solution of (38), and denote it by $\bar { x } ^ { ( n + 1 ) }$   
18: Generate all supporting valid inequalities ${ \cal C } ^ { ( n + 1 ) \top } x \dot { \leq } 0$ of at $\bar { x } ^ { ( n + 1 ) }$   
19: so that the optimal solution of (38) equals that of (39).   
20: end if   
21: end if   
22: $n  n + 1 .$   
23: end while   
24: Return $x ^ { ( n ) }$

<sup>Remark 4.1</sup> Note that (38) is a convex conic program. This problem is solved as a solution polishing step to identify solutions on the cone $\displaystyle \kappa _ { 2 }$ . The existence of a finite number of linear inequalities so that the objective value of (38) equal the objective value of (39) is due to [27, Lemma 3.3 and Lemma 4.2]. Since the second order cone program is defined by a convex function that is differentiable at all points other than zero, in this case the supporting inequality is uniquely available at all differentiable points. It is shown in [27, Lemma 4.1] that in the algorithm convergence to a zero solution can be detected at a finite iteration. Note also that for a second order cone, the projection problem (34) has a closed form solution. We refer the reader to [27] for a further discussion on these issues. A simpler algorithm that does not require the ability to generate supporting inequalities is also given in [27, Section 5]. However, this algorithm achieves -convergence while generating a finite number of inequalities. The -convergent algorithm can also be adapted to the current context.

Theorem 4.1 Assume that for a boundary solution of (38), we can identify a finite number of supporting inequalities $C ^ { ( n + 1 ) } x \leq 0 a t \bar { x } ^ { ( n + 1 ) }$ so that the objective value of (38) equal that of (39). Then Algorithm 3 solves (28) by adding finitely many cutting planes and supporting inequalities.

<sup>Proof</sup> The proof here follows the steps in the proof of [27, Theorem 3.1] with a few differences. Suppose Algorithm 3 does not terminate finitely. Then let $\{ ( \hat { y } , x ^ { ( n ) } ) \} _ { n = 1 } ^ { \infty }$ be the iterates generated by the algorithm. Note that the y-space variable are fixed to $\hat { y }$ at each iterate. Let $\{ ( \hat { y } , x ^ { ( n _ { i } ) } ) \} _ { i = 1 } ^ { \infty }$ be a convergent subsequence with the limit point $( \hat { y } , x ^ { * } )$ . By [27, Lemma 3.2, Lemma 4.1], we know that $x ^ { * } \in \mathsf { b d } ( K _ { 2 } )$ and $x ^ { * } \neq 0$ We focus on proving $L ^ { ( n _ { i } + 1 ) } = U ^ { ( n _ { i } + 1 ) }$ for sufficiently large $n _ { i } . \mathrm { B y } [ 2 7 $ , Lemma 3.1], there exists a ˆi such that $x _ { Z } ^ { ( n _ { i } ) } = x _ { Z } ^ { * } \in \mathbb { Z } ^ { l _ { 1 } }$ for any $i \geq \widehat { i }$ . Then we have $U ^ { ( n _ { i } + 1 ) } = U ^ { * }$ where $U ^ { * }$ is defined as

$$
U ^ { * } = \operatorname* { m i n } \ q ^ { \top } x \quad \mathrm { s . t . } \ W x \geq r - T \hat { y } , \ x _ { Z } = x _ { Z } ^ { * } , \ x \in \mathcal { K } _ { 2 } .\tag{40}
$$

In Algorithm $3 , x ^ { ( n _ { i } + 1 ) }$ and $L ^ { ( n _ { i } + 1 ) }$ are an optimal solution and the optimal value of the following mixed-integer linear program:

$$
L ^ { ( n _ { i } + 1 ) } : = \operatorname* { m i n } \ q ^ { \top } x \quad \mathrm { s . t . } W x \geq r - T \hat { y } , \ C ^ { ( k ) } x \leq 0 , \ \forall k \in [ n _ { i } ] , \ x \in \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 2 } } .\tag{41}
$$

After using the oracle given in Algorithm 5 to solve the mixed-integer linear program with a fixed $\hat { y }$ by adding parametric inequalities, we have the linear program:

$$
\begin{array} { r } { L ^ { ( n _ { i } + 1 ) } = \operatorname* { m i n } \ q ^ { \top } x \qquad } \\ { \mathrm { s . t . } \ W x \geq r - T \hat { y } , \ \qquad } \\ { \ Q ^ { ( k ) } x \geq s ^ { ( k ) } - R ^ { ( k ) } \hat { y } , \ \qquad \ } \\ { C ^ { ( k ) } x \leq 0 , \forall k \in [ n _ { i } ] \ x \in \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } , \ } \end{array}\tag{42}
$$

where the parametric inequalities $Q ^ { ( n _ { i } ) } x \geq s ^ { ( n _ { i } ) } - R ^ { ( n _ { i } ) } \hat { y }$ are valid for the following set

$$
\mathsf { c o n v } \{ ( y , x ) \in \mathbb { R } ^ { l _ { 0 } } \times \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 2 } } \mid F y \ge a , \ W x + T y \ge r , \ C ^ { ( k ) } x \le 0 \ \forall k \in [ n _ { i } - 1 ] \} .\tag{43}
$$

We have

$$
\begin{array} { r l } & { L ^ { ( n _ { i } + 1 ) } = \operatorname* { m i n } \ q ^ { \top } x \mathrm { ~ s . t . ~ } \left\{ \begin{array} { l l } { W x \geq r - T \hat { y } \ x \in \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 2 } } } \\ { C ^ { ( k ) } x \leq 0 , \ \forall k \in [ n _ { i } ] } \end{array} \right. } \\ & { \qquad = \operatorname* { m i n } \ q ^ { \top } x \mathrm { ~ s . t . ~ } W x \geq r - T \hat { y } , x _ { Z } = x _ { Z } ^ { * } , x \in \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } , x \in \mathcal { K } _ { 2 } , } \\ & { = U ^ { * } = U ^ { ( n _ { i } + 1 ) } . } \end{array}\tag{44}
$$

Therefore, Algorithm 3 should terminate. Note that we when the algorithm terminates, the optimal objective value of the MILP (37) will be equal to the optimal objective value of the conic program (38), but the optimal solutions of the two problems do not have to be the same in general (these problems may have multiple optimal solutions).

## 4.2 Solving two-stage conic programs using cutting planes

In this section we develop a finite cutting plane algorithm for solving two-stage conic programs with binary first stage, and mixed-integer second stage variables. Let us first consider a single scenario second-stage problem:

$$
\begin{array} { r l } & { \displaystyle \mathcal { Q } ( y , \xi ^ { \omega } ) = \displaystyle \operatorname* { m i n } _ { x ^ { \omega } } q ^ { \omega \top } x ^ { \omega } } \\ & { \quad \quad \quad \mathrm { s . t . ~ } W ^ { \omega } x ^ { \omega } \geq r ^ { \omega } - T ^ { \omega } y , x ^ { \omega } \in { \mathcal K } _ { 2 } , x ^ { \omega } \in { \mathbb Z } ^ { l _ { 1 } } \times { \mathbb R } ^ { l _ { 2 } } . } \end{array}\tag{45}
$$

By assumption $\{ x ^ { \omega } \mid W ^ { \omega } \geq r ^ { \omega } - T ^ { \omega } y \}$ is bounded for all feasible first stage solutions $y ^ { \dot { k } }$

Let $y ^ { k }$ be a binary solution obtained from solving the master problem at the kth iteration, and reinterpret ${ \hat { y } } : = y ^ { k }$ . For each scenario all the parametric and supporting inequalities generated from Algorithm 3 are represented by $\mathbf { Q } ^ { k \omega } x ^ { \omega } \geq \mathbf { s } ^ { k \omega } - \mathbf { \tilde { R } } ^ { k \omega } y ^ { k \omega }$ and $\mathbf { C } ^ { k \omega } x ^ { \omega } \leq 0$ so that (45) has a mixed-integer solution. We now find a valid inequality for the first-stage problem, and add it to the master problem at an incumbent solution. This inequality is obtained from an aggregation over all scenarios, using probabilities obtained from solving an optimization problem. The first-stage inequality generation, which is similar to the one given in previous sections, is now described.

Lemma 4.1 Let $y ^ { k }$ be an incumbent binary solution to the master problem at iteration k. Let $\lambda ^ { k \omega } \ge 0 , \mu ^ { k \omega } \ge 0$ and $\gamma ^ { k \omega } \geq 0$ be the optimal dual multipliers corresponding to the constraints $W ^ { \omega } x ^ { \omega } \geq r ^ { \omega } - T ^ { \omega } y ^ { k } , \mathbf { Q } ^ { k \omega } x ^ { \omega } \geq \mathbf { s } ^ { k \omega } - \mathbf { R } ^ { k \omega } y ^ { k }$ , and $\mathbf { C } ^ { k \omega } x ^ { \omega } \leq 0$ for the problem (31). The linear programming duality implies that

$$
\begin{array} { r } { \boldsymbol { Q } ( \boldsymbol { y } ^ { k } , \boldsymbol { \xi } ^ { \omega } ) = \lambda ^ { k \omega ^ { \top } } \boldsymbol { r } ^ { \omega } + \mu ^ { k \omega ^ { \top } } \mathbf { s } ^ { k \omega } - ( \lambda ^ { k \omega ^ { \top } } T ^ { \omega } + \mu ^ { k \omega ^ { \top } } \mathbf { R } ^ { k \omega } ) \boldsymbol { y } ^ { k } , } \end{array}\tag{46}
$$

$$
\begin{array} { r } { \boldsymbol { \mathcal { Q } } ( \boldsymbol { y } , \boldsymbol { \xi } ^ { \omega } ) \geq \boldsymbol { \lambda } ^ { k \omega ^ { \top } } \boldsymbol { r } ^ { \omega } + \boldsymbol { \mu } ^ { k \omega ^ { \top } } \mathbf { s } ^ { k \omega } - ( \boldsymbol { \lambda } ^ { k \omega ^ { \top } } \boldsymbol { T } ^ { \omega } + \boldsymbol { \mu } ^ { k \omega ^ { \top } } \mathbf { R } ^ { k \omega } ) \boldsymbol { y } , } \end{array}\tag{47}
$$

where the second inequality holds for any feasible first-stage solution y.

Note that the inequality in Lemma 4.1 does not involve the multipliers corresponding to constraints $\mathbf { C } ^ { k \omega } x \ \leq \ 0$ . This is because these constraints do not involve y variables. The worst-case probability distribution corresponding to $y ^ { k }$ is given by an optimal solution of the following problem:

$$
\operatorname* { m a x } _ { P \in \mathcal { P } } \sum _ { \omega \in \Omega } p _ { \omega } Q ( y ^ { k } , \xi ^ { \omega } ) .\tag{48}
$$

Let $p _ { \omega } ^ { k }$ be an optimal solution of (48). Then the following valid inequality is added to the master problem:

$$
\eta \geq \sum _ { \omega \in \Omega } p _ { \omega } ^ { k } ( \lambda ^ { k \omega \top } r ^ { \omega } + \mu ^ { k \omega \top } \mathbf { s } ^ { k \omega } ) - \sum _ { \omega \in \Omega } p _ { \omega } ^ { k } ( \lambda ^ { k \omega \top } T ^ { \omega } + \mu ^ { k \omega \top } \mathbf { R } ^ { k \omega } ) y .\tag{49}
$$

The master problem at the outer iteration K is given as follows:

$$
\begin{array} { r l } & { \operatorname* { m i n } { \ c ^ { \top } y } + \eta } \\ & { \mathrm { s . t . } F y \ge a , \ y \in \{ 0 , 1 \} ^ { n } \cap \mathcal K _ { 1 } , } \\ & { \qquad \eta \ge \displaystyle \sum _ { \omega \in \varOmega } p _ { \omega } ^ { k } ( \lambda ^ { k \omega \top } r ^ { \omega } + \mu ^ { k \omega \top } \mathbf s ^ { k \omega } ) } \\ & { \qquad - \displaystyle \sum _ { \omega \in \mathcal D } p _ { \omega } ^ { k } ( \lambda ^ { k \omega \top } T ^ { \omega } + \mu ^ { k \omega \top } \mathbf R ^ { k \omega } ) y \qquad \forall k \in [ K - 1 ] . } \end{array}\tag{50}
$$

This master problem can now be solved using [27, Algorithm 2] to generate a new incumbent solution $y ^ { k + 1 }$ . Algorithm 4 gives a pseudo-code of our cutting plane method for solving (DR-TSS-MICP). The following theorem shows that this algorithm will stop correctly after generating a finite number of inequalities. Its proof is given in Appendix B.

Theorem 4.2 Assume that the conditions of Theorem 4.1 hold. Then, Algorithm 4 terminates after adding finitely many inequalities, and returns an optimal solution of (DR-TSS-MICP).

Algorithm 4 A cutting plane algorithm for solving (DR-TSS-MICP).   
1: Set k 0, L<sup>k</sup> , and $U ^ { k }  \infty .$   
2: while $L ^ { k } < U ^ { k }$ do   
3: Start iteration $k + 1 .$   
4: Solve (50). Let $y ^ { k + 1 }$ and $L ^ { k + 1 }$ be an optimal solution and the optimal value of (50).   
5: Solve (28) for every scenario ω with $y ^ { k + 1 }$ as the input.   
6: Solve (48) based on $y ^ { k + 1 }$ , and let $\{ p _ { \omega } ^ { \tilde { k } + 1 }$ ω Ω be an optimal solution of (48).   
7: Generate the valid inequality (49) based on $y ^ { k + 1 }$ and $\{ p _ { \omega } ^ { k + \bar { 1 } } : ~ \omega \in \varOmega \}$   
8: Add this new inequality to (50).   
9: Set $\begin{array} { r } { U ^ { k + 1 } \gets \sum _ { \omega \in \Omega } \bar { p } _ { \omega } ^ { k + 1 } \mathcal { Q } ( y ^ { k + 1 } , \xi ^ { \omega } ) } \end{array}$   
10: Set $k \gets k + 1 .$   
11: end while   
12: Return $y ^ { k } .$

<sup>Remark 4.2</sup> We have shown that it is possible to solve (DR-TSS-MICP) by generating parametric inequalities and first stage cuts only. In practice, the parametric inequalities may be combined with the branch and cut approach for solving the second stage problems. Specifically, parametric inequalities may be added for as long as they are effective, and then one may proceed to solve the second stage problems using the branch-and-cut approach. The inequality generated from using the technique in Sects. 2 and 3 remains valid. This is because the parametric inequalities are globally valid. It may also be possible to generate parametric inequalities and second stage cuts by exploiting the definition of a specific cone. For example, generation of inequalities for a second order cone have been studied before. We refer the reader to [29,30] for a discussion on this topic.

## 5 Numerical experiments using a distributionally robust facility location model

We now discuss computational performance of the decomposition branch and cut algorithm developed in this paper to solve larger instances of DR-TSS-MISOCP. For this purpose we consider a reformulation of the utility robust facility location problem (RFL) investigated in [31]. In the RFL problem, we need to decide location of service centers from a given set of locations. Customers gain a certain utility from the service center location decisions. The objective is to maximize the expectation of total utilities gained by customers. The RFL model in [31] is studied for the case where the customer demand is deterministic. In the numerical experiments of this paper, we investigate a general version of the RFL model allowing for stochastic customer demand. We assume that the demand has a finite support (finitely many scenarios), and we robustify the model by evaluating the expected total utility via the worst-case probability distribution over the scenarios. The RFL problem with stochastic demand subject to distributional ambiguity is given as follows:

$$
\begin{array} { r l } & { \displaystyle \operatorname* { m a x } _ { \mathbf { y } } ~ c ^ { \top } { \mathbf { y } } + \displaystyle \operatorname* { m i n } _ { P \in \mathcal { P } ^ { \mathcal { D } } } \mathbb { E } _ { P } [ \mathcal { Q } ( { \mathbf { y } } , \boldsymbol { \xi } ^ { \omega } ) ] } \\ & { \mathrm { s . t . } ~ \displaystyle \sum _ { j \in F } b _ { j } y _ { j } \leq B , \quad y _ { j } \in \{ 0 , 1 \} \forall j \in F , } \end{array}\tag{SD-RFL}
$$

where y is the location vector of facilities, $b _ { j }$ is the cost of opening a facility at location $j \in F$ , B is the budget, and the the recourse function $\mathcal { Q } ( \boldsymbol { y } , \omega )$ represents the total utility of customers in scenario $\omega ,$ and it is given by the following second-stage problem:

$$
\begin{array} { r l } & { \displaystyle \mathcal { Q } ( \boldsymbol { y } , \boldsymbol { \xi } ^ { \omega } ) = \operatorname* { m a x } \ \sum _ { i \in S } \sum _ { j \in F } U ^ { \omega i j } } \\ & { \mathrm { s . t . } \ U ^ { \omega i j 1 } \leq ( \hat { \boldsymbol { \beta } } ^ { i j } ) ^ { \top } \boldsymbol { v } ^ { \omega i j 1 } - b ^ { i j } \| ( \boldsymbol { A } ^ { i j } ) ^ { - 1 / 2 } \boldsymbol { v } ^ { \omega i j 1 } \| , } \\ & { \quad \quad U ^ { \omega i j 2 } \leq ( \hat { \boldsymbol { \beta } } ^ { i j } ) ^ { \top } \boldsymbol { v } ^ { \omega i j 2 } - \sqrt { \gamma _ { 2 } ^ { i j } } \| ( \widehat { \boldsymbol { \Sigma } } ^ { i j } ) ^ { 1 / 2 } \boldsymbol { v } ^ { \omega i j 2 } \| , } \end{array}\tag{RSP}
$$

$$
\begin{array} { r } { U ^ { \omega i j } = U ^ { \omega i j 1 } + U ^ { \omega i j 2 } , ~ v ^ { \omega i j } = v ^ { \omega i j 1 } + v ^ { \omega i j 2 } , } \end{array}
$$

$$
v _ { k } ^ { \omega i j 1 } \leq R ^ { \omega i j } s ^ { \omega i j } , \quad v _ { k } ^ { \omega i j 2 } \leq R ^ { \omega i j } ( 1 - s ^ { \omega i j } )
$$

$$
v _ { k } ^ { \omega i j } \leq R ^ { \omega i j } y _ { k } , \quad v _ { k } ^ { \omega i j } \leq x _ { i j } ^ { \omega } , \quad v _ { k } ^ { \omega i j } \geq x _ { i j } ^ { \omega } - R ^ { \omega i j } ( 1 - y _ { k } ) ,
$$

$$
\forall i \in S , \forall j \in F , \forall k \in F ,
$$

$$
\pmb { x } ^ { \omega } \in X ^ { \omega } ( \pmb { y } ) , \ s ^ { \omega i j } \in \{ 0 , 1 \} , \ U ^ { \omega i j } , U ^ { \omega i j 1 } , U ^ { \omega i j 2 } \geq 0 ,
$$

$$
{ \pmb v } ^ { \omega i j } , { \pmb v } ^ { \omega i j 1 } , { \pmb v } ^ { \omega i j 2 } \in \mathbb { R } _ { + } ^ { | F | } \forall i \in S , \forall j \in F ,
$$

where the feasible set $X ^ { \omega } ( \mathfrak { y } )$ is defined as

$$
X ^ { \omega } ( \pmb { y } ) : = \left\{ x _ { i j } ^ { \omega } \forall i \in S , \forall j \in F \left| \begin{array} { l } { \sum _ { i \in S } x _ { i j } ^ { \omega } \leq C _ { j } y _ { j } \forall j \in F , } \\ { \sum _ { j \in F } x _ { i j } ^ { \omega } \leq D _ { i } \forall i \in S , } \\ { x _ { i j } ^ { \omega } \geq 0 \qquad \forall i \in S , \forall j \in F } \end{array} \right. \right\} .\tag{51}
$$

The parameter $R ^ { \omega i j }$ is defined as $R ^ { \omega i j } = \operatorname* { m i n } \{ D _ { i } ^ { \omega } , C _ { j } \}$ , where $D _ { i } ^ { \omega }$ is the demand from customer site i in scenario $\omega ,$ and $C _ { j }$ is the capacity of facility at location $j .$ . Note that (SD-RFL) is a DR-TSS-MISOCP problem. Here we have used the results in [31] for the deterministic (single scenario case) to give the more general formulation for the stochastic case. The two second order cone and the binary variables appearing in the model are due to reformulation of a worst-case utility defined over an ambiguity set. A detailed explanation of the deterministic model formulation is provided in [31].

## 5.1 Numerical instance generation

We generated 18 instances of (SD-RFL) to test the computational performance of the decomposition algorithm. The instances are labeled as FL0, FL1, …, FL17. We now describe the numerical instance generation. The number of customer sites S is given in the second column of Table 3. The customer sites are points in a $1 5 \times 1 5$ two-dimensional square. The two coordinates of each customer site are generated using a uniform random variable in the range $[ 0 , 1 5 ] ^ { 2 }$ . Every customer site is also a candidate service center location, i.e., $F = S$ . The parameters c that represent the extra gain in establishing service centers in the (SD-RFL) model are set to zero in all the numerical instances. Therefore, the instances only consider the total expected utility gained by the customers, which is computed from the evaluation of the second stage problems. Since the optimal solution is determined primarily based on the solution of the second stage problems, the models become considerably harder. The cost of establishing each service center is 1, i.e., $b _ { j } = 1$ for all $j \in F$ in (SD-RFL). The total budget is given in the third column of Table 3. For every $j \in F$ , the capacity $C _ { j }$ is generated from the interval 100, 180 using a uniform distribution. To define the parameters $\hat { \boldsymbol { \beta } } ^ { i j }$ , we follow the approach in [31]. We first define an effective distance $L _ { 0 } = 5$ , and define an effective set $F _ { i }$ of service centers for each $i \in S$ such that $F _ { i } = \left\{ j \in F \left| \| { \pmb x } ^ { j } - { \pmb x } ^ { i } \| _ { 2 } \leq L _ { 0 } \right. \right\}$ , where $\boldsymbol { x } ^ { i }$ is the coordinate vector of the customer site $i \in S$ . The parameters $\hat { \boldsymbol { \beta } } ^ { i j }$ are set as follows:

$$
\begin{array} { r } { \hat { \boldsymbol { \beta } } _ { k } ^ { i j } = \left\{ \begin{array} { l l } { 1 0 \times \left( 1 - \| \boldsymbol { x } ^ { i } - \boldsymbol { x } ^ { j } \| _ { 2 } / L _ { 0 } \right) \quad } & { \mathrm { i f ~ } j \in F _ { i } \mathrm { ~ a n d } k = j } \\ { 1 - \| \boldsymbol { x } ^ { i } - \boldsymbol { x } ^ { k } \| _ { 2 } / L _ { 0 } } & { \mathrm { i f ~ } j \in F _ { i } \mathrm { ~ a n d } k \neq j } \\ { 0 } & { \mathrm { i f ~ } j \in F \setminus F _ { i } , \forall k \in F . } \end{array} \right. } \end{array}\tag{52}
$$

Thus, the parameters reflect inverse proportionality to utility with respect to distance. The covariance matrix ${ \widehat { \pmb { \Sigma } } } ^ { i j }$ (for all $i \in S , \ j \in F )$ is set to be $\widehat { \pmb { \Sigma } } ^ { i j } = Q ^ { i j \top } Q ^ { i j }$ , where $\varrho ^ { i j }$ is a $| F | \times | F |$ matrix with each entry randomly generated from 0, 1 . The matrix $A ^ { i j }$ (for all $i \in S , \ j \in F )$ is set to be $\bar { A } ^ { i j } = I _ { | F | } \bar { + } 0 . 3 ~ Q ^ { i j \top } Q ^ { i j }$ , where $\boldsymbol { I } _ { \left| F \right| }$ is the $| F | \times | F |$ identity matrix. We set $\gamma ^ { i j } = 0 . 2$ and $b ^ { i j } = 0 . 2$ for all $i \in S , j \in F$ . In our test results we use the total variation (TV) distance [32] as the metric to measure the distance between two probability distributions on the scenario space. The ambiguity set $\mathcal { P } ^ { \varOmega }$ in (SD-RFL) is defined as

$$
\mathcal { P } ^ { \itOmega } = \Bigg \{ p \bigg | \sum _ { \omega \in \itOmega } p _ { \omega } = 1 , \ \sum _ { \omega \in \itOmega } | p _ { \omega } - p _ { \omega } ^ { 0 } | \leq d _ { T V } \Bigg \} ,\tag{53}
$$

where $\pmb { p } ^ { 0 }$ is the nominal probability distribution which is defined as $p _ { \omega } ^ { 0 } = 1 / | \varOmega |$ in the experiments. We set the ambiguity distance $d _ { T V } = 0 . 1$ in the experiments. For each scenario, the demand $D _ { i } ^ { \omega }$ is generated randomly from the interval 40, 60 for all $i \in S$ . Instance FL1 with 500 scenarios are labeled as FL1-500, and the labels are similar for other instances.

## 5.2 Cuts for second stage models

It is possible to strengthen the second stage models through generation of tangent inequalities. These tangent inequalities are described in [31] for a single scenario (deterministic) case. However, they are also applicable for the second stage model as the developed inequalities are independent of the first stage decisions. Properties of the cuts and numerical methods used to generate these tangent inequalities for the model under consideration are given in Sect. 4 of [31]. We added these inequalities for $\omega \in \Omega , i \in S$ and $j \in F$ at the $t ^ { \mathrm { { t h } } }$ main iteration of the decomposition algorithm. Specifically, the added cuts take the form:

$$
U ^ { \omega i j } \leq \tau ^ { \omega i j t \top } \pmb { v } ^ { \omega i j } + \rho ^ { \omega i j t } ,\tag{54}
$$

where $\pmb { \tau } ^ { \omega i j t }$ and $\rho ^ { \omega i t }$ are coefficients of a cut.

## 5.3 Experience with an extended formulation of (SD-RFL)

We first tested whether an off-the-shelf solver can handle an extensive form reformulation of (SD-RFL). In this test, we set $d _ { T V } = 0 , { \mathrm { i . e . } }$ ., no demand ambiguity is assumed. The extended reformulation used in this test is given in Appendix E. To test the effectiveness of the extended reformulation approach we solved small instances:

Table 1 Numerical performance of solving a small instance of (SD-RFL) using the extended reformulation, and the decomposition branch and cut algorithm (DBC)
<table><tr><td rowspan="2">ID</td><td rowspan="2">|Ω|</td><td colspan="4">Extended formulation</td><td colspan="3">DBC</td></tr><tr><td>Obj</td><td>Gap(%)</td><td>Load-T(s)</td><td> $\mathrm { S o l \mathrm { - } T ( s ) }$ </td><td>Obj</td><td>Gap(%)</td><td>Sol-T(s)</td></tr><tr><td>FL0</td><td>100</td><td>7094.28</td><td>0.00</td><td>189</td><td>194</td><td>7094.28</td><td>0.00</td><td>78</td></tr><tr><td>FL0</td><td>500</td><td>7121.65</td><td>0.00</td><td>952</td><td>1381</td><td>7121.65</td><td>0.00</td><td>157</td></tr><tr><td>FL0</td><td>1000</td><td>7119.02</td><td>0.00</td><td>2034</td><td>4495</td><td>7119.02</td><td>0.00</td><td>361</td></tr></table>

The total variation distance is set to be 0

FL0 with 100, 500 and 1000 scenarios. We also solved these instances using the proposed decomposition algorithm. We give the best objective value, the optimality gap and the solution time for these approaches in Table 1. These numerical results show that the extensive formulation as well as the decomposition approach can solve FL0- 100, FL0-500 and FL0-1000 instances to optimality. Although the extensive form reformulation of FL0 can be solved to optimality, the total time (loading time plus solution time) required by the 500 and 1000 scenario instances is more than ten times greater than that for the decomposition algorithm. We also note that the difference between the objective values of FL0 with 500 scenarios and 1000 scenarios is about 0.037%, suggesting that the objective value has nearly converged for problems with 500 scenarios.

The extensive form formulation of FL1-500 has $2 . 1 2 \times 1 0 ^ { 7 }$ continuous variables, $2 \times 1 0 ^ { 5 }$ binary variables, $3 . 2 6 \times 1 0 ^ { 7 }$ rows, $2 . 1 4 \times 1 0 ^ { 7 }$ columns, and $4 \times 1 0 ^ { 5 }$ quadratic constraints. The Gurobi solver takes about 50 minutes to load the model and it runs out of memory (4 GB) when solving the root relaxation problem.

## 5.4 Experience with the decomposition algorithm for solving (SD-RFL)

We used the decomposition algorithm to solve 18 (SD-RFL) instances of the facility location problem models as stochastic programs $( d _ { T V } = 0 )$ , and their distributionally robust counterparts $( d _ { T V } = 0 . 1 )$ . The results for $| \varOmega | = 5 0 0$ and $d _ { T V } = 0$ are given in Table 2 and those with $| \varOmega | = 5 0 0$ and $d _ { T V } = 0 . 1$ are given in Table 3. The time limit is set to 24 hours and 60 cores are used for each instance when solving the second stage programs. In Table 3, the ‘Init. LB’ and ‘Init. $\mathrm { g a p } ^ { \mathrm { , } }$ columns give the initial lower bound and optimality gap at the beginning of the algorithm. The initial first-stage solution is determined by solving a RFL model with deterministic demand. The deterministic demand is taken to be expected demand, where the expectation is calculated from the generated data. The initial lower bound is the (SD-RFL) objective evaluated at the first-stage solution for this deterministic model. The $\mathbf { \dot { \mathbf { \rho } } O b j } ^ { \mathbf { \prime } }$ and ‘final gap’ columns give the best objective value and the final optimality gap when the 24- hour time limit is reached. The optimality gap is defined as $( U B - L B ) / U B \times 1 0 0 \%$ , where $L B$ and U B are lower and upper bounds of the optimal value. The ‘Iters column is the number of main iterations in the decomposition algorithm. The ‘masT’ and ‘scenT’ columns give the percentage of time spent on the master problem and scenario problems, respectively. The number of cuts generated is given in the column ‘Cuts’, which is averaged over the iterations and scenarios.

Table 2 Numerical results for solving (SD-RFL) using the DBC algorithm. Every instance has 500 scenarios and the total variation distance is set to be 0. The column ‘Cuts’ gives the average number of cuts generated, where the average is taken over scenarios and iterations. The values in columns ‘Init. Gap’, ‘Gap’, ‘masT’ and ‘senT’ are in percentage
<table><tr><td>ID</td><td>|S|</td><td>B</td><td>Init. LB</td><td>Init. gap</td><td>Obj</td><td>Gap</td><td>Iters</td><td>masT</td><td>scenT</td><td>Cuts</td></tr><tr><td>FL0-500</td><td>10</td><td>5</td><td>7117.2</td><td>58.8</td><td>7282.3</td><td>0.0</td><td>126</td><td>23.8</td><td>76.2</td><td>63</td></tr><tr><td>FL1-500</td><td>20</td><td>5</td><td>5386.6</td><td>63.1</td><td>5438.7</td><td>0.4</td><td>921</td><td>7.8</td><td>92.2</td><td>141</td></tr><tr><td>FL2-500</td><td>40</td><td>5</td><td>5257.6</td><td>59.3</td><td>5457.8</td><td>1.5</td><td>323</td><td>7.9</td><td>92.1</td><td>264</td></tr><tr><td>FL3-500</td><td>40</td><td>10</td><td>6530.6</td><td>66.2</td><td>7214.5</td><td>20.9</td><td>155</td><td>7.8</td><td>92.2</td><td>262</td></tr><tr><td>FL4-500</td><td>60</td><td>5</td><td>5291.0</td><td>64.8</td><td>5599.1</td><td>0.4</td><td>143</td><td>7.5</td><td>92.5</td><td>390</td></tr><tr><td>FL5-500</td><td>60</td><td>10</td><td>8111.5</td><td>71.6</td><td>8482.0</td><td>7.9</td><td>294</td><td>6.7</td><td>93.3</td><td>473</td></tr><tr><td>FL6-500</td><td>80</td><td>5</td><td>4691.8</td><td>70.6</td><td>5018.3</td><td>6.7</td><td>254</td><td>6.2</td><td>93.8</td><td>530</td></tr><tr><td>FL7-500</td><td>80</td><td>10</td><td>7940.8</td><td>69.7</td><td>8769.8</td><td>16.7</td><td>210</td><td>7.2</td><td>92.8</td><td>503</td></tr><tr><td>FL8-500</td><td>100</td><td>5</td><td>5402.9</td><td>68.4</td><td>5552.4</td><td>8.2</td><td>204</td><td>7.2</td><td>92.8</td><td>643</td></tr><tr><td>FL9-500</td><td>100</td><td>10</td><td>9175.4</td><td>64.5</td><td>9942.8</td><td>17.6</td><td>169</td><td>6.8</td><td>93.2</td><td>800</td></tr><tr><td>FL10-500</td><td>200</td><td>5</td><td>5195.0</td><td>58.6</td><td>5626.7</td><td>8.5</td><td>182</td><td>7.0</td><td>93.0</td><td>691</td></tr><tr><td>FL11-500</td><td>200</td><td>10</td><td>8364.2</td><td>67.5</td><td>9050.4</td><td>21.7</td><td>137</td><td>7.2</td><td>92.8</td><td>1142</td></tr><tr><td>FL12-500</td><td>300</td><td>5</td><td>5285.9</td><td>66.3</td><td>5655.8</td><td>8.5</td><td>187</td><td>6.5</td><td>93.5</td><td>889</td></tr><tr><td>FL13-500</td><td>300</td><td>10</td><td>8623.5</td><td>62.2</td><td>9036.8</td><td>18.4</td><td>147</td><td>5.8</td><td>94.2</td><td>1012</td></tr><tr><td>FL14-500</td><td>400</td><td>5</td><td>5074.5</td><td>74.7</td><td>5526.3</td><td>8.0</td><td>145</td><td>6.7</td><td>93.3</td><td>758</td></tr><tr><td>FL15-500</td><td>400</td><td>10</td><td>8466.4</td><td>74.7</td><td>8952.5</td><td>23.3</td><td>158</td><td>7.6</td><td>92.4</td><td>863</td></tr><tr><td>FL16-500</td><td>500</td><td>5</td><td>5499.0</td><td>68.7</td><td>5983.1</td><td>9.3</td><td>160</td><td>7.2</td><td>92.8</td><td>1007</td></tr><tr><td>FL17-500</td><td>500</td><td>10</td><td>8551.7</td><td>76.2</td><td>9080.2</td><td>21.6</td><td>147</td><td>7.3</td><td>92.7</td><td>1245</td></tr><tr><td>Average</td><td></td><td></td><td></td><td>67.0</td><td></td><td>11.1</td><td>226</td><td>8.0</td><td>92.0</td><td>649</td></tr></table>

Instance FL0-500 is solved to optimality in 158 seconds using 60 cores.  
Instances FL1-500– FL17-500 are solved using 60 cores with 24-hour time limit

Tables 2 and 3 show that, except for the FL0 instances, the computational time spend in solving scenario problems is more than 90%. It is seen that instance FL0-500 is solved to optimality, and for the other 17 instances optimality gap remains when 24 hour time limit is reached. For instances FL1-500, FL2-500 and FL4-500 the final optimality gap is relatively small. For the stochastic programming instances of these problems, as indicated in Table 2, the gap is 0.4%, 1.5% and 0.4%, respectively. The gap for these instances is approximately 0.5%, 1.6% and 0.5% for the distributional robust case (see Table 3). This is a significant improvement to the gap at the initial solution. In both tables we observe that the objective value of the best known solution is improved at the first significant digit. For the results reported in Table 2 the improvement in the objective value ranges from 1% to 10% (average 5.5%), where as for the results reported in Table 3 the improvement ranges from 1% to 15% (average 8.6%). In all cases there is a very significant reduction in the optimality gap known at the initial solution. For the stochastic programming problems the optimality gap reduces from 67% on the average to approximately 11%. For the distributional robust counterparts this gap reduces from the inital gap of approximately 70% to 11.8%. The fact that initial solutions improve significantly suggests that the solutions obtained by ignoring randomness are sub-optimal, and the extent of sub-optimality increases with ambiguity in the demand distribution.

Table 3 Numerical results for solving (SD-RFL) using the DBC algorithm. Every instance has 500 scenarios and the total variation distance is set to be 0.1
<table><tr><td>ID</td><td>|S|</td><td>B</td><td>Init. LB</td><td>Init. gap</td><td>Obj</td><td>Gap</td><td>Iters</td><td>masT</td><td>scenT</td><td>Cuts</td></tr><tr><td>FL0-500</td><td>10</td><td>5</td><td>6988.1</td><td>55.9</td><td>7091.28</td><td>0</td><td>138</td><td>23.2</td><td>76.8</td><td>68</td></tr><tr><td>FL1-500</td><td>20</td><td>5</td><td>5324.6</td><td>64.1</td><td>5400.3</td><td>0.5</td><td>998</td><td>7.3</td><td>92.7</td><td>133</td></tr><tr><td>FL2-500</td><td>40</td><td>5</td><td>5002.3</td><td>67.9</td><td>5378.7</td><td>1.6</td><td>289</td><td>7.7</td><td>92.3</td><td>261</td></tr><tr><td>FL3-500</td><td>40</td><td>10</td><td>6315.5</td><td>69.8</td><td>7153.7</td><td>20.8</td><td>140</td><td>7.9</td><td>92.1</td><td>259</td></tr><tr><td>FL4-500</td><td>60</td><td>5</td><td>5134.7</td><td>68.9</td><td>5496.4</td><td>0.5</td><td>141</td><td>7.5</td><td>92.5</td><td>363</td></tr><tr><td>FL5-500</td><td>60</td><td>10</td><td>7255.1</td><td>71.5</td><td>8326.5</td><td>9.5</td><td>269</td><td>6.8</td><td>93.2</td><td>453</td></tr><tr><td>FL6-500</td><td>80</td><td>5</td><td>4129</td><td>78.4</td><td>4926.6</td><td>7.2</td><td>253</td><td>6.5</td><td>93.5</td><td>483</td></tr><tr><td>FL7-500</td><td>80</td><td>10</td><td>7650.2</td><td>70.7</td><td>8555</td><td>18.5</td><td>214</td><td>7.3</td><td>92.7</td><td>511</td></tr><tr><td>FL8-500</td><td>100</td><td>5</td><td>4765.3</td><td>69.4</td><td>5519.6</td><td>8.4</td><td>228</td><td>7.7</td><td>92.3</td><td>687</td></tr><tr><td>FL9-500</td><td>100</td><td>10</td><td>8931.8</td><td>69.4</td><td>9682.6</td><td>18.1</td><td>197</td><td>7</td><td>93</td><td>760</td></tr><tr><td>FL10-500</td><td>200</td><td>5</td><td>4845.2</td><td>63.2</td><td>5472.3</td><td>8.2</td><td>177</td><td>7.1</td><td>92.9</td><td>632</td></tr><tr><td>FL11-500</td><td>200</td><td>10</td><td>8439.1</td><td>71.1</td><td>8992</td><td>23.6</td><td>146</td><td>7</td><td>93</td><td>1217</td></tr><tr><td>FL12-500</td><td>300</td><td>5</td><td>5169.2</td><td>65.2</td><td>5575.1</td><td>8.5</td><td>179</td><td>6.5</td><td>93.5</td><td>856</td></tr><tr><td>FL13-500</td><td>300</td><td>10</td><td>8435.7</td><td>70.3</td><td>8974.8</td><td>19.7</td><td>166</td><td>6.2</td><td>93.8</td><td>983</td></tr><tr><td>FL14-500</td><td>400</td><td>5</td><td>4855.7</td><td>73.2</td><td>5489.3</td><td>9.4</td><td>142</td><td>6.8</td><td>93.2</td><td>792</td></tr><tr><td>FL15-500</td><td>400</td><td>10</td><td>8339.5</td><td>76.4</td><td>8832.3</td><td>23.6</td><td>139</td><td>7.3</td><td>92.7</td><td>941</td></tr><tr><td>FL16-500</td><td>500</td><td>5</td><td>5344.2</td><td>76.3</td><td>5814.7</td><td>9.8</td><td>143</td><td>6.9</td><td>93.1</td><td>922</td></tr><tr><td>FL17-500</td><td>500</td><td>10</td><td>8450.7</td><td>80.2</td><td>8939.2</td><td>24.2</td><td>137</td><td>7.6</td><td>92.4</td><td>1203</td></tr><tr><td>Average</td><td></td><td></td><td></td><td>70.1</td><td></td><td>11.8</td><td>228</td><td>8.0</td><td>92.0</td><td>640</td></tr></table>

Instance FL0-500 is solved to optimality in 174 seconds using 60 cores.  
Instances FL1-500 to FL17-500 are solved using 60 cores with 24-hour time limit

When comparing results in Tables 2 and 3 we find that the statistics on algorithmic performance for solving the stochastic programming problem and its distributionally robust counterpart are similar. Importantly, the number of master iterations taken for the stochastic programming instances in Table 2, and the distributionally robust instances in Table 3 are similar. On average 226 iterations were taken for the stochastic programming models in Table 2 and 228 iterations were taken for the distributionally robust models in Table 3 within the computational time limit. This suggests that the problem complexity is not increasing in the distributional robustness framework when compared with the stochastic programming model. Note that the step of identifying the worst-case probability distribution over scenarios is not needed for the case d 0. We also observe that the model difficulty increases with the budget B on the number of facilities that can be opened. In comparison with the models with B 5, the models with a larger value of B have significantly greater optimality gap when terminating with 24-hour time limit.

We also conducted numerical experiments for the first 10 instances (FL1-FL10) with 1000 scenarios under similar computational settings and using $d _ { T V } = 0 . 1$ . The results are given in Table 6 of Appendix F. For all of these instances we found that the best solution identified within the time limit is the same as that for the 500-scenario instances. The relative difference between the best objective values in the 500-scenario and 1000-scenario instances at termination is in the range of 0.017% to 0.118%. This suggests that a numerical convergence in the distributional robust model is achieved, as the sample average approximation becomes sufficiently accurate, when the number of scenarios is of moderate size.

## 5.5 Experience with the parametric cutting-plane algorithm for solving (SD-RFL)

It is proven that the problem (DR-TSS-MICP) can be solved to optimality in theory by Algorithm 4 developed in Sect. 4. Note that Algorithm 4 is established on top of Algorithm 3 which is based on the generation of cutting planes without branching. However, it is impractical to solve a general mixed integer program to optimality using a pure cut-generation approach as the number of cutting planes will exponentially increase with the problem size. To test the performance of Algorithm 4 in solving (SD-RFL), we have implemented a heuristic version of Algorithm 3. In the implemented algorithm, we generate a limited number of cutting planes and add them to the root node to strengthen the formulation of the second-stage subproblem.

Specifically, the MICP (28) for each scenario has been approximated by a MILP with a limited number of supporting inequalities (for the cone) and disjunctive cuts (for the MILP). The supporting inequalities in this case are induced by sub-optimal solutions of the MILP identified using a branch-and-cut approach. The bender’s inequalities (47) are generated based on the approximated ${ \bf M I L P } ^ { \prime } { \bf s }$ for all scenarios and then aggregated when added to the master problem. To compare the performance of Algorithm 4 (the cutting-plane algorithm) and Algorithm 2 (the DBC algorithm) in solving (SD-RFL), we focus on the instances FL3-500, FL7-500, FL9-500, FL11- 500, FL13-500, FL15-500, and FL17-500 for which the Algorithm 2 leads to a very large optimality gap. The results are given by Table 4. The comparison shows that the cutting-plane algorithm works better than the DBC algorithm in reducing the optimality gap. Furthermore, the cutting-plane algorithm identifies a better objective for the instance FL9-500.

## 5.6 Results based on using the wasserstein distance to define the ambiguity set

We have also conducted numerical experiments that are based on using the Wasserstein metric to define the ambiguity set, and compare the results with that based on the total variational distance. The ambiguity set ${ \mathcal { P } } _ { W }$ defined by the Wasserstein distance in this case is given by the following

$$
\mathcal { P } _ { W } = \left\{ p \bigg | W _ { 1 } ( p , p ^ { 0 } ) \leq d _ { W } , \sum _ { \omega \in \varOmega } p _ { \omega } = 1 \right\} ,\tag{55}
$$

Table 4 Comparison of the DBC algorithm and the cutting-plane algorithm in solving selected instances of (SD-RFL). Every instance has 500 scenarios and the total variation distance is set to be 0.1
<table><tr><td rowspan="2">ID</td><td rowspan="2">|S|</td><td rowspan="2">B</td><td colspan="4">DBC</td><td colspan="4">Cutting plane</td></tr><tr><td>Obj</td><td>Gap</td><td>Iters</td><td>Cuts</td><td>Obj</td><td>Gap</td><td>Iters</td><td>Cuts</td></tr><tr><td>FL3-500</td><td>40</td><td>10</td><td>7153.7</td><td>20.8</td><td>140</td><td>259</td><td>7153.7</td><td>14.6</td><td>211</td><td>321</td></tr><tr><td>FL7-500</td><td>80</td><td>10</td><td>8555.1</td><td>18.5</td><td>214</td><td>511</td><td>8553.6</td><td>13.2</td><td>265</td><td>652</td></tr><tr><td>FL9-500</td><td>100</td><td>10</td><td>9682.6</td><td>18.1</td><td>197</td><td>760</td><td>9721.6</td><td>14.9</td><td>273</td><td>815</td></tr><tr><td>FL11-500</td><td>200</td><td>10</td><td>8992.3</td><td>23.6</td><td>146</td><td>1217</td><td>8991.8</td><td>16.5</td><td>229</td><td>1456</td></tr><tr><td>FL13-500</td><td>300</td><td>10</td><td>8974.8</td><td>19.7</td><td>166</td><td>983</td><td>8974.8</td><td>15.2</td><td>247</td><td>1128</td></tr><tr><td>FL15-500</td><td>400</td><td>10</td><td>8832.3</td><td>23.6</td><td>139</td><td>941</td><td>8832.3</td><td>12.1</td><td>205</td><td>1037</td></tr><tr><td>FL17-500</td><td>500</td><td>10</td><td>8939.2</td><td>24.2</td><td>137</td><td>1203</td><td>8939.2</td><td>16.4</td><td>213</td><td>1319</td></tr></table>

All instances are solved using 60 cores with 24-hour time limit

where $\pmb { p } ^ { 0 }$ is the empirical probability distribution, $W _ { 1 } ( p , p ^ { 0 } )$ is the 1-Wasserstein distance between a given probability distribution $\pmb { p }$ and $\pmb { p } ^ { 0 }$ given by the optimal objective value of the following linear program

$$
\begin{array} { r l } { \displaystyle \operatorname* { m i n } _ { \mu } \sum _ { \omega _ { 1 } , \omega _ { 2 } \in \mathcal { S } } \big \| D ^ { \omega _ { 1 } } - D ^ { \omega _ { 2 } } \big \| _ { 1 } \mu _ { \omega _ { 1 } , \omega _ { 2 } } } & { } \\ { \mathrm { s . t . } \displaystyle \sum _ { \omega _ { 2 } \in \mathcal { Q } } \mu _ { \omega _ { 1 } , \omega _ { 2 } } = p _ { \omega _ { 1 } } \forall \omega _ { 1 } \in \mathcal { Q } , } \\ { \displaystyle \sum _ { \omega _ { 1 } \in \mathcal { Q } } \mu _ { \omega _ { 1 } , \omega _ { 2 } } = p _ { \omega _ { 2 } } ^ { 0 } \forall \omega _ { 2 } \in \mathcal { Q } , } \end{array}\tag{56}
$$

where $D ^ { \omega }$ is the vector of demand from every customer location at scenario ω. Note that unlike the total variational distance that is always in the range 0, 1 , the Wasserstein distance depends on the scale of demand. To build a connection between the TV distance and the Wasserstein distance, we consider the following procedures: First, for a given TV distance $d$ find an optimal solution $p ^ { * }$ (a probability distribution) of the following linear program

$$
\begin{array} { r l } & { \displaystyle \operatorname* { m i n } _ { p } \displaystyle \sum _ { \omega \in \Omega } \| D ^ { \omega } \| _ { 1 } p _ { \omega } } \\ & { \mathrm { s . t . } \quad \Big \| p - p ^ { 0 } \Big \| \le d _ { T V } , \displaystyle \sum _ { \omega \in \Omega } p _ { \omega } = 1 , \quad p _ { \omega } \ge 0 \forall \omega \in \Omega . } \end{array}\tag{57}
$$

Next, evaluate the Wasserstein distance $d _ { W } = W _ { 1 } ( p ^ { * } , p ^ { 0 } )$ . Then the TV distance $d _ { T V }$ is approximately scaled to match with the Wasserstein distance $d _ { W }$ . Note that this is just a heuristic way of connecting the two distances. An alternative way of establishing the connection is to solve the problem: max $W _ { 1 } ( p , p ^ { 0 } )$ s.t. $\left\| p - p ^ { 0 } \right\| \leq$ $\pmb { p }$ $d _ { T V }$ . However, this problem is non-convex, and hence this approach is abandoned. Numerical experiments are conducted to investigate the difference in the objective lead by the TV distance and Wasserstein distance for defining the ambiguity set. The comparison is given in Table 5 focusing on the instance FL5-500. It shows that the difference<sup>1</sup> is within 0.3%.

<table><tr><td colspan="11">Table 5 Comparison between the computational results lead by the TV distance and the Wasserstein distance, focusing on the instance FL5-500 (|S| = 60 and B = 10). The the Wasserstein distance is equal to dw = W1 (p*, p0) where p* is determined by (56) and dπ v is given by the TV distance in the same column</td></tr><tr><td>TV distance</td><td>0</td><td>0.05</td><td>0.1</td><td>0.15</td><td>0.2</td><td>0.25</td><td>0.3</td><td>0.35</td><td>0.4</td></tr><tr><td>Objective</td><td>8371.6</td><td>8347.4</td><td>8326.5</td><td>8307.1</td><td>8288.2</td><td>8269.6</td><td>8251.9</td><td>8234.5</td><td>8217.3</td></tr><tr><td>Wass. distance</td><td>0.0</td><td>202.7</td><td>403.4</td><td>603.3</td><td>807.1</td><td>1001.7</td><td>1191.1</td><td>1389.1</td><td>1585.6</td></tr><tr><td>Objective</td><td>8371.6</td><td>8353.2</td><td>8338.0</td><td>8323.6</td><td>8309.7</td><td>8296.7</td><td>8284.4</td><td>8272.4</td><td>8260.8</td></tr></table>

## 6 Concluding remarks

The decomposition branch and cut algorithm developed in this paper is a general purpose algorithm. It was used to solve a DR-TSS-MISOCP reformulation of a stochastic programming service center location problems as well as its distributionallyrobust counterpart. Results show that the decomposition algorithm achieves significant improvement in the solution time when compared to an extensive form formulation of the stochastic programming model. Achieving a reasonable optimality gap was only possible when considering the decomposition algorithm. For the test instances the numerical results suggest that the distributionally robust counterpart does not increase the model complexity. Despite significant improvements through the algorithmic development of this paper and the use of cuts to strengthen the second stage formulation, the test-case model remains hard and optimality gap remains when terminating with a 24-hour time limit. Additional strengthening of the second-stage problems by adding valid inequality constraints may further improve the computational performance of the algorithm on the test instances studied here. Identification of such formulation strengthening constraints and evaluation of their practical value is problem dependent, and it should be considered when solving instances of models from specific applications admitting mixed-integer conic second stage formulations. We also point out that it is often possible to develop linear inequalities by studying the structure of a specific cone. We refer the reader to [29,30] for a discussion on this topic.

Acknowledgements This research was supported by the Office of Naval Research grant N00014-18-1- 2097-P00001.

## A Strong duality for conic linear programming

We consider the following conic linear program:

$$
\begin{array} { c } { \displaystyle \operatorname* { m i n } _ { x } \ x } \\ { \mathrm { s . t . } A ^ { 1 } x = b ^ { 1 } , } \\ { A ^ { 2 } x \geq b ^ { 2 } , } \\ { x \in \mathcal { K } . } \end{array}\tag{P}
$$

Note that (P) is a general formulation of the node relaxation second-stage problem considered in this paper. The dual of (P) is:

$$
\begin{array} { r l } & { \underset { \mu , \lambda , y } { \operatorname* { m a x } } \mu ^ { T } b ^ { 1 } + \lambda ^ { T } b ^ { 2 } } \\ & { } \\ & { \mathrm { s . t . } c - A ^ { 1 \top } \mu - A ^ { 2 \top } \lambda - y \in { \cal K } ^ { * } , } \\ & { \quad \quad y \in { \cal K } ^ { * } , \ \lambda \geq { \bf 0 } . } \end{array}\tag{D}
$$

The following theorem (Theorem A.1) on strong duality is based on Theorem 2.5.4 of [33].

Theorem A.1 (Strong Duality) If the conic linear program (P) is feasible and has finite optimal value $\gamma _ { i }$ , and there exists an interior point ${ \tilde { x } } \in i n t ( { \mathcal { K } } )$ satisfying $A ^ { 1 } \widetilde { x } = b ^ { 1 }$ $\bar { A } ^ { 2 } \tilde { x } \ > \ b ^ { 2 }$ , then the dual problem of (P) is feasible and has finite optimal value $\beta$ which is equal to $\gamma .$

Theorem A.1 implies that the strong duality for the conic linear program (P) holds (P) has a non-empty relative interior.

## B Proofs

<sup>Proof</sup> of Proposition 2.1. Note that the expression on the right side of (9) is the objective in (8) by replacing $y ^ { k }$ with $y ^ { * }$ . We denote this expression as $\psi ( y ^ { * } )$ in the proof. The SOCP duality implies that

$$
\begin{array} { r l } & { \| Q _ { \mu } ^ { \mu \nu } ( x , \xi ^ { \nu } ) = \omega _ { \mu } ^ { \nu } ( x , \xi ^ { \nu } ) } \\ & { = [ \displaystyle \sum _ { \nu = 1 } ^ { N } ( \displaystyle \sum _ { i = 1 } ^ { N } \| \nabla _ { \nu } ^ { \mu } - \nabla _ { \nu } ^ { \mu } | ^ { \nu } \| ^ { \nu } + \nabla _ { \nu } ^ { \nu } \| ^ { \nu } \| ^ { \nu } + \nabla _ { \nu } ^ { \nu } \| ^ { \nu } \| ^ { \nu } + \nabla _ { \nu } ^ { \mu } \| ^ { \nu } \| ^ { \nu } ) ] \quad , } \\ & { = \displaystyle \sum _ { \nu = 1 } ^ { N } [ \displaystyle \sum _ { i = 1 } ^ { N } \| \nabla _ { \nu } ^ { \mu } - \nabla _ { \nu } ^ { \mu } | ^ { \nu } \| ^ { \nu } \| ^ { \nu } + \nabla _ { \nu } ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } } \\ &  \quad - \displaystyle \sum _ { \nu = 1 } ^ { N } [ \displaystyle ( \displaystyle \frac { 1 } { N } \displaystyle \sum _ { i = 1 } ^ { N } \| \nabla _ { \nu } ^ { \mu } | ^ { \nu } \| ^ { \nu } ) ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } \| ^ { \nu } ] \ \end{array}
$$

where we have applied the inequalities given by constraints in (7) and (8), the nonnegativity of dual variables and the inner product in the second-order cone to derive the above inequality. □

<sup>Proof</sup> of Proposition 2.2 Let $x ^ { \omega }$ be an optimal second-stage solution of $\operatorname { S u b } ( y , \omega )$ There exists a node $v \in \mathcal { L } ( y , \omega )$ such that $x ^ { \omega } \in \mathcal { Z } _ { v } ^ { \omega }$ . Then from Proposition 2.1 we have $\eta ^ { \omega } \geq Q ( y , \xi ^ { \omega } ) \geq R ^ { k \omega v } y + S ^ { k \omega v }$ , and hence $( \check { \eta } ^ { \omega } , y ) \in E _ { v } ^ { k \omega }$ . Therefore, we have $( \eta ^ { \omega } , y ) \in \varPi ^ { k \omega }$ □

<sup>Proof</sup> of Proposition 2.3 It is easy to verify that the solution $\sigma _ { v } = 0 , \gamma _ { v } = \mathbf { 0 } .$

$\begin{array} { r } { \lambda = \operatorname* { m i n } _ { v \in \mathcal { L } ( y ^ { k } , \omega ) } R ^ { k \omega v } , \zeta = \operatorname* { m i n } _ { v \in \mathcal { L } ( y ^ { k } , \omega ) } S ^ { k \omega v } } \end{array}$ is an extreme point of the polyhedron defined by (13). Therefore, (13) is feasible. Choose an arbitrary leaf node $v \in \mathcal { L } ( y ^ { k } , \omega )$ Based on the constraints in (12), we have $\lambda \le R ^ { k \omega v } - F ^ { \top } \sigma _ { v } + \gamma _ { v }$ and $\zeta \leq S ^ { k \omega v } +$ $\sigma _ { v } ^ { \top } a - \gamma _ { v } ^ { \top } { \bf 1 }$ . The objective of (13) satisfies:

$$
\begin{array} { r l } & { \lambda ^ { \top } y ^ { k } + \xi \leq ( R ^ { k \omega v \top } - \sigma _ { v } ^ { \top } F + \gamma _ { v } ^ { \top } ) y ^ { k } + S ^ { k \omega v } + \sigma _ { v } ^ { \top } a - \gamma _ { v } ^ { \top } \mathbf { 1 } } \\ & { \quad = R ^ { k \omega v \top } y ^ { k } + S ^ { k \omega v } + \sigma _ { v } ^ { \top } ( a - F y ^ { k } ) + \gamma _ { v } ^ { \top } ( y _ { k } - \mathbf { 1 } ) \leq R ^ { k \omega v \top } y ^ { k } + S ^ { k \omega v } , } \end{array}
$$

where the last inequality is due to $\sigma _ { v } \geq 0 , F y ^ { k } \geq a , \gamma _ { v } \geq \mathbf { 0 }$ , and $y _ { k } \le 1$ . Therefore, the optimal value of (12) is finite.

We prove by contradiction to show that (13) has an extreme-point optimal solution. Suppose $v ^ { * }$ is an optimal solution of (13). Let $\{ v ^ { s } \} _ { s \in S }$ and $\{ r ^ { t } \} _ { t \in T }$ be the set of extreme points and extreme rays of the polyhedron defined by the feasible set of (13). Then from the polyhedra decomposition theorem $v ^ { * }$ can be represented as

$$
\pmb { v } ^ { * } = \sum _ { s \in S } \beta _ { s } \pmb { v } ^ { s } + \sum _ { t \in T } c _ { t } \pmb { r } ^ { t } ,
$$

for some coefficients $\begin{array} { r } { \beta _ { s } \geq 0 , \sum _ { s \in S } \beta _ { s } = 1 } \end{array}$ , and $c _ { t } \geq 0$ . Note that the objective value can not increase along any extreme ray (otherwise, the problem is unbounded). We can take $c _ { t } = 0$ . Let ${ \pmb v } _ { s _ { 0 } }$ be the extreme point that has the largest objective value among all $s \in S$ . Then ${ \pmb v } _ { s _ { 0 } }$ is an extreme point optimal solution of (13). □

<sup>Proof</sup> of Proposition 2.4 Since (11) is valid for conv $( \boldsymbol { \Pi } ^ { k \omega } )$ , using Proposition 2.2 we have $Q ( y , \xi ^ { \bar { \omega } } ) \geq \lambda ^ { k \omega \top } y + \zeta ^ { k \omega }$ . Then it follows that

$$
\operatorname* { m a x } _ { P \in \mathcal { P } } \mathbb { E } _ { P } [ Q ( y , \xi ^ { \omega } ) ] \geq \sum _ { \omega \in \Omega } p _ { \omega } ^ { k } Q ( y , \xi ^ { \omega } ) \geq \sum _ { \omega \in \Omega } p _ { \omega } ^ { k } \lambda ^ { k \omega \top } y + \sum _ { \omega \in \Omega } p _ { \omega } ^ { k } \zeta ^ { k \omega } .
$$

Therefore, (15) is a valid constraint for (5).

<sup>Proof</sup> of Proposition 2.5. Denote by Master-k the first-stage problem (6) at the $k ^ { \mathrm { t h } }$ iteration. Let $P = \mathrm { c o n v } ( \mathcal { V } \cap B )$ be the convex hull of the feasible set of the first-stage problem. It is easy to see that P is a polytope, and $P \subseteq \mathcal { V } ^ { \prime }$ . Note that $y ^ { k }$ is a binary vector. We prove by contradiction that ${ \dot { y } } ^ { k }$ is an extreme point of $\mathcal { V } ^ { \prime }$ . Suppose $y ^ { k }$ is not an extreme point of $\mathcal { V } ^ { \prime }$ . Then there exist a $r \in \mathbb { N } _ { + }$ , a subset of extreme points $\{ u ^ { i } \} _ { i = 1 } ^ { r }$ of $\mathcal { V } ^ { \prime }$ , and coefficients $\{ \alpha ^ { i } \} _ { i = 1 } ^ { r }$ satisfying the following convex-combination equations:

$$
y ^ { k } = \sum _ { i = 1 } ^ { r } \alpha _ { i } u ^ { i } , ~ \sum _ { i = 1 } ^ { r } \alpha _ { i } = 1 , ~ \alpha _ { i } > 0 ~ \forall i \in [ r ] .\tag{58}
$$

We divide the discussion into two cases. Case 1: There exists an index $i \in [ r ]$ and an index $s \in [ n ]$ such that $0 \textless u _ { s } ^ { i } \textless 1$ . In this case, we must have $0 < y ^ { k } < 1$ 9 which contradicts with that $y ^ { k }$ is a binary vector. Case 2: All the points $\{ u ^ { i } \} _ { i = 1 } ^ { r }$ are integral points. For any index $l ~ \in ~ [ n ]$ , we let ${ \mathcal { T } _ { 0 } ^ { l } } \mathrm { ~ = ~ } \left\{ i \in [ r ] \vert u _ { l } ^ { i } = 0 \right\}$ and $\mathcal { T } _ { 1 } ^ { l } \ =$ $\left\{ i \in [ r ] \big | u _ { l } ^ { i } = 1 \right\}$ . There must exist an index $s \in [ n ]$ , such that both $\mathcal { T } _ { 0 } ^ { s }$ and $\mathcal { T } _ { 1 } ^ { s }$ are non-empty. Otherwise, all the points in $\{ u ^ { i } \} _ { i = 1 } ^ { r }$ are equal to each other. Then we have

$$
y _ { s } ^ { k } = \sum _ { i \in \mathcal { T } _ { 0 } ^ { s } } \alpha _ { i } u _ { s } ^ { i } + \sum _ { i \in \mathcal { T } _ { 1 } ^ { s } } \alpha _ { i } u _ { s } ^ { i } = \sum _ { i \in \mathcal { T } _ { 1 } ^ { s } } \alpha _ { i } ,
$$

and hence $0 < y _ { s } ^ { k } < 1$ , which contradicts with the assumption that $y ^ { k }$ is a binary vector. Therefore, $y ^ { k }$ must be an extreme point of $\mathcal { V } ^ { \prime }$ □

<sup>Proof</sup> of Lemma 2.1 From Proposition $2 . 5 , y ^ { k }$ is an extreme point of $\mathcal { V } ^ { \prime }$ . Since the second-stage problem $\operatorname { S u b } ( y ^ { k } , \omega )$ is solved to optimality, there must exist a node $v \in \mathcal { L } ( y ^ { k } , \omega )$ such that the optimal solution $x ^ { \omega * }$ of $\operatorname { S u b } ( y ^ { k } , \omega )$ is contained in the feasible set associated with node $v ^ { * }$ . Strong duality implies that

$$
\begin{array} { r } { Q ( y ^ { k } , \xi ^ { \omega } ) = { q ^ { \omega } } ^ { \top } x ^ { \omega * } = R ^ { k \omega v ^ { * } \top } y ^ { k } + S ^ { k \omega v ^ { * } } . } \end{array}
$$

Therefore, the point $( Q ( y ^ { k } , \xi ^ { \omega } ) , y ^ { k } )$ is in the epigraph

$$
\begin{array} { r } { { E } _ { v ^ { * } } ^ { k \omega } = \Big \{ ( \eta ^ { \omega } , y ) \in \mathbb { R } \times \mathbb { R } ^ { n } \Big | \eta ^ { \omega } \geq R ^ { k \omega v ^ { * } \top } y + S ^ { k \omega v ^ { * } } , \ y \in \mathcal { V } ^ { \prime } \Big \} . } \end{array}
$$

Let $\{ \lambda ^ { k \omega * } , \zeta ^ { k \omega * } , \sigma _ { v } ^ { k \omega * } , \gamma _ { v } ^ { k \omega * } \ \forall v \in \mathcal { L } ( y ^ { k } , \omega ) \}$ be the optimal solution of the linear program $( 1 3 )$ . Then the inequality $\eta ^ { \omega } \geq \lambda ^ { k \omega * \top } y + \zeta ^ { k \omega * }$ from (11) must be valid for the point $( Q ( y ^ { k } , \xi ^ { \omega } ) , y ^ { k } )$ , i.e., we have $Q ( y ^ { k } , \dot { \xi ^ { \omega } } ) \geq \lambda ^ { k \omega * \top } y ^ { k } + \zeta ^ { k \omega * }$ . We show that $Q ( { \bar { y } } ^ { k } , \xi ^ { \omega } ) = \lambda ^ { k \omega * \top } y ^ { k } + \zeta ^ { k \omega * }$ by contradiction. Assume that $Q ( y ^ { k } , \xi ^ { \omega } ) > \lambda ^ { k \omega * \top } y ^ { k } +$ $\zeta ^ { k \omega * }$ , then there exists an $\epsilon > 0$ such that $Q ( y ^ { k } , \xi ^ { \omega } ) - \epsilon \ \ge \ \lambda ^ { k \omega * \top } y ^ { k } + \xi ^ { k \omega * }$ . It implies that the point $( \boldsymbol { Q } ( y ^ { k } , \xi ^ { \omega } ) - \boldsymbol { \epsilon } , y ^ { k } )$ is a point in the set conv $( \cup _ { v \in \mathcal { L } ( y ^ { k } , \omega ) } E _ { v } ^ { k \omega } )$ Therefore, there exist a subset $s$ of $\mathcal { L } ( y ^ { k } , \omega )$ , a set of points $\{ ( \eta _ { v } ^ { \prime } , y _ { v } ^ { \prime } ) \} _ { v \in { \cal S } }$ , and a set of coefficients $\{ \alpha _ { v } \} _ { v \in { \cal S } }$ satisfying that $( \eta _ { v } ^ { \prime } , y _ { v } ^ { \prime } ) \in E _ { v } ^ { k \omega }$ for all $v \in S$ , and the following convex-combination equations:

$$
Q ( y ^ { k } , \xi ^ { \omega } ) - \epsilon = \sum _ { v \in S } \alpha _ { v } \eta _ { v } ^ { \prime } , \quad y ^ { k } = \sum _ { v \in S } \alpha _ { v } y _ { v } ^ { \prime } , \quad \sum _ { v \in S } \alpha _ { v } = 1 , \quad \alpha _ { v } > 0 \quad \forall v \in S .\tag{59}
$$

Since $y _ { v } ^ { \prime } \in \mathcal { V } ^ { \prime }$ for all $v \in S$ and $y ^ { k }$ is an extreme point of $\mathcal { V } ^ { \prime }$ , it follows that $y _ { v } ^ { \prime } = y ^ { k }$ for all $v \in S$ in (59). The equations in (59) further imply that there exists a node $v _ { 0 } \in S$ satisfying $\eta _ { v _ { 0 } } ^ { \prime } \le Q ( y ^ { k } , \xi ^ { \omega } ) - \epsilon$ and $\eta _ { v _ { 0 } } ^ { \prime } \geq R ^ { k \omega v _ { 0 } \top } y _ { v _ { 0 } } ^ { \prime } + S ^ { k \omega v _ { 0 } } = R ^ { k \omega v _ { 0 } \top } y ^ { k } + S ^ { k \omega v _ { 0 } }$ Let $x ^ { v _ { 0 } }$ be the optimal solution to the node $v _ { 0 }$ relaxation of Sub $( \boldsymbol { y } ^ { k } , \omega )$ in the branch and cut method. Using strong duality, we have

$$
Q ( y ^ { k } , \xi ^ { \omega } ) - \epsilon \ge \eta _ { v _ { 0 } } ^ { \prime } \ge R ^ { k \omega v _ { 0 } \top } y ^ { k } + S ^ { k \omega v _ { 0 } } = q ^ { \omega \top } x ^ { v _ { 0 } } \ge Q ( y ^ { k } , \xi ^ { \omega } ) ,
$$

which is a contradiction. Therefore, we must have $Q ( y ^ { k } , \xi ^ { \omega } ) = \lambda ^ { k \omega * \top } y ^ { k } + \xi ^ { k \omega * }$ .

<sup>Proof</sup> of Theorem 2.1 Let the first-stage problem at iteration k be denoted by Master-k. Lemma 2.1 implies that $Q ( y ^ { k } , \xi ^ { \omega } ) = \lambda ^ { \bar { k } \omega \top } y ^ { k } + \zeta ^ { k \omega }$ . Therefore, we have

$$
G ( y ^ { k } ) : = \operatorname* { m a x } _ { P \in \mathcal { P } } \mathbb { E } _ { P } [ Q ( y ^ { k } , \xi ^ { \omega } ) ] = \sum _ { \omega \in \varOmega } p _ { \omega } ^ { k } \lambda ^ { k \omega \top } y ^ { k } + \sum _ { \omega \in \varOmega } p _ { \omega } ^ { k } \zeta ^ { k \omega } .\tag{60}
$$

Based on the mechanism of the algorithm, it is clear that if the algorithm terminates in finitely many iterations, it returns an optimal solution. We only need to show that the algorithm must terminate in finitely many iterations. Assume that the algorithm does not terminate in finitely many iterations. Then it must generate an infinite sequence of first-stage solutions $\{ y ^ { k } \} _ { k = 1 } ^ { \infty }$ . There must have $k _ { 1 }$ and $k _ { 2 }$ so that $y ^ { k _ { 1 } } = y ^ { k _ { 2 } }$ , with $k _ { 1 } < k _ { 2 }$ . At the end of iteration $k _ { 1 }$ the upper bound $U ^ { k _ { 1 } }$ satisfies

$$
U ^ { k _ { 1 } } = c ^ { \top } y ^ { k _ { 1 } } + \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } } Q ( y ^ { k _ { 1 } } , \xi ^ { \omega } ) = c ^ { \top } y ^ { k _ { 1 } } + G ( y ^ { k _ { 1 } } ) ,\tag{61}
$$

where (60) is used to obtain the last equation. The optimal value of Master- $\cdot k _ { 2 }$ gives the lower bound $L ^ { k _ { 2 } } = c ^ { \top } y ^ { k _ { 2 } } + \eta ^ { k _ { 2 } }$ . Since $k _ { 2 } ~ > ~ k _ { 1 }$ , Master-k has the following constraint:

$$
\eta \ge \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } } \lambda ^ { k _ { 1 } \omega \top } y + \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } } \zeta ^ { k _ { 1 } \omega } .\tag{62}
$$

Therefore, we conclude that

$$
\begin{array} { r l } & { { \cal L } ^ { k _ { 2 } } = c ^ { \top } y ^ { k _ { 2 } } + \eta ^ { k _ { 2 } } } \\ & { \quad \ge c ^ { \top } y ^ { k _ { 2 } } + \displaystyle \sum _ { \omega \in \mathfrak { S } } p _ { \omega } ^ { k _ { 1 } } \lambda ^ { k _ { 1 } \omega \top } y ^ { k _ { 2 } } + \displaystyle \sum _ { \omega \in \mathfrak { S } } p _ { \omega } ^ { k _ { 1 } } \zeta ^ { k _ { 1 } \omega } } \\ & { \quad = c ^ { \top } y ^ { k _ { 1 } } + \displaystyle \sum _ { \omega \in \mathfrak { S } } p _ { \omega } ^ { k _ { 1 } } \lambda ^ { k _ { 1 } \omega \top } y ^ { k _ { 1 } } + \displaystyle \sum _ { \omega \in \mathfrak { S } } p _ { \omega } ^ { k _ { 1 } } \zeta ^ { k _ { 1 } \omega } } \\ & { \quad = c ^ { \top } y ^ { k _ { 1 } } + G ( y ^ { k _ { 1 } } ) = U ^ { k _ { 1 } } = U ^ { k _ { 2 } } , } \end{array}\tag{63}
$$

where we use the fact that $y ^ { k _ { 1 } } = y ^ { k _ { 2 } }$ , and inequalities (61)–(62) to obtain (63). Hence, we have no optimality gap at solution $y ^ { k _ { 1 } }$ , and the algorithm should have terminated at iteration $k _ { 1 }$ □

<sup>Proof</sup> of Proposition 3.1. We reorganize terms in the objective and constraints of the primal and dual problems, and then make use of primal, dual feasibility and strong duality. Specifically, we have

$$
\begin{array} { r l } & { \psi ( y ^ { * } ) = - \gamma ^ { k \omega v \top } T ^ { \omega } y ^ { * } + \gamma ^ { k \omega v \top } r ^ { \omega } + \tau _ { L } ^ { k \omega v \top } z _ { v } ^ { L \omega } - \tau _ { U } ^ { k \omega v \top } z _ { v } ^ { U \omega } } \\ & { \quad = \gamma ^ { k \omega v \top } ( r ^ { \omega } - T ^ { \omega } y ^ { * } ) + \tau _ { L } ^ { k \omega v \top } z _ { v } ^ { L \omega } - \tau _ { U } ^ { k \omega v \top } z _ { v } ^ { U \omega } } \\ & { \quad \leq \gamma ^ { k \omega v \top } ( r ^ { \omega } - T ^ { \omega } y ^ { * } ) + \tau _ { L } ^ { k \omega v \top } z _ { L ^ { \omega } } ^ { L \omega } - \tau _ { U } ^ { k \omega v \top } z _ { v } ^ { U \omega } } \\ & { \quad \quad + \left. q ^ { \omega } - s - W ^ { \omega \top } \gamma ^ { k \omega } + \tau _ { L } ^ { k \omega v } - \tau _ { L } ^ { k \omega v } , x ^ { \omega * } \right. } \\ & { \quad = \left. q ^ { \omega } , x ^ { \omega * } \right. - \gamma ^ { k \omega v \top } ( W ^ { \omega } x ^ { \omega * } - r ^ { \omega } + T ^ { \omega } y ^ { * } ) - \left. s , x ^ { \omega * } \right. } \\ & { \quad \quad - \tau _ { L } ^ { k \omega v \top } ( x ^ { \omega * } - z _ { v } ^ { L \omega } ) - \tau _ { U } ^ { k \omega v \top } ( z _ { v } ^ { U \omega } - x ^ { \omega * } ) } \\ & { \quad \leq \left. q ^ { \omega } , x ^ { \omega * } \right. = Q ( y ^ { * } , \xi ^ { \omega } ) , } \end{array}\tag{64}
$$

where the first and second inequalities make use of the primal, dual feasibility condition. □

<sup>Proof</sup> of Theorem 4.2. If the algorithm terminates, it will return an optimal solution of (DR-TSS-MICP) since the lower bound equals the upper bound. Suppose the algorithm does not terminate, and let $\{ y ^ { k } \} _ { k = 1 } ^ { \infty }$ be the sequence of solutions generated by the algorithm. Since there are only finitely many first-stage solutions, we have two iteration indices $k _ { 1 } , k _ { 2 } ( k _ { 2 } > k _ { 1 } )$ such that $y ^ { k _ { 1 } } = y ^ { k _ { 2 } }$ . Since $( \boldsymbol { y } ^ { k } , \boldsymbol { p } _ { \omega } ^ { k _ { 1 } } )$ is a feasible solution, we have the following upper bound on the optimal value of (DR-TSS-MICP):

$$
U ^ { k _ { 1 } } = \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } } Q ( y ^ { k _ { 1 } } , \xi ^ { \omega } ) .\tag{65}
$$

Furthermore, the following constraint is added to the master problem of (DR-TSS-MICP) at the end of iteration $k _ { 1 }$ :

$$
\eta \geq \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } ( \lambda ^ { \omega \top } r ^ { \omega } } + \mu ^ { k _ { 1 } \omega \top } s ^ { k _ { 1 } \omega } ) - \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } } ( \lambda ^ { k _ { 1 } \omega \top } T ^ { \omega } + \mu ^ { k _ { 1 } \omega \top } R ^ { k _ { 1 } \omega } ) y ,\tag{66}
$$

and by Lemma 4.1 we have

$$
\begin{array} { r } { \boldsymbol { U } ^ { k _ { 1 } } = \boldsymbol { c } ^ { \top } \boldsymbol { y } ^ { k _ { 1 } } + \displaystyle \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } } ( \lambda ^ { k _ { 1 } \omega \top } \boldsymbol { r } ^ { \omega } + \mu ^ { k _ { 1 } \omega \top } \boldsymbol { s } ^ { k _ { 1 } \omega } ) } \\ { - \displaystyle \sum _ { \omega \in \Omega } p _ { \omega } ^ { k _ { 1 } } ( \lambda ^ { k _ { 1 } \omega \top } \boldsymbol { T } ^ { \omega } + \mu ^ { k _ { 1 } \omega \top } R ^ { k _ { 1 } \omega } ) \boldsymbol { y } ^ { k _ { 1 } } . } \end{array}\tag{67}
$$

The constraint (66) is in the master problem at iteration $k _ { 2 }$ . Hence, by evaluating the objective value at iteration $k _ { 2 }$ and using inequality (66) we have

$$
\begin{array} { c } { { L ^ { k _ { 2 } } \geq c ^ { \top } y ^ { k _ { 2 } } + \displaystyle \sum _ { \omega \in \mathbb { Z } } p _ { \omega } ^ { k _ { 1 } } ( \lambda ^ { k _ { 1 } \omega \top } r ^ { \omega } + \mu ^ { k _ { 1 } \omega \top } s ^ { k _ { 1 } \omega } ) } } \\ { { \displaystyle - \sum _ { \omega \in \mathbb { Z } } p _ { \omega } ^ { k _ { 1 } } ( \lambda ^ { k _ { 1 } \omega \top } T ^ { \omega } + \mu ^ { k _ { 1 } \omega \top } R ^ { k _ { 1 } \omega } ) y ^ { k _ { 2 } } } } \\ { { \displaystyle = c ^ { \top } y ^ { k _ { 1 } } + \sum _ { \omega \in \mathbb { Z } } p _ { \omega } ^ { k _ { 1 } } ( \lambda ^ { k _ { 1 } \omega \top } r ^ { \omega } + \mu ^ { k _ { 1 } \omega \top } s ^ { k _ { 1 } \omega } ) } } \\ { { \displaystyle - \sum _ { \omega \in \mathbb { Z } } p _ { \omega } ^ { k _ { 1 } } ( \lambda ^ { k _ { 1 } \omega \top } T ^ { \omega } + \mu ^ { k _ { 1 } \omega \top } R ^ { k _ { 1 } \omega } ) y ^ { k _ { 1 } } } } \\ { { \displaystyle = \mathbb { I } ^ { k _ { 1 } } . } } \end{array}\tag{68}
$$

Here the second equality above is because $y ^ { k _ { 2 } } = y ^ { k _ { 1 } }$ . Therefore, we have $L ^ { k _ { 2 } } \ge U ^ { k _ { 1 } } \ge$ $U ^ { k _ { 2 } }$ , and hence $L ^ { \bar { k } _ { 2 } } = \bar { U } ^ { k _ { 2 } }$ . Then Algorithm 4 should terminate at the end of iteration $k _ { 2 }$ . We remark that generating the first-stage valid inequality (49) requires calling Algorithm 3 to solve the second-stage MICP for each scenario at a fixed first-stage solution. When Algorithm 3 terminates, the optimal objective value of the MILP (37) will be equal to the optimal objective value of the conic program (38), but the optimal solutions of the two problems do not have to be the same in general (these problems may have multiple optimal solutions). However, the validness of Theorem 4.2 does not depend on whether the solution of (37) is the same as that of (38). □

## C An oracle for generating parametric inequalities for single scenario two-stage mixed-integer linear programs

We consider a single scenario two-stage mixed-integer linear program, with the coefficients of the first stage objective set to zero:

$$
\begin{array} { r l } & { \operatorname* { m i n } ~ \boldsymbol { q } ^ { \top } \boldsymbol { x } } \\ & { s . t . ~ F y \geq a , \quad W x + T y \geq r , \quad y \in \{ 0 , 1 \} ^ { l _ { 0 } } , ~ \boldsymbol { x } \in { \mathbb Z } ^ { l _ { 1 } } \times { \mathbb R } ^ { l _ { 2 } } , } \end{array}\tag{69}
$$

where we let the set $\left. ( y , x ) \in \mathbb { R } ^ { l _ { 0 } } \times \mathbb { R } ^ { l _ { 1 } + l _ { 2 } } \middle | F y \geq a , \ W x + T y \geq r \right.$ include constraints $0 \le y _ { j } \le 1 , \ \overset { \cdot } { j } \in [ l _ { 0 } ]$ . We assume that the set $W x \ge r - T \hat { y }$ is feasible and bounded for any $\hat { y } \in \{ 0 , 1 \} ^ { l _ { 0 } }$ . For a given $\hat { y } \in \{ 0 , 1 \} ^ { l _ { 0 } }$ , in describe a finite cutting plane algorithm for solving (69). This algorithm generates parametric cuts that are valid for (69) in the $( x , y )$ space. The algorithm is motivated from the finite cutting plane algorithm in [28]. It maintains a cut generation tree $\mathcal { L } _ { k }$ . The cut generation tree maintains nodes that are specified using disjunctions on the integer variables in x identified thus far in the algorithm. The disjunctive set corresponding to node $\sigma$ of this tree is denoted by $\mathcal { C } _ { \sigma }$

Assume that at the end of iteration k we have added parametric inequalities $A ^ { ( k ) } y +$ $B ^ { ( k ) } x \geq b ^ { ( k ) }$ to the set in (69). We let

$$
\begin{array} { r } { S _ { k } = \Big \{ ( y , x ) \in { \mathbb R } ^ { l _ { 0 } + l _ { 1 } + l _ { 2 } } \Big | F y \geq a , W x + T y \geq r , A ^ { ( k ) } y + B ^ { ( k ) } x \geq b ^ { ( k ) } \Big \} . } \end{array}\tag{70}
$$

At the beginning of iteration $k + 1$ , we have a vertex solution $x ^ { k }$ of the relaxation problem mi $\boldsymbol { 1 } _ { X \in S _ { k } ( \hat { y } ) } \boldsymbol { q } ^ { \intercal } \boldsymbol { x }$ , where $S _ { k } ( \hat { y } ) = S _ { k } \cap \{ y = \hat { y } \}$ . If $x ^ { k }$ satisfies all integer constraints, it is an optimal solution of

$$
\begin{array} { r l } & { V ( \hat { y } ) = \operatorname* { m i n } \ q ^ { \top } x } \\ & { \qquad s . t . \ W x \geq r - T \hat { y } , \quad x \in \mathbb { Z } ^ { l _ { 1 } } \times \mathbb { R } ^ { l _ { 2 } } , } \end{array}\tag{71}
$$

and the cut-generation algorithm terminates. Otherwise, we verify if $( \hat { y } , x ^ { k } )$ belongs to one of the leaf nodes of $\mathcal { L } _ { k }$ . There are two cases: In Case (1) we have a leaf node $\sigma \in \mathcal { L } _ { k }$ such that $( \hat { y } , x ^ { k } ) \in \mathcal { C } _ { \sigma }$ ; and in Case (2) for every leaf node $\sigma \in \mathcal { L } _ { k }$ $( \hat { y } , x ^ { k } ) \notin \mathcal { C } _ { \sigma }$ . In Case (1), we choose the fractional variable $x _ { j } , j \in [ l _ { 1 } ]$ with the smallest index, and create two new nodes: left $( l _ { \sigma } )$ and right $( r _ { \sigma } )$ children of $\sigma$ . We let $\mathcal { C } _ { l _ { \sigma } } = \left\{ x \in \mathcal { C } _ { \sigma } \mid x _ { j } \leq \lfloor x _ { j } ^ { k } \rfloor \right\}$ , and $\mathcal { C } _ { r _ { \sigma } } = \left\{ x \in \mathcal { C } _ { \sigma } \mid x _ { j } \geq \lceil x _ { j } ^ { k } \rceil \right\}$ . We now update the collection of leaf nodes from $\mathcal { L } _ { k }$ to $\mathcal { L } _ { k + 1 }$ by replacing σ with its children nodes if the corresponding polytopes are non-empty. In this case we also update the set, denoted by $\bar { \boldsymbol { S } } ^ { T }$ , used for generating parametric cuts in the future. Specifically, we update $S ^ { T } : = S _ { k }$ . In Case (2), the cut generation tree, and the set $S ^ { T }$ are unchanged, i.e., we set $\mathcal { L } _ { k + 1 } = \mathcal { L } _ { k }$ . In both cases, we generate a valid inequality (in the $( y , x )$ space) for the set conv $\{ \cup _ { t \in \mathcal { L } _ { k + 1 } } ( S ^ { T } \cap \mathcal { C } _ { t } ) \}$ that cuts off $( \hat { y } , x ^ { k } )$ .This valid inequality uses a vertex of the cut generation linear program (CGLP) described for the disjunctive set $\cup _ { t \in \mathcal { L } _ { k + 1 } } ( S ^ { T } \cap \mathcal { C } _ { t } )$ . The algorithm is outlined in Algorithm 5. We now prove that Algorithm 5 will stop with an optimal solution of (71) after generating a finite number of cuts. We need two intermediate results. The second lemma below shows that a cut generation linear program can be used to generate a parametric cut, even when we obtain solutions from solving second stage linear programs with the first stage variables fixed to a binary solution. Specifically, this lemma shows that even though the vertex solution $x ^ { k }$ is obtained from solving a linear program in the x-space by fixing $\hat { y } _ { : }$ , we can still generate a valid parametric inequality in the $( x , y )$ -space that cuts away $( \hat { y } , x ^ { k } )$

Lemma C.1 [17, Theorem 4.2 and Corollary 4.2.1] Let $\{ P _ { i } \} _ { i = 1 } ^ { m }$ be m polytopes in $\mathbb { R } ^ { n }$ defined using linear equality and inequality constraints. Then every facet defining inequality of the polytope conv $\left( \cup _ { i = 1 } ^ { m } P _ { i } \right)$ can be obtained from using extreme points of a cut generation linear program (CGLP) obtained from the equalty and inequality constriants specifying $P _ { i }$ $i \in [ m ]$

Lemma C.2 At any iteration $k + 1$ of Algorithm 5, the valid inequality derived from the CGLP for the set conv $\{ \cup _ { t \in \mathcal { L } _ { k + 1 } } ( S ^ { T } \cap \mathcal { C } _ { t } ) \}$ at Line 25 cuts off $( \hat { y } , x ^ { k } )$ .

<sup>Proof</sup> of Lemma C.2. Consider iteration $k { + 1 }$ of Algorithm 5. Suppose $x ^ { k }$ is an optimal vertex solution of $\mathrm { m i n } _ { x \in S _ { k } ( \hat { y } ) } \ q ^ { \top } x$ . We show that the point $( \hat { y } , x ^ { k } )$ is a vertex of $S _ { k }$ To see this, we first note that $\hat { y }$ is a vertex of the polytope $\{ y \in \mathbb { R } ^ { n } \mid F y \geq a \}$ . If not, there exist two different points $y ^ { \prime }$ and $y ^ { \prime \prime }$ from this set and $0 < \lambda < 1$ such that $\hat { y } =$ $\lambda y ^ { \prime } + ( 1 - \lambda ) y ^ { \prime \prime }$ . It follows that there exists an index $j \in [ n ]$ , such that $y _ { j } ^ { \prime } < \hat { y } _ { j } < y _ { j } ^ { \prime \prime }$ Therefore, either $y _ { j } ^ { \prime } < 0$ or $y _ { j } ^ { \prime \prime } > 1$ , which contradicts to the constraint $0 \leq y _ { j } \leq 1$ Now we show that $( \hat { y } , x ^ { k } )$ is a vertex of $S _ { k }$ . If not, there exist two different points $( y ^ { \prime } , x ^ { \prime } ) , ( y ^ { \prime \prime } , x ^ { \prime \prime } )$ in $S _ { k }$ and $0 < \lambda < 1$ such that $( \hat { y } , x ^ { k } ) = \lambda ( y ^ { \prime } , x ^ { \prime } ) + ( 1 - \lambda ) ( y ^ { \prime \prime } , x ^ { \prime \prime } )$ Since $\hat { y }$ is a vertex solution of $\{ y \in \mathbb { R } ^ { n } \mid F y \geq a \}$ , we must have $y ^ { \prime } = y ^ { \prime \prime } = \hat { y }$ . Then it follows that $x ^ { k } = \lambda x ^ { \prime } + ( 1 - \lambda ) x ^ { \prime \prime }$ , which contradicts with the assumption that $x ^ { k }$ is an optimal vertex solution of $S _ { k } ( \hat { y } )$ . Now we prove by contradiction that the inequality obtained from the CGLP for the set conv $\{ \cup _ { t \in \mathcal { L } _ { k + 1 } } ( S ^ { T } \cap \mathcal { C } _ { t } ) \}$ cuts $( \hat { y } , x ^ { k } )$ . If it is not the case, we must have $( \hat { y } , x ^ { k } ) \in \mathrm { c o n v } \{ \cup _ { t \in \mathcal { L } _ { k + 1 } } ( S ^ { T } \cap \mathcal { C } _ { t } ) \}$ . Now, if we have a leaf node $\sigma \in \mathcal { L } _ { k }$ such that $( \hat { y } , x ^ { k } ) \in \mathcal { C } _ { \sigma } \left( \mathrm { C a s e } \ 1 \right)$ , σ generates two child nodes using the fractional variable $v _ { \sigma } , q _ { \sigma } < x _ { v _ { \sigma } } ^ { k } < q _ { \sigma } + 1$ , and $S ^ { T } = S _ { k }$ . Since $( \hat { y } , x ^ { k } )$ is a vertex of $S _ { k }$ and $S _ { k }$ is defined by a subset of facets of conv $\{ \cup _ { t \in \mathcal { L } _ { k + 1 } } ( S ^ { T } \cap \mathcal { C } _ { t } ) \}$ , we have a $t \in \mathcal { L } _ { k + 1 }$ such that $( \hat { y } , x ^ { k } ) \in S ^ { T } \cap \mathcal { C } _ { t }$ . It implies that $x _ { v _ { \sigma } } ^ { k } \leq q _ { \sigma }$ or $x _ { v _ { \sigma } } ^ { k } \geq q _ { \sigma } + 1$ , which contradicts to that $q _ { \sigma } < x _ { v _ { \sigma } } ^ { k } < q _ { \sigma } + 1$ . On the other hand if $( \hat { y } , x ^ { k } )$ does not belong to any leaf node in $\mathcal { L } _ { k } \left( \mathbf { C a s e } ^ { 2 } \right)$ , and the leaf nodes are not updated $( \mathrm { i . e . , } \mathcal { L } _ { k + 1 } = \mathcal { L } _ { k } )$ since $( \hat { y } , x ^ { k } )$ is a vertex of $S _ { k }$ and if a valid inequality does not cut off $( \hat { y } , x ^ { k } )$ , we have a $t \in \mathcal { L } _ { k + 1 }$ such that $( \hat { y } , x ^ { k } ) \in S ^ { T } \cap \mathcal { C } _ { t }$ . This contradicts the condition of Case (2).

Theorem C.1 Algorithm 5 terminates after adding finitely many cuts and returns an optimal solution of (71).

<sup>Proof</sup> of Theorem C.1. Note that the cut generation tree $\mathcal { T }$ has finitely many nodes. This is because, by assumption, the feasible set of (69) is bounded, and after generating a node $\sigma$ of the form

$$
\mathcal { C } _ { \sigma } = \left\{ ( y , x ) \in \mathbb { R } ^ { n + l _ { 1 } + l _ { 2 } } \bigg | q _ { j } \leq x _ { j } \leq q _ { j } \forall j \in [ l _ { 1 } ] \right\}
$$

for some integers $0 \le q _ { j } \le u _ { j } , j \in [ l _ { 1 } ]$ , the algorithm no longer generates its children nodes. Therefore, we have an iteration index $k ^ { * }$ so that $\mathcal { L } _ { k } = \mathcal { L } _ { k } ,$ <sub>∗</sub> for any $k > k ^ { * }$ ; i.e., the cut generation tree $\mathcal { T }$ does not change after iteration $k ^ { * }$ . Consequently, for $k > k ^ { * }$ , the CGLP based on the disjunctive set $\{ S ^ { T } \cap \mathcal C _ { t } \} _ { t \in \mathcal L _ { k } }$ does not change. By Lemma C.1, the facets of conv $\{ \cup _ { t \in \mathcal { L } _ { k ^ { * } } } S ^ { T } \cap \mathcal { C } _ { t } \}$ will be generated in finitely many iterations since a previously added cut will not be repeated. □

<sup>Remark C.1</sup> Algorithm 5 uses a cut generation tree in identifying a finite number of parametric cuts. If the second stage variables are mixed binary, then we can combine arguments in the Proof of Lemma C.2 and Theorem C.1 with those in [34, Section 3.2, Theorem 3.1] to develop an algorithm that generates cuts based on ideas from sequential convexification.

```latex
Algorithm 5 A Cutting Plane Algorithm for solving (69) with a fixed $\hat { y }$
1: Initialization: $k = 1 ,$ , create a node ${ } _ { _ { - } } O ,$ where $p _ { o } = n u l l , m _ { o } = 1 . \mathrm { L e t } \ \mathcal { T } = \{ o \} , \mathcal { L } _ { k } = \{ o \} , \mathcal { C } _ { o } =$
$\big \{ x \big | x _ { j } \in [ 0 , u _ { j } ] , j \in [ l _ { 1 } ] \big \} , S _ { k } = S ^ { L } , S ^ { T } = \hat { S } _ { k } .$
2: Let $\begin{array} { r } { x ^ { k } \in \mathop { \mathrm { a r g m i n } } _ { x \in S _ { k } ( \hat { y } ) } { q ^ { \top } } x , } \end{array}$ where $x ^ { k }$ is a vertex of $S ^ { T } ( \hat { y } )$
3: while $S _ { k } ( \hat { y } ) \neq \varnothing$ and $\exists j \in [ l _ { 1 } ]$ such that $x _ { j } ^ { k } \notin \mathbb { Z } _ { + }$ do
4: Start iteration $k + 1 .$
5: if σ $\in \mathcal { L } _ { k }$ such that $x ^ { k } \in \mathcal { C } _ { \sigma }$ then
6: Choose the smallest index j such that $x _ { j } ^ { k } \notin \mathbb { Z } .$ Let $\mathcal { L } _ { k + 1 }  \mathcal { L } _ { k } \backslash$ σ .
7: Create a node $\sigma _ { 1 }$ and set $l _ { \sigma } = \sigma _ { 1 } , p _ { \sigma _ { 1 } } \dot { = } \sigma .$
8: Create a node σ and set $r _ { \sigma } = \sigma _ { 2 } , p _ { \sigma _ { 2 } } = \sigma _ { \cdot }$
9: Let $\mathcal { C } _ { \sigma _ { 1 } } = \left\{ x \in \mathcal { C } _ { \sigma } \Big \vert x _ { j } \leq \lfloor x _ { j } ^ { k } \rfloor \right\} \mathrm { a n d } \mathcal { C } _ { \sigma _ { 2 } } = \left\{ x \in \mathcal { C } _ { \sigma } \Big \vert x _ { j } \geq \lceil x _ { j } ^ { k } \rceil \right\}$
10: if $\mathcal { C } _ { \sigma _ { 1 } } \cap \dot { S _ { k } } \neq \varnothing$ then
11: Let $\mathscr { L } _ { k + 1 } \gets \mathscr { L } _ { k + 1 } \cup \{ \sigma _ { 1 } \} . \operatorname { L e t } \mathscr { T } \gets \mathscr { T } \cup \{ \sigma _ { 1 } \} .$
12: else
13: Let $\sigma _ { 1 } = n u l l$ (fathom).
14: end if
15: if $\mathcal { C } _ { \sigma _ { 2 } } \cap S _ { k } \neq \emptyset$ then
16: $\mathrm { L e t } \mathcal { L } _ { k + 1 }  \mathcal { L } _ { k + 1 } \cup \{ \sigma _ { 2 } \} . \mathrm { L e t } \mathcal { T }  \mathcal { T } \cup \{ \sigma _ { 2 } \}$
17: else
18: Let $\sigma _ { 2 } = n u l l$ (fathom).
19: end if
20: Let $v _ { \sigma } = j , q _ { \sigma } = \lfloor x _ { j } ^ { k } \rfloor$
21: Let $S ^ { T } = S _ { k }$
22: else
23: Let $\mathcal { L } _ { k + 1 }  \mathcal { L } _ { k } , \mathrm { i . e . }$ , no new leaf nodes added to the tree.
24: end if
25: Generate a valid inequality for the set conv $\{ \cup _ { t \in \mathcal { L } _ { k + 1 } } ( S ^ { T } \cap \mathcal { C } _ { t } ) \}$ that cuts off $[ \hat { y } , x ^ { k } ]$ (using an
extreme point of the CGLP). Let $S _ { k + 1 }$ be $S _ { k }$ <sup>+</sup> with incorporating the new valid inequality.
26: Let $k \gets k + 1$ and $\begin{array} { r } { x ^ { k } \in \operatornamewithlimits { a r g m i n } _ { x \in S _ { k } ( \hat { y } ) } q ^ { \top } x } \end{array}$ , where $x ^ { k }$ is a vertex of $S _ { k } ( \hat { y } )$
27: end while
28: Return $x ^ { k } .$
```

## D An illustrative numerical example

We now provide a numerical example to illustrate the decomposition branch and cut algorithm developed in this paper. Consider a (DR-TSS-MISOCP) instance with four scenarios $\varOmega = \{ \omega _ { 1 } , \omega _ { 2 } , \omega _ { 3 } , \omega _ { 4 } \}$ . The optimization problem is as follows:

$$
\begin{array} { r l } & { \underset { y } { \operatorname* { m i n } } ~ 1 0 y _ { 1 } + 1 2 y _ { 2 } + \underset { p \in \mathcal { P } } { \operatorname* { m a x } } \left[ p _ { 1 } Q ( y , \xi ^ { \omega _ { 1 } } ) + p _ { 2 } Q ( y , \xi ^ { \omega _ { 2 } } ) + p _ { 3 } Q ( y , \xi ^ { \omega _ { 3 } } ) \right. } \\ & { \left. + p _ { 4 } Q ( y , \xi ^ { \omega _ { 4 } } ) \right] \mathrm { s . t . } ~ y _ { 1 } + y _ { 2 } \geq 1 , ~ y _ { 1 } , y _ { 2 } \in \{ 0 , 1 \} } \end{array}\tag{72}
$$

We let the ambiguity set be defined using the total-variance metric as follows:

$$
\mathcal { P } = \Big \{ p \in \mathbb { R } ^ { 2 } \Big | p _ { 1 } + p _ { 2 } + p _ { 3 } + p _ { 4 } = 1 , ~ d _ { T V } ( p , p ^ { 0 } ) \leq 0 . 1 \Big \} ,\tag{73}
$$

where $p ^ { 0 } = ( 1 / 4 , 1 / 4 , 1 / 4 , 1 / 4 )$ is the nominal probability distribution, and the total-variance metric $d _ { T V }$ for the problem instance is given by $d _ { T V } ( p , p ^ { 0 } ) \ =$ $\textstyle \sum _ { i = 1 } ^ { 4 } | p _ { i } - 1 / 4 |$ . We may use alternative definitions of $\mathcal { P }$ such as a set defined using

the Wasserstein metric, a moment based set, or a φ-divergence based set [35]. The second-stage problems are given as follows.

Scenario ω<sub>1</sub>:

$$
\begin{array} { r l } & { \mathcal { Q } ( y , \xi ^ { \omega _ { 1 } } ) = \underset { x } { \mathrm { m i n } } ~ 2 x _ { 1 } + x _ { 2 } } \\ & { \qquad \mathrm { s . t . } \left\| \bigg [ x _ { 1 } + 0 . 5 y _ { 1 } \bigg ] \right\| _ { 2 } \leq 0 . 5 x _ { 1 } + x _ { 2 } + 1 , } \\ & { \qquad x _ { 1 } + x _ { 2 } \geq 0 . 5 y _ { 1 } + 0 . 5 y _ { 2 } , ~ x _ { 1 } \in \{ 0 , 1 \} , ~ 0 \leq x _ { 2 } \leq 1 . } \end{array}\tag{74}
$$

Scenario ω<sub>2</sub>:

$$
\begin{array} { r l } & { Q ( y , \xi ^ { \omega _ { 2 } } ) = \underset { x } { \mathrm { m i n } } ~ 1 . 5 x _ { 1 } + 1 . 5 x _ { 2 } } \\ & { \qquad \mathrm { s . t . } \left\| \left[ \begin{array} { l } { x _ { 1 } + 0 . 5 y _ { 1 } } \\ { x _ { 2 } + 0 . 5 y _ { 2 } } \end{array} \right] \right\| _ { 2 } \leq 0 . 5 x _ { 1 } + x _ { 2 } + 1 , } \\ & { \qquad x _ { 1 } + x _ { 2 } \geq 0 . 5 y _ { 1 } + 0 . 5 y _ { 2 } , \ x _ { 1 } \in \{ 0 , 1 \} , \ 0 \leq x _ { 2 } \leq 1 . } \end{array}\tag{75}
$$

Scenario ω<sub>3</sub>:

$$
\begin{array} { r l } & { Q ( y , \xi ^ { \omega _ { 3 } } ) = \underset { x } { \mathrm { m i n } } ~ 1 . 2 x _ { 1 } + 1 . 5 x _ { 2 } } \\ & { \qquad \mathrm { s . t . } \left\| \left[ \begin{array} { l } { x _ { 1 } + 0 . 5 y _ { 1 } } \\ { x _ { 2 } + 0 . 5 y _ { 2 } } \end{array} \right] \right\| _ { 2 } \leq 0 . 5 x _ { 1 } + x _ { 2 } + 1 . 5 , } \\ & { \qquad x _ { 1 } + x _ { 2 } \geq 0 . 5 y _ { 1 } + 0 . 5 y _ { 2 } , ~ x _ { 1 } \in \{ 0 , 1 \} , ~ 0 \leq x _ { 2 } \leq 1 . } \end{array}\tag{76}
$$

Scenario ω<sub>4</sub>:

$$
\begin{array} { r l } & { Q ( y , \xi ^ { \theta 4 } ) = \underset { x } { \mathrm { m i n } } x _ { 1 } + x _ { 2 } } \\ & { \qquad \mathrm { s . t . } \left\| \left[ \begin{array} { l } { x _ { 1 } + 0 . 5 y _ { 1 } } \\ { x _ { 2 } + 0 . 5 y _ { 2 } } \end{array} \right] \right\| _ { 2 } \leq 0 . 5 x _ { 1 } + 1 . 5 x _ { 2 } + 1 , } \\ & { \qquad x _ { 1 } + x _ { 2 } \geq 0 . 5 y _ { 1 } + 0 . 5 y _ { 2 } , \ x _ { 1 } \in \{ 0 , 1 \} , \ 0 \leq x _ { 2 } \leq 1 . } \end{array}\tag{77}
$$

Consider an initial first-stage solution $\begin{array} { r } { \mathrm { ~  ~ { ~ \cal ~ y ~ } ~ } ^ { 0 } { \bf \Psi } = { \bf \Psi } ( 1 , 1 ) } \end{array}$ . The root relaxation of $\mathrm { S u b } ( y ^ { 0 } , \xi ^ { \omega _ { 1 } } )$ gives a feasible solution $x ^ { \omega _ { 1 } * } = ( 0 , 1 )$ , and $Q ( y ^ { 0 } , \xi ^ { \omega _ { 1 } } ) ~ = ~ 1$ . The branch and cut tree of $\mathrm { S u b } ( y ^ { 0 } , \omega _ { 1 } )$ contains only one leaf node (the root node): $\mathcal { L } ( y ^ { 0 } , \omega _ { 1 } ) = \{ v _ { 1 1 } \}$ . The (scenario-node) constraint of scenario $\omega _ { 1 }$ at node $v _ { 1 1 }$ is given by:

$$
\eta ^ { \omega _ { 1 } } \geq 0 . 7 0 9 7 y _ { 1 } + 0 . 7 0 9 7 y _ { 2 } - 0 . 4 1 9 4 .\tag{78}
$$

Since there is only one node in $\mathcal { L } ( y ^ { 0 } , \omega _ { 1 } )$ , taking the union of epigraphs is not needed for $\mathcal { L } ( y ^ { 0 } , \omega _ { 1 } )$ . Now consider scenario $\omega _ { 2 }$ . The root relaxation of $\mathrm { S u b } ( y ^ { 0 } , \omega _ { 2 } )$ gives a second-stage solution $x ^ { \omega _ { 2 } } = ( 0 . 5 3 6 1 , 0 . 4 6 3 9 )$ . The branch and cut tree of $\mathrm { S u b } ( y ^ { 0 } , \omega _ { 2 } )$

contains two leaf nodes $\mathcal { L } ( y ^ { 0 } , \omega _ { 2 } ) = \{ v _ { 2 1 } , v _ { 2 2 } \}$ , where the feasible subsets of the two nodes are:

$$
\mathcal { Z } _ { v _ { 2 1 } } ^ { \omega _ { 2 } } = \Big \{ x \in \mathbb { R } ^ { 2 } \Big | x _ { 1 } = 0 , ~ 0 \le x _ { 2 } \le 1 \Big \} ; \quad \mathcal { Z } _ { v _ { 2 2 } } ^ { \omega _ { 2 } } = \Big \{ x \in \mathbb { R } ^ { 2 } \Big | x _ { 1 } = 1 , ~ 0 \le x _ { 2 } \le 1 \Big \} .
$$

By solving the node relaxation SOCP at $v _ { 2 1 }$ and $v _ { 2 2 }$ , we obtain the following constraints for scenario $\omega _ { 2 }$ nodes $v _ { 2 1 }$ and $v _ { 2 2 } .$

$$
\begin{array} { r l } & { v _ { 2 1 } \mathrm { c o n s t r a i n t : } \eta ^ { \omega _ { 2 } } \geq 0 . 7 5 y _ { 1 } + 0 . 7 5 y _ { 2 } } \\ & { v _ { 2 2 } \mathrm { c o n s t r a i n t : } \eta ^ { \omega _ { 2 } } \geq 1 . 1 2 5 y _ { 1 } + 0 . 4 6 8 7 y _ { 2 } + 0 . 0 9 3 8 . } \end{array}
$$

The recourse function value at scenario $\omega _ { 2 }$ is $Q ( y ^ { 0 } , \xi ^ { \omega _ { 2 } } ) = 1 . 5 $ . Solving disjunctive programming formulation (13), we generate a valid scenario constraint:

$$
\eta ^ { \omega _ { 2 } } \geq 0 . 7 5 y _ { 1 } + 0 . 7 5 y _ { 2 } .\tag{79}
$$

The parameters in (13) are given by $y ^ { 0 } = ( 1 , 1 ) , R ^ { 0 \omega _ { 2 } 1 } = ( 0 . 7 5 , 0 . 7 5 ) ^ { \top } , R ^ { 0 \omega _ { 2 } 2 } =$ $( 1 . 1 2 5 , 0 . 4 6 8 7 ) ^ { \top } , S ^ { 0 \omega _ { 2 } 1 } = 0 , S ^ { 0 \omega _ { 2 } 2 } = 0 . 0 9 3 8 , F = ( 1 , 1 )$ and $a = 1$ . Note that this disjunctive constraint is the same as the constraint for node $v _ { 2 1 }$ corresponding to scenario $\omega _ { 2 }$ . For scenario $\omega _ { 3 }$ , the root relaxation SOCP gives solution $x ^ { \omega _ { 3 } * } = ( 1 , 0 )$ The recourse function value at scenario $\omega _ { 3 }$ is $Q ( y ^ { 0 } , \xi ^ { \omega _ { 3 } } ) = 1 . 2$ . The corresponding scenario constraint is given by:

$$
\eta ^ { \omega _ { 3 } } \geq 0 . 6 5 y _ { 1 } + 0 . 6 5 y _ { 2 } - 0 . 1 .\tag{80}
$$

For scenario $\omega _ { 4 }$ , the branch and cut tree of $\mathrm { S u b } ( y ^ { 0 } , \omega _ { 4 } )$ contains two leaf nodes: ${ \mathcal L } ( y ^ { 0 } , \omega ^ { 4 } ) = \{ v _ { 4 1 } , v _ { 4 2 } \}$ . By solving the node relaxation SOCP at $v _ { 4 1 }$ and $v _ { 4 2 }$ , we obtain the following scenario-node constraints:

$$
\begin{array} { r l } & { \omega _ { 4 } , v _ { 4 1 } \mathrm { ~ c o n s t r a i n t : } \eta ^ { \omega _ { 4 } } \geq 0 . 5 y _ { 1 } + 0 . 5 y _ { 2 } } \\ & { } \\ & { \omega _ { 4 } , v _ { 4 2 } \mathrm { ~ c o n s t r a i n t : } \eta ^ { \omega _ { 4 } } \geq 0 . 4 0 8 2 y _ { 1 } + 0 . 1 5 5 y _ { 2 } + 0 . 5 0 6 4 . } \end{array}
$$

The recourse function value at scenario $\omega _ { 4 }$ is $Q ( y ^ { 0 } , \xi ^ { \omega _ { 4 } } ) = 1$ . Solving disjunctive programming formulation (13), we generate a valid scenario constraint

$$
\eta ^ { \omega _ { 4 } } \geq 0 . 5 y _ { 1 } + 0 . 5 y _ { 2 } .\tag{81}
$$

The parameters in (13) are given by $y ^ { 0 } = ( 1 , 1 ) , R ^ { 0 \omega _ { 4 } 1 } = ( 0 . 5 , 0 . 5 ) ^ { \top } , R ^ { 0 \omega _ { 4 } 2 } =$ $( 0 . 4 0 8 2 , 0 . 1 5 5 ) ^ { \top } , S ^ { 0 \omega _ { 4 } 1 } = 0 , S ^ { 0 \omega _ { 4 } 2 } = 0 . 5 0 6 4 , F = ( 1 , 1 )$ and $a = 1$ . Note that this disjunctive constraint is the same as the constraint for $\omega _ { 4 }$ from node $v _ { 4 1 }$ . The

worst-case probability distribution is given by the following linear program:

$$
\begin{array} { l } { \displaystyle \operatorname* { m a x } _ { p } \displaystyle \sum _ { i = 1 } ^ { 4 } p _ { i } \varrho ( { y ^ { 0 } } , \xi ^ { \omega _ { i } } ) } \\ { \displaystyle \mathrm { s . t . } \sum _ { i = 1 } ^ { 4 } | p _ { i } - 1 / 4 | \le 0 . 1 , \sum _ { i = 1 } ^ { 4 } p _ { i } = 1 , p \in \mathbb { R } _ { + } ^ { 4 } . } \end{array}\tag{82}
$$

The worst-case probability distribution is $p ^ { * } = ( 0 . 2 5 , 0 . 3 , 0 . 2 5 , 0 . 2 )$ . Aggregating constraints (78)-(81) using this worst-case probability distribution $p ^ { * }$ , we obtain the following aggregated constraint:

$$
\eta \geq 0 . 6 6 5 y _ { 1 } + 0 . 6 6 5 y _ { 2 } - 0 . 1 2 9 8 5 .\tag{83}
$$

The algorithm adds constraint (83) to the first-stage problem. In the next iteration the lower and upper bounds are $L = 1 0 . 5 3 5 , U = 2 3 . 2$ . The lower bound is attained at $y ^ { 1 } = ( 1 , 0 )$

We repeat the cut generation steps for the current first-stage solution $y ^ { 1 } = ( 1 , 0 )$ and obtain the following aggregated constraint:

$$
\eta \geq 0 . 6 0 3 7 5 y _ { 1 } + 0 . 6 3 7 5 y _ { 2 } .\tag{84}
$$

Adding this constraint to the first-stage problem, we obtain an updated lower bound $L = 1 0 . 6 3 7 5$ , which is attained at $y ^ { 2 } = \left( 1 , 0 \right)$ . The updated upper bound is $U =$ 10.6375. Since $L = U$ , the optimal solution is ${ \boldsymbol y } ^ { * } = ( 1 , 0 )$

## E Extended formulation of the DR-TSS-MISOCP reformulation of utility robust facility location problem

The extended formulation of (SD-RFL) with $d _ { T V } = 0$ is given as follows:

$$
\begin{array} { r l } & { \operatorname* { m a x } \mathbf { \Xi } c ^ { \top } \mathbf { \boldsymbol { y } } + \displaystyle \sum _ { \omega \in \Omega } \displaystyle \sum _ { i \in S } \displaystyle \sum _ { j \in F } p _ { \omega } ^ { 0 } U ^ { \omega i j } } \\ & { \mathrm { s . t . } \displaystyle \sum _ { j \in F } b _ { j } y _ { j } \leq B , } \\ & { \mathrm { a l l ~ c o n s t r a i n t s ~ f r o m } \left( R S P \right) \mathrm { f o r } \mathrm { a l } } \end{array}\tag{RFL-E}
$$

$$
\omega \in \varOmega
$$

where $p ^ { 0 } : = \{ p _ { \omega } ^ { 0 } : \omega \in \varOmega \}$ is the nominal probability distribution over all scenarios.

## F Additional numerical results

See Table 6.

123

<table><tr><td>ID</td><td>|S|,B</td><td>Init. LB</td><td>Init. Gap</td><td>Obj</td><td>Gap</td><td>Iters</td><td>masT</td><td>scenT</td><td>Cuts</td><td>Diff</td></tr><tr><td>FL0-1000</td><td>10,5</td><td>6969.7</td><td>53.1</td><td>7090.07</td><td>0.0</td><td>145</td><td>23.0</td><td>77.0</td><td>70</td><td>0.017</td></tr><tr><td>FL1-1000</td><td>20,5</td><td>5228.8</td><td>64.5</td><td>5398.8</td><td>0.6</td><td>687</td><td>5.8</td><td>94.2</td><td>137</td><td>0.028</td></tr><tr><td>FL2-1000</td><td>40,5</td><td>5020.3</td><td>71.5</td><td>5382.7</td><td>2.0</td><td>223</td><td>5.4</td><td>94.6</td><td>247</td><td>0.074</td></tr><tr><td>FL3-1000</td><td>40,10</td><td>6318.2</td><td>66.7</td><td>7148.9</td><td>27.8</td><td>106</td><td>7.2</td><td>92.8</td><td>274</td><td>0.067</td></tr><tr><td>FL4-1000</td><td>60,5</td><td>5340.9</td><td>66.7</td><td>5502.9</td><td>0.6</td><td>98</td><td>6.9</td><td>93.1</td><td>388</td><td>0.118</td></tr><tr><td>FL5-1000</td><td>60,10</td><td>7260.1</td><td>71.0</td><td>8319.3</td><td>14.0</td><td>182</td><td>3.9</td><td>96.1</td><td>402</td><td>0.086</td></tr><tr><td>FL6-1000</td><td>80,5</td><td>4190.4</td><td>84.9</td><td>4928.6</td><td>10.7</td><td>90</td><td>3.5</td><td>96.5</td><td>512</td><td>0.041</td></tr><tr><td>FL7-1000</td><td>80,10</td><td>7667.4</td><td>68.0</td><td>8558.7</td><td>21.4</td><td>80</td><td>5.8</td><td>94.2</td><td>523</td><td>0.043</td></tr></table>

## References

1. Luo, F.Q., Mehrotra, S.: Distributionally robust service center location problem with decision dependent utilities. Tech. report, Northwestern University (2019)

2. Birge, J., Louveaux, F.: Introduction to stochastic programming. Springer, New York (1997)

3. Ruszczy ´nski, A., Shapiro, A. (eds.): Stochastic programming, operations research and management science, vol. 10. Elsevier, Amsterdam (2003)

4. Bertsimas, D., Tsitsiklis, J.N., Tsitsiklis, J.: Introduction to linear optimization. Athena scientific, India (1997)

5. Blair, C.E., Jeroslow, R.G.: The value function of an integer program. Math Program 23(1), 237–237 (1982)

6. Schultz, R.: Continuity properties of expectation functions in stochastic integer programming. Math Oper Res 18, 578–589 (1993)

7. Carøe, C.C., Tind, J.: A cutting-plane approach to mixed 0–1 stochastic integer programs. Eur J Oper Res 101, 306–316 (1997)

8. Carøe, C.C., Tind, J.: L-shaped decomposition of two-stage stochastic programs with integer recourse. Math Program 83, 451–464 (1998)

9. Laporte, G., Louveaux, F.V.: The integer L-shaped method for stochastic integer programs with complete recourse. Oper Res Lett 18, 133–142 (1993)

10. Gade, D., Küçükyavuz, S., Sen, S.: Decomposition algorithms with parametric Gomory cuts for twostage stochastic integer programs. Math Program 144, 39–64 (2014)

11. Zhang, M., Küçükyavuz, S.: Finitely convergent decomposition algorithms for two-stage stochastic pure integer programs. SIAM J Opt 24(4), 1933–1951 (2014)

12. Bansal, M., Huang, K.L., Mehrotra, S.: Tight second stage formulations in two-stage stochastic mixed integer programs. SIAM J Opt 28, 788–819 (2018)

13. Bansal, M., Zhang, Y.: Two-stage stochastic and distributionally robust p-order conic mixed integer programs (2018). http://www.optimization-online.org/DB\_FILE/2018/05/6630.pdf

14. Atamtürk, A., Narayanan, V.: Conic mixed-integer rounding cuts. Math Program 122, 1–20 (2008)

15. Sen, S., Sherali, H.D.: Decomposition with branch-and-cut approaches for two-stage stochastic mixedinteger programming. Math Program 106, 203–223 (2006)

16. Balas, E.: Disjunctive programming and a hierarchy of relaxations for discrete optimization problems. SIAM. J. on Algebraic Discret Meth 6(3), 466–486 (1985)

17. Balas, E.: Disjunctive programming: properties of the convex hull of feasible points. Discret Appl Math 89, 3–44 (1998)

18. Sen, S., Higle, J.L.: The $C ^ { 3 }$ theorem and a $D ^ { 2 }$ algorithm for large scale stochastic mixed-integer programming: set convexification. Math Program 104, 1–20 (2005)

19. Sen, S., Sherali, H.D.: On the convergence of cutting plane algorithms for a class of nonconvex mathematical programs. Math Program 31, 42–56 (1985)

20. Qi, Y., Sen, S.: The ancestral Benders’ cutting plane algorithm with multi-term disjunctions for mixedinteger recourse decisions in stochastic programming. Math Program 161, 193–235 (2017)

21. Küçükyavuz, S., Sen, S.: An introduction to two-stage stochastic mixed-integer programming (2017). http://faculty.washington.edu/simge/Preprints/SMIP\_Tutorial.pdf

22. Bansal, M., Huang, K.L., Mehrotra, S.: Decomposition algorithms for two-stage distributionally robust mixed binary programs. SIAM J Opt 28, 2360–2383 (2017)

23. Bansal, M., Mehrotra, S.: On solving two-stage distributionally robust disjunctive programs with a general ambiguity set. Eur J Oper Res 279(2), 296–307 (2019)

24. Conforti, M., Cornuéjols, G., Zambelli, G.: Integer programming graduate texts in mathematics. Springer, New York (2014)

25. Chandrasekaran, V., Shah, P.: Relative entropy optimization and its applications. Math Program Series A 161, 1–32 (2016)

26. Shapiro, A.: On duality theory of conic linear problems. In: Semi-infinite programming. nonconvex optimization and its applications, vol. 57, pp. 135–165. Springer, US (2001)

27. Luo, F., Mehrotra, S.: Finitely convergent cutting plane algorithms for mixed-integer convex programs and their stochastic and distributionally robust counterparts. Technical report (in preparation) (2021)

28. Chen, B., Simge Küçükyavuz, S.S.: Finite disjunctive programming characterizations for general mixed-integer linear programs. Oper Res 59(1), 202–210 (2011)

29. Lubin, M., Yamangil, E., Bent, R., Vielma, J.P.: Polyhedral approximation in mixed-integer convex optimization. Math Program pp. 139–168 (2018)

30. Lubin, M.: Mixed-integer convex optimization: outer approximation algorithms and modeling power. Ph.D. thesis, Massachusetts Institute of Technology, One Rogers Street, Cambridge, MA 02142-1209 (2017). https://mlubin.github.io/pdf/thesis.pdf

31. Luo, F.Q., Mehrotra, S.: Distributionally robust service center location problem with decision dependent utilities. Tech. report, Northwestern University (2019). https://arxiv.org/pdf/1910.09765.pdf

32. Villani, C.: Optimal transport: old and new. Springer, New York (2008)

33. Gärtner, B.: Cone programming (2009). https://www.ti.inf.ethz.ch/ew/lehre/ApproxSDP09/notes/ conelp.pdf

34. Balas, E., Ceria, S., Cornuéjols, G.: A lift-and-project cutting plane algorithm for mixed 0–1 programs. Math. Prog. 58, 295–324 (1993)

35. Rahimian, H., Mehrotra, S.: Distributionally-robust optimization: a review (2019). Available on optimization online

Publisher’s Note Springer Nature remains neutral with regard to jurisdictional claims in published maps and institutional affiliations.