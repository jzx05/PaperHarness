# 3 Our Approach: AcTOL

## Figure caption (what the figure must convey)

Figure 2: Comparison of existing goal-reaching pre-training strategies and the proposed AcTOL approach. Our learned multi-modal representations can be effectively transferred to downstream language-conditioned robot manipulation tasks, exhibiting robustness to diverse instruction and linguistic variations.

## Method section

# 3 Our Approach: AcTOL

We introduce an action temporal coherence learning (AcTOL) to capture two temporal properties of video actions: ordering and continuity. Ordering was ensured in the vision-language ordering loss (Section 3.1), where the semantic difference between frames reflects their temporal distance, with closer frames exhibiting smaller differences than those further apart. Continuity requires smooth visual transitions between adjacent frames, avoiding abrupt changes and high variance. To achieve this, we model sampled frame intervals as a Brownian bridge process (Section 3.2), penalizing deviations from the expected trajectories. Different from prior works that relies on setting explicit goal frames, the proposed approach implicitly explore the global and local structure of actions without imposing rigid constraints.

# 3.1 Visual-Language Ordering

To capture the temporal coherence of video actions, we first propose a vision-language ordering (VLO) loss that ensures the semantic alignment between frames reflects their temporal order. Since the VLO loss is applied within each video individually, we henceforth write $\mathcal { O } _ { i } , l _ { i }$ as $\mathcal { O } , l$ for simplicity. Consider an anchor frame $o _ { i } \in \mathcal { O }$ with an index $n ( i )$ corresponding to its position in the original video. For any given frame pair $( o _ { i } , o _ { j } )$ , we first define the semantic alignment score $\Re$ to quantify differences in their VL similarities w.r.t a language description $l$ as:

$$
\Re ( { \mathbf { v } } _ { i } , { \mathbf { v } } _ { j } , { \mathbf { l } } ) = - \| \sin ( { \mathbf { v } } _ { i } , { \mathbf { l } } ) - \sin ( { \mathbf { v } } _ { j } , { \mathbf { l } } ) \| _ { 2 } ,
$$

where $\mathbf { v } _ { i } = \phi ( o _ { i } ) , 1 = \varphi ( l )$ . The function $\mathrm { s i m } ( \cdot , \cdot )$ computes the VL similarity using cosine similarity. To ensure the proposed $\Re$ adhere to the temporal ordering of frames, we construct a negative set $\mathcal { N } _ { i , j }$ by selecting $o _ { k } \in \mathcal { O }$ correspond to frames that are temporally more distant from $o _ { i }$ than $o _ { j }$ :

$$
\begin{array} { l l } { \displaystyle { \mathcal { N } _ { i , j } = \{ o _ { k } \mid k \neq i , | n ( i ) - n ( k ) | \ge | n ( i ) - n ( j ) | \} , } } \end{array}
$$

This formulation allows us to reformulate $\mathcal { L } _ { \mathrm { t N C E } }$ by enforcing that the VL similarity difference between frames $i$ and $j$ should be smaller than that between frame $i$ and any negative frame $k$ within the video $\mathcal { O }$ :

$$
\mathcal { L } _ { \mathrm { V L O } } = - \mathbb { E } _ { ( o _ { i } , o _ { j } ) \sim \mathcal { O } } \log \frac { \exp { ( \Re ( \mathbf { v } _ { i } , \mathbf { v } _ { j } , \mathbf { l } ) ) } } { \sum _ { o _ { k } \in \mathcal { N } _ { i , j } } \exp { ( \Re ( \mathbf { v } _ { i } , \mathbf { v } _ { k } , \mathbf { l } ) ) } } .
$$

Notably, our VLO loss does not strictly require $o _ { j }$ to be from a future timestep for goal-reaching. Instead, we leverage the inherent temporal dynamics in videos, allowing the model to learn the natural ordering in an unsupervised manner.

# 3.2 Vision-Language Continuity

While the VLO property provides a strong global constraint on the structural alignment of VL pretraining, optimizing triplet relationships alone can be unstable. Variations in frame content and noise often lead to suboptimal local consistency. To mitigate this, we introduce an additional local continuity constraint inspired by the Brownian bridge [36]. This stochastic process models transitions between two fixed endpoints over by any sampled local video interval $[ n ( i ) , n ( j ) ]$ . For any time step $t \in [ n ( i ) , n ( j ) ]$ within this interval, the transition density of Brownian Bridge process $\mathbf { B } ( t )$ follows a time-dependent Gaussian distribution:

$$
\mathcal { N } \left( \mathbf { v } _ { i } + \frac { t - n ( i ) } { n ( j ) - n ( i ) } ( \mathbf { v } _ { j } - \mathbf { v } _ { i } ) , \frac { t ( n ( j ) - n ( i ) ) - t ^ { 2 } ) } { n ( j ) - n ( i ) } \right) ,
$$

where $\mathbf { v } _ { i } , \mathbf { v } _ { j } \in \mathbb { R } ^ { d }$ are the visual embeddings of the first and last frames in the sampled interval. The mean trajectory $\mathbb { E } [ \mathbf { B } ( t ) ]$ linearly interpolates between the two endpoints, while the variance

$\mathrm { V a r } [ \mathbf { B } ( t ) ]$ provides uncertainty modeling that peaks in the middle of the interval. To enforce this local continuity, the Brownian bridge loss $\mathcal { L } _ { \mathrm { B B } }$ is formulated as,

$$
\mathcal { L } _ { \mathrm { B B } } = \frac { 1 } { T } \sum _ { t = 1 } ^ { T } \frac { 1 } { 2 \mathrm { V a r } [ \mathbf { B } ( t ) ] } \left. \mathbf { v } _ { t } - \mathbb { E } [ \mathbf { B } ( t ) ] \right. _ { 2 } ^ { 2 } .
$$

This loss encourages local consistency by penalizing deviations from expected trajectories, ensuring consistency across short temporal spans.

Overall Objective. The final training objective integrates both global and local constraints to achieve temporal coherence simultaneously:

$$
\mathcal { L } _ { \mathrm { A c T O L } } = \mathcal { L } _ { \mathrm { V L O } } + \lambda \mathcal { L } _ { \mathrm { B B } } ,
$$

where $\lambda$ is empirically set to balance two components.
