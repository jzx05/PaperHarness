# 3 Temporal Metric Distillation (TMD)

## Figure caption (what the figure must convey)

Figure 1: (Left) TMD learns a temporal distance $d _ { \theta }$ that satisfies the triangle inequality and action invariance. It does this by minimizing the distance between the learned distance and the distance between the successor features of the states and actions in the dataset. (Right) The learned distance is used to extract a goal-conditioned policy.

## Method section

# 3 Temporal Metric Distillation (TMD)

In this section, we formally define TMD in terms of the invariances it must enforce to recover optimal distances, and by extension, the optimal policy. In Section 4 we will then show how these invariances can be converted into losses which can be optimized with a quasimetric architecture that enforces the triangle inequality.

# 3.1 Notation

We consider a controlled Markov process $\mathbf { M }$ with state space $s$ , action space $\mathcal { A }$ , and dynamics $\mathrm { P } ( s ^ { \prime } \mid s , a )$ . The agent interacts with the environment by selecting actions according to a policy $\pi ( a \mid s )$ , i.e., a mapping from $s$ to distributions over $\mathcal { A }$ . We further assume the state and action spaces are compact.

Policies $\pi \in \Pi$ are defined as distributions $\pi ( a \mid s )$ for $s \in S , a \in A$ . When applicable, for a fixed policy $\pi$ , we can denote the state and action at step $t$ as random variables ${ \mathfrak { s } } _ { t }$ and ${ \mathfrak { a } } _ { t }$ , respectively. We will also use the shorthand

$$
\mathfrak { s } _ { t } ^ { + } \triangleq \mathfrak { s } _ { t + K } \mathrm { f o r } K \sim \mathrm { G e o m } ( 1 - \gamma ) .
$$

We equip M with an additional notion of distances between states. At the most basic level, a distance $S \times S  \mathbb { R }$ must be non-negative and equal zero only when passed two identical states. We will denote the set of all distances as $\mathcal { D }$ , defined as

$$
\mathcal { D } \triangleq \{ d : \mathcal { S } \times \mathcal { S } \to \mathbb { R } : d ( s , s ) = 0 , d ( s , s ^ { \prime } ) \geq 0 \mathrm { ~ f o r ~ e a c h ~ } s , s ^ { \prime } \in \mathcal { S } \} .
$$

A desirable property for distances to satisfy is the triangle inequality, which states that the distance between two states is no greater than the sum of the distances between the states and a waypoint [18]. A distance satisfying this property is known as a quasimetric. Formally, we construct

$$
\mathcal { Q } \triangleq \{ d \in \mathcal { D } : d ( s , g ) \leq d ( s , w ) + d ( w , g ) \mathrm { ~ f o r ~ a l l ~ } s , g , w \in \mathcal { S } \} .
$$

If we further restrict distances to be symmetric $( d ( x , y ) = d ( y , x ) )$ , we obtain the set of traditional metrics over $s$ .

# 3.2 TMD Operators

TMD learns a distance parameterization that is made to satisfy two constraints: (i) the triangle inequality,

$$
\begin{array} { r } { d ( x , z ) \leq d ( x , y ) + d ( y , z ) \mathrm { ~ f o r ~ a n y ~ } x , y , z \in S \times A \cup \mathcal { S } , } \end{array}
$$

and (ii) action invariance,

$$
d { \big ( } s , ( s , a ) { \big ) } = 0 { \mathrm { ~ f o r ~ a n y ~ } } s \in S { \mathrm { ~ a n d ~ } } a \in { \mathcal { A } } .
$$

We will show that to ensure that we recover the optimal distance $d _ { S D }$ [16] given the learned (backward NCE) contrastive critic distance, the missing additional constraint is a form of consistency over the environment dynamics with respect to the expected (exponentiated) distances. This constraint resembles the “SARSA”-style Bellman consistency, which backs up values by averaging over dynamics to learn on-policy values. So, what TMD is doing with these additional constraints is weakening the form of Bellman consistency that is required to recover the optimal distance from the standard $\operatorname* { m a x } _ { a \in { \mathcal { A } } }$ Bellman operator to the weaker on-policy SARSA Bellman operator. TMD thus turns on-policy SARSA into an off-policy algorithm through the metric constraints.

We can define this additional constraint as the fixed point of the following operator:

$$
\begin{array} { r } { \mathcal { T } ( d ) ( x , y ) = \left\{ \begin{array} { l l } { - \log \mathbb { E } _ { \mathbb { P } ( s ^ { \prime } \mid s , a ) } \left[ e ^ { - d ( s ^ { \prime } , y ) } \right] - \log \gamma } & { \mathrm { ~ i f ~ } x = ( s , a ) \in \mathcal { S } \times \mathcal { A } , } \\ { d ( x , y ) } & { \mathrm { ~ o t h e r w i s e } . } \end{array} \right. } \end{array}
$$

The triangle inequality Eq. (2) and action invariance Eq. (3) properties can also be written in terms of operator fixed points:

$$
\mathcal { P } ( d ) ( x , z ) \triangleq \operatorname* { m i n } _ { y \in { \cal S } } \big [ d ( x , y ) + d ( y , z ) \big ]
$$

$$
{ \mathcal { T } } d ( s , x ) \triangleq { \left\{ \begin{array} { l l } { 0 } & { { \mathrm { ~ i f ~ } } x = ( s , a ) } \\ { {  { \mathbb { T } } } ( d ) ( s , x ) } & { { \mathrm { ~ o t h e r w i s e . } } } \end{array} \right. }
$$

# 3.3 Properties of path relaxation

Path relaxation $\mathcal { P }$ [19] (Eq. 5) enforces invariance to the triangle inequality, i.e., $\mathcal { P } ( d ) = d$ if and only if $d \in \mathcal { Q }$ .

Theorem 1. Take $d \in \mathcal { D }$ and consider the sequence

$$
d _ { n } = { \mathcal { P } } ^ { n } ( d ) .
$$

Then, $d _ { n }$ converges uniformly to a fixed point $d _ { \infty } \in \mathcal { Q }$ .

In light of Theorem 1 we denote by $\mathcal { P } _ { * } = \operatorname* { l i m } _ { n \to \infty } \mathcal { P } ^ { n }$ the fixed point operator of $\mathcal { P }$ , and note that $\mathcal { P } _ { * }$ is in fact a projection operator onto $\mathcal { Q }$ .

Proofs of Lemmas 5 to 7 and Theorem 1 can be found in Appendix C.

# 3.4 The modified successor distance

The modified successor distance $d _ { \mathrm { S D } } ^ { \pi } \in D$ can be defined by [16]: 11.5

$$
\begin{array} { r } { d _ { \mathrm { { s D } } } ^ { \pi } ( x , y ) \triangleq \left\{ \begin{array} { l l } { 0 } & { \mathrm { i f ~ } x = y , } \\ { - \log p ^ { \pi } \left( \frac { \mathrm { P } ( s ^ { + } = g | s _ { 0 } = s , \mathfrak { a } _ { 0 } = a ) } { \mathrm { P } ( s ^ { + } = g | s _ { 0 } = g ) } \right) \mathrm { ~ f o r ~ } K \sim \gamma } & { \mathrm { i f ~ } x = ( s , a ) \in \mathcal { S } \times \mathcal { A } , y = g \in \mathcal { S } } \\ { - \log \mathbb { E } _ { \pi ( a | s ) } \left[ e ^ { - d _ { \mathrm { { s D } } } ^ { \pi } ( s , a ) , g } \right] - \log \gamma } & { \mathrm { i f ~ } x = s \in \mathcal { S } , x \neq y } \\ { d _ { \mathrm { { s D } } } ^ { \pi } ( s , g ) - \log \pi ( a \mid g ) } & { \mathrm { i f ~ } y = ( g , a ) \in \mathcal { S } \times \mathcal { A } . } \end{array} \right. } \end{array}
$$

The optimal successor distance $d _ { \mathrm { S D } } ^ { \ast }$ can then be stated as

$$
d _ { \mathrm { s D } } ^ { * } ( x , y ) \triangleq \operatorname* { m i n } _ { \pi \in \Pi } d _ { \mathrm { s D } } ^ { \pi } ( x , y ) .
$$

This distance is useful since it lets us recover optimal goal-reaching policies. For any $s , g \in S , a \in { \mathcal { A } }$ , the distance is proportional to the optimal goal-reaching value function

$$
d _ { \mathrm { S D } } ^ { \ast } ( ( s , a ) , g ) \propto _ { a } - Q _ { g } ^ { \ast } ( s , a )
$$

where $Q _ { g } ^ { * } ( s , a )$ is defined as the standard optimal $Q$ -function for reaching goal $g$ [15]:

$$
Q _ { g } ^ { * } ( s , a ) \triangleq \operatorname* { m a x } _ { \pi \in \Pi } \mathbb { E } _ { \{ s _ { i } , \mathtt { a } _ { i } \} \sim \pi } \Big [ \sum _ { t = 0 } ^ { \infty } \gamma ^ { t } \mathrm { P } ( \mathfrak { s } _ { t } = g \mid \mathfrak { s } _ { 0 } = s , \mathfrak { a } _ { 0 } = a ) \Big ] .
$$

and

$$
V _ { g } ^ { * } ( s ) \triangleq \operatorname* { m a x } _ { a \in \mathcal { A } } Q _ { g } ^ { * } ( s , a ) .
$$

In fact, we can equivalently define $d _ { \mathrm { S D } } ^ { * } \big ( ( s , a ) , g \big )$ in terms of $Q ^ { * }$ :

$$
d _ { \mathrm { S D } } ^ { \ast } \big ( ( s , a ) , g \big ) = \log V _ { g } ^ { \ast } ( g ) - \log Q _ { g } ^ { \ast } ( s , a ) .
$$

Similar to Myers et al. [16], we argue that contrastive learning can recover these distances, i.e.,

$$
\mathcal { C } ( \pi ) = d _ { \mathrm { { s D } } }
$$

Then, through the operators in Section 3.2, we will extend this to the optimal distance $d _ { \mathrm { S D } } ^ { \ast }$

For convenience, we also define the set of realized successor distances

$$
\widetilde { D } \triangleq \{ d _ { \mathrm { S D } } ^ { \pi } : \pi \in \Pi \} .
$$

Note that $\widetilde { \mathcal { D } }$ does not necessarily contain the optimal distance $d _ { \mathrm { { s D } } } ^ { \ast }$ , as no single policy is generally optimal for reaching all goals.

Remark 2. The optimal successor distance $d _ { \mathrm { S D } } ^ { \ast }$ satisfies

# 3.5 Convergence to the optimal successor distance

Applying the invariances in Section 3.2 to the contrastive distance Eq. (13), the TMD algorithm can be defined symbolically as

$$
\mathcal { M } ( \pi ) \triangleq ( \mathcal { P } _ { * } \circ \mathcal { T } \circ \mathcal { T } ) ^ { \infty } \mathcal { C } ( \pi ) .
$$

In other words, TMD computes the initial $\pi _ { \beta }$ distance $\mathcal { C } ( \pi )$ , and then enforces the invariance (architecturally or explicitly), as expressed with the iterative application of $\tau \circ \tau$ followed by projection onto $\mathcal { Q }$ by $\mathcal { P } _ { * }$ .

Theorem 3. The TMD algorithm converges pointwise to the optimal successor distance $d _ { \mathrm { S D } } ^ { \ast }$ for any policy $\pi$ with full state and action coverage, i.e.,

$$
\operatorname* { l i m } _ { n  \infty } ( \mathcal { P } _ { \ast } \circ \mathcal { T } \circ \mathcal { T } ) ^ { n } \mathcal { C } ( \pi ) = d _ { \mathrm { s D } } ^ { \ast } .
$$

Our approach for proving Theorem 3 will be to analyze the convergence properties of $( \mathcal { P } _ { * } \circ \mathcal { T } \circ \mathcal { T } )$ over the space of “suboptimal” distances $\mathcal { D } _ { + } ^ { * }$ , defined as

$$
\mathcal { D } _ { + } ^ { * } \triangleq \{ d \in \mathcal { D } : d ( x , y ) \geq d _ { \operatorname { s D } } ^ { * } ( x , y ) \mathrm { ~ f o r ~ a l l ~ } x , y \in \mathcal { S } \times \mathcal { A } \cup \mathcal { S } \} .
$$

Unfortunately, $( \mathcal { P } _ { * } \circ \mathcal { T } \circ \mathcal { T } )$ is not a contraction on $\mathcal { D } _ { + } ^ { * }$ , so we cannot directly apply the Banach fixed-point theorem as we would for the standard Bellman (optimality) operator. Instead, we will show this operator induces a “more aggressive” form of tightening over $\mathcal { D } _ { + } ^ { * }$ , which will allow us to prove convergence to $d _ { \mathrm { S D } } ^ { \ast }$ . We start by showing that $d _ { \mathrm { S D } } ^ { \ast }$ is a fixed point of $( \dot { \mathcal { P } } _ { * } \circ \mathcal { T } \circ \mathcal { I } )$ in Lemma 4.

Lemma 4. The optimal successor distance $d _ { \mathrm { S D } } ^ { \ast }$ is the unique fixed point of $\mathcal { P } _ { * } \circ \mathcal { T } \circ \mathcal { T }$ on $\mathcal { D } _ { + } ^ { * }$

Proofs are in Appendix B.

# Algorithm 1: Temporal Metric Distillation (TMD)

1: input: dataset $\mathcal { D }$ , learning rate $\eta$   
2: initialize representations $\phi , \psi$ , policy $\pi$   
3: while training do   
4: sample $\begin{array} { r } { \tilde { B = \{ s _ { i } , a _ { i } , s _ { i } ^ { \prime } , g _ { i } \} _ { i = 1 } ^ { N } \sim \mathcal { D } } } \end{array}$   
5: ${ \overline { { \psi } } }  \psi$   
6: $( \phi , \psi )  ( \phi , \psi ) - \eta \nabla _ { \phi , \psi } \mathcal { L } _ { \mathrm { T M D } } ( \phi , \psi ; \overline { { \psi } } , \mathcal { B } )$   
7: $\pi  \pi - \eta \nabla _ { \pi } \mathcal { L } _ { \pi } ( \phi , \psi , \pi ; B )$

# E.1 Empirical Comparison

Table 5: Ablation of $\tau$ -invariance loss in pointmaze-teleport-stitch   
8: return π

In practice, we found it was important to use this divergence in TMD for stable learning (Table 5). Ths loss could also be applied to other GCRL algorithms where learned value functions are probabilities but are predicted in log-space to improve gradients. Future work should explore this divergence in other GCRL algorithms to improve training compared to the more commonly used squared loss or binary cross-entropy loss [35].

# F Algorithm Pseudocode

Full pseudocode for TMD is provided in Algorithm 1. We provide the full TMD loss function in Eq. (26) and the policy extraction loss in Eq. (27) below for reference:

$$
\begin{array} { c } { { \displaystyle { \mathcal { L } } _ { \mathrm { T M D } } \big ( \phi , \psi ; \overline { { \psi } } , \mathcal { B } \big ) = \mathcal { L } _ { \mathrm { N C E } } \big ( \phi , \psi ; \mathcal { B } \big ) + \zeta \Big ( \mathcal { L } _ { \boldsymbol { T } } \big ( \phi , \psi ; \mathcal { B } \big ) + \mathcal { L } _ { \boldsymbol { T } } \big ( \phi , \overline { { \psi } } ; \mathcal { B } \big ) \Big ) } } \\ { { \displaystyle { \mathcal { L } } _ { \pi } \big ( \pi ; \phi , \psi , \{ s _ { i } , a _ { i } , s _ { i } ^ { \prime } , g _ { i } \} _ { i = 1 } ^ { N } \big ) = \sum _ { i , j = 1 } ^ { N } ( 1 - \lambda ) d _ { \mathrm { M R N } } \big ( \phi \big ( s _ { i } , \hat { a } _ { i j } \big ) , \psi ( g _ { j } ) \big ) , g _ { j } \big ) } } \\ { { \displaystyle { + \lambda d _ { \mathrm { M R N } } \big ( \phi \big ( s _ { i } , \hat { a } _ { i i } \big ) , \psi \big ( g _ { i } \big ) \big ) + \alpha \Big \| \hat { a } _ { i i } - a _ { i } \Big \| _ { 2 } ^ { 2 } } } } \end{array}
$$

where $\hat { a } _ { i j } = \pi ( s _ { i } , g _ { j } )$ , batch $\mathcal { B } \sim p ^ { \pi _ { \beta } } = \{ s _ { i } , a _ { i } , s _ { i } ^ { \prime } , g _ { i } \} _ { i = 1 } ^ { N }$

The components of Eq. (26) are (see Section 4):

$$
\begin{array} { r l } & { \mathcal { L } _ { \mathrm { N C E } } \left( \phi , \psi ; \{ s _ { i } , a _ { i } , s _ { i } ^ { \prime } , g _ { i } \} _ { i = 1 } ^ { N } \right) = \displaystyle \sum _ { i = 1 } ^ { N } \log \Biggl ( \frac { e ^ { f ( s _ { i } , a _ { i } , g _ { i } ) } } { \sum _ { j = 1 } ^ { N } e ^ { f ( s _ { j } , a _ { j } , g _ { i } ) } } \Biggr ) } \\ & { \mathcal { L } _ { \mathcal { Z } } \left( \phi , \psi ; \{ s _ { i } , a _ { i } , s _ { i } ^ { \prime } , g _ { i } \} _ { i = 1 } ^ { N } \right) = \displaystyle \sum _ { i , j = 1 } ^ { N } d _ { \mathrm { M R N } } \left( \psi ( s _ { i } ) , \phi ( s _ { i } , a _ { j } ) \right) } \\ & { \mathcal { L } _ { \mathcal { T } } \left( \phi , \psi ; \{ s _ { i } , a _ { i } , s _ { i } ^ { \prime } , g _ { i } \} _ { i = 1 } ^ { N } \right) = \displaystyle \sum _ { i , j = 1 } ^ { N } D _ { T } \left( d _ { \mathrm { M R N } } ( \phi ( s _ { i } , a _ { i } ) , \psi ( g _ { j } ) ) , d _ { \mathrm { M R N } } ( \psi ( s _ { i } ^ { \prime } ) , \psi ( g _ { j } ) ) - \log \gamma \right) . } \end{array}
$$

# Glossary

$Q ^ { \beta }$ The behavioral $Q$ -function under policy $\pi _ { \beta }$ thereafter. 4   
$Q _ { g } ^ { * } ( s , a )$ the optimal goal-conditioned Q-function for reaching goal $g$ . 4, 5   
$V _ { g } ^ { * } ( s )$ the optimal goal-conditioned value function for reaching goal $g$ . 5   
$\Pi$ All policies $\pi ( a \mid s )$ mapping states to distributions over actions. 4   
$\mathcal { C } ( \pi )$ the outcome of running CRL with policy $\pi$ , equivalent to $d _ { \mathrm { S D } }$ under suitable assumptions. 5   
$\mathcal { D } _ { + } ^ { * }$ the set of all distances that upper bound the optimal successor distance $d _ { \mathrm { S D } } ^ { \ast }$ . 6, 13   
$\mathcal { D }$ the set of all distances over states S. 4, 5, 13   
$\mathcal { Q }$ the set of all quasimetrics over states $s$ . 4, 5   
$d _ { \mathbf { S } \mathbf { D } } ^ { \pi }$ the modified successor distance under policy $\pi$ , defined in Eq. (7). 5   
$\mathcal { A }$ the action space. 4–8, 13, 14, 19   
$\mathcal { T }$ the action invariance operator defined in Eq. (6). 5–8, 13, 14   
$\mathcal { P }$ the path relaxation operator defined in Eq. (5). 5, 14, 15   
$s$ the state space. 4–8, 13–15, 18, 19   
$\tau$ the backup operator defined in Eq. (4). 4, 6–8, 13, 14   
$\mathcal { P } _ { * }$ the projection operator onto the set of quasimetrics $\mathcal { Q }$ , defined as the fixed point of path. 5, 6, 13   
$\pi _ { \beta }$ the behavior policy used to collect the offline dataset. 6, 7, 18   
${ \mathfrak { a } } _ { t }$ the action at time step $t$ (random variable). 4   
${ \mathfrak { s } } _ { t }$ the state at time step $t$ (random variable). 4   
$\mathfrak { s } _ { t } ^ { + }$ the state at a random future time step $t + K$ where $K \sim \operatorname { G e o m } ( 1 - \gamma )$ . 4   
$\widetilde { \mathcal { D } }$ the set of all realized successor distances $d _ { \mathrm { S D } } ^ { \pi }$ under policies $\pi \in \Pi$ . 5   
$D _ { T }$ The Bregman divergence defined in Eq. (24), analogous to the Linex loss [38, 39]. 7, 16–18   
$\mathcal { L } _ { \mathcal { T } }$ The action invariance loss defined in Eq. (22). 7, 18

$d _ { \mathbf { s } \mathbf { p } } ^ { * }$ the optimal successor distance,defined in Eq. (8). 5, 6, 13, 18

$\mathbf { M }$ a controlled Markov process with state space $s$ , action space $\mathcal { A }$ , and dynamics $\mathrm { P } ( s ^ { \prime } \mid s , a )$ . 4   
$\zeta$ weight of the invariance losses in the overall distance learning objective defined in Eq. (26). 7, 8, 15, 18   
$d _ { \mathbf { M R N } }$ an ensemble version of the MRN [17] quasimetric parameterization defined in Eq. (20). 7, 8, 18

action invariance the property that the distance between a state and a state-action pair with that state is zero, $\bar { d ( s , ( s , a ) ) } = 0$ for all $s \in S , a \in \mathcal { A } . 4 , 5$

OGBench A benchmark for offline goal-conditioned reinforcement learning [43]. 9, 13, 15

# Acronyms

CMD Contrastive Metric Distillation. 8, 9, 15   
CRL Contrastive Reinforcement Learning. 8, 9, 15, 18   
GCBC Goal-Conditioned Behavioral Cloning. 8, 9   
GCIQL Goal-Conditioned Implicit Q-Learning. 8, 9   
GCIVL Goal-Conditioned Implicit Value Learning. 9   
GCRL Goal-Conditioned Reinforcement Learning. 2, 3, 10, 17

IQE Interval Quasimetric Embedding. 10

MLP Multi-Layer perceptron. 16   
MRN Metric Residual Network. 6, 10, 15, 16

QRL Quasimetric Reinforcement Learning. 8, 9

RL Reinforcement Learning. 1, 3

TD Temporal Difference. 1   
TMD Temporal Metric Distillation. 2, 4, 6, 8–10, 13, 15–18
