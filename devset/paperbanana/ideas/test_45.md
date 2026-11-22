# 4 Continuous Simplicial Neural Network

## Figure caption (what the figure must convey)

Figure 2: The PDE-based signal evolution on a simplicial complex, governed by independent diffusion processes on the lower and upper Hodge Laplacians and a coupled process integrating both spaces. The colors in the simplicial complexes represent the values of the underlying simplicial signals.

## Method section

# Continuous Simplicial Neural Networks

Aref Einizade LTCI, Télécom Paris Institut Polytechnique de Paris aref.einizade@telecom-paris.fr

Dorina Thanou EPFL, Lausanne, Switzerland dorina.thanou@epfl.ch

Fragkiskos D. Malliaros CentraleSupélec, Inria Université Paris-Saclay fragkiskos.malliaros@centralesupelec.fr

Jhony H. Giraldo LTCI, Télécom Paris Institut Polytechnique de Paris jhony.giraldo@telecom-paris.fr

# Abstract

Simplicial complexes provide a powerful framework for modeling higher-order interactions in structured data, making them particularly suitable for applications such as trajectory prediction and mesh processing. However, existing simplicial neural networks (SNNs), whether convolutional or attention-based, rely primarily on discrete filtering techniques, which can be restrictive. In contrast, partial differential equations (PDEs) on simplicial complexes offer a principled approach to capture continuous dynamics in such structures. In this work, we introduce continuous simplicial neural network (COSIMO), a novel SNN architecture derived from PDEs on simplicial complexes. We provide theoretical and experimental justifications of COSIMO’s stability under simplicial perturbations. Furthermore, we investigate the over-smoothing phenomenon—a common issue in geometric deep learning—demonstrating that COSIMO offers better control over this effect than discrete SNNs. Our experiments on real-world datasets demonstrate that COSIMO achieves competitive performance compared to state-of-the-art SNNs in complex and noisy environments. The implementation codes are available in https://github.com/ArefEinizade2/COSIMO.

# 4 Continuous Simplicial Neural Network

Discrete SNNs provide flexibility in filtering simplicial signals through lower and upper projections. However, their information propagation remains fixed for each polynomial order, limiting adaptability. In this section, we introduce COSIMO, which enables a dynamic receptive field in each convolutional operation. We begin by formulating the PDEs that govern physics-informed dynamics over simplicial complexes. Next, we define the fundamental operations of COSIMO as the solutions to these PDEs. Finally, we provide a rigorous stability analysis of COSIMO, showing its robustness to topological perturbations in simplicial complexes.

# 4.1 PDEs in Simplicial Complexes

Our set of PDEs is inspired by heat diffusion on simplicial complexes, providing a natural extension of discrete SNNs. Intuitively, performing heat diffusion over the decoupled Hodge Laplacians enables information propagation at different rates within the continuous domain of the simplicial complex. This parallels the case in graphs [19], where continuous GNN formulations have been shown to generalize certain discrete GNNs [36], opening new possibilities for architectural design.

In our framework, considering both joint diffusion on $s ^ { k }$ and independent diffusion on $s ^ { k - 1 }$ and $s ^ { k + 1 }$ allows for greater flexibility in modeling complex relationships. By enabling these dynamics to evolve at different rates, we can better adapt to the underlying topology. Motivated by these considerations, we model simplicial heat diffusion using a system of PDEs on the Hodge Laplacians. Let $t _ { d }$ and $t _ { u }$ be the time variables governing the dynamics in the lower and upper Laplacians, respectively. We define these dynamics through the following system of PDEs:

Figure 2: The PDE-based signal evolution on a simplicial complex, governed by independent diffusion processes on the lower and upper Hodge Laplacians and a coupled process integrating both spaces. The colors in the simplicial complexes represent the values of the underlying simplicial signals.

Independent lower dynamics: The signal evolution in the lower space follows a heat diffusion process:

$$
\frac { \partial \mathbf { x } _ { k , d } ( t _ { d } ) } { \partial t _ { d } } = - \mathbf { L } _ { k , d } \mathbf { x } _ { k , d } ( t _ { d } ) .
$$

Independent upper dynamics: Similarly, the signal in the upper space evolves according to:

$$
\frac { \partial \mathbf { x } _ { k , u } ( t _ { u } ) } { \partial t _ { u } } = - \mathbf { L } _ { k , u } \mathbf { x } _ { k , u } ( t _ { u } ) .
$$

Joint dynamics: The interaction between the lower and upper spaces is captured by:

$$
\frac { \partial \mathbf { x } _ { k } ( t _ { d } , t _ { u } ) } { \partial t _ { d } } + \frac { \partial \mathbf { x } _ { k } ( t _ { d } , t _ { u } ) } { \partial t _ { u } } = - \mathbf { L } _ { k , d } \mathbf { x } _ { k } ( t _ { d } , \infty ) - \mathbf { L } _ { k , u } \mathbf { x } _ { k } ( \infty , t _ { u } ) ,
$$

where $\begin{array} { r } { \mathbf { x } _ { k } ( t _ { d } , \infty ) = \operatorname* { l i m } _ { t _ { u }  \infty } \mathbf { x } _ { k } ( t _ { d } , t _ { u } ) } \end{array}$ and $\begin{array} { r } { \mathbf { x } _ { k } ( \infty , t _ { u } ) = \operatorname* { l i m } _ { t _ { d }  \infty } \mathbf { x } _ { k } ( t _ { d } , t _ { u } ) } \end{array}$ state marginal stable solutions in upper and lower subspaces.

Integrated dynamics: The final solution by integration of the independent and joint dynamics is as:

$$
\begin{array} { r } { { \bf x } _ { k } ( t _ { d } , t _ { u } ) = { \bf x } _ { k , d } ( t _ { d } ) + { \bf x } _ { k } ( t _ { d } ) + { \bf x } _ { k } ( t _ { u } ) + { \bf x } _ { k , u } ( t _ { u } ) . } \end{array}
$$

These dynamics describe the information flow across different simplicial levels, ensuring a principled integration of independent and coupled dynamics. Refer to Fig. 2 for a visual representation on $\boldsymbol { s } ^ { 2 }$ .

Remark 4.1. With $t _ { d } = t _ { u } = t$ , the joint dynamic PDE in (7) turns into $\begin{array} { r } { \frac { \partial \mathbf { x } _ { k } ( t ) } { \partial t } = - \mathbf { L } _ { k , d } \mathbf { x } _ { k } ( t ) \_ = } \end{array}$ $\mathbf { L } _ { k , u } \mathbf { x } _ { k } ( t )$ , and its steady state solution, $\mathbf { L } _ { k } \mathbf { x } _ { k } = \mathbf { 0 }$ , lies in the kernel space of $\mathbf { L } _ { k }$ [18], justifying the need for independent lower and upper Hodge-aware PDEs.

# 4.2 COSIMO as a Solution to the Simplicial PDEs

We propose COSIMO as a solution to the descriptive sets of PDEs introduced in Section 4.1.

Proposition 4.2. The solution to the descriptive sets of PDEs in Section 4.1 is given by:

$$
\begin{array} { r } { \mathbf { x } _ { k } ^ { \prime } ( t _ { d } , t _ { u } ) = \overbrace { e ^ { - t _ { d } \mathbf { L } _ { k , d } } \mathbf { x } _ { k , d } ( 0 ) } ^ { \mathbf { x } _ { k , d } ( t _ { d } ) } \overbrace { e ^ { - t _ { u } \mathbf { L } _ { k , u } } \mathbf { x } _ { k , u } ( 0 ) } ^ { \mathbf { x } _ { k , u } ( t _ { u } ) } + \overbrace { e ^ { - t _ { u } \mathbf { L } _ { k , u } } \mathbf { x } _ { k , u } ( 0 ) } ^ { \mathbf { x } _ { k } ( t _ { d } , t _ { u } ) } + \overbrace { e ^ { - t _ { u } \mathbf { L } _ { k , d } } \mathbf { x } _ { k } ( 0 , 0 ) + e ^ { - t _ { u } \mathbf { L } _ { k , u } } \mathbf { x } _ { k } ( 0 , 0 ) } ^ { \mathbf { x } _ { k } ( t _ { d } , t _ { u } ) } , } \end{array}
$$

where $\mathbf { x } _ { k , d } ( 0 ) , \mathbf { x } _ { k , u } ( 0 )$ , and $\mathbf { x } _ { k } ( 0 , 0 )$ are the initial conditions for the PDEs.

Using (9) and extending the solution to the multidimensional case, we propose the $l$ -th layer of COSIMO as (considering $\sigma ( \cdot )$ as a nonlinearity and $\{ \mathbf { X } _ { k } ^ { 0 } , \mathbf { X } _ { k , d } ^ { 0 } , \mathbf { X } _ { k , u } ^ { 0 } \}$ as the initial conditions):

$$
\mathbf { X } _ { k } ^ { l } = \sigma \Bigl ( e ^ { - t _ { d } \mathbf { L } _ { k , d } } \mathbf { X } _ { k , d } ^ { l - 1 } \boldsymbol { \Theta } _ { k , d } ^ { l } + e ^ { - t _ { u } \mathbf { L } _ { k , u } } \mathbf { X } _ { k , u } ^ { l - 1 } \boldsymbol { \Theta } _ { k , u } ^ { l } + e ^ { - t _ { d } \mathbf { L } _ { k , d } } \mathbf { X } _ { k } ^ { l - 1 } \boldsymbol { \Psi } _ { k , d } ^ { l } + e ^ { - t _ { u } \mathbf { L } _ { k , u } } \mathbf { X } _ { k } ^ { l - 1 } \boldsymbol { \Psi } _ { k , u } ^ { l } \Bigr ) ,
$$

where $\{ \mathbf { e } _ { k , d } ^ { l } , \mathbf { e } _ { k , u } ^ { l } , \Psi _ { k , d } ^ { l } , \Psi _ { k , u } ^ { l } \}$ are learnable linear projections in $\mathbb { R } ^ { F _ { l - 1 } \times F _ { l } }$ .

Remark 4.3. One possible approach to make our model more expressive is the aggregation of $M$ learnable branches. Let $f _ { k , l } ^ { ( m ) } \left( { \mathbf { X } } ; t , \Theta , \Psi \right)$ be the $m$ -th branch of layer $l$ as the right-hand side of the COSIMO model in (10), where $\{ \boldsymbol { \Theta } _ { k , d } ^ { l , ( m ) } , \boldsymbol { \Theta } _ { k , u } ^ { l , ( m ) } \}$ , and $\Psi ^ { ( m ) } = \{ \Psi _ { k , d } ^ { l , ( m ) } , \Psi _ { k , u } ^ { l , ( m ) } \}$ $\mathbf { X } = \{ \mathbf { X } _ { k } ^ { 0 } , \mathbf { X } _ { k , d } ^ { 0 } , \mathbf { X } _ { k , u } ^ { 0 } \}$ k k. Consi d k,ering $\mathtt { A G G } ( . )$ , $t ^ { ( m ) } = \{ t _ { d } ^ { ( m ) } , t _ { u } ^ { ( m ) } \}$ d as a well-defined aggregation , $\Theta ^ { ( m ) } = $ function, e.g., a multilayer perceptron, the output for the $l$ -th layer can be stated as:

$$
\mathbf { X } _ { k } ^ { l } = \mathtt { A G G } ( \{ f _ { k , l } ^ { ( m ) } ( \mathbf { X } ; t , \Theta , \Psi ) \} _ { m = 1 } ^ { M } ) .
$$

# 4.3 Computational Complexity of COSIMO

For the efficient implementation of exponential Hodge filters, we benefit from the eigenvalue decomposition (EVD) of the Hodge Laplacians [37, 21]. Precisely, for a Laplacian $\mathbf { L } \in \mathbf { \mathbb { R } } ^ { N \times N }$ with the eigenvalues $\lambda _ { 0 } = 0 \le \lambda _ { 1 } \le . . . \le \lambda _ { N - 1 }$ , after performing EVD, $\mathbf { L } = \mathbf { \bar { V } } \mathbf { \Lambda } \mathbf { \Lambda } \mathbf { V } ^ { \top }$ , the exponential Laplacian filtering on input $\mathbf { X } \in \mathbb { R } ^ { N \times F }$ and learnable weight $\mathbf { W } \in \mathbb { R } ^ { F \times F ^ { \prime } }$ can be implemented as:

$$
e ^ { - t \mathbf { L } } \mathbf { X } \mathbf { W } \approx \mathbf { V } ^ { ( K ) } ( [ \tilde { \boldsymbol { \lambda } } ^ { ( K ) } | . . . | \tilde { \boldsymbol { \lambda } } ^ { ( K ) } ] \odot ( \mathbf { V } ^ { ( K ) ^ { \top } } \mathbf { X } ) ) \mathbf { W } ,
$$

$\tilde { \lambda } : = e ^ { - t \lambda ^ { ( K ) } } = ( e ^ { - t \lambda _ { N - 1 } } , \ldots , e ^ { - t \lambda _ { N - K } } ) ^ { \top }$ , and $\mathbf { V } ^ { ( K ) } \in \mathbb { R } ^ { N \times K }$ is built by choosing the $K$ most dominant eigenvalue-eigenvector pairs of $\mathbf { L }$ , and $\odot$ states the element-wise multiplication. As $K$ gets closer to $N$ , the estimation is more accurate. Using the implementation in (12), the computational complexity of the EVD decreases from $\mathcal { O } ( N ^ { 3 } )$ to $\mathcal { \bar { O } } ( K N ^ { 2 } )$ . Thus, the computational complexity of calculating the Hodge-aware exponential Hodge filters in (9) can be reduced from $\mathcal { O } ( | \mathcal { X } _ { k } | ^ { 3 } )$ to $\mathcal { O } ( \vert \mathcal { X } _ { k } \vert ^ { 2 } ( K _ { k } ^ { ( d ) } + K _ { k } ^ { ( u ) } + K _ { k } ) )$ , where $K _ { k } ^ { ( d ) } , K _ { k } ^ { ( u ) }$ , and $K _ { k }$ are the most dominant eigenvalue-eigenvectors of $\mathbf { L } _ { k , d }$ , $\mathbf { L } _ { k , u }$ , and $\mathbf { L } _ { k }$ , respectively. The empirical analysis regarding the trade-off on runtime, computational complexity, and performance is presented in the Appendix I.

# 4.4 Stability Analysis

Here, we study the robustness of our model against simplicial perturbations. We model these perturbations as structural inaccuracies in the incidence matrices, given by the additive error models $\mathbf { \bar { B } } _ { k } = \mathbf { B } _ { k } + \mathbf { E } _ { k }$ and $\tilde { \mathbf { B } } _ { k + 1 } = \mathbf B _ { k + 1 } + \mathbf E _ { k + 1 }$ , where $\| \mathbf { E } _ { k } \| \le \epsilon _ { k }$ and $\| \mathbf { E } _ { k + 1 } \| \le \epsilon _ { k + 1 }$ represent the perturbation errors. Building upon these additive models on the continuous simplicial filtering operations in (9), the following theorem bounds the COSIMO’s stability:

Theorem 4.4. Given the additive simplicial perturbation models $\tilde { \mathbf { B } } _ { k } = \mathbf B _ { k } + \mathbf E _ { k }$ and $\tilde { \mathbf { B } } _ { k + 1 } =$ $\mathbf { B } _ { k + 1 } + \mathbf { E } _ { k + 1 }$ , where $\| \mathbf { E } _ { k } \| \leq \epsilon _ { k }$ and $\| \mathbf { E } _ { k + 1 } \| \leq \epsilon _ { k + 1 }$ , the error between true and perturbed targets in (9), i.e., $\delta _ { \mathbf { X } _ { k } } : = \| \tilde { \mathbf { X } } _ { k } ( t _ { d } , t _ { u } ) - \mathbf { X } _ { k } ( t _ { d } , t _ { u } ) \|$ , is bounded as:

$$
\begin{array} { r l } & { \mathbf { x } _ { k } \leq t _ { d } \delta _ { k , d } e ^ { t _ { d } \delta _ { k , d } } \left( \| \mathbf { x } _ { k , d } ( 0 ) \| + \| \mathbf { x } _ { k } ( 0 , 0 ) \| \right) + t _ { u } \delta _ { k , u } e ^ { t _ { u } \delta _ { k , u } } \left( \| \mathbf { x } _ { k , u } ( 0 ) \| + \| \mathbf { x } _ { k } ( 0 , 0 ) \| \right) , } \\ & { r e \delta _ { k , d } : = 2 \sqrt { \lambda _ { m a x } ( \mathbf { L } _ { k , d } ) } \epsilon _ { k } + \epsilon _ { k } ^ { 2 } , \delta _ { k , u } : = 2 \sqrt { \lambda _ { m a x } ( \mathbf { L } _ { k , u } ) } \epsilon _ { k + 1 } + \epsilon _ { k + 1 } ^ { 2 } . } \end{array}
$$

Theorem 4.4 shows how the robustness of the model is influenced by the maximum eigenvalues of $\mathbf { L } _ { k , d }$ and $\mathbf { L } _ { k , u }$ , as well as by the Hodge receptive fields $t _ { d }$ and $t _ { u }$ . Furthermore, the error bounds of $\epsilon _ { k }$ and $\epsilon _ { k + 1 }$ play a critical role in determining $\delta _ { k , d }$ and $\delta _ { k , u }$ , which ultimately control the stability. The following corollary simplifies Theorem 4.4 under the assumption of sufficiently small error bounds.

Corollary 4.5. When the error bounds $\epsilon _ { k }$ and $\epsilon _ { k + 1 }$ are sufficiently small, the error between the true and perturbed targets is given by $\delta _ { \mathbf { X } _ { k } } = \mathcal { O } ( \epsilon _ { k } ) + \mathcal { O } ( \epsilon _ { k + 1 } )$ .

Corollary 4.5 demonstrates stability of the proposed network against small simplicial perturbations, generalizing the stability results on the continuous GNNs [20].
