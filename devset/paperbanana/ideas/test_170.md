# 2.2 Normalization

## Figure caption (what the figure must convey)

Figure 1: Normalization layer placements in various architectures.

## Method section

# Normalization in Attention Dynamics

Nikita Karagodin1 Shu $\mathbf { G e ^ { 2 } }$ Yury Polyanskiy1 Philippe Rigollet2∗†

# Abstract

We study the effect of normalization schemes on token representations in deep transformers. Modeling their evolution as interacting particles on the sphere, we show that normalization acts as a form of speed regulation. This perspective enables a unified analysis of several schemes—including Post-LN, Pre-LN, Mix-LN, PeriLN, nGPT, and LN-Scaling—revealing how they influence clustering dynamics and representation collapse. Our framework clarifies how different schemes shape token representations across layers and provides a principled basis for comparing them, identifying Peri-LN as a particularly effective choice.

# 2.2 Normalization.

The Root Mean Squared (RMS) norm $\mathsf { N o r m } ( x ) = x / \| x \|$ of a token Zhang and Titov (2019) is a critical ingredient of all normalization schemes considered here.

Figure 1: Normalization layer placements in various architectures.

In this paper, we study six major schemes: Post-LN (Vaswani et al., 2017), Pre-LN (Xiong et al., 2020), Mix-LN (Li et al., 2025), Peri-LN (Kim, B., Johnson, M. et al., 2025), nGPT (Loshchilov et al., 2025), and LN-Scaling (Sun et al., 2025). Note that Mix-LN is a combination of Post-LN for $t \leq \tau$ and Pre-LN for $t > \tau$ while LayerNorm-Scaling (LN-Scaling) is a deterministic rescaling of Post-LN. The four remaining schemes are presented in Figure 1. Such explicitly layer-normalization rules are not the only strategies employed in practice. Other attempts to improve normalization suggest better initializations $Q ^ { 0 } , K ^ { \dot { 0 } } , \bar { V } ^ { 0 }$ (Kedia et al., 2024) and explicit scaling of the updates, similarly to $\alpha _ { t }$ that is trainable in nGPT.

Thanks to the residual connections, each layer-update can be seen as a forward Euler discretization of a continuous-time ODE that captures the dynamics of tokens while enabling the deployment of useful calculus tools. In this context, it is convenient to write $X ( t )$ as a function of time and replace $X ^ { t + 1 } - X ^ { t }$ with $\dot { X } ( t )$ . For any two matrices $X , Y \in \mathbb { R } ^ { d \times n }$ where $X$ has unit-norm columns, define the projection operator $\mathbf { P } _ { X } Y$ to be the column-wise projection on to the tangent space of the sphere $S ^ { d - 1 }$ :

$$
\mathbf { P } _ { X } Y = \left[ \mathbf { P } _ { x _ { 1 } } y _ { 1 } , \dots , \mathbf { P } _ { x _ { n } } y _ { n } \right] ,
$$

where for any $x \in { \mathcal { S } } ^ { d - 1 } , y \in \mathbb { R } ^ { d }$ , $\mathbf { P } _ { x } y = y - \langle y , x \rangle x$ is the projection of $y$ onto the tangent space of $S ^ { d - 1 }$ at $x$ .

The dynamics described by each normalization schemes are presented in Table 1.

Table 1: Normalization Schemes in Discrete and Continuous Time Domains. In nGPT, $\alpha _ { t } \in \mathbb { R }$ is a layer-dependent learnable parameter.   
# 2.3 Speed regulation formulation

In Post-LN, nGPT, and LN-Scaling, tokens are constrained to the the sphere $S ^ { d - 1 }$ with LN-Scaling simply adjusting the speed of the particles as a function of $t$ compared to Post-LN. For the other rules where tokens may have varying magnitude, one final projection is typically applied before the final decoding layer in practice. In particular, this means that decoding depends on directions $\theta _ { j } ( t ) = \mathsf { N o r m } ( x _ { j } ( t ) )$ , for $j = 1 , \dotsc , n$ .

Interestingly, when tracking only the directional components $\theta _ { 1 } ( t ) , \ldots , \theta _ { n } ( t ) \in S ^ { d - 1 }$ , all normalization rules give rise to interacting particle systems evolving on the sphere, governed by a common velocity field but subject to distinct, rule-dependent speed-regulation mechanisms. Note that this does not imply the particles follow the same trajectories at different speeds; indeed the speed parameter has a significant impact on the trajectories. More specifically, directions $\theta _ { 1 } , \ldots , \theta _ { n } \in { \mathcal { S } } ^ { d - 1 }$ undergo the normalized attention dynamics given by

$$
\boxed { \dot { \theta } _ { j } ( t ) = \frac { 1 } { s _ { j } ( t ) } \mathbf { P } _ { \theta _ { j } ( t ) } A _ { j } ^ { t } ( \Theta ( t ) ) }
$$

where $\Theta ( t ) = [ \theta _ { 1 } ( t ) , \dots , \theta _ { n } ( t ) ]$ and we recall that $\mathbf { P } _ { \theta } = I _ { d } - \theta \theta ^ { \top }$ is the projection from $\mathbb { R } ^ { d }$ to the tangent space of the sphere at $\theta$ . Using the following identities

$$
\begin{array} { l } { \dot { r } _ { j } ( t ) = \langle \theta _ { j } ( t ) , \dot { x } _ { j } ( t ) \rangle , } \\ { \dot { \theta } _ { j } ( t ) = \displaystyle \frac { 1 } { r _ { j } ( t ) } \big ( \dot { x } _ { j } ( t ) - \dot { r } _ { j } ( t ) \theta _ { j } ( t ) \big ) = \frac { 1 } { r _ { j } ( t ) } { \bf P } _ { \theta _ { j } ( t ) } \dot { x } _ { j } ( t ) , } \end{array}
$$

we readily get:

Table 2: Speed regulation factors   
![](images/0421f38aa4f1edcc42b76d062c57fd78f745c57179237ca8d60372311349bf23.jpg)
