# 3 Action Minimizing Problems via Parametric Pushforwards

## Figure caption (what the figure must convey)

Figure 1: Visualization of our framework. (a) Illustrates the three main components: the space of probability densities ${ \mathcal { P } } ( \mathbb { R } ^ { d } )$ (top), the admissible parameter space $\Theta \subseteq \mathbb { R } ^ { d }$ (left), and the sampling space $\mathbb { R } ^ { d }$ containing an obstacle (right). (b) and (c) depict the pushforwards of the optimized control points $( T _ { \theta _ { i } } ) _ { \# } \lambda$ for $i = 0 , \ldots , K$ and the continuous spline trajectory $( T _ { \theta ( t ) } ) _ { \# } \lambda$ , respectively. Time is color-coded, with red indicating $t = 0$ and yellow indicating $t = 1$ .

## Method section

# 3 Action Minimizing Problems via Parametric Pushforwards

# 3.1 Projection of the action-minimizing problem to the parametric setting

To motivate our framework, we begin by revisiting an alternative formulation of the classical Wasserstein-2 distance defined in (3). Given $x , y ~ \in ~ \mathbb { R } ^ { d }$ , define the set of admissible paths $\Gamma ( x , y ) : = \left\{ \gamma ( t ) \in C ^ { 1 } ( [ 0 , 1 ] , \mathbb { R } ^ { d } ) : \gamma ( 0 ) = x , \gamma ( 1 ) = y \right\}$ . Then the classical formula

$$
\| x - y \| ^ { 2 } = \operatorname* { i n f } _ { \gamma ( t ) \in \Gamma ( x , y ) } \int _ { 0 } ^ { 1 } \| \gamma ^ { \prime } ( t ) \| ^ { 2 } d t ,
$$

allows us to write the Wasserstein-2 distance as

$$
W _ { 2 } ^ { 2 } ( \rho _ { 0 } , \rho _ { 1 } ) = \operatorname* { i n f } _ { \substack { \pi \in \Pi ( \rho _ { 0 } , \rho _ { 1 } ) } } \int _ { \mathbb { R } ^ { d } \times \mathbb { R } ^ { d } } \operatorname* { i n f } _ { \substack { \gamma ( t ) \in \Gamma ( x , y ) } } \int _ { 0 } ^ { 1 } \| \gamma ^ { \prime } ( t ) \| ^ { 2 } d t d \pi ( x , y ) .
$$

In other words, one first chooses a coupling $\pi$ between the endpoints and then pays, for each pair $( x , y )$ , the minimal kinetic energy needed to drive a particle from $x$ to $y$ . Our framework adopts exactly this viewpoint: we cast the dynamic optimization in (6) as a static coupling problem whose cost is still evaluated via a dynamic (least-action) criterion.

For generalized action-minimizing problems, the action of a path is

$$
\mathcal { A } ( \gamma ) = \mathbb { E } _ { x \sim \rho _ { 0 } } \left[ \int _ { 0 } ^ { 1 } \left. \frac { d } { d t } \gamma _ { t } ( x ) \right. ^ { 2 } d t \right] + \int _ { 0 } ^ { 1 } F ( \rho _ { \gamma _ { t } } ) d t .
$$

We make the following restrictions to guarantee the existence of the density in all the trajectories of a coupling. Define the set

$$
\mathcal { T } _ { \rho _ { 0 } , \rho _ { 1 } } = \{ T : \mathbb { R } ^ { d }  \mathbb { R } ^ { d } : T \mathrm { ~ d i f f e o m o r p h i c } , T _ { \# } ( \rho _ { 0 } ) = \rho _ { 1 } , \det ( D T ) > 0 \} .
$$

Since the $\rho _ { 0 }$ and $\rho _ { 1 }$ have densities, the Monge map $T ^ { * }$ is a diffeomorphism that satisfies $\operatorname* { d e t } ( D T ) > 0$ [4] and the set $\dot { \mathcal { T } } _ { \rho _ { 0 } , \rho _ { 1 } } \neq \emptyset$ . If $T \in \mathcal { T } _ { \rho _ { 0 } , \rho _ { 1 } }$ then it is smoothly isotopic to the identity $i d$ , see Lemma 2, Chapter 6 [7]. By the definition of diffeomorphism being smoothly isotopic, for maps $T \in \mathcal { T } _ { \rho _ { 0 } , \rho _ { 1 } }$ , the set $\Gamma ( \pi )$ consisting of the flow maps $\gamma \in C ^ { 1 } ( [ 0 , 1 ] \times \mathbb { R } ^ { d } , \mathbb { R } ^ { d } )$ , such that $\gamma _ { t } ( x ) : = \gamma ( t , x )$ describes the position at time $t$ of a particle starting at $x$ , i.e., $\gamma _ { 0 } ( x ) = x$ , $\gamma _ { t } ( \cdot )$ is diffeomorphic for each $t \in [ 0 , 1 ]$ , and $( \gamma _ { 0 } , \gamma _ { 1 } ) _ { \# } \rho _ { 0 } = \pi$ is non-empty. We also define the set of couplings

$$
\tilde { \Pi } = \{ \pi \in \Pi ( \rho _ { 0 } , \rho _ { 1 } ) : \pi = ( i d , T _ { \pi } ) _ { \# } ( \rho _ { 0 } ) \mathrm { f o r } \mathrm { s o m e } \operatorname* { m a p } T _ { \pi } \in \mathcal { T } _ { \rho _ { 0 } , \rho _ { 1 } } \} .
$$

accumulated potential over the evolving density path. The cost associated with a coupling $\pi \in { \tilde { \Pi } }$ is then defined as

$$
c ( \pi ) = \operatorname* { i n f } _ { \gamma \in \Gamma ( \pi ) } \mathcal { A } ( \gamma ) .
$$

Our primary objective is the following action-minimizing problem:

$$
\operatorname* { i n f } _ { \pi \in \tilde { \Pi } ( \rho _ { 0 } , \rho _ { 1 } ) } c ( \pi ) = \operatorname* { i n f } _ { \pi \in \tilde { \Pi } ( \rho _ { 0 } , \rho _ { 1 } ) } \operatorname* { i n f } _ { \gamma \in \Gamma ( \pi ) } \mathcal { A } ( \gamma ) .
$$

To the best of our knowledge, this formulation is novel. While related ideas appear in [29] and [32], those works are limited to linear potentials or “lifted” Lagrangians. In contrast, our formulation includes internal and interaction energy terms, which significantly alter the structure of the problem. In particular, the cost of each particle trajectory depends not only on its velocity and position, but also on the global density path $\rho _ { t }$ .

The following theorem, whose proof can be found in Appendix B, establishes the equivalence between the dynamic and static formulations given in Equations (6) and (11), respectively.

Theorem 1. The dynamic formulation in Equation (6) is equivalent to the static formulation in Equation (11).

With these definitions in place, we now formulate the action-minimizing problem from a parametric perspective. Let the parameter space $\Theta$ , the parametric map $T$ , and the reference density $\lambda$ be fixed. Define the set of admissible boundary parameters as

$$
\begin{array} { r } { \Theta _ { 0 } ^ { 1 } = \left\{ ( \theta _ { 0 } , \theta _ { 1 } ) \in \mathbb { R } ^ { D } \times \mathbb { R } ^ { D } : ( T _ { \theta _ { i } } ) _ { \# } \lambda = \rho _ { i } , i = 0 , 1 \right\} . } \end{array}
$$

Given a parameter curve with boundary condition $\begin{array} { r } { \theta _ { 0  1 } \in \Theta _ { 0  1 } : = \{ \theta _ { 0  1 } \in C ^ { 1 } ( [ 0 , 1 ] , \Theta ) : \theta ( 0 ) = } \end{array}$ $\theta _ { 0 } , \theta ( 1 ) { \overset { \cdot } { = } } \theta _ { 1 } \}$ , we define its action (by slight abuse of notation) as

$$
\mathcal { A } ( \theta _ { 0 \to 1 } ) : = \mathbb { E } _ { z \sim \lambda } \left[ \int _ { 0 } ^ { 1 } \left. \frac { d } { d t } T _ { \theta ( t ) } ( z ) \right. ^ { 2 } d t \right] + \int _ { 0 } ^ { 1 } F ( ( T _ { \theta ( t ) } ) _ { \# } \lambda ) d t ,
$$

where $T _ { \theta ( t ) } ( z )$ denotes the transported trajectory at $t$ of a particle $z$ drawn from the reference distribution with density $\lambda$ . The corresponding parametric action-minimization problem is given by:

$$
\operatorname* { i n f } _ { ( \theta _ { 0 } , \theta _ { 1 } ) \in \Theta _ { 0 } ^ { 1 } \theta _ { 0 }  1 } \operatorname* { i n f } _ { \in \Theta _ { 0 }  1 } \mathcal { A } ( \theta _ { 0  1 } ) .
$$

This formulation parallels the coupling-based problem in Equation (11) but operates directly in the parameter space of the transport maps.

While [16] explored the Lagrangian formulation of Equation (6) in parameter space from a theoretical perspective, our approach in Equation (13) introduces an alternative formulation based on coupling costs. This perspective not only offers conceptual clarity but also lends itself naturally to numerical implementation.

Motivated by [20], we employ cubic Hermite spline approximation of the parameter curve $\theta _ { 0 \to 1 }$ in solving the optimization problem (13). The following theorem provides an estimate for the error introduced in the objective action. The full set of assumptions and proof are provided in Appendix $\textrm { C }$

Theorem 2. Let $\theta _ { 0 \to 1 }$ be a parameter curve with $l \geq 1$ continuous derivatives, and let $\tilde { \theta } _ { 0 \to 1 }$ be its cubic Hermite spline approximation using $K$ uniformly spaced control (collocation) points. Then the error in the action satisfies $| A [ \theta _ { 0  1 } ] - A [ \tilde { \theta } _ { 0  1 } ] | = O ( h ^ { \kappa - 1 } )$ , where $\kappa : = \operatorname* { m i n } ( l , 4 )$ .

While action-minimizing curves can be computed analytically or via numerical integration for simple parametric families (e.g., affine maps) and linear potentials (see [33]), such formulations are inherently limited in expressivity. To overcome this, we adopt Neural ODEs [9] as flexible and expressive parametric maps for modeling complex density dynamics.

# 3.2 Pushforward map via Neural ODE

Neural Ordinary Differential Equations (Neural ODEs) [9] define continuous-time transformations via parameterized differential equations:

$$
\frac { d \psi ( \tau , z ) } { d \tau } = v _ { \theta } ( \tau , \psi ( \tau , z ) ) , \quad \psi ( 0 , z ) = z \sim \lambda ,
$$

where $v _ { \theta } : [ 0 , 1 ] \times \mathbb { R } ^ { d } \to \mathbb { R } ^ { d }$ is a neural network parameterized by $\theta , \lambda$ is typically a standard normal distribution, and $\tau$ denotes the ODE time variable. The resulting transport map is defined as:

$$
T _ { \theta } ( z ) = z + \int _ { 0 } ^ { 1 } v _ { \theta } ( \tau , \psi ( \tau , z ) ) d \tau .
$$

We adopt Neural ODEs as parametric maps due to their ability to support efficient computation of both the entropy $\log ( \rho )$ and the score $\nabla _ { x } \log ( \rho )$ through auxiliary ODE systems [35]. Details of these complementary entropy and score equations are provided in Appendix D.

# 3.3 Optimization framework

The static formulation (13) defines a bilevel optimization problem: the boundary conditions ensure feasibility by satisfying $( T _ { \theta _ { i } } ) _ { \# } \lambda = \rho _ { i } , i = 0 , 1$ . The curve $\theta _ { 0 \to 1 }$ minimizes the action and determines the coupling cost. From the perspective of the spline control points $\{ \theta _ { t _ { i } } \} _ { i = 0 } ^ { K + 1 }$ , the boundary parameters are $\theta _ { 0 } , \theta _ { 1 }$ , while the interior path is defined by $\{ \theta _ { t _ { i } } \} _ { i = 1 } ^ { K }$ . This motivates our optimization strategy:

Step 1: Initialization. First, initialize the boundary parameters $\theta _ { 0 }$ and $\theta _ { 1 }$ such that $( T _ { \theta _ { i } } ) _ { \# } \lambda$ are good approximations of $\rho _ { i }$ for $i = 0 , 1$ . We employ Flow Matching (FM) for its efficiency. We in general consider this step outside of the main algorithm. In Table 1 we include in the last column the FM training times. A parameter can be used for any functional, so once a boundary parameter has been obtained, it can be reused across multiple problems, see Appendix F.1.2. Second, initialize the control points $\{ \theta _ { t _ { i } } \} _ { i = 1 } ^ { K }$ as the linear interpolation of $\theta _ { 0 }$ and $\theta _ { 1 }$ . Then run a few iterations of path optimization with $F ( \rho ) = 0$ . In Appendix F.1.1 and Appendix F.2, we show the computational advantages of each part of the initialization step.

Step 2: Path optimization. Perform a gradient-based path optimization to update the interior control points $\{ \theta _ { t _ { i } } \} _ { i = 1 } ^ { K }$ to minimize the action (12), while keeping the boundary parameters fixed, see details in Algorithm 1. The action functional (12) is evaluated using the trapezoidal rule with $N$ time steps and $M$ Monte Carlo samples. The gradient is computed using automatic differentiation. See Algorithm 1

Step 3: Boundary/coupling optimization. Optimize the boundary parameters $( \theta _ { 0 } , \theta _ { 1 } )$ while keeping the interior spline control points $\{ \theta _ { t _ { i } } \} _ { i = 1 } ^ { K }$ fixed, see details in Algorithm 2. Specifically, we formulate this as a penalized optimization problem:

$$
\operatorname* { m i n } _ { \theta _ { 0 } , \theta _ { 1 } \in \Theta } \mathbb { E } _ { z \sim \lambda } [ \sum _ { i = 0 } ^ { 1 } \alpha _ { i } L ( ( T _ { \theta _ { i } } ) _ { \# } \lambda , \rho _ { i } ) ] + \mathcal { A } [ \theta _ { 0  1 } ] .
$$

Here $L$ is a dissimilarity metric between distributions, for which we use the FM loss function. The weights $\alpha _ { i }$ , $i = 0 , 1$ , balance boundary accuracy and coupling optimality. The action $\boldsymbol { \mathcal { A } } [ \boldsymbol { \theta } _ { 0  1 } ]$ (12) is added as a penalty term, which is estimated at the current control points, see Algorithm 2

We repeat the optimizations of step 2 and step 3 alternatively until convergence, producing both an optimal coupling and a minimal-action path between $\rho _ { 0 }$ and $\rho _ { 1 }$ , see Algorithm 3. Observe as long as the action is lower bounded, step 2 will converge to a local minimum. The dissimilarity is assumed to be nonnegative, thus step 3 also converges to a local minimum.
