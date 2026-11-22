# 3 The Flow-Based Combinatorial Auction Menu Network

## Figure caption (what the figure must convey)

Figure 1: Demonstration of the BUNDLEFLOW method. The $\mathbf { X } ^ { - }$ and y-axes represent the bundle variables for two specific items: $x = 1$ and $y = 1$ correspond to item A and B, respectively, being in the bundle. An ODE $d \pmb { s } _ { t } = \varphi ( t , \pmb { s } _ { t } ) d t$ (blue curves) generates bundle distributions $\alpha _ { T } ( s _ { T } )$ (blue dots) from simple initial distributions $\alpha _ { 0 } ( s _ { 0 } )$ (green dots). The opacity represents probability density. Left. Stage 1: Fix $\alpha _ { 0 } ( s _ { 0 } )$ and train the vector field, so the final distribution has all feasible bundles as its support. Right. Stage 2: Fix the vector field and update initial distributions of menu elements to manipulate bundle distributions. We present snapshots of four menu elements (organized in columns) at different training iterations (organized in rows), showing the bundle distribution and price for each element, along with the test-time auctioneer revenue from the entire menu at the corresponding iteration (see Sec. 4).

## Method section

# 3 The Flow-Based Combinatorial Auction Menu Network

The major challenge in learning menus for CAs is to provide a suitable representation of bundle distributions. This representation should be efficient to avoid bottlenecks associated with the exponential number of bundles, while remaining differentiable to support gradient-based training.

# 3.1 Menu representation

Our key idea, inspired by score-based diffusion models and continuous normalizing flow, is to construct a concise and differentiable representation of a bundle distribution by modeling this through

the solution of an ODE. Specifically, the $k$ th menu element generates its bundle distribution by the ODE,

$$
d \pmb { s } _ { t } ^ { ( k ) } = \varphi ( t , \pmb { s } _ { t } ^ { ( k ) } ) d t ,
$$

for a suitable vector field $\varphi$ . The bundle variable at time $t$ , $\pmb { s } _ { t } ^ { ( k ) } \in \mathbb { R } ^ { m }$ , is generated from $\pmb { s } _ { 0 } ^ { ( k ) }$ by $\begin{array} { r } { s _ { t } ^ { ( k ) } ( s _ { 0 } ^ { ( k ) } ) = s _ { 0 } ^ { ( k ) } + \int _ { 0 } ^ { t } \varphi ( \tau , s _ { \tau } ^ { ( k ) } ) d \tau } \end{array}$ . For clarity, we omit the superscript $( k )$ and the explicit dependence on $\scriptstyle { \pmb { s } } _ { 0 }$ and write $\mathbf { \Delta } _ { \mathbf { \mathcal { S } } _ { t } }$ when it is clear from the context.

We train the vector field $\varphi$ so that, at time $T$ , a bundle variable $s _ { T }$ has all its entries being 0s or 1s and thus represents a valid bundle. By the Liouville equation [36], the allocation probability of this bundle, $\alpha _ { T } ( s _ { T } )$ , derived from Eq. 3 satisfies:

$$
\log \alpha _ { T } ( \pmb { s } _ { T } ) = \log \alpha _ { 0 } ( \pmb { s } _ { 0 } ) - \int _ { 0 } ^ { T } \nabla \cdot \varphi ( t , \pmb { s } _ { t } ) d t ,
$$

where $\alpha _ { 0 } ( s _ { 0 } )$ is the initial probability and $\nabla \cdot \varphi ( t , s _ { t } )$ is the divergence of $\varphi$ .

Training scheme. Both the vector field $\varphi$ and the initial distribution $\alpha _ { 0 }$ can influence the final distribution $\alpha _ { T }$ . Our method proceeds in two stages, involving the training of each of these two components in turn: $( I )$ Flow Initialization. We fix the initial distribution $\alpha _ { 0 }$ and train the vector field $\varphi ( t , \cdot )$ so that the final distribution, $\alpha _ { T }$ , provides a reasonable coverage over bundles. (2) Menu Optimization. We fix the vector field from Stage 1, and backpropagate the revenue-maximizing loss through the flow to update the initial distribution $\alpha _ { 0 } ^ { ( k ) }$ for each menu element $k$ .

$\varphi$ and $\alpha _ { 0 } ( s _ { 0 } )$ play a crucial role in ensuring a concise and easily differentiable representation for efficient training. We next propose specific functional forms that meet these criteria.

Vector field. We adopt the following functional form for the vector field,

$$
\varphi ( t , s _ { t } ; \xi , \theta ) = \eta ( t ; \xi ) Q ( s _ { 0 } ; \theta ) \pmb { s } _ { t } ,
$$

where $Q : \mathbb { R } ^ { m }  \mathbb { R } ^ { m \times m }$ , written as a function of $s _ { 0 }$ , and the scalar factor $\eta : \mathbb { R }  \mathbb { R }$ , written as a function of the ODE time $t \in [ 0 , T ]$ , are neural networks with learnable parameters $\theta$ and $\xi$ , respectively. We omit dependence on $\theta$ and $\xi$ when the context is clear. This formulation’s advantage becomes apparent when we consider $\varphi$ ’s divergence:

$$
\nabla \cdot \varphi ( t , s _ { t } ) = \sum _ { i = 1 } ^ { m } \frac { \partial \varphi _ { i } } { \partial s _ { t , i } } = \sum _ { i = 1 } ^ { m } \frac { \partial } { \partial s _ { t , i } } \eta ( t ) Q _ { i } ( s _ { 0 } ) s _ { t } = \sum _ { i = 1 } ^ { m } \eta ( t ) Q _ { i i } ( s _ { 0 } ) = \eta ( t ) \mathrm { T r } [ Q ( s _ { 0 } ) ] .
$$

Here, $\varphi _ { i }$ and $s _ { t , i }$ are the ith element of $\varphi$ and $\mathbf { \boldsymbol { s } } _ { t }$ , respectively, $Q _ { i }$ is the ith row of $Q$ , and $Q _ { i i }$ is the ith diagonal element of $Q$ . Thus, the probability density at $T$ (Eq. 4) becomes

$$
\log \alpha _ { T } ( s _ { T } ) = \log \alpha _ { 0 } ( s _ { 0 } ) - { \mathrm { T r } } [ Q ( s _ { 0 } ) ] \int _ { 0 } ^ { T } \eta ( t ) d t .
$$

The integral in Eq. 7 is tractable as it only involves a scalar function, instead of bundle variables. We can efficiently estimate this integral by time discretization.

Initial distribution. In Stage 1, we use a mixture-of-Gaussian distribution to model $\alpha _ { 0 } ( s _ { 0 } )$ , with $\begin{array} { r } { \pmb { s } _ { 0 } \sim \sum _ { d = 1 } ^ { D } \mathnormal { w } _ { d } \pmb { \mathcal { N } } ( \pmb { \mu } _ { d } , \sigma _ { d } ^ { 2 } \pmb { I } _ { m } ) } \end{array}$ , where, for $D$ components, $\pmb { \mu } _ { d } \in \mathbb { R } ^ { m }$ , $\sigma _ { d } \in \mathbb { R } _ { > 0 }$ , ${ \cal I } _ { m }$ is the $m \times m$ identity matrix, and $\begin{array} { r } { w _ { d } \geq 0 , \sum _ { d = 1 } ^ { D } w _ { d } = 1 } \end{array}$ . In Stage 2, as discussed later, we ensure DSIC by adopting a mixture-of-Dirac distribution for $\alpha _ { 0 } ( s _ { 0 } )$ , which is operationalized by setting a very small variance $\sigma _ { d }$ in the mixture-of-Gaussian distribution.

# 3.2 Stage 1: Flow initialization

Stage 1 ensures that the flow maps any initial bundle variable $s _ { 0 }$ to a feasible bundle $S \in 2 ^ { M }$ . Denote the indicator vector of $S$ by $s = ( \mathbb { I } \{ i \in S \} )$ ). $s _ { i } = 1$ if item $i$ is in $S$ and 0 otherwise. In practice, numerical issues make it challenging to obtain exactly $\pmb { s }$ . To account for this, we allow a small region around $\pmb { s }$ to be approximated as $\pmb { s }$ by modeling the bundle as a Gaussian variable, $S _ { \sigma _ { z } } = \bar { \mathcal { N } } ( s , \sigma _ { z } ^ { 2 } I _ { m } )$ . We thereby define the target distribution $\begin{array} { r } { \alpha _ { T } ^ { * } ( \pmb { \mathscr { s } } _ { T } ) = \frac { 1 } { 2 ^ { m } } \sum _ { S \in 2 ^ { M } } S _ { \sigma _ { z } } } \end{array}$ as a uniform mixture-of-Gaussian model, with components centered around each feasible bundle. This target distribution only applies in Stage 1, where it serves to encourage a balanced coverage of the final distribution over feasible bundles. In Stage 2, we have an optimization problem, and there is no longer a fixed target distribution.

For Stage1, we fix the initial distribution $\alpha _ { 0 } ( s _ { 0 } )$ to a mixture-of-Gaussian model $\alpha _ { 0 } ( s _ { 0 } ) \ =$ $\begin{array} { r } { \sum _ { d = 1 } ^ { D } w _ { d } \mathcal { N } ( \pmb { \mu } _ { d } , \sigma _ { d } ^ { 2 } \pmb { I } _ { m } ) } \end{array}$ with $D$ components. The flow training loss is

$$
\begin{array} { r l } & { \mathcal { L } _ { \mathrm { F L o w } } ( \theta , \xi ) = \mathbb { E } _ { ( s _ { 0 } , s _ { T } ) \sim ( \alpha _ { 0 } , \alpha _ { T } ^ { * } ) , t \sim [ 0 , T ] } \left[ \Vert ( s _ { T } - s _ { 0 } ) - \varphi ( t , s _ { t } ; \theta , \xi ) \Vert ^ { 2 } \right] , } \\ & { \qquad s _ { t } = t \cdot s _ { T } + ( T - t ) \cdot s _ { 0 } ; \quad \varphi ( t , s _ { t } ; \theta , \xi ) = \eta ( t ; \xi ) Q ( s _ { 0 } ; \theta ) s _ { t } . } \end{array}
$$

This loss is used to update the neural networks $Q$ and $\eta$ to encourage the vector field at interpolated points $\mathbf { } _  \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf \mathbf { } \mathbf { } \mathbf { } \mathbf { } \mathbf \mathbf { } \mathbf { } \mathbf \mathbf { } \mathbf { } \mathbf \mathbf { } \mathbf { } \mathbf \mathbf { } \mathbf \mathbf { } \mathbf { } \mathbf \mathbf { } \mathbf \mathbf { } \mathbf \mathbf { } \mathbf \mathbf { } \mathbf \mathbf { } \mathbf \mathbf { } \mathbf \mathbf { } \mathbf \mathbf \mathbf { } \mathbf \mathbf { } \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf \mathbf \mathbf { } \mathbf \mathbf \mathbf \mathbf \mathbf \mathbf { }$ to point from $\scriptstyle { \pmb { s } } _ { 0 }$ to $s _ { T }$ . The expectation in the flow training loss is taken over $( \alpha _ { 0 } , \alpha _ { T } ^ { * } )$ , but directly sampling from $\alpha _ { T }$ is intractable as it involves $2 ^ { m }$ bundles. Using a flow-based representation provides a workaround. We first draw $s _ { 0 } \sim \alpha _ { 0 }$ , which is straightforward given that $\alpha _ { 0 }$ comprises a manageable number of components $( D )$ . We then round $\scriptstyle { \pmb { s } } _ { 0 }$ to the nearest feasible bundle, $s =$ $\mathbb { I } ( \pmb { \mathscr { s } } _ { 0 } \geq \mathbf { \bar { 0 } } . 5 ) \in \{ 0 , 1 \} ^ { m }$ , and sample $\pmb { s } _ { T } \sim \mathcal { N } ( \pmb { s } , \sigma _ { z } ^ { 2 } \pmb { I } _ { m } )$ .

# 3.3 Stage 2: Menu optimization

In Stage 2, we train the menu to optimize the expected revenue. Trainable parameters are prices $\beta ^ { ( k ) }$ , and w(kd ) (k) , that define initial distributions α(k)0 . The vector field φ is fixed in Stage 2 and shared among all menu elements. We always maintain a null menu element (zero allocation, zero price), which ensures individual rationality (IR), so that the bidder has non-negative expected utility.

Computing the expected utility corresponding to a menu element with bundle distribution $\alpha ^ { ( k ) }$ is central to evaluating the revenue objective but intractable when done with a direct calculation, because $\begin{array} { r } { \underline { { u } } ^ { ( k ) } ( v ) = \sum _ { S \in 2 ^ { M } } \overset { \cdot } { \alpha } { ^ { ( k ) } } ( S ) v ( S ) } \end{array}$ requires enumerating $2 ^ { m }$ bundles for a general valuation function. By contrast, with a flow, we can get the bundle allocation probabilities by applying the exponential operation to both sides of Eq. 7 and writing

$$
u ^ { ( k ) } ( v ) = \mathbb { E } _ { s _ { 0 } \sim \alpha _ { 0 } ^ { ( k ) } } [ \alpha _ { 0 } ^ { ( k ) } ( s _ { 0 } ) \exp ( - \operatorname { T r } [ Q ( s _ { 0 } ) ] \int _ { 0 } ^ { T } \eta ( t ) d t ) ) v ( \lfloor s _ { T } ( s _ { 0 } ) \rceil ) ] .
$$

Here, $\lfloor s _ { T } ( s _ { 0 } ) \rceil = \mathbb { I } ( \phi ( T , s _ { 0 } ) \geq 0 . 5 )$ is the rounded final bundle, and $s _ { T } ( s _ { 0 } )$ is the solution of the ODE, and solved by forward Euler,

$$
s _ { T } ( s _ { 0 } ) = \phi ( T , s _ { 0 } ) = s _ { 0 } + Q ( s _ { 0 } ) \int _ { 0 } ^ { T } \eta ( t ) s _ { t } d t .
$$

Due to its simple form, a modern ODE solver can efficiently solve the ODE (Eq. 10) in just a few steps. In this way, and since we also make the initial distribution simple, the calculation of $\boldsymbol { u } ^ { ( k ) } ( \boldsymbol { v } )$ becomes tractable.

To ensure DSIC, we need to accurately calculate the expectation in Eq. 9 to get the exact utility to the bidder. We accomplish this by employing a mixture-of-Dirac distribution as the initial distribution, which has finite support. To implement this in practice, we set, for Stage 2 only, a very small variance to the Gaussian components, with $\sigma _ { d } = 1 e \mathrm { - } 2 0$ for every component $d$ . In this way, the utility can be obtained by enumerating over the finite support of the initial distribution:

$$
u ^ { ( k ) } ( v ) = \sum _ { d = 1 } ^ { D } \left[ \alpha _ { 0 } ^ { ( k ) } ( \pmb { \mu } _ { d } ^ { ( k ) } ) \exp \left( - \operatorname { T r } [ Q ( \pmb { \mu } _ { d } ^ { ( k ) } ) ] \int _ { 0 } ^ { T } \eta ( t ) d t ] \right) v ( \lfloor s _ { T } ( \pmb { \mu } _ { d } ^ { ( k ) } ) \rceil ) \right] ,
$$

where $\lvert s _ { T } ( \pmb { \mu } _ { d } ^ { ( k ) } ) \rvert = \mathbb { I } ( \phi ( T , \pmb { \mu } _ { d } ^ { ( k ) } ) \geq 0 . 5 )$ . That is, the support of $\alpha _ { 0 } ^ { ( k ) }$ consists, in effect, of the set of means, one for each component. It is worth noting that $D$ in Eq. 11 does not need to be the same $D$ as in Stage 1, and it could even vary across menu elements.

With $u ^ { ( k ) } ( v )$ in Eq. 11, given a set of bidder valuations $\nu$ , the revenue-maximization loss is defined as

$$
\mathcal { L } _ { \mathrm { R E V } } \left( \{ \beta ^ { ( k ) } \} _ { k = 1 } ^ { K } , \{ w _ { d } ^ { ( k ) } \} _ { \stackrel { d \in [ D ] } { k \in [ K ] } } , \{ \mu _ { d } ^ { ( k ) } \} _ { \stackrel { d \in [ D ] } { k \in [ K ] } } \right) = - \frac { 1 } { | \mathcal { V } | } \sum _ { v \in \mathcal { V } } \left[ \sum _ { k \in [ K ] } z ^ { ( k ) } ( v ) \beta ^ { ( k ) } \right] ,
$$

Table 1: Revenue comparison on CATS. When $m = 1 0$ , menus of baselines are large enough to accommodate all possible bundles. VCG has zero revenue for single-bidder CAs.   
where $z ^ { ( k ) } ( v ) = \mathsf { S o f t M a x } _ { k }$ $\big ( \lambda _ { \mathrm { S O F T M A X } } \cdot u ^ { ( 1 ) } ( v ) , \dots , \lambda _ { \mathrm { S O F T M A X } } \cdot u ^ { ( K ) } ( v ) \big )$ is a scaled SoftMax over bidder utilities and $\lambda _ { \mathrm { S O F T M A X } }$ is a scaling factor. In Stage 2, we fix the vector field $\varphi$ ( $Q$ and $\eta$ networks) in Eq. 11 and update trainable parameters associated with the price and initial distribution $\alpha _ { 0 } ^ { ( k ) }$ , i.e., $\beta ^ { ( k ) }$ , $\{ w _ { d } ^ { ( k ) } \} _ { d = 1 } ^ { D }$ , and $\{ \mu _ { d } ^ { ( k ) } \} _ { d = 1 } ^ { D }$ .

We formally prove that the learned mechanism is always DSIC.

Theorem 1. [Exact DSIC] The BUNDLEFLOW framework ensures the learned auction mechanisms are DSIC.

The detailed proof can be found in Appx. A.
