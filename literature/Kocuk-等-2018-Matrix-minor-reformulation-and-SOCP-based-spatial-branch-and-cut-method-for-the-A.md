# Matrix minor reformulation and SOCP-based spatial branch-and-cut method for the AC optimal power flow problem

Burak Kocuk \( {}^{1} \) - Santanu S. Dey \( {}^{2} \cdot \) X. Andy Sun \( {}^{2} \)

Received: 13 March 2017 / Accepted: 7 February 2018 / Published online: 4 October 2018

© Springer-Verlag GmbH Germany, part of Springer Nature and The Mathematical Programming Society 2018

## Abstract

Alternating current optimal power flow (AC OPF) is one of the most fundamental optimization problems in electrical power systems. It can be formulated as a semidefinite program (SDP) with rank constraints. Solving AC OPF, that is, obtaining near optimal primal solutions as well as high quality dual bounds for this non-convex program, presents a major computational challenge to today's power industry for the real-time operation of large-scale power grids. In this paper, we propose a new technique for reformulation of the rank constraints using both principal and non-principal 2-by-2 minors of the involved Hermitian matrix variable and characterize all such minors into three types. We show the equivalence of these minor constraints to the physical constraints of voltage angle differences summing to zero over three- and four-cycles in the power network. We study second-order conic programming (SOCP) relaxations of this minor reformulation and propose strong cutting planes, convex envelopes, and bound tightening techniques to strengthen the resulting SOCP relaxations. We then propose an SOCP-based spatial branch-and-cut method to obtain the global optimum of AC OPF. Extensive computational experiments show that the proposed algorithm significantly outperforms the state-of-the-art SDP-based OPF solver and on a simple personal computer is able to obtain on average a 0.71% optimality gap in no more than 720 s for the most challenging power system instances in the literature.

Mathematics Subject Classification 90C20 \( \cdot  {90}\mathrm{C}{26} \cdot  {90}\mathrm{C}{57} \cdot  {90}\mathrm{C}{90} \)

---

andy.sun@isye.gatech.edu

Burak Kocuk

burakkocuk@sabanciuniv.edu

Santanu S. Dey

santanu.dey@isye.gatech.edu

Industrial Engineering Program, Sabanc1 University, 34956 Istanbul, Turkey

H. Milton Stewart School of Industrial and Systems Engineering, Georgia Institute of Technology, Atlanta, GA 30332, USA

---

## 1 Introduction

### 1.1 Approaches to solving alternating current optimal power flow problem

Alternating current optimal power flow (AC OPF) is one of the most fundamental optimization problems in electrical power system operation. It involves deciding the dispatch levels of a set of generators to minimize the total generation cost while satisfying the demand of electricity together with several operational restrictions. Since its introduction in 1962 [10], developing efficient algorithms for solving AC OPF has remained an active field of research. The main challenge in solving AC OPF in order to obtain a near-optimal primal solution and a high quality dual bound lies in the non-convex nature of the AC OPF model, the very large scale of the resulting optimization problem for real-world power grids, and the very short amount of solution time required by the real-time dispatch of the generation and demand resources in the power grid.

Literature on the AC OPF problem can be categorized into four groups: approximation-based methods, local methods, relaxation approaches, and global optimization methods (e.g. see recent surveys in [9,19,20,44,45]). Due to the nonlinearity and non-convexity of the AC OPF problem, approximation-based methods are proposed in the literature, and widely used in the electricity industry. Such methods exploit some physical properties of the power flows in typical power systems, such as tight bounds on voltage magnitudes at buses and small voltage angle differences between buses. The most well-known approach is based on the direct current (DC) approximation of the AC power flows [9]. Recent research has focused on improving this basic approximation by taking into account reactive powers and voltage magnitudes, which are generally ignored in this context [14]. However, approximation methods do not yield valid primal or dual bounds, hence, their use in solving the AC OPF problem is typically limited to providing initial solutions for the local methods.

In the local methods, the aim is to find a local optimal solution or a stationary point of the OPF problem. Typically, these methods are based on the Newton-Raphson algorithm or interior point methods (IPM) [30,56-58,60], and are effective in locating good feasible solutions only under normal operating conditions (e.g. when the power system is not stressed by high level of load and/or tight transmission constraints). However, since the OPF problem is non-convex, such local methods may get stuck at local optimal or stationary solutions [8,34]. Also, local methods are sensitive to the initial point and may fail to produce solutions when a warm starting point is not available [34].

Relaxation approaches for solving AC OPF are mainly based on the semidefinite programming (SDP) relaxation techniques [2,3,35]. It recently become a popular approach as researchers found that the SDP relaxations of the standard IEEE test instances up to 300 buses all obtained globally optimal solutions [35]. However, it was soon realized that the requirements to guarantee exactness of the SDP relaxation are typically quite restrictive (e.g. resistive networks with no reactive loads [35], networks with a large number of virtual phase shifters [51], radial networks with no generation lower bounds [6,7,59]). Furthermore, when the relaxation is not exact, it is a challenge to recover a feasible primal solution. However, since the dual bounds obtained by SDP relaxations are typically strong, this approach proves to be a valuable tool for evaluating the quality of the primal feasible solutions obtained by other methods, e.g. a local method. Last but not the least, solving SDP is not very scalable with the existing algorithms. Methods exploiting the sparsity pattern of the underlying graph have been proposed for general polynomial optimization problems in in [21] and [47], and later applied to the OPF problem in [29,37,39,42,43]. Despite the considerable efforts, solving large-scale AC OPF with SDP relaxation is still a computational challenge for real-world power systems.

The scalability issue of SDP-based relaxations motivates researchers (including the present paper) to pursue simpler convex relaxations, such as second-order cone programming (SOCP) and linear programming (LP) relaxations. Standard SOCP relaxation is first applied to the OPF problem in [27]. Various strengthening techniques using valid inequalities, convex envelopes, and cutting planes are proposed to strengthen the SOCP relaxation, and the resulting strong SOCP relaxations prove to be not dominated by SDP relaxations and can be solved much faster [15,24,33,34]. LP approximation and relaxation techniques are also applied to the OPF problem in [5,17]. Global methods try to combine the above methods. A particular work in this area is [49], where a local solver (IPOPT) is used to find feasible primal solutions and a Lagrangian relaxation algorithm is used to obtain dual bounds in a spatial branch-and-bound framework. However, the proposed approach in [49] is only tested on standard IEEE instances, which turn out to be simple instances and can all be solvable in the root node. A recent work [12] also proposed a branch-and-cut algorithm for solving complex quadratic constrained quadratic programs with applications to AC OPF. Finally, the hierarchy of moment-based methods have been applied to the OPF problem in [31,42].

### 1.2 Our contributions

In this paper, our aim is to certify the global optimality of a given feasible solution of the AC OPF problem. We first propose a new systematic approach to dealing with the rank constraint of a complex Hermitian matrix in a nonconvex QCQP in lifted space. In particular, we use the fact that enforcing the rank of a Hermitian matrix being equal to one is equivalent to imposing the condition that all the \( 2 \times  2 \) minors of the matrix are zero. These minor constraints can be classified into three types. Each type can be further reformulated as a set of quadratic or bilinear constraints involving a small set of variables. This reformulation applies to any non-convex quadratic problem with Hermitian matrices and it lays the foundation for a systematic approach to relaxing and/or convexifying the rank constraints. Interestingly, these three types of minors also have clear interpretations. In particular, they correspond to edges, 3-cycles (i.e. cycles of three nodes), and 4-cycles (i.e. cycles of 4 nodes) of the underlying network. In the context of AC OPF, these cycle constraints have a clear physical meaning, e.g. voltage angle differences of edges in a cycle sum to zero. In [11,12,16], only principal \( 2 \times  2 \) minors, corresponding to Type 1 minors in our language, are considered to improve the SDP relaxation. By considering the other two types of non-principal minors, we are able to obtain stronger relaxations than existing ones.

Based on this minor reformulation, we propose convexification techniques to exploit the special structures of cycles in a graph, and design and implement a complete spatial branch-and-cut algorithm based on second-order conic programming (SOCP) for obtaining global or near global optimal solutions of AC OPF. Extensive computational experiments show that the proposed algorithm significantly outperforms the state-of-the-art SDP-based OPF solver and on a simple personal computer is able to obtain on average a 0.71% optimality gap in no more than 720 s for the most challenging power system instances in the literature.

The rest of the paper is organized as follows: In Sect. 2, we formally define the AC OPF problem. In Sect. 3, we give the new reformulation of a complex SDP problem with rank constraint as a real quadratic optimization problem with minor constraints. Then, we propose several outer-approximation schemes to incorporate the minor conditions in a convex relaxation of the AC OPF problem. Section 4 presents our SOCP based spatial branch-and-cut algorithm with a particular emphasis on the root node relaxation. Our extensive computational experiments on challenging NESTA instances [13] are summarized in Sect. 5. Finally, Sect. 6 concludes the paper with some further remarks and possible future research directions.

## 2 AC optimal power flow problem

In this section, we present the mathematical optimization formulation of the AC OPF problem using the so-called rectangular formulation. Consider a power network \( \mathcal{N} = \; \left( {\mathcal{B},\mathcal{L}}\right) \) , where \( \mathcal{B} \) denotes the set of nodes (or buses), and \( \mathcal{L} \) denotes the set of edges (or transmission lines). Electric power generators are attached to a subset of buses, which is denoted as \( \mathcal{G} \subseteq  \mathcal{B} \) . We assume that there is electric demand (or load) at every bus, some of which might potentially be zero. The aim of the AC OPF problem is to determine generation levels of generators to satisfy demand with the minimum total generation cost in such a way that various physical constraints and operational constraints are satisfied. We also note that other objective functions such as loss minimization are sometimes preferred.

Let \( Y \in  {\mathbb{C}}^{\left| \mathcal{B}\right|  \times  \left| \mathcal{B}\right| } \) denote the nodal admittance matrix, which has components \( {Y}_{ij} = \; {G}_{ij} + \mathrm{i}{B}_{ij} \) for each line \( \left( {i, j}\right)  \in  \mathcal{L} \) , and \( {G}_{ii} = {g}_{ii} - \mathop{\sum }\limits_{{j \neq  i}}{G}_{ij},{B}_{ii} = {b}_{ii} - \mathop{\sum }\limits_{{j \neq  i}}{B}_{ij} \) , where \( {g}_{ii} \) and \( {b}_{ii} \) are respectively the shunt conductance and susceptance at bus \( i \in  \mathcal{B} \) . Here, \( \mathrm{i} = \sqrt{-1} \) . Let \( {p}_{i}^{d} \) and \( {q}_{i}^{d} \) be the real and reactive load at bus \( i \) given as part of the data. We also define decision variables \( {p}_{i}^{g} \) and \( {q}_{i}^{g} \) to represent the real and reactive power output of the generator at bus \( i \) . Another set of decision variables is the complex voltage (also called voltage phasor) \( {V}_{i} \) at bus \( i \) , which can be expressed in the rectangular form as \( {V}_{i} = {e}_{i} + \mathrm{i}{f}_{i} \) . It is sometimes convenient to represent \( {V}_{i} \) in the polar form as \( {V}_{i} = \left| {V}_{i}\right| \left( {\cos {\theta }_{i} + \mathrm{i}\sin {\theta }_{i}}\right) \) , where \( {\left| {V}_{i}\right| }^{2} = {e}_{i}^{2} + {f}_{i}^{2} \) is the magnitude and \( {\theta }_{i} \) is the angle of the complex voltage.

Finally, the AC OPF problem in the rectangular formulation is given below [10].

\[
\min \mathop{\sum }\limits_{{i \in  \mathcal{G}}}{C}_{i}\left( {p}_{i}^{g}\right) \tag{1a}
\]

\[
\text{ s.t. }{p}_{i}^{g} - {p}_{i}^{d} = {G}_{ii}\left( {{e}_{i}^{2} + {f}_{i}^{2}}\right)  + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {{G}_{ij}\left( {{e}_{i}{e}_{j} + {f}_{i}{f}_{j}}\right) }\right.
\]

\[
\left. {-{B}_{ij}\left( {{e}_{i}{f}_{j} - {e}_{j}{f}_{i}}\right) }\right\rbrack
\]

\[
i \in  \mathcal{B} \tag{1b}
\]

\[
{q}_{i}^{g} - {q}_{i}^{d} =  - {B}_{ii}\left( {{e}_{i}^{2} + {f}_{i}^{2}}\right)  + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {-{B}_{ij}\left( {{e}_{i}{e}_{j} + {f}_{i}{f}_{j}}\right) }\right.
\]

\[
\left. {-{G}_{ij}\left( {{e}_{i}{f}_{j} - {e}_{j}{f}_{i}}\right) }\right\rbrack \tag{1c}
\]

\[
{\underline{V}}_{i}^{2} \leq  {e}_{i}^{2} + {f}_{i}^{2} \leq  {\bar{V}}_{i}^{2}
\]

\[
{p}_{i}^{\min } \leq  {p}_{i}^{g} \leq  {p}_{i}^{\max }\;i \in  \mathcal{B}\;\left( {1\mathrm{e}}\right) \tag{1e}
\]

\[
{q}_{i}^{\min } \leq  {q}_{i}^{g} \leq  {q}_{i}^{\max } \tag{1f}
\]

\[
{\left. \left\lbrack  -{G}_{ij}\left( {e}_{i}^{2} + {f}_{i}^{2}\right)  + {G}_{ij}\left( {e}_{i}{e}_{j} + {f}_{i}{f}_{j}\right) \right)  - {B}_{ij}\left( {e}_{i}{f}_{j} - {e}_{j}{f}_{i}\right) \right\rbrack  }^{2}
\]

\[
+ \left\lbrack  {{B}_{ij}\left( {{e}_{i}^{2} + {f}_{i}^{2}}\right)  - {B}_{ij}\left( {{e}_{i}{e}_{j} + {f}_{i}{f}_{j}}\right) }\right.
\]

\[
{\left. -{G}_{ij}\left( {e}_{i}{f}_{j} - {e}_{j}{f}_{i}\right) \right\rbrack  }^{2} \leq  {\left( {S}_{ij}^{\max }\right) }^{2}
\]

\[
\left( {i, j}\right)  \in  \mathcal{L}
\]

(1g)

In the OPF formulation, the objective function is separable over the generators and \( {C}_{i}\left( {p}_{i}^{g}\right) \) is typically linear or convex quadratic in the real power output \( {p}_{i}^{g} \) . Constraints (1b) and (1c) correspond to the Kirchoff's Current Law, i.e. the conservation of active and reactive power flows at each bus, respectively, where \( \delta \left( i\right) \) denotes the set of neighbors of bus \( i \) . Constraint (1d) limits voltage magnitude at each bus, which is usually normalized against a unit voltage level and is expressed in per unit (p.u.). Therefore, \( {\underline{V}}_{i} \) and \( {\bar{V}}_{i} \) are both close to 1 p.u. at each bus \( i \) . This strict requirement is crucial to maintain the stability across the power system. Constraints (1e) and (1f), respectively, restrict the active and reactive power output of each generator to their physical capability. Here, we set \( {p}_{i}^{\min } = {p}_{i}^{\max } = {q}_{i}^{\min } = {q}_{i}^{\max } = 0 \) for non-generator bus \( i \in  \mathcal{B} \smallsetminus  \mathcal{G} \) . Finally, constraint (1g) puts an upper bound on the total electric power on each transmission line \( \left( {i, j}\right) \) .

## 3 Minor-based reformulation of AC OPF problem

### 3.1 Standard rank formulation

The AC OPF problem given in (1) is a polynomial optimization problem involving quadratic and quartic polynomials, and it can be posed as a quadratically constrained quadratic program (QCQP) by rewriting the constraint (1g) using additional variables. For nonconvex QCQPs, a standard strategy is to lift the variable into a higher dimensional space [48]. This can be accomplished by defining a matrix variable to replace the quadratic terms in the original variables with linear ones in the lifted matrix variable. In this reformulation, the only nonconvex constraint is a requirement that the rank of the matrix variable is one, which we call the rank-one constraint. The procedure to obtain this lifted formulation for the OPF problem is given below.

First, let us define a Hermitian matrix \( X \in  {\mathbb{C}}^{\left| \mathcal{B}\right|  \times  \left| \mathcal{B}\right| } \) , i.e., \( X = {X}^{ * } \) , where \( {X}^{ * } \) is the conjugate transpose of \( X \) . Consider the following set of constraints:

\[
{p}_{i}^{g} - {p}_{i}^{d} = {G}_{ii}{X}_{ii} + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {{G}_{ij}\Re \left( {X}_{ij}\right)  + {B}_{ij}\Im \left( {X}_{ij}\right) }\right\rbrack  \;i \in  \mathcal{B} \tag{2a}
\]

\[
{q}_{i}^{g} - {q}_{i}^{d} =  - {B}_{ii}{X}_{ii} + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {-{B}_{ij}\Re \left( {X}_{ij}\right)  + {G}_{ij}\Im \left( {X}_{ij}\right) }\right\rbrack  \;i \in  \mathcal{B} \tag{2b}
\]

\[
{\underline{V}}_{i}^{2} \leq  {X}_{ii} \leq  {\bar{V}}_{i}^{2} \tag{2c}
\]

\[
{\left\lbrack  -{G}_{ij}{X}_{ii} + {G}_{ij}\Re \left( {X}_{ij}\right)  + {B}_{ij}\Im \left( {X}_{ij}\right) \right\rbrack  }^{2}
\]

\[
+ {\left\lbrack  {B}_{ij}{X}_{ii} - {B}_{ij}\Re \left( {X}_{ij}\right)  + {G}_{ij}\Im \left( {X}_{ij}\right) \right\rbrack  }^{2} \leq  {\left( {S}_{ij}^{\max }\right) }^{2}\;\left( {i, j}\right)  \in  \mathcal{L} \tag{2d}
\]

\( X \) is Hermitian(2e)

\[
X \succcurlyeq  0 \tag{2f}
\]

\[
\operatorname{rank}\left( X\right)  = 1, \tag{2g}
\]

where \( \Re \left( x\right) \) and \( \Im \left( x\right) \) are the real and imaginary parts of the complex number \( x \) , respectively. Let \( V \) denote the vector of voltage phasors with the \( i \) -th entry \( {V}_{i} = {e}_{i} + \mathrm{i}{f}_{i} \) for each bus \( i \in  \mathcal{B} \) . Then, the AC OPF problem in (1) can be equivalently rewritten in the following rank formulation:

\[
{z}_{\text{ rank }} \mathrel{\text{ := }} \min \left\{  {\mathop{\sum }\limits_{{i \in  \mathcal{G}}}{C}_{i}\left( {p}_{i}^{g}\right)  : \left( 2\right) ,\left( {1\mathrm{e}}\right)  - \left( {1\mathrm{f}}\right) }\right\}  . \tag{3}
\]

Let \( {z}_{\text{ ACOPF }} \) denote the optimal value of the AC OPF problem in the rectangular formulation (1). Then, clearly \( {z}_{\text{ ACOPF }} = {z}_{\text{ rank }} \) . The nonconvexity in the rank formulation (3) is captured by the rank constraint (2g). In order to deal with this challenging constraint, in the following we propose a new reformulation of AC OPF, based on conditions on the minors of matrix \( X \) .

### 3.2 New approach: minor-based reformulation

In this section, we propose a new approach to reformulating the rank-one constraints. First, we recall the definition of an \( m \times  m \) minor of a matrix [26]:

Definition 3.1 Let \( X \) be an \( n \times  n \) complex matrix. Then, an \( m \times  m \) minor of the matrix \( X \) for \( 1 \leq  m \leq  n \) is the determinant of an \( m \times  m \) submatrix of \( X \) obtained by deleting \( n - m \) rows and columns from \( X \) .

The following Proposition 3.1 provides the key characterization of the rank-one constraint in terms of \( 2 \times  2 \) minors.

Proposition 3.1 A nonzero, Hermitian matrix \( X \) is positive semidefinite and has rank one, i.e. \( X \succcurlyeq  0 \) and \( \operatorname{rank}\left( X\right)  = 1 \) , if and only if all the \( 2 \times  2 \) minors of \( X \) are zero and the diagonal elements of \( X \) are nonnegative.

Proof \( \left(  \Rightarrow  \right) \) Assume \( X \succcurlyeq  0 \) and \( \operatorname{rank}\left( X\right)  = 1 \) . Then, there exists a vector \( x \in  {\mathbb{C}}^{n} \) such that \( X = x{x}^{ * } \) . Let us consider a \( 2 \times  2 \) submatrix of \( X \) of the form

\[
{X}_{\left( {i, j}\right) ,\left( {k, l}\right) } = \left\lbrack  \begin{array}{ll} {X}_{ik} & {X}_{il} \\  {X}_{jk} & {X}_{jl} \end{array}\right\rbrack  .
\]

Note that we have \( {X}_{ik} = {x}_{i}{x}_{k}^{ * },{X}_{il} = {x}_{i}{x}_{l}^{ * },{X}_{jk} = {x}_{j}{x}_{k}^{ * } \) , and \( {X}_{jl} = {x}_{j}{x}_{l}^{ * } \) . Hence, \( \det {X}_{\left( {i, j}\right) ,\left( {k, l}\right) } = 0 \) , implying that all the \( 2 \times  2 \) minors of \( X \) are zero. Also, for any diagonal element of the matrix \( X \) , we have \( {X}_{ii} = {x}_{i}{x}_{i}^{ * } = {\left| {x}_{i}\right| }^{2} \geq  0 \) . Therefore, we conclude that the diagonal elements of \( X \) are nonnegative.

\( \left(  \Leftarrow  \right) \) Recall that \( \operatorname{rank}\left( X\right) \) is equal to the size of the largest invertible submatrix of \( X \) [26]. Since all the \( 2 \times  2 \) minors of \( X \) are zero, none of the \( k \times  k \) submatrices of \( X \) are invertible for \( k \geq  2 \) (note that the determinant of any submatrix of \( X \) can be written as a linear combination of its \( 2 \times  2 \) minors). This implies that \( \operatorname{rank}\left( X\right)  = 1 \) as \( X \) is a nonzero matrix. Finally, since a rank-one, Hermitian matrix with nonnegative diagonal elements can be written in the form \( X = x{x}^{ * } \) for some vector \( x \in  {\mathbb{C}}^{n} \) , we conclude that \( X \succcurlyeq  0 \) .

Based on this property of matrix minors, we can reformulate the AC OPF problem (1) as

\[
{z}_{\text{ minor }} = \min \left\{  {\mathop{\sum }\limits_{{i \in  \mathcal{G}}}{C}_{i}\left( {p}_{i}^{g}\right)  : \left( {2\mathrm{a}}\right)  - \left( {2\mathrm{f}}\right) ,\left( {1\mathrm{e}}\right)  - \left( {1\mathrm{f}}\right) ,\text{ all }2 \times  2\text{ minors of }X\text{ are zero }}\right\}  .
\]

(4)

We call (4) the minor-based reformulation, which is an exact reformulation of (1). Therefore, we have \( {z}_{\mathrm{{ACOPF}}} = {z}_{\text{ rank }} = {z}_{\text{ minor }} \) .

### 3.3 Discussion on relaxations

The rank (3) and the minor-based (4) reformulations lead to systematic ways to construct relaxations of the AC OPF problem (1). For example, the standard SDP relaxation for the OPF problem can be obtained by relaxing the rank constraint (2g), or equivalently, all the minor constraints in (4) as

\[
{z}_{\mathrm{{SDP}}} = \min \left\{  {\mathop{\sum }\limits_{{i \in  \mathcal{G}}}{C}_{i}\left( {p}_{i}^{g}\right)  : \left( {2\mathrm{a}}\right)  - \left( {2\mathrm{f}}\right) ,\left( {1\mathrm{e}}\right)  - \left( {1\mathrm{f}}\right) }\right\}  . \tag{5}
\]

By construction, \( {z}_{\mathrm{{SDP}}} \leq  {z}_{\mathrm{{ACOPF}}} \) . The standard SDP relaxation has been shown to be exact for the standard IEEE test cases up to 300 buses [35,38]. However, it is also shown by recent study that, for challenging test cases such as the instances from NESTA archive [13], the duality gap of the standard SDP relaxation (5) can be quite large [15]. Another challenge of (5) is the computational difficulty of solving large-scale SDP problems. Although sparsity exploitation methods help reduce the solution times significantly [42], for truly large-scale power systems, it is necessary to seek computationally less demanding methods.

Our approach is to avoid the SDP constraint (2f), which is computationally expensive to handle, and focus on providing efficient ways to incorporate convex relaxations of the minor constraints in the form of linear or second-order conic representable constraints. In this approach, some of the proposed constraints will be a convex relaxation of the \( 2 \times  2 \) minor constraints, discussed in Sects. 3.4 and 3.5; and some will be a weaker version of the semidefiniteness requirement on \( X \) , discussed in Sects. 3.4 and 3.6. The computational cost of the proposed approach can be significantly lower than the standard SDP relaxation. Moreover, the convex relaxation of the minor constraints may provide additional strengthen that is not captured by the standard SDP relaxation. In this way, the proposed approach may be both faster and stronger than the SDP relaxation, which is indeed verified by extensive experiments on the challenging NESTA instances.

### 3.4 Analysis of \( 2 \times  2 \) Minors

In this section, we analyze all the \( 2 \times  2 \) minors of the matrix \( X \) in detail and characterize them into three different types. Note that for notational purposes, we will define \( {c}_{ij} \mathrel{\text{ := }} \; \Re \left( {X}_{ij}\right) \) and \( {s}_{ij} \mathrel{\text{ := }}  - \Im \left( {X}_{ij}\right) \) for \( i, j \in  \mathcal{B} \) in the sequel.

(i) Type 1: Edge Minor. Let \( i \) and \( j \) be distinct elements of the set \( \mathcal{B} \) . Then, we have

\[
\left| \begin{array}{ll} {X}_{ii} & {X}_{ij} \\  {X}_{ji} & {X}_{jj} \end{array}\right|  = 0 \tag{6}
\]

which is equivalent to

\[
0 = {X}_{ii}{X}_{jj} - {X}_{ij}{X}_{ji} = {c}_{ii}{c}_{jj} - \left( {{c}_{ij} - \mathrm{i}{s}_{ij}}\right) \left( {{c}_{ij} + \mathrm{i}{s}_{ij}}\right)  = {c}_{ii}{c}_{jj} - \left( {{c}_{ij}^{2} + {s}_{ij}^{2}}\right) . \tag{7}
\]

Note that this relation defines the boundary of the rotated SOCP cone in \( {\mathbb{R}}^{4} \) .

(ii) Type 2: 3-Cycle Minor. Let \( i, j \) and \( k \) be distinct elements of the set \( \mathcal{B} \) , assuming \( \left| \mathcal{B}\right|  \geq  3 \) . Then, consider the following minor

\[
\left| \begin{array}{ll} {X}_{ii} & {X}_{ij} \\  {X}_{ki} & {X}_{kj} \end{array}\right|  = 0 \tag{8}
\]

which is equivalent to

\[
0 = {X}_{ii}{X}_{kj} - {X}_{ij}{X}_{ki} = {c}_{ii}\left( {{c}_{kj} - \mathrm{i}{s}_{kj}}\right)  - \left( {{c}_{ij} - \mathrm{i}{s}_{ij}}\right) \left( {{c}_{ki} - \mathrm{i}{s}_{ki}}\right) \tag{9}
\]

\[
= \left( {{c}_{ii}{c}_{kj} - {c}_{ij}{c}_{ki} + {s}_{ij}{s}_{ki}}\right)  - \mathrm{i}\left( {{c}_{ii}{s}_{kj} - {s}_{ij}{c}_{ki} - {c}_{ij}{s}_{ki}}\right) .
\]

Note that this relation defines two bilinear equations in \( {\mathbb{R}}^{7} \) .

(iii) Type 3: 4-Cycle Minor. Let \( i, j, k \) and \( l \) be distinct elements of the set \( \mathcal{B} \) , assuming \( \left| \mathcal{B}\right|  \geq  4 \) . Then, consider the following minor

\[
\left| \begin{array}{ll} {X}_{ij} & {X}_{ik} \\  {X}_{lj} & {X}_{lk} \end{array}\right|  = 0 \tag{10}
\]

which is equivalent to

\[
0 = {X}_{ij}{X}_{lk} - {X}_{ik}{X}_{lj} = \left( {{c}_{ij} - \mathrm{i}{s}_{ij}}\right) \left( {{c}_{lk} - \mathrm{i}{s}_{lk}}\right)  - \left( {{c}_{ik} - \mathrm{i}{s}_{ik}}\right) \left( {{c}_{lj} - \mathrm{i}{s}_{lj}}\right)
\]

\[
= \left( {{c}_{ij}{c}_{lk} - {s}_{ij}{s}_{lk} - {c}_{lj}{c}_{ik} + {s}_{lj}{s}_{ik}}\right)  - \mathrm{i}\left( {{s}_{ij}{c}_{lk} - {c}_{ij}{s}_{lk} - {s}_{lj}{c}_{ik} - {c}_{lj}{s}_{ik}}\right) .
\]

(11)

Note that this relation defines two bilinear equations in \( {\mathbb{R}}^{8} \) .

We analyze these minors and their relaxations in detail below. At this point, we would like to contrast our approach with the existing literature. In [11,12,16], only principal \( 2 \times  2 \) minors, corresponding to Type 1 minors in our language, are considered. Since the condition that a \( 2 \times  2 \) minor is equal to zero yields a nonconvex constraint, its convex relaxation is included in the SDP relaxation to improve the dual bound. In our work, by also taking into account the non-principal \( 2 \times  2 \) minors, corresponding to Type 2 and 3 minors in our language, we can potentially obtain stronger relaxations.

#### 3.4.1 Type 1: Edge minors

Type 1 minors are principal minors of the matrix \( X \) . The straightforward convex relaxation of (7) as \( {c}_{ii}{c}_{jj} - \left( {{c}_{ij}^{2} + {s}_{ij}^{2}}\right)  \geq  0 \) leads to an SOCP relaxation of the standard SDP relaxation of AC OPF and has been extensively used in the literature \( \left\lbrack  {{11},{12},{16},{27},{28}}\right\rbrack \) . Our goal is to go beyond the simple SOCP relaxation and to obtain the convex hull description of the set defined by a Type 1 minor in (6) over the hypercube \( {\mathcal{D}}_{ij} \mathrel{\text{ := }} \left\lbrack  {{\underline{c}}_{ii},{\bar{c}}_{ii}}\right\rbrack   \times  \left\lbrack  {{\underline{c}}_{jj},{\bar{c}}_{jj}}\right\rbrack   \times  \left\lbrack  {{\underline{c}}_{ij},{\bar{c}}_{ij}}\right\rbrack   \times  \left\lbrack  {{\underline{s}}_{ij},{\bar{s}}_{ij}}\right\rbrack \) , where \( \left( {i, j}\right) \) is an edge in the power network. Specifically, we define the following nonconvex set.

\[
{\mathcal{K}}_{ij}^{ = } \mathrel{\text{ := }} \left\{  {\left( {{c}_{ii},{c}_{jj},{c}_{ij},{s}_{ij}}\right)  \in  {\mathcal{D}}_{ij} : {c}_{ij}^{2} + {s}_{ij}^{2} = {c}_{ii}{c}_{jj}}\right\}  . \tag{12}
\]

Convex hull description of \( {\mathcal{K}}_{\mathbf{{ij}}}^{ = } \) . It follows from [52, Theorem 1] that

\[
\operatorname{conv}\left( {\mathcal{K}}_{ij}^{ = }\right)  = {\mathcal{K}}_{ij}^{ \leq  } \cap  \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ \geq  }\right) , \tag{13}
\]

where \( {\mathcal{K}}_{ij}^{ \leq  } \) and \( {\mathcal{K}}_{ij}^{ \geq  } \) are defined accordingly. First of all, \( {\mathcal{K}}_{ij}^{ \leq  } \) is a convex set (in fact, second-order cone representable as it is the rotated cone in \( {\mathbb{R}}^{4} \) ). Therefore, in order to construct \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ = }\right) \) , it suffices to find \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ \geq  }\right) \) , which is the intersection of a polytope and the complement of a convex set. Here, we use the following result:

Theorem 3.1 (Theorem 1 in [25]) Let \( P \subset  {\mathbb{R}}^{n} \) be a nonempty polytope and \( G \) be a proper subset of \( {\mathbb{R}}^{n} \) such that \( {\mathbb{R}}^{n} \smallsetminus  G \) is convex. Then, conv \( \left( {P \cap  G}\right) \) is a polytope.

The proof of Theorem 3.1 is constructive. Let \( {E}_{l}, l = 1,\ldots , L \) be all the one-dimensional faces of the polytope \( P \) , i.e. edges of \( P \) . Then, we have

\[
\operatorname{conv}\left( {P \cap  G}\right)  = \operatorname{conv}\left( {\mathop{\bigcup }\limits_{{l = 1}}^{L}\operatorname{conv}\left( {{E}_{l} \cap  G}\right) }\right) . \tag{14}
\]

Hence, \( \operatorname{conv}\left( {P \cap  G}\right) \) is precisely the convex hull of the extreme points of \( \operatorname{conv}\left( {{E}_{l} \cap  G}\right) \) , \( l = 1,\ldots , L \) .

We can apply Theorem 3.1 to our case, where \( P = {\mathcal{D}}_{ij} \) and \( G = \; \left\{  {\left( {{c}_{ii},{c}_{jj},{c}_{ij},{s}_{ij}}\right)  \in  {\mathbb{R}}^{4} : {c}_{ij}^{2} + {s}_{ij}^{2} \geq  {c}_{ii}{c}_{jj}}\right\} \) . The hypercube \( {\mathcal{D}}_{ij} \) has 32 one-dimensional faces. The extreme points of conv \( \left( {\mathcal{K}}_{ij}^{ \geq  }\right) \) can be easily obtained by fixing three of the variables to one of their bounds, and then finding the extreme points of the intersection of each edge with the cone constraint.

After we have computed the extreme points of one-dimensional faces, say \( {z}_{ij}^{k} \) , \( k = 1,\ldots , K \) , where \( {z}_{ij} \mathrel{\text{ := }} \left( {{c}_{ii},{c}_{jj},{c}_{ij},{s}_{ij}}\right) \) and \( K \leq  {32} \) , we can give the convex hull description of \( {\mathcal{K}}_{ij}^{ \geq  } \) as follows:

\[
\operatorname{conv}\left( {\mathcal{K}}_{ij}^{ \geq  }\right)  = \operatorname{conv}\left( {\left\{  {z}_{ij}^{k}\right\}  }_{k = 1}^{K}\right)  = \left\{  {{z}_{ij} : \exists \lambda ,{z}_{ij} = \mathop{\sum }\limits_{{k = 1}}^{K}{\lambda }_{k}{z}_{ij}^{k},\mathop{\sum }\limits_{{k = 1}}^{K}{\lambda }_{k} = 1,\lambda  \geq  0}\right\}  .
\]

(15)

The above discussion can be summarized as the following result:

Proposition 3.2 Let \( {\left\{  {z}_{ij}^{k}\right\}  }_{k = 1}^{K} \) be the set of extreme points of the set \( {\mathcal{K}}_{ij}^{ \geq  } \) . Then,

\[
\operatorname{conv}\left( {\mathcal{K}}_{ij}^{ = }\right)  = \left\{  {{z}_{ij} \in  {\mathcal{D}}_{ij} : \exists \lambda  : {c}_{ij}^{2} + {s}_{ij}^{2} \leq  {c}_{ii}{c}_{jj},{z}_{ij} = \mathop{\sum }\limits_{{k = 1}}^{K}{\lambda }_{k}{z}_{ij}^{k},\mathop{\sum }\limits_{{k = 1}}^{K}{\lambda }_{k} = 1,\lambda  \geq  0}\right\}  .
\]

(16)

An Outer Approximation to \( \operatorname{conv}\left( {\mathcal{K}}_{\mathbf{i}\mathbf{j}}^{ = }\right) \) . Note that Proposition 3.2 describes the convex hull of \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ = }\right) \) in an extended space of \( \left( {z,\lambda }\right) \) , and the dimension of the \( \lambda \) variables, \( K \) , can be as large as 32 (it can be strictly less than 32 since some edges of the box \( {\mathcal{D}}_{ij} \) may not intersect with the boundary of the rotated cone). Directly incorporating the full convex hull description (16) for each edge in the power network could lead to a very large formulation. Instead, we propose an outer approximation to \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ = }\right) \) in the space of the \( z \) variable using only four linear inequalities. Our extensive experiments show that this approximation is quite accurate and computationally efficient.

We again focus on \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ \geq  }\right) \) and rewrite the "reverse-cone" constraint as follows:

\[
f\left( {{c}_{ij},{s}_{ij}}\right)  \mathrel{\text{ := }} \sqrt{{c}_{ij}^{2} + {s}_{ij}^{2}} \geq  \sqrt{{c}_{ii}{c}_{jj}} =  : g\left( {{c}_{ii},{c}_{jj}}\right) . \tag{17}
\]

Note that \( f \) is a convex function and \( g \) is a concave function. If we overestimate the former and underestimate the latter by hyperplanes, the inequality still holds. The following propositions formalize this idea:

Proposition 3.3 The affine functions \( {g}_{m}\left( {{c}_{ii},{c}_{jj}}\right)  \mathrel{\text{ := }} {v}_{ij}^{m} + {\eta }_{ij}^{m}{c}_{ii} + {\delta }_{ij}^{m}{c}_{jj}, m = 1,2 \) , underestimate \( \sqrt{{c}_{ii}{c}_{jj}} \) over the box \( \left\lbrack  {{\underline{c}}_{ii},{\bar{c}}_{ii}}\right\rbrack   \times  \left\lbrack  {{\underline{c}}_{jj},{\bar{c}}_{jj}}\right\rbrack \) , where

\[
{\eta }_{ij}^{1} = \frac{\sqrt{{\underline{c}}_{jj}}}{\sqrt{{\underline{c}}_{ii}} + \sqrt{{\bar{c}}_{ii}}},{\delta }_{ij}^{1} = \frac{\sqrt{{\underline{c}}_{ii}}}{\sqrt{{\underline{c}}_{jj}} + \sqrt{{\bar{c}}_{jj}}},{v}_{ij}^{1} = \sqrt{{\underline{c}}_{ii}{\underline{c}}_{jj}} - {\eta }_{ij}^{1}{\underline{c}}_{ii} - {\delta }_{ij}^{1}{\underline{c}}_{jj}\text{ and }
\]

\[
{\eta }_{ij}^{2} = \frac{\sqrt{{\bar{c}}_{jj}}}{\sqrt{{\underline{c}}_{ii}} + \sqrt{{\bar{c}}_{ii}}},{\delta }_{ij}^{2} = \frac{\sqrt{{\bar{c}}_{ii}}}{\sqrt{{\underline{c}}_{jj}} + \sqrt{{\bar{c}}_{jj}}},{v}_{ij}^{2} = \sqrt{{\bar{c}}_{ii}{\bar{c}}_{jj}} - {\eta }_{ij}^{2}{\bar{c}}_{ii} - {\delta }_{ij}^{2}{\bar{c}}_{jj}.
\]

Proposition 3.4 Let \( \Omega  \mathrel{\text{ := }} \sqrt{{\bar{c}}_{ij}^{2} + {\bar{s}}_{ij}^{2}} + \sqrt{{\underline{c}}_{ij}^{2} + {\underline{s}}_{ij}^{2}} - \sqrt{{\bar{c}}_{ij}^{2} + {\underline{s}}_{ij}^{2}} - \sqrt{{\underline{c}}_{ij}^{2} + {\bar{s}}_{ij}^{2}},\omega  \mathrel{\text{ := }} \; \frac{\sqrt{{\bar{c}}_{ij}^{2} + {\underline{s}}_{ij}^{2}} - \sqrt{{\underline{c}}_{ij}^{2} + {\underline{s}}_{ij}^{2}}}{{\bar{c}}_{ij} - {\underline{c}}_{ij}} \) , and \( {\omega }^{\prime } \mathrel{\text{ := }} \frac{\sqrt{{\bar{c}}_{ij}^{2} + {\bar{s}}_{ij}^{2}} - \sqrt{{\underline{c}}_{ij}^{2} + {\bar{s}}_{ij}^{2}}}{{\bar{c}}_{ij} - {\underline{c}}_{ij}} \) . The affine functions \( {f}_{n}\left( {{c}_{ij},{s}_{ij}}\right)  \mathrel{\text{ := }} \; {v}_{ij}^{n} + {\eta }_{ij}^{n}{c}_{ij} + {\delta }_{ij}^{l}{s}_{ij}, n = 3,4 \) , overestimate \( \sqrt{{c}_{ij}^{2} + {s}_{ij}^{2}} \) over the box \( \left\lbrack  {{\underline{c}}_{ij},{\bar{c}}_{ij}}\right\rbrack   \times  \left\lbrack  {{\underline{s}}_{ij},{\bar{s}}_{ij}}\right\rbrack \) , where

\[
{\eta }_{ij}^{3} = \left\{  {\begin{array}{ll} \omega & \text{ if }\Omega  < 0 \\  {\omega }^{\prime } & \text{ otherwise } \end{array},{\delta }_{ij}^{3} = \frac{\sqrt{{\underline{c}}_{ij}^{2} + {\bar{s}}_{ij}^{2}} - \sqrt{{\underline{c}}_{ij}^{2} + {\underline{s}}_{ij}^{2}}}{{\bar{s}}_{ij} - {\underline{s}}_{ij}},{v}_{ij}^{3} = \sqrt{{\underline{c}}_{ij}^{2} + {\underline{s}}_{ij}^{2}} - {\eta }_{ij}^{3}{\underline{c}}_{ij} - {\delta }_{ij}^{3}{\underline{s}}_{ij}}\right. \text{ and }
\]

\[
{\eta }_{ij}^{4} = \left\{  {\begin{array}{ll} {\omega }^{\prime } & \text{ if }\Omega  < 0 \\  \omega & \text{ otherwise } \end{array},{\delta }_{ij}^{4} = \frac{\sqrt{{\bar{c}}_{ij}^{2} + {\bar{s}}_{ij}^{2}} - \sqrt{{\bar{c}}_{ij}^{2} + {\underline{s}}_{ij}^{2}}}{{\bar{s}}_{ij} - {\underline{s}}_{ij}},{v}_{ij}^{4} = \sqrt{{\bar{c}}_{ij}^{2} + {\bar{s}}_{ij}^{2}} - {\eta }_{ij}^{4}{\bar{c}}_{ij} - {\delta }_{ij}^{4}{\bar{s}}_{ij}.}\right.
\]

Proposition 3.5 Let \( {v}_{ij}^{m},{\eta }_{ij}^{m} \) and \( {\delta }_{ij}^{m}, m = 1,2 \) and \( {v}_{ij}^{n},{\eta }_{ij}^{n} \) and \( {\delta }_{ij}^{n}, n = 3,4 \) be calculated using Propositions 3.3 and 3.4. Then, the edge cuts (EC) defined as

\[
E{C}_{ij}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right)  : {v}_{ij}^{n} + {\eta }_{ij}^{n}{c}_{ij} + {\delta }_{ij}^{n}{s}_{ij} \geq  {v}_{ij}^{m} + {\eta }_{ij}^{m}{c}_{ii} + {\delta }_{ij}^{m}{c}_{jj}, m = 1,2\text{ and }n = 3,4
\]

(18)are valid for \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ = }\right) \) .

We note that the edge cuts (18) may not be facet defining for \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{ = }\right) \) due to the outer-approximation scheme we used.

A different analysis related to Type 1 minor condition is carried out in [12] by considering the following set:

\[
{\mathcal{K}}_{ij}^{\prime } = \left\{  {\left( {{c}_{ii},{c}_{jj},{c}_{ij},{s}_{ij}}\right)  : {c}_{ij}^{2} + {s}_{ij}^{2} = {c}_{ii}{c}_{jj},\left( {{c}_{ii},{c}_{jj}}\right)  \in  \left\lbrack  {{\underline{c}}_{ii},{\bar{c}}_{ii}}\right\rbrack   \times  \left\lbrack  {{\underline{c}}_{jj},{\bar{c}}_{jj}}\right\rbrack  ,}\right.
\]

\[
{c}_{ij}\tan {\underline{\theta }}_{ij} \leq  {s}_{ij} \leq  {c}_{ij}\tan {\overline{\theta }}_{ij}\}
\]

(19)

It turns out that \( \operatorname{conv}\left( {\mathcal{K}}_{ij}^{\prime }\right) \) is second-order cone representable with two non-trivial linear inequalities. In our experiments, we observe that the addition of these valid linear inequalities does not produce any extra gap closure in our approach at the root node level, and hence, they are not used in our relaxation scheme.

#### 3.4.2 Types 2 and 3: 3- and 4-cycle minors

The real and imaginary parts of Type 2 and Type 3 minors in (8) and (10) can be written generically as \( \mathop{\sum }\limits_{{i = 1}}^{N}{a}_{i}{x}_{i}{y}_{i} = 0 \) for some \( a \in  {\mathbb{R}}^{N} \) with \( {a}_{i} \neq  0 \) . Let \( \underline{x},\bar{x}, y,\bar{y} \) be \( N \) -vectors with the property that \( \underline{x} < \bar{x} \) and \( y < \bar{y} \) . We are interested in finding the convex hull of the following set:

\[
{\mathcal{S}}_{a} = \left\{  {\left( {x, y}\right)  \in  {\mathbb{R}}^{N} \times  {\mathbb{R}}^{N} : \mathop{\sum }\limits_{{i = 1}}^{N}{a}_{i}{x}_{i}{y}_{i} = 0,\underline{x} \leq  x \leq  \bar{x},\underline{y} \leq  y \leq  \bar{y}}\right\}  . \tag{20}
\]

We have the following theorem, whose proof is given in Appendix B:

Theorem 3.2 conv \( \left( {\mathcal{S}}_{a}\right) \) is second-order cone representable.

In the proof of Theorem 3.2, we construct the convex hull of \( \operatorname{conv}\left( {S}_{a}\right) \) in an extended space with the number of disjunctions exponential in \( N \) , where some of the disjunctions may contain second-order conic constraints. Including the exact description of \( \operatorname{conv}\left( {S}_{a}\right) \) as part of the relaxation might be quite costly. In the following, we propose tight outer approximation of \( \operatorname{conv}\left( {S}_{a}\right) \) .

An Outer Approximation to \( \operatorname{conv}\left( {S}_{a}\right) \) . We propose a linear outer approximation to \( \operatorname{conv}\left( {S}_{a}\right) \) using McCormick envelopes [40] as follows:

\[
{\mathcal{S}}_{a}^{M} = \left\{  {\left( {x, y}\right)  \in  {\mathbb{R}}^{N} \times  {\mathbb{R}}^{N} : \exists w \in  {\mathbb{R}}^{N} : \mathop{\sum }\limits_{{i = 1}}^{N}{a}_{i}{w}_{i} = 0,}\right.
\]

\[
\max \{ \underline{y}x + \underline{x}y - \underline{x}\underline{y},\bar{y}x + \bar{x}y - \bar{x}\bar{y}\}  \leq  w \leq  \min \{ \underline{y}x + \bar{x}y - \bar{x}\underline{y},\bar{y}x
\]

\[
\left. \left. {+\underline{x}y - \underline{x}\bar{y}}\right\}  \right\} \tag{21}
\]

Our extensive tests show that \( {\mathcal{S}}_{a}^{M} \) closely approximates \( \operatorname{conv}\left( {\mathcal{S}}_{a}\right) \) .

A Cycle Based Relaxation Although we have linear outer approximations of Type 2 and 3 minors, their total number is cubic and quartic in the number of buses. Therefore, including relaxations for every minor can be quite expensive. Instead, we focus on a set of cycles in the graph and include a subset of minors for each cycle. This corresponds to triangulating a given cycle into 3- and 4-cycles. This idea is similar to the one used in our previous paper [33] although the construction in that paper is entirely different. In order to be computationally efficient, we consider a limited number of cycles in our analysis, for example, a cycle basis which can be obtained efficiently by the procedure in [32].

We do not propose to include all such minors in our relaxation scheme either. Rather, we construct a cycle relaxation and use it as a basis to generate cutting planes. More precisely, let \( C \) be a given cycle in the power network and \( {X}^{C} \) denote the principal submatrix of \( X \) , which corresponds to the rows and columns of the nodes in the cycle

![bo_d7qr4c491nqc7386855g_12_360_197_815_622_0.jpg](images/bo_d7qr4c491nqc7386855g_12_360_197_815_622_0.jpg)

Fig. 1 Triangulation of a 7-cycle. Here, we consider three minors corresponding to the "subcycles" \( \{ 1,2,3,4\} ,\{ 1,4,5,6\} \) and \( \{ 1,6,7\} \) . Variables corresponding to each node and edge are also shown

\( C \) . Next, we choose a subset of Type 2 and 3 minors from \( {X}^{C} \) and define the following set

\[
{\mathcal{Q}}_{C} = \left\{  {\left( {c, s}\right)  : \exists \left( {\widetilde{c},\widetilde{s}}\right)  : {q}_{k}\left( {c, s,\widetilde{c},\widetilde{s}}\right)  = 0, k \in  {\mathcal{K}}_{C}}\right\}  , \tag{22}
\]

where \( {q}_{k} \) ’s are bilinear equations corresponding to minor constraints (9) and (11) index by \( {\mathcal{K}}_{C} \) . Here, we denote the variables associated with original edge \( \left( {i, j}\right) \) in the power network as \( {c}_{ij},{s}_{ij} \) , and denote \( {\widetilde{c}}_{ij},{\widetilde{s}}_{ij} \) for an artificial edge added to triangulate the cycle \( C \) . See Fig. 1 for an illustration on how a 7-cycle can be triangulated. We note that the triangulations are done arbitrarily in our implementation as it is not immediately clear how to decide which particular triangulation would work better than another one.

Finally, we write the McCormick relaxation for the nonconvex set \( {\mathcal{Q}}_{C} \) , parametrized by the variable bounds \( \underline{c},\bar{c},\underline{s},\bar{s} \) , for a given cycle \( C \) , compactly, as follows:

\[
{\mathcal{M}}_{C}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right)  = \left\{  {\left( {c, s}\right)  : \exists \left( {\widetilde{c},\widetilde{s}, w}\right)  : A\left\lbrack  \begin{array}{l} c \\  s \end{array}\right\rbrack   + \widetilde{A}\left\lbrack  \begin{matrix} \widetilde{c} \\  \widetilde{s} \end{matrix}\right\rbrack   + {Bw} \leq  c,{Ew} = 0}\right\}  . \tag{23}
\]

Here, \( w \) is a vector of new variables defined to linearize the bilinear terms in the minor constraints. Inequality constraints contain the McCormick envelopes of the bilinear terms and bounds on the variables, while equality constraints include the linearized minor equality constraints.

Discretization Our preliminary analysis has shown that \( {\mathcal{M}}_{C} \) does not approximate \( \operatorname{conv}\left( {\mathcal{Q}}_{C}\right) \) accurately in most cases. However, it is well-known that McCormick relaxation of a nonconvex set converges to the convex hull of the set as the variable ranges shrink. Motivated by this fact, we propose a discretization technique to improve the accuracy of the set \( {\mathcal{M}}_{C} \) . We note that this idea has been applied to other nonconvex problems in the literature (e.g. pooling problem [18,22,41]).

To begin with, let \( \left\lbrack  {{\underline{c}}_{d},{\bar{c}}_{d}}\right\rbrack   \times  \left\lbrack  {{\underline{s}}_{d},{\bar{s}}_{d}}\right\rbrack \) , for \( d \in  D \) , be a partition of the initial box \( \left\lbrack  {\underline{c},\bar{c}}\right\rbrack   \times  \left\lbrack  {\underline{s},\bar{s}}\right\rbrack \) . Then, the following relations trivially hold:

\[
{\mathcal{M}}_{C}^{D} \mathrel{\text{ := }} \operatorname{conv}\left( {\mathop{\bigcup }\limits_{{d \in  D}}{\mathcal{M}}_{C}\left( {{\underline{c}}_{d},{\bar{c}}_{d},{\underline{s}}_{d},{\bar{s}}_{d}}\right) }\right)  \subseteq  {\mathcal{M}}_{C}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right) \;\text{ and }\;\operatorname{conv}\left( {\mathcal{Q}}_{D}\right)  \subseteq  {\mathcal{M}}_{C}^{D}. \tag{24}
\]

Note that since \( \mathop{\bigcup }\limits_{{d \in  D}}{\mathcal{M}}_{C}\left( {{\underline{c}}_{d},{\bar{c}}_{d},{\underline{s}}_{d},{\bar{s}}_{d}}\right) \) is a finite union of polyhedral representable sets, \( {\mathcal{M}}_{C}^{D} \) is also polyhedral representable.

In our implementation, we use the following construction. First, we decide a set of variables and bisect their variable ranges to obtain the collection \( D \) . Then, we construct the set \( {\mathcal{M}}_{C}^{D} \) . Finally, we solve the separation problem presented in Sect. 3.7 to obtain cutting planes valid for \( {\mathcal{M}}_{C}^{D} \) .

After initial calibration, we decided to choose the collection \( D \) as follows. We first choose a reference node to start triangulation. Then, for each subcycle of a cycle, we pick the edges which are neither the first nor the last line in a subcycle and apply bisection to the corresponding \( {c}_{ij} \) and \( {s}_{ij} \) variables. For instance, in Fig. 1, variables \( {c}_{23},{s}_{23},{c}_{34},{s}_{34},{c}_{45},{s}_{45},{c}_{56},{s}_{56},{c}_{67},{s}_{67} \) are bisected.

### 3.5 An alternative to Type 2 and 3 minor conditions: arctangent constraints

In this section, we propose another equivalent characterization of the rank-one, or equivalently \( 2 \times  2 \) minors requirement explained above. Our alternative condition is based on the following relationship between the phase angles \( \theta \) and \( c, s \) variables, which correspond to the real and imaginary parts of the complex matrix variable \( X \) using the atan \( 2{\left( y, x\right) }^{1} \) function:

\[
{\theta }_{j} - {\theta }_{i} = \operatorname{atan}2\left( {{s}_{ij},{c}_{ij}}\right) \;i, j \in  \mathcal{B} \tag{25}
\]

#### 3.5.1 Equivalence

First, we claim that Type 1 minor constraint (6) together with arctangent constraint (25) implies Type 2 minor (8) equations.

Proposition 3.6

\[
\left\{  {\left( {c, s}\right)  : \left| \begin{array}{ll} {X}_{ii} & {X}_{ij} \\  {X}_{ki} & {X}_{kj} \end{array}\right|  = 0}\right\}   \supseteq  \left\{  {\left( {c, s}\right)  : \exists \theta  : \left| \begin{array}{ll} {X}_{ii} & {X}_{ij} \\  {X}_{ji} & {X}_{jj} \end{array}\right|  = \left| \begin{array}{ll} {X}_{kk} & {X}_{ki} \\  {X}_{ik} & {X}_{ii} \end{array}\right|  = \left| \begin{array}{ll} {X}_{kk} & {X}_{kj} \\  {X}_{jk} & {X}_{jj} \end{array}\right|  = 0,}\right.
\]

\[
{\theta }_{j} - {\theta }_{i} = \operatorname{atan}2\left( {{s}_{ij},{c}_{ij}}\right) ,{\theta }_{i} - {\theta }_{k} = \operatorname{atan}2\left( {{s}_{ki},{c}_{ki}}\right) ,{\theta }_{j} - {\theta }_{k} = \operatorname{atan}2\left( {{s}_{kj},{c}_{kj}}\right) \} .
\]

\[
{}^{1}\operatorname{atan}2\left( {y, x}\right)  = \left\{  {\begin{array}{ll} \arctan \frac{y}{x} & x > 0 \\  \arctan \frac{y}{x} + \pi & y \geq  0, x < 0 \\  \arctan \frac{y}{x} - \pi & y < 0, x < 0 \\   + \frac{\pi }{2} & y > 0, x = 0 \\   - \frac{\pi }{2} & y < 0, x = 0 \\  \text{ undefined } & y = 0, x = 0. \end{array}.}\right.
\]

Proof From (25), we have that \( {c}_{ij} = \sqrt{{c}_{ii}{c}_{jj}}\cos \left( {{\theta }_{j} - {\theta }_{i}}\right) \) and \( {s}_{ij} = \sqrt{{c}_{ii}{c}_{jj}}\sin \left( {{\theta }_{j} - }\right. \; \left. {\theta }_{i}\right) \) . Then,

\[
{c}_{ii}{c}_{kj} - {c}_{ij}{c}_{ki} + {s}_{ij}{s}_{ki} = {c}_{ii}\sqrt{{c}_{kk}{c}_{jj}}\cos \left( {{\theta }_{j} - {\theta }_{k}}\right)  - \sqrt{{c}_{ii}{c}_{jj}}\cos \left( {\theta }_{j}\right.
\]

\[
\left. {-{\theta }_{i}}\right) \sqrt{{c}_{kk}{c}_{ii}}\cos \left( {{\theta }_{i} - {\theta }_{k}}\right)
\]

\[
+ \sqrt{{c}_{ii}{c}_{jj}}\sin \left( {{\theta }_{j} - {\theta }_{i}}\right) \sqrt{{c}_{kk}{c}_{ii}}\sin \left( {{\theta }_{i} - {\theta }_{k}}\right)
\]

\[
= {c}_{ii}\sqrt{{c}_{jj}{c}_{kk}}\left\lbrack  {\cos \left( {{\theta }_{j} - {\theta }_{k}}\right)  - \cos \left( {{\theta }_{j} - {\theta }_{i}}\right) \cos \left( {{\theta }_{i} - {\theta }_{k}}\right) }\right.
\]

\[
\left. {+\sin \left( {{\theta }_{j} - {\theta }_{i}}\right) \sin \left( {{\theta }_{i} - {\theta }_{k}}\right) }\right\rbrack
\]

\[
= 0\text{ , }
\]

and

\[
{c}_{ii}{s}_{kj} - {s}_{ij}{c}_{ki} - {c}_{ij}{s}_{ki} = {c}_{ii}\sqrt{{c}_{kk}{c}_{jj}}\sin \left( {{\theta }_{j} - {\theta }_{k}}\right)  - \sqrt{{c}_{ii}{c}_{jj}}\sin \left( {\theta }_{j}\right.
\]

\[
\left. {-{\theta }_{i}}\right) \sqrt{{c}_{kk}{c}_{ii}}\cos \left( {{\theta }_{i} - {\theta }_{k}}\right)
\]

\[
- \sqrt{{c}_{ii}{c}_{jj}}\cos \left( {{\theta }_{j} - {\theta }_{i}}\right) \sqrt{{c}_{kk}{c}_{ii}}\sin \left( {{\theta }_{i} - {\theta }_{k}}\right)
\]

\[
= {c}_{ii}\sqrt{{c}_{jj}{c}_{kk}}\left\lbrack  {\sin \left( {{\theta }_{j} - {\theta }_{k}}\right)  - \sin \left( {{\theta }_{j} - {\theta }_{i}}\right) \cos \left( {{\theta }_{i} - {\theta }_{k}}\right) }\right.
\]

\[
\left. {-\cos \left( {{\theta }_{j} - {\theta }_{i}}\right) \sin \left( {{\theta }_{i} - {\theta }_{k}}\right) }\right\rbrack
\]

\[
= 0\text{ , }
\]

which imply Type 2 minor (8).

A similar proposition about Type 3 minors is also true, that is, Type 1 minor constraint (6) together with arctangent constraint (25) implies Type 3 minor (10) equations.

Proposition 3.7

\[
\left\{  {\left( {c, s}\right)  : \left| \begin{array}{ll} {X}_{ij} & {X}_{ik} \\  {X}_{lj} & {X}_{lk} \end{array}\right|  = 0}\right\}   \supseteq  \left\{  {\left( {c, s}\right)  : \exists \theta  : \left| \begin{array}{ll} {X}_{ii} & {X}_{ij} \\  {X}_{ji} & {X}_{jj} \end{array}\right|  = \left| \begin{array}{ll} {X}_{ii} & {X}_{ik} \\  {X}_{ki} & {X}_{kk} \end{array}\right| }\right.
\]

\[
= \left| \begin{array}{ll} {X}_{jj} & {X}_{jl} \\  {X}_{lj} & {X}_{ll} \end{array}\right|  = 0,\left| \begin{array}{ll} {X}_{kk} & {X}_{kl} \\  {X}_{lk} & {X}_{ll} \end{array}\right|  = 0,
\]

\[
{\theta }_{j} - {\theta }_{i} = \operatorname{atan}2\left( {{s}_{ij},{c}_{ij}}\right) ,{\theta }_{k} - {\theta }_{i} = \operatorname{atan}2\left( {{s}_{ik},{c}_{ik}}\right) ,{\theta }_{j} - {\theta }_{l} = \operatorname{atan}2\left( {{s}_{lj},{c}_{lj}}\right) ,{\theta }_{l} - {\theta }_{l}
\]

\[
\left. { = \operatorname{atan}2\left( {{s}_{lk},{c}_{lk}}\right) }\right\}  \text{ . }
\]

We omitted the proof of Proposition 3.7 due to its similarity to the proof of Proposition 3.6.

#### 3.5.2 Convexification

In Sect. 3.4.2, we analyzed Type 2 and 3 minors and proposed a method to obtain a linear outer-approximation. Now, we propose another linearization method using the arctangent restriction (25). To start with, let us define the following nonconvex set

\[
\mathcal{A}\mathcal{T} \mathrel{\text{ := }} \left\{  {\left( {c, s,\theta }\right)  \in  {\mathbb{R}}^{3} : \theta  = \arctan \left( \frac{s}{c}\right) ,\left( {c, s,\theta }\right)  \in  \left\lbrack  {\underline{c},\bar{c}}\right\rbrack   \times  \left\lbrack  {\underline{s},\bar{s}}\right\rbrack   \times  \left\lbrack  {\underline{\theta },\overline{\theta }}\right\rbrack  }\right\}  , \tag{26}
\]

where we denote \( \theta  = {\theta }_{j} - {\theta }_{i} \) and drop \( \left( {i, j}\right) \) indices for brevity. We also assume \( \underline{c} > 0 \) , which is implied by the fact that \( \left\lbrack  {\underline{\theta },\overline{\theta }}\right\rbrack   \subseteq  \left( {-\pi /2,\pi /2}\right) \) for the instances considered in this paper. Let us denote the four corners of the box in \( \left( {c, s,\theta }\right) \) space as follows:

(27)

\[
{\zeta }^{1} = \left( {\underline{c},\bar{s},\arctan \left( {\bar{s}/\underline{c}}\right) }\right) ,\;{\zeta }^{2} = \left( {\bar{c},\bar{s},\arctan \left( {\bar{s}/\bar{c}}\right) }\right) ,
\]

\[
{\zeta }^{3} = \left( {\bar{c},\underline{s},\arctan \left( {\underline{s}/\bar{c}}\right) }\right) ,\;{\zeta }^{4} = \left( {\underline{c},\underline{s},\arctan \left( {\underline{s}/\underline{c}}\right) }\right) .
\]

Two inequalities that approximate the upper envelope of \( \mathcal{A}\mathcal{T} \) are described below.

Proposition 3.8 Let \( \theta  = {\gamma }_{1} + {\alpha }_{1}c + {\beta }_{1}s \) and \( \theta  = {\gamma }_{2} + {\alpha }_{2}c + {\beta }_{2}s \) be the planes passing through points \( \left\{  {{\zeta }^{1},{\zeta }^{2},{\zeta }^{3}}\right\} \) , and \( \left\{  {{\zeta }^{1},{\zeta }^{3},{\zeta }^{4}}\right\} \) , respectively. Then, two valid inequalities for \( \mathcal{A}\mathcal{T} \) can be obtained as

\[
{\overline{\gamma }}_{m} + {\alpha }_{m}c + {\beta }_{m}s \geq  \arctan \left( \frac{s}{c}\right) \tag{28}
\]

for all \( \left( {c, s}\right)  \in  \left\lbrack  {\underline{c},\bar{c}}\right\rbrack   \times  \left\lbrack  {\underline{s},\bar{s}}\right\rbrack \) with \( {\overline{\gamma }}_{m} = {\gamma }_{m} + \Delta {\gamma }_{m} \) , where

\[
\Delta {\gamma }_{m} = \max \left\{  {\arctan \left( \frac{s}{c}\right)  - \left( {{\gamma }_{m} + {\alpha }_{m}c + {\beta }_{m}s}\right)  : \left( {c, s}\right)  \in  \left\lbrack  {\underline{c},\bar{c}}\right\rbrack  }\right.
\]

\[
\left. {\times \left\lbrack  {\underline{s},\bar{s}}\right\rbrack  , c\tan \underline{\theta } \leq  s \leq  c\tan \overline{\theta }}\right\}  , \tag{29}
\]

for \( m = 1,2 \) .

Note that by the construction of (29), it is evident that \( {\overline{\gamma }}_{m} + {\alpha }_{m}c + {\beta }_{m}s \) dominates the \( \arctan \left( {s/c}\right) \) over the box. The nonconvex optimization problem (29) can be solved by enumerating all possible Karush-Kuhn-Tucker (KKT) points. See Appendix A for details. These inequalities are improvements over the similar ones in [33] since the bounds on \( \theta \) variables are also taken into consideration in the calculation of the offset value \( \Delta {\gamma }_{m} \) .

Two inequalities that approximate the lower envelope of \( \mathcal{A}\mathcal{T} \) are described below.

Proposition 3.9 Let \( \theta  = {\gamma }_{3} + {\alpha }_{3}c + {\beta }_{3}s \) and \( \theta  = {\gamma }_{4} + {\alpha }_{4}c + {\beta }_{4}s \) be the planes passing through points \( \left\{  {{\zeta }^{1},{\zeta }^{2},{\zeta }^{4}}\right\} \) , and \( \left\{  {{\zeta }^{2},{\zeta }^{3},{\zeta }^{4}}\right\} \) , respectively. Then, two valid inequalities for \( \mathcal{A}\mathcal{T} \) are defined as

\[
{\overline{\gamma }}_{n} + {\alpha }_{n}c + {\beta }_{n}s \leq  \arctan \left( \frac{s}{c}\right) \tag{30}
\]

for all \( \left( {c, s}\right)  \in  \left\lbrack  {\underline{c},\bar{c}}\right\rbrack   \times  \left\lbrack  {\underline{s},\bar{s}}\right\rbrack \) with \( {\overline{\gamma }}_{n} = {\gamma }_{n} - \Delta {\gamma }_{n} \) , where

\[
\Delta {\gamma }_{n} = \max \left\{  {\left( {{\gamma }_{n} + {\alpha }_{n}c + {\beta }_{n}s}\right)  - \arctan \left( \frac{s}{c}\right)  : \left( {c, s}\right)  \in  \left\lbrack  {\underline{c},\bar{c}}\right\rbrack  }\right.
\]

\[
\left. {\times \left\lbrack  {\underline{s},\bar{s}}\right\rbrack  , c\tan \underline{\theta } \leq  s \leq  c\tan \overline{\theta }}\right\}  , \tag{31}
\]

\[
\text{ for }n = 3,4\text{ . }
\]

In summary, the four linear inequalities that approximate \( \operatorname{conv}\left( {\mathcal{{AT}}}_{ij}\right) \) are given as

\[
{\mathrm{{AT}}}_{ij}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right)  : {\overline{\gamma }}_{ij}^{m} + {\alpha }_{ij}^{m}{c}_{ij} + {\beta }_{ij}^{m}{s}_{ij} \leq  {\theta }_{j} - {\theta }_{i} \leq  {\overline{\gamma }}_{ij}^{n} + {\alpha }_{ij}^{n}{c}_{ij}
\]

\[
+ {\beta }_{ij}^{n}{s}_{ij}, m = 1,2\text{ and }n = 3,4 \tag{32}
\]

for some line \( \left( {i, j}\right) \) .

### 3.6 General principal submatrices

Up until this point, we have mainly discussed how to incorporate the minor constraints into our relaxation scheme. In this section, we propose an approach to include a relaxed version of the positive semidefiniteness constraint by considering general principal minors of the matrix variable \( X \) . Our approach is a relaxation of the positive semidefiniteness requirement since \( X \succcurlyeq  0 \) implies that all principal submatrices should be positive semidefinite while we only include a few hyperplanes which outer-approximate \( {X}^{s} \succcurlyeq  0 \) for some principal submatrix \( {X}^{s} \) . From a different view point, the approach in this section can be seen as a simultaneous convexification of several, appropriately chosen Type 2 and 3 minor conditions (9) and (11).

Let \( {\mathcal{B}}^{\prime } \) be a subset of buses. Let \( x \in  {\mathbb{R}}^{2\left| {\mathcal{B}}^{\prime }\right| } \) be a vector of bus voltages defined as \( x = {\left\lbrack  {e}^{T};{f}^{T}\right\rbrack  }^{T} \) such that \( {x}_{i} = {e}_{i} \) for \( i \in  {\mathcal{B}}^{\prime } \) and \( {x}_{{i}^{\prime }} = {f}_{i} \) for \( {i}^{\prime } = i + \left| {\mathcal{B}}^{\prime }\right| \) . Observe that the following linear relationship between \( c, s \) and \( W \) holds,

\[
{c}_{ij} = {e}_{i}{e}_{j} + {f}_{i}{f}_{j} = {W}_{ij} + {W}_{{i}^{\prime }{j}^{\prime }}\;i, j \in  {\mathcal{B}}^{\prime } \tag{33a}
\]

\[
{s}_{ij} = {e}_{i}{f}_{j} - {e}_{j}{f}_{i} = {W}_{i{j}^{\prime }} - {W}_{j{i}^{\prime }}\;i, j \in  {\mathcal{B}}^{\prime } \tag{33b}
\]

\[
{c}_{ii} = {e}_{i}^{2} + {f}_{i}^{2} = {W}_{ii} + {W}_{{i}^{\prime }{i}^{\prime }},\;i \in  {\mathcal{B}}^{\prime } \tag{33c}
\]

\[
W = x{x}^{T}. \tag{33d}
\]

Here, we used real matrices instead of complex matrices for convenience. It is proven in [55] that using real matrices is equivalent to complex matrices.

Clearly, the set defined by (33) is nonconvex. A straightforward SDP relaxation can be presented as follows:

\[
{\mathcal{S}}_{{\mathcal{B}}^{\prime }} \mathrel{\text{ := }} \left\{  {\left( {c, s}\right)  \in  {\mathbb{R}}^{2\left| {\mathcal{B}}^{\prime }\right| } : \exists W \in  {\mathbb{S}}_{ + }^{2\left| {\mathcal{B}}^{\prime }\right| },{c}_{ij} = {W}_{ij} + {W}_{{i}^{\prime }{j}^{\prime }}\;i, j \in  {\mathcal{B}}^{\prime }}\right\}
\]

\[
{s}_{ij} = {W}_{i{j}^{\prime }} - {W}_{j{i}^{\prime }}\;i, j \in  {\mathcal{B}}^{\prime } \tag{34}
\]

\[
\left. {{c}_{ii} = {W}_{ii} + {W}_{{i}^{\prime }{i}^{\prime }}\;i \in  {\mathcal{B}}^{\prime }}\right\}  \text{ . }
\]

Note that this relaxation is a further relaxation of the SDP relaxation since only one principal submatrix is considered here. Although the subset \( {\mathcal{B}}^{\prime } \) can be general, previous experience [33] shows that it makes sense to use a subset of buses that correspond to a cycle. In particular, we define the following set \( {\mathcal{S}}_{C} \) for a cycle \( C \)

\[
{\mathcal{S}}_{C} \mathrel{\text{ := }} \left\{  {\left( {c, s}\right)  \in  {\mathbb{R}}^{2\left| C\right| } : \exists W \in  {\mathbb{S}}_{ + }^{2\left| C\right| },{c}_{ij} = {W}_{ij} + {W}_{{i}^{\prime }{j}^{\prime }}\;\left( {i, j}\right)  \in  C}\right.
\]

\[
{s}_{ij} = {W}_{i{j}^{\prime }} - {W}_{j{i}^{\prime }}\;\left( {i, j}\right)  \in  C
\]

\[
\left. {{c}_{ii} = {W}_{ii} + {W}_{{i}^{\prime }{i}^{\prime }}\;i \in  \{ k : \left( {k, l}\right)  \in  C\} }\right\}  ,
\]

(35)

and then, use the following procedure in Sect. 3.7 to obtain cutting planes for this set.

We now compare our approach with two other methods in the literature that generate cuts based on SDP relaxations. In [4,50], the LP relaxations of general QCQPs are considered. Given a solution matrix \( X \) , its eigenvectors corresponding to negative eigenvalues are used to obtain cutting planes. We note that this approach relies on the availability of the full \( X \) matrix and its spectral decomposition. However, we do not use the full matrix \( X \) in our SOCP-based approach due to the sparsity of the power networks. Therefore, this approach is not directly applicable in the case of sparse matrices.

In [23], a more direct approach is preferred to generate cutting planes based on the SDP relaxation of the AC OPF problem. In particular, the nonnegativity of the determinant of \( 3 \times  3 \) principal submatrices of the solution matrix \( X \) is explicitly enforced as a polynomial constraint. Although this idea can be extended to larger submatrices, the degree of the resulting polynomial grows linearly in the size of the submatrix, hence, it may not be practical to utilize this approach for more general structures.

### 3.7 Separation problems for LP and SDP based cycle relaxations

In Sects. 3.4.2 and 3.6, we presented LP and SDP based approximations for the cycles in our problem. In this section, we propose to utilize these relaxations in a cutting plane framework.

Suppose that we are given a solution \( \left( {{c}^{ * },{s}^{ * }}\right) \) and we want to determine whether this point belongs to either LP or SDP relaxation given in (23) or (35). In order to cover both cases, let us focus on a generic setting where we have a conic representable set \( S = \left\{  {x : \exists u,{Ax} + {Bu}{ \succcurlyeq  }_{K}b}\right\} \) and a point \( {x}^{ * } \) that we want to separate. Here, we assume that the cone \( K \) is either the nonnegative orthant or the cone of positive semidefinite matrices with appropriate dimension. Suppose we want to determine if the given point \( {x}^{ * } \) is in \( S \) , or find a separating hyperplane \( {\alpha }^{T}x \geq  \beta \) such that \( {\alpha }^{T}{x}^{ * } < \beta \) otherwise. This problem can be formulated as

\[
\mathop{\max }\limits_{{\alpha ,\beta }}\left\{  {\beta  - {\alpha }^{T}{x}^{ * } : {\alpha }^{T}x \geq  \beta \forall x \in  S,\parallel \alpha {\parallel }_{\infty } \leq  1}\right\}  .
\]

Clearly, the optimal value of this problem without the norm constraint is unbounded if \( {x}^{ * } \notin  S \) . In order to find a cutting plane in the proposed form, we dualize the constraint and normalize the \( \alpha \) vector to be in the unit \( {\ell }_{\infty } \) ball. The resulting problem of separating a given point \( {x}^{ * } \) from a conic representable set \( S \) is given as follows:

\[
\operatorname{SEP}\left( {S,{x}^{ * }}\right)  : {Z}^{ * } \mathrel{\text{ := }} \mathop{\max }\limits_{{\alpha ,\beta ,\mu }}\left\{  {\beta  - {\alpha }^{T}{x}^{ * } : {b}^{T}\mu  \geq  \beta ,{A}^{T}\mu  = \alpha ,{B}^{T}\mu  = 0,\mu  \in  K, - e \leq  \alpha  \leq  e}\right\}  .
\]

(36)

Here, we have two cases: If \( {Z}^{ * } \leq  0 \) , then \( {x}^{ * } \in  S \) , otherwise, the optimal solution \( \left( {{\alpha }^{ * },{\beta }^{ * }}\right) \) from (36) gives a separating hyperplane of the form \( {\alpha }^{T}x \geq  \beta \) , which then can be used as a cutting plane.

### 3.8 Bound tightening

So far, one of the standing assumptions for the construction of McCormick relaxations and arctangent outer-approximation was the availability of lower and upper bounds on \( c \) and \( s \) variables. Clearly, tighter variable bounds will lead to better relaxations. In this section, we explain how good bounds can be obtained by first solving small size bounding SOCPs and then, improving these bounds further by incorporating some dual information.

#### 3.8.1 Optimization-based bound tightening

Assuming some angle bounds for a line \( \left( {i, j}\right)  \in  \mathcal{L} \) as

\[
{\underline{\theta }}_{ij} \leq  {\theta }_{i} - {\theta }_{j} \leq  {\overline{\theta }}_{ij} \tag{37}
\]

we can obtain a rough first estimate for the bounds on \( c \) and \( s \) as follows:

\[
{\underline{c}}_{ij} = {\underline{V}}_{i}{\underline{V}}_{j}\cos \left( {\underline{\theta }}_{ij}\right) ,\;{\bar{c}}_{ij} = {\bar{V}}_{i}{\bar{V}}_{j}, \tag{38a}
\]

\[
{\underline{s}}_{ij} = {\bar{V}}_{i}{\bar{V}}_{j}\sin \left( {\underline{\theta }}_{ij}\right) ,\;{\bar{s}}_{ij} = {\bar{V}}_{i}{\bar{V}}_{j}\sin \left( {\overline{\theta }}_{ij}\right) . \tag{38b}
\]

We claim that these bounds can be further tightened by solving SOCP bounding problems. Let us consider a line \( \left( {k, l}\right)  \in  \mathcal{L} \) and fix a "closeness" parameter \( r \) . We first define the following sets: \( {\mathcal{B}}_{kl}\left( r\right) \) , the set of buses which can be reached from either \( k \) or \( l \) in at most \( r \) steps, and \( {\mathcal{L}}_{kl}\left( r\right) \) , the set of lines incident to at least one bus in \( {\mathcal{B}}_{kl}\left( r\right) \) . Consider the following second-order cone representable set,

\[
{p}_{i}^{g} - {p}_{i}^{d} = {G}_{ii}{c}_{ii} + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {{G}_{ij}{c}_{ij} - {B}_{ij}{s}_{ij}}\right\rbrack
\]

(39a)

\[
{q}_{i}^{g} - {q}_{i}^{d} =  - {B}_{ii}{c}_{ii} + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {-{B}_{ij}{c}_{ij} - {G}_{ij}{s}_{ij}}\right\rbrack
\]

(39b)

\[
{\underline{V}}_{i}^{2} \leq  {c}_{ii} \leq  {\bar{V}}_{i}^{2}
\]

\[
i \in  {\mathcal{B}}_{kl}\left( {r + 1}\right) \text{ , }
\]

(39c)

\[
{p}_{i}^{\min } \leq  {p}_{i}^{g} \leq  {p}_{i}^{\max }
\]

\[
i \in  {\mathcal{B}}_{kl}\left( r\right) ,
\]

(39d)

\[
{q}_{i}^{\min } \leq  {q}_{i}^{g} \leq  {q}_{i}^{\max }
\]

\[
i \in  {\mathcal{B}}_{kl}\left( r\right) ,
\]

(39e)

\[
{c}_{ij} = {c}_{ji},\;{s}_{ij} =  - {s}_{ji}
\]

\( \left( {i, j}\right)  \in  {\mathcal{L}}_{kl}\left( r\right) \) ,

(39f)

\[
{\left\lbrack  -{G}_{ij}{c}_{ii} + {G}_{ij}{c}_{ij} - {B}_{ij}{s}_{ij}\right\rbrack  }^{2} + {\left\lbrack  {B}_{ij}{c}_{ii} - {B}_{ij}{c}_{ij} - {G}_{ij}{s}_{ij}\right\rbrack  }^{2} \leq  {\left( {S}_{ij}^{\max }\right) }^{2}\;(i, j
\]

\( \left( {i, j}\right)  \in  {\mathcal{L}}_{kl}\left( r\right) \) ,

(39g)

\[
{c}_{ij}^{2} + {s}_{ij}^{2} \leq  {c}_{ii}{c}_{jj}\;\left( {i, j}\right)  \in  {\mathcal{L}}_{kl}\left( r\right) ,
\]

(39h)

\[
{\mathrm{{EC}}}_{ij}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right)
\]

(39i)

\[
{\operatorname{AT}}_{ij}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right)
\]

(39j)

\[
{\underline{\theta }}_{ij} \leq  {\theta }_{i} - {\theta }_{j} \leq  {\overline{\theta }}_{ij}\;\left( {i, j}\right)  \in  {\mathcal{L}}_{kl}\left( r\right) ,
\]

(39k)

\[
{\underline{c}}_{ij} \leq  {c}_{ij} \leq  {\bar{c}}_{ij},\;{\underline{s}}_{ij} \leq  {s}_{ij} \leq  {\bar{s}}_{ij}
\]

(391)

\( \left( {i, j}\right)  \in  {\mathcal{L}}_{kl}\left( r\right) \) ,

where EC and AT are defined as in (18) and (32), respectively. This set is an improved version of the one proposed in [33], which does not contain edge cut inequalities (39i) for Type 1 minors or arctangent envelopes (39j) .

Let us now define the following problems:

\[
{\underline{P}}_{kl}^{c}\left( {\underline{c},\bar{c},\underline{s},\bar{s}, r}\right)  : {\underline{c}}_{kl}^{ * } = \min \left\{  {{c}_{kl} : \left( {39}\right) }\right\}  ,
\]

(40)

\[
{\bar{P}}_{kl}^{c}\left( {\underline{c},\bar{c},\underline{s},\bar{s}, r}\right)  : {\bar{c}}_{kl}^{ * } = \max \left\{  {{c}_{kl} : \left( {39}\right) }\right\}  ,
\]

\[
{\underline{P}}_{kl}^{s}\left( {\underline{c},\bar{c},\underline{s},\bar{s}, r}\right)  : {\underline{s}}_{kl}^{ * } = \min \left\{  {{s}_{kl} : \left( {39}\right) }\right\}  ,
\]

\[
{\bar{P}}_{kl}^{s}\left( {\underline{c},\bar{c},\underline{s},\bar{s}, r}\right)  : {\bar{s}}_{kl}^{ * } = \max \left\{  {{s}_{kl} : \left( {39}\right) }\right\}  .
\]

For improved numerical stability, we update a variable bound only if it is improved by at least \( {10}^{-3} \) . As an implementation note, since these problems are independent of each other for different edges, they can be solved in parallel. According to our experiments, this synchronous parallelization saves a significant amount of computational time.

For artificial edges, it is not possible to use the above procedure as they do not appear in the flow balance constraints. However, we can utilize the bounds already computed for the original edges to obtain some bounds for the variables defined for the artificial edges by adopting the procedure proposed in [33].

#### 3.8.2 Dual-based bound tightening

Let us suppose that the problems (40) have been solved and we have updated the variable bounds on \( c \) and \( s \) variables to \( {\underline{c}}^{ * },{\bar{c}}^{ * },{\underline{s}}^{ * } \) and \( {\bar{s}}^{ * } \) . Note that while solving these problems, the existing variable bounds are used, that is, the bounds are not updated. A simple way to incorporate the change in one problem to another is to use the dual variables. Related methods have been used by LP based global solvers [54]. Let us now formally explain how this can be accomplished.

Consider the problem \( {\underline{P}}_{kl}^{c} \) . Let \( {\underline{\pi }}_{kl}^{c}\left( {\underline{c}}_{ij}\right) ,{\underline{\pi }}_{kl}^{c}\left( {\bar{c}}_{ij}\right) ,{\underline{\pi }}_{kl}^{c}\left( {\underline{s}}_{ij}\right) \) and \( {\underline{\pi }}_{kl}^{c}\left( {\bar{s}}_{ij}\right) \) be the optimal dual variables corresponding to the constraints \( {c}_{ij} \geq  {\underline{c}}_{ij},{c}_{ij} \leq  {\bar{c}}_{ij},{s}_{ij} \geq  {\underline{s}}_{ij} \) and \( {s}_{ij} \leq  {\bar{s}}_{ij} \) , respectively. First, we calculate the contribution of the constraints other than the bounds on the dual objective as

\[
{\Pi }_{kl}^{c} = {\underline{c}}_{kl}^{ * } - \mathop{\sum }\limits_{{\left( {i, j}\right)  \in  {\mathcal{L}}_{kl}\left( r\right) }}\left( {{\underline{c}}_{ij}{\underline{\pi }}_{kl}^{c}\left( {\underline{c}}_{ij}\right)  + {\bar{c}}_{ij}{\overline{\pi }}_{kl}^{c}\left( {\bar{c}}_{ij}\right)  + {\underline{s}}_{ij}{\underline{\pi }}_{kl}^{c}\left( {\underline{s}}_{ij}\right)  + {\bar{s}}_{ij}{\underline{\pi }}_{kl}^{c}\left( {\bar{s}}_{ij}\right) }\right) .
\]

(41)

Now, since the bounds on \( {c}_{ij} \) and \( {s}_{ij} \) variables are improved via their own bounding problems \( {\underline{P}}_{ij}^{c},{\bar{P}}_{ij}^{c},{\underline{P}}_{ij}^{s} \) and \( {\bar{P}}_{ij}^{s} \) , the lower bound on \( {c}_{kl} \) can be updated as follows:

\[
{\underline{c}}_{kl}^{ * } = \max \left\{  {{\underline{c}}_{kl}^{ * },{\Pi }_{kl}^{c} + \mathop{\sum }\limits_{{\left( {i, j}\right)  \in   \in  {\mathcal{L}}_{kl}\left( r\right) }}\left( {{\underline{c}}_{ij}^{ * }{\underline{\pi }}_{kl}^{c}\left( {\underline{c}}_{ij}\right)  + {\bar{c}}_{ij}^{ * }{\underline{\pi }}_{kl}^{c}\left( {\bar{c}}_{ij}\right)  + {\underline{s}}_{ij}^{ * }{\underline{\pi }}_{kl}^{c}\left( {\underline{s}}_{ij}\right) }\right) }\right.
\]

\[
\left. \left. {+{\bar{s}}_{ij}^{ * }{\underline{\pi }}_{kl}^{c}\left( {\bar{s}}_{ij}\right) }\right) \right\}  \text{ . } \tag{42}
\]

Similarly, using the dual variables from \( {\bar{P}}_{kl}^{c},{\underline{P}}_{kl}^{s} \) and \( {\bar{P}}_{kl}^{s} \) , we may try to tighten \( {\bar{c}}_{kl}^{ * } \) , \( {\underline{s}}_{kl}^{ * } \) and \( {\bar{s}}_{kl}^{ * } \) further.

## 4 SOCP based spatial branch-and-cut method

In Sect. 3, we proposed several convexification techniques for the minor (or equivalently, rank) constrained OPF problem including convex and concave envelopes and cutting planes. In this section, we will show how they can be used in a relaxation scheme. In Sect. 4.1, we develop an algorithm which can be used stand-alone as a cutting plane approach to find dual bounds for the OPF problem. It can also be treated as the root node relaxation of the SOCP based spatial branch-and-cut algorithm proposed in Sect. 4.2. Finally, Sect. 4.3 presents the implementation details of the spatial branch-and-cut algorithm.

### 4.1 Root node relaxation

The computational experiments will be based on an SOCP relaxation of the OPF problem. Let \( \operatorname{SOCP}\left( {\underline{c},\bar{c},\underline{s},\bar{s},\mathcal{H}}\right) \) denote this relaxation constructed by using the variable bounds \( \underline{c},\bar{c},\underline{s} \) and \( \bar{s} \) , and a set of cutting planes of the form \( {\alpha }_{h}^{T}\left\lbrack  \begin{array}{l} c \\  s \end{array}\right\rbrack   \geq  {\beta }_{h} \) from an index set \( h \in  \mathcal{H} \) obtained by solving separation problems. The full model is defined as follows: vspace*-12pt

\[
\operatorname{SOCP}\left( {\underline{c},\bar{c},\underline{s},\bar{s},\mathcal{H}}\right)  :
\]

\[
\min \mathop{\sum }\limits_{{i \in  \mathcal{G}}}{C}_{i}\left( {p}_{i}^{g}\right) \tag{43a}
\]

\[
\text{ s.t. }{p}_{i}^{g} - {p}_{i}^{d} = {G}_{ii}{c}_{ii} + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {{G}_{ij}{c}_{ij} - {B}_{ij}{s}_{ij}}\right\rbrack
\]

(43b)

\( i \in  \mathcal{B} \) ,

\[
{q}_{i}^{g} - {q}_{i}^{d} =  - {B}_{ii}{c}_{ii} + \mathop{\sum }\limits_{{j \in  \delta \left( i\right) }}\left\lbrack  {-{B}_{ij}{c}_{ij} - {G}_{ij}{s}_{ij}}\right\rbrack
\]

(43c)

\( i \in  \mathcal{B} \) ,

\[
{\underline{V}}_{i}^{2} \leq  {c}_{ii} \leq  {\bar{V}}_{i}^{2}
\]

(43d)

\( i \in  \mathcal{B} \) ,

\( {c}_{ij} = {c}_{ji},\;{s}_{ij} =  - {s}_{ji} \; \left( {i, j}\right)  \in  \mathcal{L} \)(43e)

\( {\left\lbrack  -{G}_{ij}{c}_{ii} + {G}_{ij}{c}_{ij} - {B}_{ij}{s}_{ij}\right\rbrack  }^{2} + {\left\lbrack  {B}_{ij}{c}_{ii} - {B}_{ij}{c}_{ij} - {G}_{ij}{s}_{ij}\right\rbrack  }^{2} \leq  {\left( {S}_{ij}^{\max }\right) }^{2} \; \left( {i, j}\right)  \in  \mathcal{L} \)

(43f)

\( {c}_{ij}^{2} + {s}_{ij}^{2} \leq  {c}_{ii}{c}_{jj} \; \left( {i, j}\right)  \in  \mathcal{L} \) ,

(43g)

\( {\mathrm{{EC}}}_{ij}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right) \; \left( {i, j}\right)  \in  \mathcal{L} \) ,

(43h)

\( {\operatorname{AT}}_{ij}\left( {\underline{c},\bar{c},\underline{s},\bar{s}}\right) \; \left( {i, j}\right)  \in  \mathcal{L} \) ,(43i)

\[
{\underline{\theta }}_{ij} \leq  {\theta }_{i} - {\theta }_{j} \leq  {\overline{\theta }}_{ij}
\]

(43j)

\( \left( {i, j}\right)  \in  \mathcal{L} \) ,

\[
{\underline{c}}_{ij} \leq  {c}_{ij} \leq  {\bar{c}}_{ij},{\underline{s}}_{ij} \leq  {s}_{ij} \leq  {\bar{s}}_{ij}
\]

(43k)

\( \left( {i, j}\right)  \in  \mathcal{L} \) ,

\[
{\alpha }_{h}^{T}\left\lbrack  \begin{array}{l} c \\  s \end{array}\right\rbrack   \geq  {\beta }_{h}
\]

\( h \in  \mathcal{H} \) ,

\[
\text{ (1e) } - \left( {1\mathrm{f}}\right) \text{ . } \tag{431}
\]

Our approach heavily depends on tightening the variable bounds and enriching the set of cutting planes so that SOCP relaxation gets tightened. The main steps of this root node relaxation algorithm is summarized in Algorithm 1.

For small \( \left( {\left| \mathcal{B}\right|  \leq  {B}_{\max }}\right) \) and challenging instances, we generate new cycles for \( {T}_{C} \) many rounds using every pair of distinct cycles in the current set \( \mathcal{C} \) which share at least one common line.

### 4.2 Spatial branch-and-cut algorithm

Algorithm 1 is quite successful in proving strong dual bounds for many instances from the NESTA archive as the numerical experiments in Sect. 5.2.1 show. Nevertheless, the optimality gap may be more than an acceptable threshold for some of the more challenging instances, for which we propose an SOCP based spatial branch-and-cut algorithm. The main steps can be seen in Algorithm 2.

Algorithm 1 Root node relaxation.

---

\( {LB} =  - \infty ,{UB} = \infty ,\mathcal{C} = \varnothing ,\mathcal{H} = \varnothing , t = 0 \)

Use a local solver (e.g. MATPOWER) to find a feasible solution and update \( {UB} \) .

Obtain a cycle basis \( {C}_{b} \) and set \( \mathcal{C} = {C}_{b} \) .

Solve bound tightening problems \( {\underline{P}}_{kl}^{c},{\bar{P}}_{kl}^{c},{\underline{P}}_{kl}^{s} \) and \( {\bar{P}}_{kl}^{s} \) for all \( \left( {k, l}\right)  \in  \mathcal{L} \) with \( {r}_{1} \) and apply dual

improvement.

while \( t < T \) and \( {LB} < \left( {1 - \epsilon }\right) {UB} \) do

	if \( t < {T}_{C} \) and \( \left| \mathcal{B}\right|  \leq  {B}_{\max } \) then

		Enlarge \( \mathcal{C} \) by adding more cycles.

	end if

	Solve bound tightening problems \( {\underline{P}}_{kl}^{c},{\bar{P}}_{kl}^{c},{\underline{P}}_{kl}^{s} \) and \( {\bar{P}}_{kl}^{s} \) for all \( \left( {k, l}\right)  \in  \mathcal{L} \) with \( {r}_{2} \) and apply dual

	improvement.

	Solve \( \operatorname{SOCP}\left( {\underline{c},\bar{c},\underline{s},\bar{s},\mathcal{H}}\right) \) to obtain a solution \( \left( {{c}^{ * },{s}^{ * }}\right) \) and update \( {LB} \) .

	Solve \( \operatorname{SEP}\left( {{\mathcal{S}}_{C},{c}^{ * },{s}^{ * }}\right) \) and/or \( \operatorname{SEP}\left( {{\mathcal{M}}_{C}^{D},{c}^{ * },{s}^{ * }}\right) \) to obtain a set of cutting planes \( {H}_{t} \) for all \( C \in  \mathcal{C} \) .

	Update \( \mathcal{H} = \mathcal{H} \cup  {H}_{t} \) .

	Set \( t = t + 1 \) .

end while

---

Our approach is built on the following principles:

(i) Branching: In our approach, we decide a transmission line \( \left( {i, j}\right) \) and branch on either \( {c}_{ij} \) and \( {s}_{ij} \) . This branching rule allows us to update convex approximations to both \( {\mathrm{{EC}}}_{ij} \) and \( {\mathrm{{AT}}}_{ij} \) . We pick the line to be branched on node \( L \) of the branch-and-bound tree as follows:

\[
{\operatorname{line}}_{L} = \mathop{\max }\limits_{{\left( {i, j}\right)  \in  \mathcal{L}}}\left| {{\theta }_{j} - {\theta }_{i} - \arctan \left( \frac{{s}_{ij}}{{c}_{ij}}\right) }\right| . \tag{44}
\]

Then, among \( {c}_{ij} \) and \( {s}_{ij} \) , we choose the variable whose smallest distance to the boundary is the largest. In particular, if \( \min \left\{  {{c}_{ij} - {\underline{c}}_{ij},{\bar{c}}_{ij} - {c}_{ij}}\right\}   \geq  \min \left\{  {{s}_{ij} - }\right. \; \left. {{\underline{s}}_{ij},{\bar{s}}_{ij} - {s}_{ij}}\right\} \) , then \( {c}_{ij} \) is chosen; otherwise, \( {s}_{ij} \) is chosen. Finally, we use bisection-branching to partition the space [53].

(ii) Local bound tightening: Since branching on a variable \( {c}_{ij} \) or \( {s}_{ij} \) reduces the variable range, other variables which correspond to the nearby lines to the branched line can be improved as well. Therefore, we solve the bound tightening problems for such lines in our algorithm.

(iii) Node selection: Since our aim is to reduce the duality gap on the problem, we choose the node with the smallest node relaxation value and carry out the branching.

(iv) Cutting plane generation: We keep on generating cutting planes to separate relaxation solutions. To be computationally efficient, we only solve the separating problems for the cycles at hand which contains the branched line.

### 4.3 Implementation

In Algorithm 2, SOCP relaxation of each node can be constructed from scratch given the following four pieces of information:

(i) variable bounds,

Algorithm 2 Spatial branch-and-cut.

---

Let \( {LB},{UB},\mathcal{C} \) and \( \mathcal{H} \) be computed from Algorithm 1.

Set list \( = \{ \) root \( \} \) .

while \( \left| {list}\right|  > 0 \) do

	\( {LB} = \mathop{\min }\limits_{{l \in  \text{ list }}}L{B}_{l} \) and \( L = {\operatorname{argmin}}_{l \in  \text{ list }}L{B}_{l} \) .

	list \( = \operatorname{list} \smallsetminus  \{ L\} \) .

	if \( {LB} \geq  \left( {1 - \epsilon }\right) {UB} \) then

		STOP.

	end if

	Solve bound tightening problems \( {\underline{P}}_{kl}^{c},{\bar{P}}_{kl}^{c},{\underline{P}}_{kl}^{s} \) and \( {\bar{P}}_{kl}^{s} \) for all \( \left( {k, l}\right) \) near \( {\text{ line }}_{\text{ parent }\left( L\right) } \) with \( {r}_{2} \) and

	apply dual improvement.

	Solve \( \operatorname{SEP}\left( {{\mathcal{S}}_{C},{c}^{ * },{s}^{ * }}\right) \) and/or \( \operatorname{SEP}\left( {{\mathcal{M}}_{C}^{D},{c}^{ * },{s}^{ * }}\right) \) to obtain a set of cutting planes \( {H}_{t} \) for all \( C \in  \mathcal{C} \)

	such that \( {\text{ line }}_{\text{ parent }\left( L\right) } \in  C \) .

	Update \( {\mathcal{H}}_{L} = {\mathcal{H}}_{L} \cup  {H}_{t} \) .

	Solve \( \operatorname{SOCP}\left( {\underline{c},\bar{c},\underline{s},\bar{s},\mathcal{H}}\right) \) to obtain a solution \( \left( {{c}^{ * },{s}^{ * }}\right) \) and update \( {LB} \) .

	Decide on a transmission line \( {lin}{e}_{L} \) to branch on.

	Obtain two children \( {L}_{1} \) and \( {L}_{2} \) by updating variable bounds, EC and AT.

	list \( = \operatorname{list} \cup  \left\{  {{L}_{1},{L}_{2}}\right\} \) .

end while

---

(ii) its parent's relaxation solution,

(iii) transmission line branched on, and

(iv) the valid inequalities of its parent.

Therefore, a direct implementation can be obtained by explicit tree handling as long as the parent inherits this set of information.

This implementation is a reasonable attempt since, unlike LPs, there is no efficient warm-start availability for SOCPs. There are also some disadvantages: For instance, the proposed implementation requires the construction of each problem from scratch and explicit tree handling. Although the data needed to be stored at each node is limited, there may be some issues for large problems.

In this implementation, the overhead is the solution of SOCPs at each node of the branch-and-bound tree. We prefer to use MOSEK in this implementation since it is an efficient conic interior point solver.

Finally, bound tightening and separation problems are parallelized to reduce the total computational time.

## 5 Computational experiments

In this section, we present the results of our extensive computational experiments from NESTA 0.3.0 archive [13] with Typical, Congested and Small Angle Operating Conditions. We are particularly interested in this set of instances due to their difficulty level, as explained below. Our main code is written in the C# language with Visual Studio 2010 as the compiler. For comparison purposes, we use OPF Solver [36] to solve the SDP relaxation of the OPF problem. This MATLAB package exploits sparsity of the power networks to efficiently solve large-scale SDP problems [37,39]. We modified the code slightly to incorporate phase angle difference constraints. For all experiments, we used a 64-bit computer with Intel Core i5 CPU 2.50GHz processor and 16 GB

RAM. Time is measured in seconds, unless otherwise stated. Conic interior point solver MOSEK 8 [46] is used to solve LPs, SOCPs and SDPs in our main algorithms. OPF Solver is run with MOSEK and SDPT3.

### 5.1 Methods

We run our algorithms with different settings as to cutting plane generation procedures:

- McCormick Separation (SEP(M)): We only separate the point from \( {\mathcal{M}}_{C}^{D} \) defined in (24).

- SDP Separation (SEP(S)): We only separate the point from \( {\mathcal{S}}_{C} \) defined in (35).

- SDP + McCormick Separation (SEP(M, S)): We separate the point from \( {\mathcal{M}}_{C}^{D} \) and \( {\mathcal{S}}_{C} \) .

We use a fixed cycle basis to generate cutting planes for most instances. For small ( \( \left| \mathcal{B}\right|  \leq  {B}_{\max } = {118} \) ) and difficult instances, we enlarge the set of cycles to obtain more cuts. After initial calibration, we decide to set the number of bound tightening rounds \( T \) to 5, the number of cycle addition rounds \( {T}_{C} \) to 1, the initial radius \( {r}_{1} \) to 2, the later radius \( {r}_{2} \) to 4, and the optimality tolerance \( \epsilon \) to \( {10}^{-3} \) . We also employ coefficient rounding for SDP cuts to improve numerical stability.

The OPF Solver code is modified to incorporate the phase angle bounds in NESTA instances by adding the following constraints:

\[
\Im \left( {X}_{ij}\right)  - \tan {\overline{\theta }}_{ij}\Re \left( {X}_{ij}\right)  \leq  0\;\text{ and }\;\Im \left( {X}_{ij}\right)  - \tan {\underline{\theta }}_{ij}\Re \left( {X}_{ij}\right)  \geq  0. \tag{45}
\]

We run the OPF Solver with two solvers:

- MOSEK

- SDPT3.

We also compare the three approaches proposed in this paper to our previous paper [33], which utilizes strong SOCP relaxations. For Typical and Congested Operating Conditions, we use a simplified version of SEP(S) and for Small Angle Operating Condition, we again use a simpler version of SEP(M), which proved to be the best setting in that paper.

### 5.2 Comparison to the SOCP and SDP relaxation

We compared the relaxation values obtained from our approach to the plain SOCP, strong SOCP, and SDP relaxations in terms of the optimality gap, which is calculated as follows: \( \% \) gap \( = {100} \times  \frac{{z}^{\mathrm{{UB}}} - {z}^{\mathrm{{LB}}}}{{z}^{\mathrm{{UB}}}} \) . Here, \( {z}^{\mathrm{{LB}}} \) is the optimal objective cost of a relaxation and \( {z}^{\mathrm{{UB}}} \) is the objective cost of a feasible solution obtained by MATPOWER [60].

#### 5.2.1 Root node relaxation

In this section, we present the computational results for Typical, Congested, and Small Angle Operating Condition instances in Tables 1, 2 and 3, respectively. Also, we provide a scatter plot Fig. 2, which visualizes the average percentage optimality gap and computational times.

Table 1 Root node relaxation results for Typical Operating Condition instances

<table><tr><td rowspan="2">Case</td><td colspan="2">SOCP</td><td colspan="2">SDP</td><td colspan="2">Best of [33]</td><td colspan="2">SEP(M)</td><td colspan="2">SEP(S)</td><td colspan="2">SEP(M, S)</td></tr><tr><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td></tr><tr><td>31mbd</td><td>1.32</td><td>0.06</td><td>0.39</td><td>1.00</td><td>0.43</td><td>0.14</td><td>0.10</td><td>1.09</td><td>0.09</td><td>1.12</td><td>0.10</td><td>0.95</td></tr><tr><td>4gs</td><td>0.00</td><td>0.05</td><td>0.00</td><td>0.98</td><td>0.00</td><td>0.08</td><td>0.00</td><td>0.11</td><td>0.00</td><td>0.05</td><td>0.00</td><td>0.03</td></tr><tr><td>5pjm</td><td>14.54</td><td>0.09</td><td>5.22</td><td>1.03</td><td>6.22</td><td>0.17</td><td>5.63</td><td>1.59</td><td>3.68</td><td>2.04</td><td>2.11</td><td>3.26</td></tr><tr><td>6ww</td><td>0.63</td><td>0.02</td><td>0.00</td><td>1.30</td><td>0.00</td><td>0.44</td><td>0.02</td><td>0.51</td><td>0.01</td><td>0.75</td><td>0.01</td><td>1.08</td></tr><tr><td>9wscc</td><td>0.00</td><td>0.06</td><td>0.00</td><td>1.03</td><td>0.00</td><td>0.08</td><td>0.00</td><td>0.09</td><td>0.00</td><td>0.06</td><td>0.00</td><td>0.09</td></tr><tr><td>14ieee</td><td>0.11</td><td>0.05</td><td>0.00</td><td>1.36</td><td>0.00</td><td>0.53</td><td>0.03</td><td>0.80</td><td>0.00</td><td>1.31</td><td>0.00</td><td>2.70</td></tr><tr><td>29edin</td><td>0.14</td><td>0.11</td><td>0.00</td><td>2.98</td><td>0.00</td><td>1.81</td><td>0.06</td><td>8.67</td><td>0.01</td><td>21.06</td><td>0.01</td><td>33.99</td></tr><tr><td>30as</td><td>0.06</td><td>0.03</td><td>0.00</td><td>2.49</td><td>0.00</td><td>0.90</td><td>0.06</td><td>0.06</td><td>0.06</td><td>0.14</td><td>0.06</td><td>0.11</td></tr><tr><td>30fsr</td><td>0.39</td><td>0.06</td><td>0.00</td><td>1.93</td><td>0.03</td><td>0.92</td><td>0.10</td><td>9.61</td><td>0.07</td><td>8.58</td><td>0.07</td><td>14.49</td></tr><tr><td>30ieee</td><td>15.65</td><td>0.03</td><td>0.00</td><td>1.50</td><td>0.00</td><td>0.92</td><td>0.09</td><td>10.55</td><td>0.03</td><td>10.05</td><td>0.03</td><td>14.55</td></tr><tr><td>39epri</td><td>0.05</td><td>0.09</td><td>0.01</td><td>2.21</td><td>0.01</td><td>0.67</td><td>0.05</td><td>0.14</td><td>0.05</td><td>0.09</td><td>0.05</td><td>0.25</td></tr><tr><td>57ieee</td><td>0.06</td><td>0.06</td><td>0.00</td><td>3.05</td><td>0.00</td><td>1.73</td><td>0.06</td><td>0.11</td><td>0.06</td><td>0.25</td><td>0.06</td><td>0.22</td></tr><tr><td>118ieee</td><td>2.10</td><td>0.17</td><td>0.07</td><td>6.31</td><td>0.25</td><td>4.67</td><td>0.42</td><td>115.50</td><td>0.14</td><td>228.60</td><td>0.14</td><td>355.50</td></tr><tr><td>162ieee</td><td>4.19</td><td>0.17</td><td>1.12</td><td>17.93</td><td>3.50</td><td>9.19</td><td>2.14</td><td>373.38</td><td>1.56</td><td>666.08</td><td>1.57</td><td>948.30</td></tr><tr><td>189edin</td><td>0.22</td><td>0.28</td><td>0.07</td><td>6.59</td><td>0.08</td><td>2.04</td><td>0.28</td><td>48.30</td><td>0.10</td><td>87.17</td><td>0.04</td><td>63.15</td></tr><tr><td>300ieee</td><td>1.19</td><td>0.39</td><td>0.08</td><td>16.36</td><td>0.30</td><td>9.41</td><td>0.23</td><td>321.62</td><td>0.09</td><td>345.69</td><td>0.09</td><td>520.50</td></tr><tr><td>2383wp</td><td>1.68</td><td>6.37</td><td>0.37</td><td>840.31</td><td>1.56</td><td>74.25</td><td>1.48</td><td>33.59</td><td>1.36</td><td>46.10</td><td>1.16</td><td>163.27</td></tr><tr><td>2736sp</td><td>1.57</td><td>8.21</td><td>0.00</td><td>1265.13</td><td>1.42</td><td>91.07</td><td>1.82</td><td>49.62</td><td>1.07</td><td>90.00</td><td>0.87</td><td>165.61</td></tr><tr><td>2737sop</td><td>6.54</td><td>4.68</td><td>0.00</td><td>1228.51</td><td>1.57</td><td>87.30</td><td>5.35</td><td>51.83</td><td>1.15</td><td>185.08</td><td>1.15</td><td>348.35</td></tr><tr><td>2746wop</td><td>13.61</td><td>3.98</td><td>0.00</td><td>1329.97</td><td>1.50</td><td>91.39</td><td>2.40</td><td>66.19</td><td>2.57</td><td>140.07</td><td>2.57</td><td>273.07</td></tr><tr><td>2746wp</td><td>2.48</td><td>6.44</td><td>0.00</td><td>1383.23</td><td>1.54</td><td>91.84</td><td>2.61</td><td>41.28</td><td>1.08</td><td>61.44</td><td>1.04</td><td>107.09</td></tr><tr><td>Average</td><td>3.17</td><td>1.50</td><td>0.35</td><td>291.20</td><td>0.88</td><td>22.36</td><td>1.09</td><td>54.03</td><td>0.63</td><td>90.27</td><td>0.53</td><td>143.65</td></tr></table>

Table 2 Root node relaxation results for Congested Operating Condition instances

<table><tr><td rowspan="2">Case</td><td colspan="2">SOCP</td><td colspan="2">SDP</td><td colspan="2">Best of [33]</td><td colspan="2">SEP(M)</td><td colspan="2">SEP(S)</td><td colspan="2">SEP(M, S)</td></tr><tr><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td></tr><tr><td>31mbd</td><td>3.30</td><td>0.05</td><td>1.26</td><td>0.93</td><td>1.31</td><td>0.14</td><td>0.81</td><td>0.62</td><td>0.78</td><td>1.68</td><td>0.81</td><td>1.05</td></tr><tr><td>4gs</td><td>0.65</td><td>0.02</td><td>0.00</td><td>0.88</td><td>0.00</td><td>0.09</td><td>0.05</td><td>0.78</td><td>0.03</td><td>0.47</td><td>0.03</td><td>0.55</td></tr><tr><td>5pjm</td><td>0.45</td><td>0.05</td><td>0.45*</td><td>1.03</td><td>0.00</td><td>0.20</td><td>0.09</td><td>0.41</td><td>0.05</td><td>0.76</td><td>0.05</td><td>0.81</td></tr><tr><td>6ww</td><td>13.33</td><td>0.03</td><td>0.00</td><td>1.04</td><td>0.00</td><td>0.48</td><td>0.00</td><td>1.18</td><td>0.00</td><td>1.87</td><td>0.00</td><td>3.39</td></tr><tr><td>9wscc</td><td>0.00</td><td>0.05</td><td>0.00</td><td>0.93</td><td>0.00</td><td>0.11</td><td>0.00</td><td>0.08</td><td>0.00</td><td>0.08</td><td>0.00</td><td>0.06</td></tr><tr><td>14ieee</td><td>1.35</td><td>0.06</td><td>0.00</td><td>1.06</td><td>0.00</td><td>0.58</td><td>0.14</td><td>8.67</td><td>0.03</td><td>7.16</td><td>0.04</td><td>13.18</td></tr><tr><td>29edin</td><td>0.44</td><td>0.11</td><td>0.44*</td><td>2.90</td><td>0.03</td><td>1.96</td><td>0.08</td><td>66.27</td><td>0.04</td><td>93.01</td><td>0.04</td><td>136.83</td></tr><tr><td>30as</td><td>4.76</td><td>0.06</td><td>0.00</td><td>1.96</td><td>1.72</td><td>1.00</td><td>0.11</td><td>25.06</td><td>0.08</td><td>37.44</td><td>0.09</td><td>62.09</td></tr><tr><td>30fsr</td><td>45.97</td><td>0.06</td><td>11.06</td><td>1.90</td><td>40.22</td><td>1.00</td><td>9.91</td><td>27.92</td><td>5.13</td><td>50.09</td><td>5.15</td><td>90.56</td></tr><tr><td>30ieee</td><td>0.99</td><td>0.05</td><td>0.00</td><td>2.32</td><td>0.08</td><td>0.98</td><td>0.18</td><td>24.04</td><td>0.06</td><td>37.84</td><td>0.06</td><td>60.03</td></tr><tr><td>39epri</td><td>2.99</td><td>0.05</td><td>0.00</td><td>2.55</td><td>0.00</td><td>0.73</td><td>0.09</td><td>9.44</td><td>0.01</td><td>17.14</td><td>0.01</td><td>26.33</td></tr><tr><td>57ieee</td><td>0.21</td><td>0.06</td><td>0.08</td><td>2.69</td><td>0.13</td><td>1.82</td><td>0.20</td><td>13.95</td><td>0.06</td><td>84.38</td><td>0.06</td><td>125.44</td></tr><tr><td>118ieee</td><td>44.19</td><td>0.14</td><td>31.53</td><td>7.47</td><td>39.09</td><td>5.07</td><td>14.38</td><td>285.36</td><td>7.91</td><td>517.63</td><td>7.83</td><td>911.90</td></tr><tr><td>162ieee</td><td>1.52</td><td>0.23</td><td>1.00</td><td>21.43</td><td>1.20</td><td>9.88</td><td>1.17</td><td>617.04</td><td>1.03</td><td>1393.66</td><td>1.03</td><td>2007.66</td></tr><tr><td>189edin</td><td>5.88</td><td>0.22</td><td>0.05</td><td>6.53</td><td>3.82</td><td>2.28</td><td>1.12</td><td>212.12</td><td>0.89</td><td>444.09</td><td>0.91</td><td>592.86</td></tr><tr><td>300ieee</td><td>0.85</td><td>0.39</td><td>0.00</td><td>14.65</td><td>0.15</td><td>9.94</td><td>0.22</td><td>571.77</td><td>0.10</td><td>735.95</td><td>0.10</td><td>1048.07</td></tr><tr><td>2383wp</td><td>0.89</td><td>2.07</td><td>0.10</td><td>857.87</td><td>0.00</td><td>58.46</td><td>0.99</td><td>69.62</td><td>0.40</td><td>208.76</td><td>0.40</td><td>592.17</td></tr><tr><td>2736sp</td><td>2.13</td><td>2.73</td><td>0.07</td><td>1439.24</td><td>0.72</td><td>66.89</td><td>1.57</td><td>65.91</td><td>1.32</td><td>109.79</td><td>1.32</td><td>308.40</td></tr><tr><td>2737sop</td><td>1.08</td><td>2.93</td><td>0.01</td><td>1203.03</td><td>0.31</td><td>63.74</td><td>1.10</td><td>40.59</td><td>0.65</td><td>268.75</td><td>0.65</td><td>636.37</td></tr><tr><td>2746wop</td><td>0.52</td><td>2.70</td><td>0.00</td><td>1413.02</td><td>0.00</td><td>67.87</td><td>0.51</td><td>42.65</td><td>0.42</td><td>118.05</td><td>0.42</td><td>296.78</td></tr><tr><td>2746wp</td><td>0.59</td><td>2.96</td><td>0.00</td><td>1457.02</td><td>0.00</td><td>74.26</td><td>0.64</td><td>43.13</td><td>0.21</td><td>174.71</td><td>0.71</td><td>153.60</td></tr><tr><td>Average</td><td>6.29</td><td>0.72</td><td>2.19</td><td>306.69</td><td>4.23</td><td>17.50</td><td>1.59</td><td>101.27</td><td>0.91</td><td>204.92</td><td>0.94</td><td>336.58</td></tr></table>

*Numerical difficulties are encountered for the SDP relaxation, the resuts from SOCP relaxation is used instead

Table 3 Root node relaxation results for Small Angle Operating Condition instances

<table><tr><td rowspan="2">Case</td><td colspan="2">SOCP</td><td colspan="2">SDP</td><td colspan="2">Best of [33]</td><td colspan="2">SEP(M)</td><td colspan="2">SEP(S)</td><td colspan="2">SEP(M, S)</td></tr><tr><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td><td>%gap</td><td>Time (s)</td></tr><tr><td>31mbd</td><td>4.28</td><td>0.05</td><td>2.06</td><td>1.15</td><td>1.52</td><td>0.10</td><td>0.11</td><td>1.02</td><td>0.28</td><td>0.64</td><td>0.09</td><td>1.29</td></tr><tr><td>4gs</td><td>4.90</td><td>0.02</td><td>0.05</td><td>1.01</td><td>0.03</td><td>0.11</td><td>0.01</td><td>0.20</td><td>0.01</td><td>0.22</td><td>0.01</td><td>0.66</td></tr><tr><td>5pjm</td><td>3.61</td><td>0.03</td><td>0.00</td><td>1.11</td><td>0.39</td><td>0.14</td><td>0.07</td><td>0.34</td><td>0.08</td><td>0.36</td><td>0.07</td><td>0.94</td></tr><tr><td>6ww</td><td>0.80</td><td>0.02</td><td>0.00</td><td>1.34</td><td>0.02</td><td>0.27</td><td>0.00</td><td>0.51</td><td>0.00</td><td>0.66</td><td>0.00</td><td>1.53</td></tr><tr><td>9wscc</td><td>1.50</td><td>0.05</td><td>0.00</td><td>1.02</td><td>0.43</td><td>0.20</td><td>0.01</td><td>0.44</td><td>0.01</td><td>0.45</td><td>0.01</td><td>1.14</td></tr><tr><td>14ieee</td><td>0.07</td><td>0.03</td><td>0.00</td><td>1.39</td><td>0.06</td><td>0.44</td><td>0.06</td><td>0.03</td><td>0.06</td><td>0.06</td><td>0.06</td><td>0.16</td></tr><tr><td>29edin</td><td>34.47</td><td>0.09</td><td>28.44</td><td>2.51</td><td>21.92</td><td>4.79</td><td>0.90</td><td>63.05</td><td>0.80</td><td>168.42</td><td>0.70</td><td>325.68</td></tr><tr><td>30as</td><td>9.16</td><td>0.08</td><td>0.47</td><td>1.82</td><td>2.47</td><td>1.26</td><td>0.14</td><td>11.64</td><td>0.09</td><td>20.67</td><td>0.09</td><td>38.85</td></tr><tr><td>30fsr</td><td>0.62</td><td>0.09</td><td>0.07</td><td>2.19</td><td>0.29</td><td>1.12</td><td>0.13</td><td>10.44</td><td>0.09</td><td>14.01</td><td>0.09</td><td>26.57</td></tr><tr><td>30ieee</td><td>5.87</td><td>0.08</td><td>0.00</td><td>2.41</td><td>2.04</td><td>1.01</td><td>0.08</td><td>5.30</td><td>0.02</td><td>13.78</td><td>0.02</td><td>26.78</td></tr><tr><td>39epri</td><td>0.11</td><td>0.03</td><td>0.09</td><td>2.25</td><td>0.09</td><td>1.02</td><td>0.03</td><td>2.67</td><td>0.02</td><td>6.01</td><td>0.02</td><td>11.54</td></tr><tr><td>57ieee</td><td>0.11</td><td>0.08</td><td>0.02</td><td>2.92</td><td>0.10</td><td>1.83</td><td>0.08</td><td>6.07</td><td>0.07</td><td>19.81</td><td>0.07</td><td>36.75</td></tr><tr><td>118ieee</td><td>12.88</td><td>0.17</td><td>7.55</td><td>6.03</td><td>7.41</td><td>6.20</td><td>4.57</td><td>122.62</td><td>3.35</td><td>375.91</td><td>3.35</td><td>748.42</td></tr><tr><td>162ieee</td><td>7.06</td><td>0.14</td><td>3.56</td><td>20.66</td><td>5.86</td><td>14.30</td><td>4.12</td><td>418.86</td><td>3.77</td><td>1123.51</td><td>3.76</td><td>1741.94</td></tr><tr><td>189edin</td><td>2.36</td><td>0.25</td><td>1.20</td><td>6.70</td><td>2.33</td><td>5.44</td><td>4.04</td><td>56.13</td><td>1.04</td><td>346.65</td><td>1.41</td><td>315.67</td></tr><tr><td>300ieee</td><td>1.27</td><td>0.39</td><td>0.13</td><td>15.61</td><td>0.71</td><td>16.75</td><td>0.23</td><td>345.04</td><td>0.11</td><td>773.31</td><td>0.10</td><td>1226.36</td></tr><tr><td>2383wp</td><td>5.46</td><td>5.26</td><td>1.30</td><td>850.43</td><td>3.67</td><td>554.44</td><td>3.56</td><td>86.25</td><td>3.08</td><td>142.53</td><td>3.08</td><td>550.16</td></tr><tr><td>2736sp</td><td>3.47</td><td>6.49</td><td>0.69</td><td>1415.42</td><td>2.02</td><td>676.52</td><td>2.77</td><td>57.89</td><td>3.07</td><td>113.58</td><td>3.81</td><td>448.04</td></tr><tr><td>2737sop</td><td>3.63</td><td>7.27</td><td>1.00</td><td>1298.22</td><td>3.55</td><td>694.33</td><td>6.82</td><td>38.16</td><td>4.56</td><td>71.45</td><td>5.37</td><td>153.54</td></tr><tr><td>2746wop</td><td>4.32</td><td>7.10</td><td>1.20</td><td>1448.25</td><td>3.94</td><td>772.76</td><td>6.36</td><td>40.00</td><td>3.98</td><td>67.80</td><td>4.56</td><td>150.09</td></tr><tr><td>2746wp</td><td>3.76</td><td>6.38</td><td>0.43</td><td>1327.80</td><td>2.73</td><td>811.51</td><td>3.50</td><td>42.57</td><td>4.20</td><td>129.86</td><td>2.74</td><td>155.73</td></tr><tr><td>Average</td><td>5.22</td><td>1.62</td><td>2.30</td><td>305.25</td><td>2.93</td><td>169.74</td><td>1.79</td><td>62.34</td><td>1.37</td><td>161.41</td><td>1.40</td><td>283.90</td></tr></table>

Fig. 2 Scatter plot for root node relaxation results

![bo_d7qr4c491nqc7386855g_28_651_182_718_594_0.jpg](images/bo_d7qr4c491nqc7386855g_28_651_182_718_594_0.jpg)

Tables 1, 2 and 3 summarize the results of our three methods applied only to the root node relaxation. We see that SEP(M) approach is both the most efficient and the weakest in terms of the optimality gap proven among the three methods whereas SEP(M, S) approach takes the longest computational times but provides the strongest relaxations overall. The accuracy of SEP(S) approach is very close to SEP(M, S) with lower computational cost.

Figure 2 compares our three methods against SDP Relaxation solved using OPF Solver with SDPT3 chosen as the solver. Although MOSEK is much faster with 172.66 s on the average than SDPT3 with \( {301.05}\mathrm{\;s} \) , SDPT3 provides more accurate solutions with \( {1.61}\% \) optimality gap on the average while the optimality gap for MOSEK is 1.98%. This might be due to the fact that MOSEK experiences numerical difficulties and flags the resulting solutions as "near-optimal" for large-scale test cases. This issue may perhaps be alleviated via scaling as in [1]. Therefore, we will base our comparisons with SDPT3 results. We can easily see that all our methods, SEP(M), SEP(S) and SEP(M, S), dominate OPF Solver. In particular, SEP(S) and SEP(M, S) methods are about two times more accurate than OPF Solver in terms of the average optimality gap proven. The computational costs of SEP(S) and SEP(M, S) are about 50% and 15% less than OPF Solver. We would like to emphasize the success of purely LP and SOCP based method SEP(M) here. Although it provides the weakest relaxation among our three approaches, it is still stronger than a purely SDP based approach in about 25% of the computational time. In general, we should note that our approaches are much faster on large instances, more accurate on hard instances, and comparable to the SDP relaxation on small or easy instances.

We also compare the three approaches proposed in this paper to our previous paper [33]. The approaches in our previous paper are typically faster than the ones proposed in the current paper, however, the optimality gaps are about 2-3 times worse. This shows the significant improvement from our previous work.

Table 4 Percentage optimality gaps corresponding to the strengthened SDP relaxation results for small size instances. Columns for SDP and SEP(M, S) are repeated from Tables 1, 2 and 3 for convenience

<table><tr><td>OC</td><td>Case</td><td>SDP</td><td>SEP(M, S)</td><td>SDP+</td><td>\( {\mathrm{{SDP}}}^{ + }\left( \mathrm{M}\right) \)</td></tr><tr><td>TYP</td><td>5pjm</td><td>5.22</td><td>2.11</td><td>3.46</td><td>1.88</td></tr><tr><td>API</td><td>30fsr</td><td>11.06</td><td>5.15</td><td>2.61</td><td>2.41</td></tr><tr><td>SAD</td><td>29edin</td><td>28.44</td><td>0.70</td><td>0.06</td><td>-0.07</td></tr></table>

We observe that for some particular instances such as 5pjm (typical OC), 30fsr (congested OC) and 29edin (small-angle OC), the optimality gap of the SDP relaxation is quite large. As a final test, we integrate the bound tightening and valid inequalities based on edge cuts \( \left( {\mathrm{{EC}}}_{ij}\right) \) and arctangent envelopes \( \left( {\mathrm{{AT}}}_{ij}\right) \) into the SDP relaxation to see how much gap we can close if the "strongest" possible relaxation is applied. We consider two versions:

- SDP \( {}^{ + } \) : Algorithm 1 is run where the SDP relaxation is applied instead of the SOCP relaxation, but no cutting planes are generated.

- \( {\mathrm{{SDP}}}^{ + }\left( \mathrm{M}\right) \) : Same as \( {\mathrm{{SDP}}}^{ + } \) , except the cutting planes obtained through the McCormick separation approach are also added (note that in this case SDP separation is redundant).

The results are summarized in Table 4. We observe that the \( {\mathrm{{SDP}}}^{ + } \) approach is much better than the SDP approach in terms of the optimality gap, suggesting that the bound tightening and valid inequalities can improve the SDP relaxation as well. We also see that the \( {\mathrm{{SDP}}}^{ + }\left( \mathrm{M}\right) \) approach improves over both the \( \mathrm{{SEP}}\left( {\mathrm{M},\mathrm{S}}\right) \) and \( {\mathrm{{SDP}}}^{ + } \) approaches. However, these improvements come with two drawbacks: The relaxations based on SDP rather than SOCP are much more costly in terms of the computational time, and are more prone to numerical issues. For instance, the computed optimality gap of the 29edin instance with the small-angle OC is a negative (albeit small) number, indicating that one should be careful about the application of the SDP-based approaches in a cutting plane framework. Future research might focus on how to circumvent these numerical issues to make the strengthened SDP relaxation a viable option.

#### 5.2.2 Effect of branching

In this section, we present the detailed branch-and-cut results for the instances which are not solved within the optimality threshold at the root node relaxation in Table 5. We run the branch-and-cut algorithm with a budget of 15 and \( {30}\mathrm{\;{min}} \) . The average results are also presented in Table 6.

Overall, the branching reduces the average optimality gaps from 1.49, 0.97 and 0.96 at the root node to 1.21, 0.78 and 0.87 after 15 min for the methods SEP(M), SEP(S) and SEP(M, S), respectively. There are quite significant gap closure thanks to branching for 5pjm (typical OC instance), 30fsr (congested OC) and 118ieee (congested and small angle OC) instances. We should point out that it is possible to process more nodes with SEP(M) method, which helps to reduce the optimality gaps the most among our three methods, however, it is still the weakest relaxation approach. Also, we can see that SEP(S) method is able to provide lower average optimality gap than SEP(M, S) at the end since it processes more nodes.

Table 5 Branch-and-cut results for the instances which are not solved at the root node up to the optimality threshold \( \epsilon  = {10}^{-3} \) (empty cells correspond to the instances solved at the root node for a particular method)

<table><tr><td rowspan="2">OC</td><td rowspan="2">Case</td><td colspan="4">SEP(M)</td><td colspan="4">SEP(S)</td><td colspan="4">SEP(M, S)</td></tr><tr><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td></tr><tr><td rowspan="12">Typical (TYP)</td><td>31mbd</td><td>0.09</td><td>0.09</td><td>1.62</td><td>3</td><td>0.09</td><td>0.09</td><td>1.12</td><td>1</td><td>0.09</td><td>0.09</td><td>0.95</td><td>1</td></tr><tr><td>5pjm</td><td>0.10</td><td>0.10</td><td>124.46</td><td>270</td><td>0.10</td><td>0.10</td><td>80.23</td><td>136</td><td>0.10</td><td>0.10</td><td>108.39</td><td>129</td></tr><tr><td>30fsr</td><td>0.10</td><td>0.10</td><td>12.18</td><td>3</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>118ieee</td><td>0.26</td><td>0.24</td><td>1801.44</td><td>364</td><td>0.09</td><td>0.09</td><td>324.33</td><td>13</td><td>0.10</td><td>0.10</td><td>502.47</td><td>13</td></tr><tr><td>162ieee</td><td>1.96</td><td>1.46</td><td>1811.55</td><td>139</td><td>1.56</td><td>1.33</td><td>1810.54</td><td>56</td><td>1.46</td><td>1.46</td><td>1837.44</td><td>21</td></tr><tr><td>189edin</td><td>0.14</td><td>0.10</td><td>660.44</td><td>179</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>300ieee</td><td>0.21</td><td>0.19</td><td>1807.97</td><td>287</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>2383wp</td><td>1.33</td><td>1.28</td><td>1811.84</td><td>43</td><td>1.16</td><td>1.08</td><td>1826.53</td><td>27</td><td>0.92</td><td>0.92</td><td>1881.99</td><td>24</td></tr><tr><td>2736sp</td><td>0.93</td><td>0.93</td><td>1810.29</td><td>50</td><td>0.87</td><td>0.87</td><td>1854.32</td><td>30</td><td>0.76</td><td>0.63</td><td>1869.73</td><td>23</td></tr><tr><td>2737sop</td><td>5.35</td><td>5.35</td><td>1820.06</td><td>44</td><td>1.15</td><td>1.15</td><td>1800.99</td><td>27</td><td>1.15</td><td>1.15</td><td>1858.50</td><td>19</td></tr><tr><td>2746wop</td><td>2.40</td><td>2.40</td><td>1828.43</td><td>46</td><td>2.57</td><td>2.18</td><td>1819.52</td><td>29</td><td>2.57</td><td>2.57</td><td>1819.18</td><td>21</td></tr><tr><td>2746wp</td><td>1.61</td><td>1.61</td><td>1828.00</td><td>38</td><td>1.04</td><td>1.04</td><td>1812.67</td><td>26</td><td>2.54</td><td>2.54</td><td>1852.72</td><td>22</td></tr><tr><td rowspan="7">Congested (API)</td><td>31mbd</td><td>0.02</td><td>0.02</td><td>2.09</td><td>5</td><td>0.02</td><td>0.02</td><td>3.99</td><td>5</td><td>0.02</td><td>0.02</td><td>3.34</td><td>5</td></tr><tr><td>14ieee</td><td>0.09</td><td>0.09</td><td>11.86</td><td>5</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>30as</td><td>0.06</td><td>0.06</td><td>28.84</td><td>3</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>30fsr</td><td>4.13</td><td>1.79</td><td>1801.24</td><td>603</td><td>0.73</td><td>0.35</td><td>1803.06</td><td>393</td><td>1.31</td><td>0.83</td><td>1802.18</td><td>220</td></tr><tr><td>30ieee</td><td>0.09</td><td>0.09</td><td>29.33</td><td>5</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>57ieee</td><td>0.10</td><td>0.10</td><td>226.32</td><td>57</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>118ieee</td><td>13.57</td><td>12.14</td><td>1803.17</td><td>115</td><td>7.83</td><td>6.17</td><td>1809.53</td><td>49</td><td>7.83</td><td>7.83</td><td>1834.74</td><td>23</td></tr></table>

Table 5 continued

<table><tr><td rowspan="2">OC</td><td rowspan="2">Case</td><td colspan="4">SEP(M)</td><td colspan="4">SEP(S)</td><td colspan="4">SEP(M, S)</td></tr><tr><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td></tr><tr><td rowspan="8"></td><td>162ieee</td><td>1.17</td><td>1.16</td><td>1831.99</td><td>48</td><td>1.03</td><td>1.03</td><td>1821.67</td><td>6</td><td>1.03</td><td>1.03</td><td>2007.68</td><td>0</td></tr><tr><td>189edin*</td><td>0.12</td><td>0.12</td><td>472.70</td><td>42</td><td>0.89</td><td>0.89</td><td>543.14</td><td>9</td><td>0.12</td><td>0.12</td><td>663.19</td><td>5</td></tr><tr><td>300ieee</td><td>0.22</td><td>0.18</td><td>1810.43</td><td>100</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>2383wp</td><td>0.98</td><td>0.98</td><td>1806.07</td><td>24</td><td>0.20</td><td>0.20</td><td>1801.00</td><td>20</td><td>0.40</td><td>0.40</td><td>1885.56</td><td>12</td></tr><tr><td>2736sp</td><td>1.57</td><td>1.57</td><td>1802.19</td><td>36</td><td>1.26</td><td>1.21</td><td>1825.24</td><td>18</td><td>1.32</td><td>1.26</td><td>1869.59</td><td>12</td></tr><tr><td>2737sop</td><td>1.10</td><td>1.10</td><td>1808.90</td><td>32</td><td>0.65</td><td>0.65</td><td>1809.25</td><td>18</td><td>0.65</td><td>0.65</td><td>1835.00</td><td>10</td></tr><tr><td>2746wop</td><td>0.51</td><td>0.51</td><td>1852.43</td><td>31</td><td>0.42</td><td>0.41</td><td>1852.74</td><td>25</td><td>0.42</td><td>0.36</td><td>1931.52</td><td>16</td></tr><tr><td>2746wp</td><td>0.64</td><td>0.64</td><td>1847.24</td><td>27</td><td>0.20</td><td>0.20</td><td>1811.35</td><td>19</td><td>0.71</td><td>0.43</td><td>1814.47</td><td>12</td></tr><tr><td rowspan="13">Small Angle (SAD)</td><td>3lmbd</td><td>0.03</td><td>0.03</td><td>1.63</td><td>3</td><td>0.03</td><td>0.03</td><td>1.19</td><td>3</td><td>0.03</td><td>0.03</td><td>1.29</td><td>1</td></tr><tr><td>29edin</td><td>0.85</td><td>0.84</td><td>1800.96</td><td>302</td><td>0.70</td><td>0.70</td><td>1819.15</td><td>102</td><td>0.69</td><td>0.67</td><td>1837.01</td><td>52</td></tr><tr><td>30as</td><td>0.08</td><td>0.08</td><td>14.71</td><td>5</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>30fsr</td><td>0.08</td><td>0.08</td><td>18.55</td><td>9</td><td></td><td></td><td></td><td></td><td></td><td></td><td></td><td></td></tr><tr><td>118ieee</td><td>4.02</td><td>3.98</td><td>1801.68</td><td>216</td><td>3.07</td><td>2.43</td><td>1811.48</td><td>71</td><td>3.35</td><td>3.07</td><td>1804.74</td><td>26</td></tr><tr><td>162ieee</td><td>4.12</td><td>3.84</td><td>1813.33</td><td>118</td><td>3.76</td><td>3.76</td><td>1820.50</td><td>15</td><td></td><td></td><td></td><td></td></tr><tr><td>189edin*</td><td>4.04</td><td>4.04</td><td>185.41</td><td>34</td><td>1.14</td><td>1.14</td><td>1800.41</td><td>139</td><td>2.70</td><td>1.06</td><td>1814.79</td><td>96</td></tr><tr><td>300ieee</td><td>0.21</td><td>0.16</td><td>1805.98</td><td>261</td><td>0.10</td><td>0.10</td><td>797.41</td><td>3</td><td></td><td></td><td></td><td></td></tr><tr><td>2383wp</td><td>3.56</td><td>3.56</td><td>1813.15</td><td>66</td><td>3.03</td><td>2.89</td><td>1867.73</td><td>18</td><td>3.08</td><td>2.83</td><td>1805.81</td><td>12</td></tr><tr><td>2736sp</td><td>2.77</td><td>2.77</td><td>1810.32</td><td>62</td><td>2.98</td><td>2.50</td><td>1827.66</td><td>31</td><td>3.81</td><td>3.81</td><td>1879.16</td><td>16</td></tr><tr><td>2737sop</td><td>6.82</td><td>6.82</td><td>1808.89</td><td>71</td><td>3.57</td><td>3.57</td><td>1821.21</td><td>22</td><td>2.81</td><td>2.81</td><td>1805.93</td><td>15</td></tr><tr><td>2746wop</td><td>6.36</td><td>5.61</td><td>1836.42</td><td>53</td><td>4.56</td><td>4.56</td><td>1899.28</td><td>26</td><td>5.41</td><td>5.41</td><td>1850.18</td><td>19</td></tr><tr><td>2746wp</td><td>3.50</td><td>3.50</td><td>1806.90</td><td>53</td><td>2.74</td><td>2.74</td><td>1868.46</td><td>22</td><td>4.49</td><td>4.49</td><td>1860.37</td><td>15</td></tr></table>

Percentage optimality gaps are reported after 15 and \( {30}\mathrm{\;{min}} \) of branching (root node computation time is included). OC Operating Condition

Table 6 Averages of branch-and-cut results for all the instances. Percentage optimality gaps are reported after 15 and \( {30}\mathrm{\;{min}} \) of branching (root node computation time is included)

<table><tr><td rowspan="2">OC</td><td colspan="4">SEP(M)</td><td colspan="4">SEP(S)</td><td colspan="4">SEP(M, S)</td></tr><tr><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td><td>15 m</td><td>30 m</td><td>Time (s)</td><td>Node</td></tr><tr><td>TYP</td><td>0.71</td><td>0.68</td><td>730.44</td><td>70.24</td><td>0.43</td><td>0.40</td><td>562.17</td><td>17.00</td><td>0.48</td><td>0.48</td><td>589.65</td><td>13.57</td></tr><tr><td>API</td><td>1.18</td><td>0.99</td><td>819.67</td><td>54.24</td><td>0.65</td><td>0.55</td><td>766.53</td><td>27.29</td><td>0.68</td><td>0.64</td><td>815.43</td><td>15.52</td></tr><tr><td>SAD</td><td>1.75</td><td>1.70</td><td>787.31</td><td>60.05</td><td>1.24</td><td>1.18</td><td>829.07</td><td>22.00</td><td>1.46</td><td>1.36</td><td>852.02</td><td>12.57</td></tr><tr><td>ALL</td><td>1.21</td><td>1.12</td><td>779.14</td><td>61.51</td><td>0.78</td><td>0.71</td><td>719.26</td><td>22.10</td><td>0.87</td><td>0.82</td><td>752.37</td><td>13.89</td></tr></table>

![bo_d7qr4c491nqc7386855g_33_360_189_815_796_0.jpg](images/bo_d7qr4c491nqc7386855g_33_360_189_815_796_0.jpg)

Fig. 3 Fraction of instances solved up to a given percentage optimality gap for different methods

After 30 min, the percentage optimality gaps reduce further to 1.12, 0.71 and 0.82 for the methods SEP(M), SEP(S) and SEP(M, S), respectively.

A final comparison of different methods is presented in Fig. 3, which can be interpreted as a cumulative distribution function. In this figure, we record the fraction of instances solved up to a given percentage optimality gap. Therefore, a method whose corresponding curve is below the others is dominated. By construction, the plain SOCP relaxation approach is dominated since it is the weakest relaxation considered. Strong SOCP relaxations from our previous paper [33] improves the plain SOCP relaxation considerably but it is not very competitive against the SDP relaxation, especially for easier instances. However, the proposed SEP(S) approach at the root node and after branching is more successful than the SDP relaxation, especially for the more difficult instances.

## 6 Conclusion

In this paper, we proposed new approaches that can be used to prove the global optimality of a given feasible solution of the AC OPF Problem. We first reformulated the AC OPF problem as a minor constrained problem, and then proposed several convexification techniques for nonconvexities involving minor constraints using only second-order conic and linear relaxations. We improved the resulting SOCP relaxation via cutting planes and convex envelopes by incorporating bound tightening techniques. We proposed three methods with respect to the cutting plane procedure. Our methods are successful in proving global optimal solutions for many challenging OPF instances from the NESTA archive. Compared to the standard SDP relaxation, our approaches provide about 2 times smaller optimality gaps with only half of the average computation time. For the instances not solved, we propose to use a branch-and-cut scheme where the proposed SOCP relaxation serves as the root node relaxation. The strongest of our SOCP based branch-and-cut algorithms proves 0.71% optimality gap in 720 s on the average for the NESTA library.

As a future work, we would like to apply the methodology developed in this chapter to multi-period AC OPF and Optimal Transmission Switching Problems. Another possible line of research is to implement an LP based outer-approximation to SOCP based branch-and-cut method. This would lead to weaker relaxations than a pure SOCP based approach but can incorporate warm-start and it may be possible to process significantly more nodes in the same amount of time.

## A KKT Points for Arctangent Envelopes

Let us rewrite the optimization problem in (29) as

\[
{\Delta \gamma } = \max \{ f\left( {c, s}\right)  : \left( {c, s}\right)  \in  F\} , \tag{46}
\]

where

\[
f\left( {c, s}\right)  \mathrel{\text{ := }} \arctan \left( \frac{s}{c}\right)  - \left( {\gamma  + {\alpha c} + {\beta s}}\right)
\]

and

\[
F \mathrel{\text{ := }} \{ \left( {c, s}\right)  : \left( {c, s}\right)  \in  \left\lbrack  {\underline{c},\bar{c}}\right\rbrack   \times  \left\lbrack  {\underline{s},\bar{s}}\right\rbrack  , c\tan \underline{\theta } \leq  s \leq  \tan \overline{\theta }\} .
\]

Without loss of generality, let us assume that the relations \( \arctan \left( {\underline{s}/\underline{c}}\right)  \leq  \underline{\theta } \) and \( \overline{\theta } \leq \; \arctan \left( {\bar{s}/\underline{c}}\right) \) hold between the variable bounds (otherwise, at least one of the bounds can be improved). Let us denote the optimal solution to problem (46) as \( \left( {{c}^{ * },{s}^{ * }}\right) \) . First, we claim that \( \left( {{c}^{ * },{s}^{ * }}\right) \) is not in the interior of \( F \) . This is due to the fact that the Hessian of \( f \) at a point \( \left( {c, s}\right) \) , which is given as

\[
\frac{1}{{\left( {c}^{2} + {s}^{2}\right) }^{2}}\left\lbrack  \begin{matrix} {2cs} & {s}^{2} - {c}^{2} \\  {s}^{2} - {c}^{2} &  - {2cs} \end{matrix}\right\rbrack  ,
\]

is an indefinite matrix. Therefore, an interior point of \( F \) will not satisfy the second-order necessary conditions of local optimality.

The above argument implies that \( \left( {{c}^{ * },{s}^{ * }}\right) \) belongs to the boundary of \( F \) , which is the union of the following six line segments:

(i) \( \left\lbrack  {\left( {\underline{c},\underline{c}\tan \underline{\theta }}\right) ,\left( {\underline{c},\underline{c}\tan \overline{\theta }}\right) }\right\rbrack \)

(ii) \( \left\lbrack  {\left( {\underline{c},\underline{c}\tan \overline{\theta }}\right) ,\left( {\bar{s}/\tan \overline{\theta },\bar{s}}\right) }\right\rbrack \)

(iii) \( \left\lbrack  {\left( {\bar{s}/\tan \overline{\theta },\bar{s}}\right) ,\left( {\bar{c},\bar{s}}\right) }\right\rbrack \)

(iv) \( \left\lbrack  {\left( {\bar{c},\bar{s}}\right) ,\left( {\bar{c},\underline{s}}\right) }\right\rbrack \)

(v) \( \left\lbrack  {\left( {\bar{c},\underline{s}}\right) ,\left( {\underline{s}/\tan \underline{\theta },\underline{s}}\right) }\right\rbrack \)

(vi) \( \left\lbrack  {\left( {\underline{s}/\tan \underline{\theta },\underline{s}}\right) ,\left( {\underline{c},\underline{c}\tan \underline{\theta }}\right) }\right\rbrack \)

Note that the line segments (ii) and (vi) cannot contain \( \left( {{c}^{ * },{s}^{ * }}\right) \) in their relative interior since the function \( f \) is linear along them. Hence, the problem reduces to four 1- dimensional optimization problems, which can be solved easily. The global optimal solution \( \left( {{c}^{ * },{s}^{ * }}\right) \) is the one that gives the largest objective value among the KKT points calculated by solving those four 1-dimensional optimization problems.

## B Proof of Theorem 3.2

Our proof approach is based on identifying the extreme points of \( {\mathcal{S}}_{a} \) . Let us start with a proposition.

Proposition B. 1 Let \( \left( {x, y}\right) \) be an extreme point of the set \( {\mathcal{S}}_{a} \) . Then, for a distinct pair of indices \( i \) and \( j \) , the following four statements hold:

(i) either \( {x}_{i} \) or \( {y}_{j} \) is at one of its bounds,

(ii) either \( {x}_{i} \) or \( {y}_{i} \) is at one of its bounds,

(iii) either \( {x}_{j} \) or \( {y}_{j} \) is at one of its bounds,

(iv) either \( {x}_{j} \) or \( {y}_{i} \) is at one of its bounds.

Proof We only prove the first statement. The others can be proven using exactly the same reasoning.

Assume for a contradiction that \( {\underline{x}}_{i} < {x}_{i} < {\bar{x}}_{i} \) and \( {\underline{y}}_{j} < {y}_{j} < {\bar{y}}_{j} \) . Consider the following cases:

Case 1: \( {y}_{i} \neq  0 \) and \( {x}_{j} \neq  0 \)

Case 1a:

\[
\frac{{a}_{i}{y}_{i}}{{a}_{j}{x}_{j}} > 0
\]

Let \( \epsilon  = \left\{  {{x}_{i} - {\underline{x}}_{i},{\bar{x}}_{i} - {x}_{i},\frac{{a}_{j}{x}_{j}}{{a}_{i}{y}_{i}}\left( {{y}_{i} - {\underline{y}}_{i}}\right) ,\frac{{a}_{j}{x}_{j}}{{a}_{i}{y}_{i}}\left( {{\bar{y}}_{i} - {y}_{i}}\right) }\right\} \) and \( \delta  = \frac{{a}_{i}{y}_{i}}{{a}_{j}{x}_{j}}\epsilon \) . Note that both \( \epsilon \) and \( \delta \) are positive. Now, construct \( \left( {{x}^{ + },{y}^{ - }}\right)  = (x + \; \left. {\epsilon {e}_{i}, y - \delta {e}_{j}}\right) \) and \( \left( {{x}^{ - },{y}^{ + }}\right)  = \left( {x - \epsilon {e}_{i}, y + \delta {e}_{j}}\right) \) where \( {e}_{i} \) is the \( i \) -th unit vector. Observe that both \( \left( {{x}^{ + },{y}^{ - }}\right) \) and \( \left( {{x}^{ - },{y}^{ + }}\right) \) belong to \( {\mathcal{S}}_{a} \) . Moreover, \( \left( {x, y}\right)  = \frac{1}{2}\left( {{x}^{ + },{y}^{ - }}\right)  + \frac{1}{2}\left( {{x}^{ - },{y}^{ + }}\right) \) . But, this is a contradiction to \( \left( {x, y}\right) \) being an extreme point of \( {\mathcal{S}}_{a} \) .

Case 1b:

\[
\frac{{a}_{i}{y}_{i}}{{a}_{j}{x}_{j}} < 0
\]

Let \( \epsilon  = \left\{  {{x}_{i} - {\underline{x}}_{i},{\bar{x}}_{i} - {x}_{i},\frac{{a}_{j}{x}_{j}}{{a}_{i}{y}_{i}}\left( {{\underline{y}}_{i} - {y}_{i}}\right) ,\frac{{a}_{j}{x}_{j}}{{a}_{i}{y}_{i}}\left( {{y}_{i} - {\bar{y}}_{i}}\right) }\right\} \) and \( \delta  =  - \frac{{a}_{i}{y}_{i}}{{a}_{j}{x}_{j}}\epsilon \) . Note that both \( \epsilon \) and \( \delta \) are positive. Now, construct \( \left( {{x}^{ + },{y}^{ + }}\right)  = (x + \; \left. {\epsilon {e}_{i}, y + \delta {e}_{j}}\right) \) and \( \left( {{x}^{ - },{y}^{ - }}\right)  = \left( {x - \epsilon {e}_{i}, y - \delta {e}_{j}}\right) \) . Observe that both \( \left( {{x}^{ + },{y}^{ + }}\right) \) and \( \left( {{x}^{ - },{y}^{ - }}\right) \) belong to \( {\mathcal{S}}_{a} \) . Moreover, \( \left( {x, y}\right)  = \frac{1}{2}\left( {{x}^{ + },{y}^{ + }}\right)  + \; \frac{1}{2}\left( {{x}^{ - },{y}^{ - }}\right) \) . But, this is a contradiction to \( \left( {x, y}\right) \) being an extreme point of \( {\mathcal{S}}_{a} \) .

Case 2: \( {y}_{i} = 0 \)

Let \( \epsilon  = \left\{  {{x}_{i} - {\underline{x}}_{i},{\bar{x}}_{i} - {x}_{i}}\right\} \) . Note that \( \epsilon \) is positive. Now, construct \( \left( {{x}^{ + }, y}\right)  = \; \left( {x + \epsilon {e}_{i}, y}\right) \) and \( \left( {{x}^{ - }, y}\right)  = \left( {x - \epsilon {e}_{i}, y}\right) \) . Observe that both \( \left( {{x}^{ + }, y}\right) \) and \( \left( {{x}^{ - }, y}\right) \) belong to \( {\mathcal{S}}_{a} \) . Moreover, \( \left( {x, y}\right)  = \frac{1}{2}\left( {{x}^{ + }, y}\right)  + \frac{1}{2}\left( {{x}^{ - }, y}\right) \) . But, this is a contradiction to \( \left( {x, y}\right) \) being an extreme point of \( {\mathcal{S}}_{a} \) .

Case 3: \( {x}_{j} = 0 \) Let \( \delta  = \left\{  {{y}_{i} - {\underline{y}}_{i},{\bar{y}}_{i} - {y}_{i}}\right\} \) . Note that \( \delta \) is positive. Now, construct \( \left( {x,{y}^{ + }}\right)  = \; \left( {x, y + \delta {e}_{j}}\right) \) and \( \left( {x,{y}^{ - }}\right)  = \left( {x, y - \epsilon {e}_{j}}\right) \) . Observe that both \( \left( {x,{y}^{ + }}\right) \) and \( \left( {x,{y}^{ - }}\right) \) belong to \( {\mathcal{S}}_{a} \) . Moreover, \( \left( {x, y}\right)  = \frac{1}{2}\left( {x,{y}^{ + }}\right)  + \frac{1}{2}\left( {x,{y}^{ - }}\right) \) . But, this is a contradiction to \( \left( {x, y}\right) \) being an extreme point of \( {\mathcal{S}}_{a} \) .

Proposition B. 1 implies the following corollary.

Corollary B. 1 Let \( \left( {x, y}\right) \) be an extreme point of the set \( {\mathcal{S}}_{a} \) . Then, either \( {x}_{i} \) and \( {y}_{i} \) or \( {x}_{j} \) and \( {y}_{j} \) are at their bounds for a distinct pair of indices \( i \) and \( j \) .

Proof Let \( {x}_{i} = {\widehat{x}}_{i} \) be a shorthand for "either \( {x}_{i} = {\underline{x}}_{i} \) or \( {x}_{i} = {\bar{x}}_{i} \) ". Then, Proposition B. 1 implies that

\[
\left( {{x}_{i} = {\widehat{x}}_{i} \vee  {y}_{j} = {\widehat{y}}_{j}}\right)  \land  \left( {{x}_{i} = {\widehat{x}}_{i} \vee  {x}_{j} = {\widehat{x}}_{j}}\right)  \land  \left( {{y}_{i} = {\widehat{y}}_{i} \vee  {y}_{j} = {\widehat{y}}_{j}}\right)  \land  \left( {{y}_{i} = {\widehat{y}}_{i}}\right.
\]

\[
\left. {\vee {x}_{j} = {\widehat{x}}_{j}}\right)
\]

\[
= \left( {{x}_{i} = {\widehat{x}}_{i} \land  {y}_{i} = {\widehat{y}}_{i}}\right)  \vee  \left( {{x}_{j} = {\widehat{x}}_{j} \land  {y}_{j} = {\widehat{y}}_{j}}\right) ,
\]

(47)

which is the desired conclusion.

An immediate consequence of Corollary B. 1 is the following characterization of extreme points of \( {\mathcal{S}}_{a} \) :

Corollary B. 2 All the extreme points of \( {\mathcal{S}}_{a} \) are in one of the following sets:

- \( {D}_{0} = \left\{  {\left( {x, y}\right)  \in  {\mathcal{S}}_{a} : \left( {{x}_{i},{y}_{i}}\right)  = \left( {{\widehat{x}}_{i},{\widehat{y}}_{i}}\right) \forall i}\right\} \)

- \( {D}_{k} = \left\{  {\left( {x, y}\right)  \in  {\mathcal{S}}_{a} : \left( {{x}_{i},{y}_{i}}\right)  = \left( {{\widehat{x}}_{i},{\widehat{y}}_{i}}\right) i \neq  k,{x}_{k}{y}_{k} =  - \frac{1}{{a}_{k}}\mathop{\sum }\limits_{{i \neq  k}}{a}_{i}{\widehat{x}}_{i}{\widehat{y}}_{i},{x}_{k} \in  }\right. \; \left. {\left\lbrack  {{\underline{x}}_{k},{\bar{x}}_{k}}\right\rbrack  ,{y}_{k} \in  \left\lbrack  {{\underline{y}}_{k},{\bar{y}}_{k}}\right\rbrack  }\right\}  k = 1,\ldots , N \)

Note that \( {D}_{0} \) is a collection of at most \( {4}^{N} \) singletons whereas \( {D}_{k} \) is a collection of \( {4}^{N - 1} \) sets for each \( k \) . The projection of such a set onto \( \left( {{x}_{k},{y}_{k}}\right) \) is of the following form

\[
{T}_{\alpha } = \left\{  {\left( {x, y}\right)  \in  {\mathbb{R}}^{2} : {xy} = \alpha , x \in  \left\lbrack  {\underline{x},\bar{x}}\right\rbrack  , y \in  \left\lbrack  {\underline{y},\bar{y}}\right\rbrack  }\right\} \tag{48}
\]

for some constant \( \alpha \) .

Proposition B. 2 Set \( \operatorname{conv}\left( {T}_{\alpha }\right) \) is second-order cone representable for any value of \( \alpha \) .

There are several cases based on parameter values. In the most complicated case, we need \( {xy} \geq  \alpha \) (which is conic representable) and McCormick envelopes.

Now, we are ready to prove the main result.

Proof of Theorem 3.2 Since the convex hull of all the disjunctions are second-order cone representable (could be polyhedral or singleton depending on parameter values), \( \operatorname{conv}\left( {\mathcal{S}}_{a}\right) \) is also second-order cone representable.

## References

1. Andersen, M.S., Hansson, A., Vandenberghe, L.: Reduced-complexity semidefinite relaxations of optimal power flow problems. IEEE Trans. Power Syst. 29(4), 1855-1863 (2014)

2. Bai, X., Wei, H.: Semi-definite programming-based method for security-constrained unit commitment with operational and optimal power flow constraints. IET Gener. Transm. Distrib. 3(2), 182-197 (2009)

3. Bai, X., Wei, H., Fujisawa, K., Wang, Y.: Semidefinite programming for optimal power flow problems. Electr. Power Energy Syst. 30, 383-392 (2008)

4. Bienstock, D., Chen, C., Muñoz, G.: Outer-product-free sets for polynomial optimization and oracle-based cuts. arXiv preprint arXiv:1610.04604 (2016)

5. Bienstock, D., Munoz, G.: On linear relaxations of OPF problems. arXiv preprint arXiv:1411.1120 (2014)

6. Bose, S., Gayme, D.F., Chandy, K.M., Low, S.H.: Quadratically constrained quadratic programs on acyclic graphs with application to power flow. IEEE Trans. Control Netw. Syst. 2(3), 278-287 (2015)

7. Bose, S., Gayme, D.F., Low, S., Chandy, K.M.: Optimal power flow over tree networks. In: 49th Annual Allerton Conference on Communication, Control, and Computing (Allerton), pp. 1342-1348 (2011)

8. Bukhsh, W.A., Grothey, A., McKinnon, K., Trodden, P.: Local solutions of optimal power flow. IEEE Trans. Power Syst. 28(4), 4780-4788 (2013)

9. Cain, M.B., O'Neill, R.P., Castillo, A.: History of optimal power flow and formulations. http://www.ferc.gov/industries/electric/indus-act/market-planning/opf-papers/acopf-1-history-formulation-testing.pdf (2012)

10. Carpentier, J.: Contributions to the economic dispatch problem. Bull. Soc. Fr. Electr. 8(3), 431-447 (1962)

11. Chen, C., Atamtürk, A., Oren, S.S.: Bound tightening for the alternating current optimal power flow problem. IEEE Trans. Power Syst. PP(99), 1-8 (2015)

12. Chen, C., Atamtürk, A., Oren, S.S.: A spatial branch-and-cut method for nonconvex QCQP with bounded complex variables. Math. Program. 165, 549-577 (2017)

13. Coffrin, C., Gordon, D., Scott, P.: NESTA, The NICTA energy system test case archive. arXiv preprint arXiv:1411.0359 (2014)

14. Coffrin, C., Van Hentenryck, P.: A linear-programming approximation of AC power flows. INFORMS J. Comput. 26(4), 718-734 (2014)

15. Coffrin, C., Hijazi, H.L., Van Hentenryck, P.: The QC relaxation: a theoretical and computational study on optimal power flow. IEEE Trans. Power Syst. 31(4), 3008-3018 (2016)

16. Coffrin, C., Hijazi, H.L., Van Hentenryck, P.: Strengthening the SDP relaxation of AC power flows with convex envelopes, bound tightening, and valid inequalities. IEEE Trans. Power Syst. 32(5), 3549-3558 (2017)

17. Coffrin, C., Van Hentenryck, P.: A linear-programming approximation of AC power flows. INFORMS J. Comput. 26(4), 718-734 (2014)

18. Dey, S.S., Gupte, A.: Analysis of MILP techniques for the pooling problem. Oper. Res. 63(2), 412-427 (2015)

19. Frank, S., Steponavice, I., Rebennack, S.: Optimal power flow: a bibliographic survey I—formulations and deterministic methods. Energy Syst. 3(3), 221-258 (2012)

20. Frank, S., Steponavice, I., Rebennack, S.: Optimal power flow: a bibliographic survey II— nondeterministic and hybrid methods. Energy Syst. 3(3), 259-289 (2012)

21. Fukuda, M., Kojima, M., Murota, K., Nakata, K.: Exploiting sparsity in semidefinite programming via matrix completion I: general framework. SIAM J. Optim. 11(3), 647-674 (2001)

22. Gupte, A., Ahmed, S., Dey, S.S., Cheon, M.-S.: Relaxations and discretizations for the pooling problem. J. Glob. Optim. 67(3), 631-669 (2017)

23. Hijazi, H., Coffrin, C., Van Hentenryck, P.: Polynomial SDP cuts for optimal power flow. In: 2016 Power Systems Computation Conference (PSCC), pp. 1-7 (June 2016)

24. Hijazi, H.L., Coffrin, C., Van Hentenryck, P.: Convex quadratic relaxations of mixed-integer nonlinear programs in power systems. Technical Report, NICTA, Canberra, ACT Australia (2013)

25. Hillestad, R.J., Jacobsen, S.E.: Linear programs with an additional reverse convex constraint. Appl. Math. Optim. 6(1), 257-269 (1980)

26. Horn, R.A., Johnson, C.R.: Matrix Analysis, 2nd edn. Cambridge University Press, Cambridge (2013)

27. Jabr, R.A.: Radial distribution load flow using conic programming. IEEE Trans. Power Syst. 21(3), 1458-1459 (2006)

28. Jabr, R.A.: Optimal power flow using an extended conic quadratic formulation. IEEE Trans. Power Syst. 23(3), 1000-1008 (2008)

29. Jabr, R.A.: Exploiting sparsity in SDP relaxations of the OPF problem. IEEE Trans. Power Syst. 27(2), 1138-1139 (2012)

30. Jabr, R.A., Coonick, A.H., Cory, B.J.: A primal-dual interior point method for optimal power flow dispatching. IEEE Trans. Power Syst. 17(3), 654-662 (2002)

31. Josz, C., Maeght, J., Panciatici, P., Gilbert, J.C.: Application of the moment-sos approach to global optimization of the OPF problem. IEEE Trans. Power Syst. 30(1), 463-470 (2015)

32. Kocuk, B.: Global Optimization Methods for Optimal Power Flow and Transmission Switching Problems in Electric Power Systems. PhD thesis, Georgia Institute of Technology (2016)

33. Kocuk, B., Dey, S.S., Sun, X.A.: Strong SOCP relaxations for the optimal power flow problem. Oper. Res. 64(6), 1176-1196 (2016)

34. Kocuk, B., Dey, S.S., Sun, X.A.: Inexactness of SDP relaxation and valid inequalities for optimal power flow. IEEE Trans. Power Syst. 31(1), 642-651 (2016)

35. Lavaei, J., Low, S.H.: Zero duality gap in optimal power flow problem. IEEE Trans. Power Syst. 27(1), 92-107 (2012)

36. Madani, R., Ashraphijuo, M., Lavaei, J.: OPF Solver Guide (2014). http://ieor.berkeley.edu/~lavaei/ Software.html

37. Madani, R., Ashraphijuo, M., Lavaei, J.: Promises of conic relaxation for contingency-constrained optimal power flow problem. Allerton (2014)

38. Madani, R., Sojoudi, S., Lavaei, J.: Convex relaxation for optimal power flowproblem: Mesh networks. In: Asilomar Conference on Signals, Systems, and Computers (ACSSC), pp. 1375-1382 (2013)

39. Madani, R., Sojoudi, S., Lavaei, J.: Convex relaxation for optimal power flow problem: Mesh networks. IEEE Trans. Power Syst. 30(1), 199-211 (2015)

40. McCormick, G.P.: Computability of global solutions to factorable nonconvex programs: part I—convex underestimating problems. Math. Program. 10(1), 147-175 (1976)

41. Misener, R., Thompson, J.P., Floudas, C.A.: Apogee: global optimization of standard, generalized, and extended pooling problems via linear and logarithmic partitioning schemes. Comput. Chem. Eng. 35(5), 876-892 (2011)

42. Molzahn, D.K., Hiskens, I.A.: Sparsity-exploiting moment-based relaxations of the optimal power flow problem. IEEE Trans. Power Syst. 30(6), 3168-3180 (2015)

43. Molzahn, D.K., Holzer, J.T., Lesieutre, B.C., DeMarco, C.L.: Implementation of a large-scale optimal power flow solver based on semidefinite programming. IEEE Trans. Power Syst. 28(4), 3987-3998 (2013)

44. Momoh, J.A., El-Hawary, M.E., Adapa, R.: A review of selected optimal power flow literature to 1993 part I: nonlinear and quadratic programming approaches. IEEE Trans. Power Syst. 14(1), 96-104 (1999)

45. Momoh, J.A., El-Hawary, M.E., Adapa, R.: A review of selected optimal power flow literature to 1993 part II: Newton, linear programming and interior point methods. IEEE Trans. Power Syst. 14(1), 105-111 (1999)

46. MOSEK ApS. MOSEK Optimizer API for .NET manual. Version 8.1 (2017)

47. Nakata, K., Fujisawa, K., Fukuda, M., Kojima, M., Murota, K.: Exploiting sparsity in semidefinite programming via matrix completion II: implementation and numerical results. Math. Program. 95(2), 303-327 (2003)

48. Nesterov, Y., Wolkowicz, H., Ye, Y.: Semidefinite programming relaxations of nonconvex quadratic optimization. In: Wolkowicz, H., Saigal, R., Vandenberghe, L. (eds.) Handbook of Semidefinite Programming. International Series in Operations Research & Management Science, vol. 27, pp. 361-419. Springer, Boston (2000)

49. Phan, D.T.: Lagrangian duality and branch-and-bound algorithms for optimal power flow. Oper. Res. 60(2), 275-285 (2012)

50. Qualizza, A., Belotti, P., Margot, F.: Linear programming relaxations of quadratically constrained quadratic programs. In: Lee, J., Leyffer, S. (eds.) Mixed Integer Nonlinear Programming, pp. 407- 426. Springer, New York (2012)

51. Sojoudi, S., Lavaei, J.: Physics of power networks makes hard optimization problems easy to solve. In: IEEE Power and Energy Society General Meeting, pp. 1-8 (2012)

52. Tawarmalani, M., Richard, J.P.P.: Decomposition Techniques in Convexification of Inequalities. Technical Report. Working paper (2013)

53. Tawarmalani, M., Sahinidis, N.V.: Convexification and Global Optimization in Continuous and Mixed-Integer Nonlinear Programming: Theory, Algorithms, Software, and Applications, vol. 65. Springer, New York (2002)

54. Tawarmalani, M., Sahinidis, N.V.: A polyhedral branch-and-cut approach to global optimization. Math. Program. 103, 225-249 (2005)

55. Taylor, J.A.: Convex Optimization of Power Systems. Cambridge University Press, Cambridge (2015)

56. Torres, G.L., Quintana, V.H.: An interior-point method for nonlinear optimal power flow using voltage rectangular coordinates. IEEE Trans. Power Syst. 13(4), 1211-1218 (1998)

57. Wang, H., Murillo-Sánchez, C.E., Zimmerman, R.D., Thomas, R.J.: On computational issues of market based optimal power flow. IEEE Trans. Power Syst. 22(3), 1185-1193 (2007)

58. Wu, Y., Debs, A.S., Marsten, R.E.: A direct nonlinear predictor-corrector primal-dual interior point algorithm for optimal power flows. IEEE Trans. Power Syst. 9(2), 876-883 (1994)

59. Zhang, B., Tse, D.: Geometry of feasible injection region of power networks. In: 2011 49th Annual Allerton Conference on Communication, Control, and Computing (Allerton), pp. 1508-1515 (Sept 2011)

60. Zimmerman, R.D., Murillo-Sanchez, C.E., Thomas, R.J.: MATPOWER: steady-state operations, planning, and analysis tools for power systems research and education. IEEE Trans. Power Syst. 26(1), 12-19 (2011)