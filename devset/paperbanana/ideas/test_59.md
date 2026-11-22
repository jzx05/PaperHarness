# 3 Proposed Method

## Figure caption (what the figure must convey)

Figure 1: Overview of the proposed pipeline (illustrative hyperparameters). (a) For each pixel $x$ , the pre-trained diffusion model yields a feature representation $\mathbf { z } _ { x }$ , an uncertainty estimate $\mathrm { e D A L D } ( x )$ , and the class prediction ${ \hat { y } } ( x )$ (here shown with $T = 2$ diffusion steps and $L = 3$ layers purely for illustration). (b) These outputs drive our two-stage selection: Stage 1 picks $K = 5$ representative pixels per image to form a global pool of size $M = 1 0$ , then Stage 2 applies the uncertainty criterion to select the final $b = 5$ pixels (all parameter values are example settings, not the exact experimental hyperparameters).

## Method section

# 3 Proposed Method

In this work, we present a novel two-stage active learning pipeline tailored for semantic segmentation under a strictly low-budget setting. Our approach integrates the strengths of pre-trained diffusion models for feature extraction with a two-pronged sample selection strategy that first ensures representation diversity and then refines the selection using uncertainty estimation. The overall pipeline is illustrated in Figure 1 and detailed in Algorithm 1.

# 3.1 Preliminaries

Problem Setup. Let ${ \mathcal { T } } = \{ I ^ { ( n ) } \} _ { n = 1 } ^ { N }$ denote a set of $N$ images, where each image $I _ { i }$ contains pixels. At each AL round $r \in [ R ]$ with a labeled pixel set $\mathcal { L } _ { r }$ and an unlabeled set $\mathcal { U } _ { r }$ , we select a subset $S _ { r } \subseteq \mathcal { U } _ { r }$ such that $| S _ { r } | = b$ for annotation, where $b$ is a pre-defined labeling budget per round. More specifically, active learning involves the following steps in each $r$ -th round:

1. Measure how informative each pixel in (or a subset of) $\mathcal { U } _ { r }$ is   
2. Select a subset $S _ { r } \subseteq \mathcal { U } _ { r }$ that consists of $b$ “most informative” pixels   
3. Update both $\mathcal { L } _ { r + 1 }  \mathcal { L } _ { r } \cup \mathcal { S } _ { r }$ and $\smash { \mathcal { U } _ { r + 1 }  \mathcal { U } _ { r } \setminus \mathcal { S } _ { r } }$   
4. Retrain the segmentation model on $\mathcal { L } _ { \boldsymbol { r } + 1 }$

In this work, we focus on extremely low-budget setting i.e., $b \ll ( N \times H \times W )$ , the total number o pixels. The challenge is then to select highly informative pixels for robust generalization in semantic segmentation tasks.

Require: Image set $\mathcal { T }$ , labeled pixel set $\mathcal { L } _ { r }$ , unlabeled pixel set $\mathcal { U } _ { r }$ , diffusion feature extractor $f$ , current segmentation head $s _ { \theta }$ , the number of candidates per image $K$ , global candidate pool size $M$ , per-round budget $b$ .

Ensure: Update labeled set $\mathcal { L } _ { r }$ and unlabeled set $\mathcal { U } _ { r }$ with $b$ new annotated pixels.

1: $\mathcal { M } _ { 0 }  \emptyset$ // Initialize the global candidate pool   
2: // Stage 1: Representation-based Candidate Selection   
3: for each image $I \in \mathcal { T }$ do   
4: Extract multi-scale features $\mathcal { Z } = \{ \mathbf { z } _ { \mathrm { x } } \} _ { \mathrm { x } \in I , \mathrm { x } \in \mathcal { U } }$ using $f$   
5: Select a set of $K$ representative pixels $\mathcal { R }$ by applying MaxHerding to $\mathcal { Z }$   
6: $\mathcal { M } _ { 0 }  \mathcal { M } _ { 0 } \cup \mathcal { R }$   
7: end for   
8: Obtain the global candidate pool $\mathcal { M }$ of size $M$ by applying MaxHerding to $\mathcal { M } _ { 0 }$   
9: // Stage 2: Uncertainty-driven Selection   
10: for each $\mathbf { x } \in \mathcal { M }$ do   
11: Compute $\mathrm { e D A L D ( x ) }$ as in Eq. (8) using the segmentation head $s _ { \theta }$ and $f$   
12: end for   
13: $B _ { r } \gets \mathrm { T o p } { - } b$ pixels from $\mathcal { M }$ sorted by descending eDALD $\left( \mathbf { x } \right)$   
14: $\mathcal { L } _ { r + 1 }  \mathcal { L } _ { r } \cup \mathcal { B } _ { r }$ , $\mathcal { U } _ { r + 1 }  \mathcal { U } _ { r } \backslash B _ { r }$   
15: return $\mathscr { L } _ { r + 1 } , \mathscr { U } _ { r + 1 }$

Diffusion-based Semantic Segmentation. Our segmentation framework builds on the LEDM architecture [15] and exploits a pre-trained diffusion model denoted as $f ( \cdot ) - e . g .$ , DDPM [13] to extract robust multi-scale features. Note that it is crucial to utilize good representations, particularly in low-budget regimes, as a segmentation model trained on a small labeled set itself would not be sufficient to learn good representations.

For an image $I$ , the diffusion model produces feature maps at multiple denoising timesteps $t \in$ $\{ t _ { 1 } , t _ { 2 } , \ldots , t _ { T } \}$ and layers $l \in \{ l _ { 1 } , l _ { 2 } , \ldots , l _ { L } \}$ . For a given pixel $_ \textrm { x }$ in an image $I$ (at coordinates $( w , h )$ , where $1 \leq w \leq W$ and $1 \leq h \leq H$ ), let $f _ { t , l } ( \mathbf { x } ) \mathbf { \bar { \Psi } } \in \mathbb { R } ^ { D _ { t , l } }$ denote a feature vector from a layer $l$ at denoising timestep $t$ . We obtain a multi-scale representation by concatenating these features:

$$
\mathbf { z } _ { \mathbf { x } } : = \left[ f _ { t _ { 1 } , l _ { 1 } } ( \mathbf { x } ) ; \ldots ; f _ { t _ { 1 } , l _ { L } } ( \mathbf { x } ) ; \ldots ; f _ { t _ { T } , l _ { 1 } } ( \mathbf { x } ) ; \ldots ; f _ { t _ { T } , l _ { L } } ( \mathbf { x } ) \right] \in \mathbb { R } ^ { D } ,
$$

where $\begin{array} { r } { D = \sum _ { i = 1 } ^ { T } \sum _ { j = 1 } ^ { L } D _ { t _ { i } , l _ { j } } } \end{array}$ . This comprehensive feature vector $\mathbf { z } _ { \mathrm { x } }$ encapsulates rich semantic cues learned during the diffusion process as demonstrated in [15]. We omit the subscript $_ \textrm { x }$ when it is clear from context.

The predicted probability of segmentation for $C$ object classes is produced by a lightweight segmentation head $s _ { \theta } : \mathbb { R } ^ { D ^ { \bullet } } \to \mathbb { R } ^ { \widetilde { C } }$ . It consists of a 2-layer MLP with a ReLU activation and batch normalization, followed by a softmax layer. Note that we deliberately add a parameter notation $\theta$ only for the segmentation head $s _ { \theta }$ not for the diffusion model $f$ , to describe that we only update the segmentation head not the diffusion model.

# 3.2 Representation-based Candidate Selection

Representation-based AL methods rely on the pairwise similarity measure. Hence, it is often infeasible to select pixels from all possible $( N \times H \times W )$ pixels, as it requires $O ( N ^ { 2 } W ^ { 2 } H ^ { 2 } )$ computation for a pairwise comparison. To tackle this problem, we adopt a two-step strategy that leverages the MaxHerding algorithm [16], a representation-based AL method, in each step to ensure diversity while reducing computational complexity; please refer to Line 1–8 in Algorithm 1.

We first identify $K$ representative pixels within each image $I$ . More specifically, for each pixel $\mathbf x \in I$ we obtain a multi-scale feature vector $\mathbf { z }$ extracted from the diffusion model $f$ using Eq. (2). We then greedily select an optimal pixel $\tilde { \mathrm { x } } ^ { * }$ at a time using generalized coverage $\hat { \mathrm { C } } _ { k }$ [16] as follows:

$$
\tilde { \mathbf { x } } ^ { * } \in \underset { \tilde { \mathbf { x } } \in I , \tilde { \mathbf { x } } \in \mathcal { U } } { \mathrm { a r g m a x } } \hat { \mathbf { C } } _ { k } ( \mathcal { L } \cup \{ \tilde { \mathbf { x } } \} ) \mathrm { w h e r e } \hat { \mathbf { C } } _ { k } ( \mathcal { L } \cup \{ \tilde { \mathbf { x } } \} ) : = \frac { 1 } { | \mathcal { U } | } \sum _ { \mathbf { x } \in \mathcal { U } } \left[ \underset { \mathbf { x ^ { \prime } } \in \mathcal { L } \cup \{ \tilde { \mathbf { x } } \} } { \mathrm { m a x } } k ( \mathbf { x } , \mathbf { x ^ { \prime } } ) \right] .
$$

Here, $k$ is a function that measures pairwise similarity between x and $\mathrm { x ^ { \prime } }$ . We simply use a RBF kernel for $k$ as $\begin{array} { r } { k ( \mathbf { x } , \mathbf { x } ^ { \prime } ) = \exp \left( - \frac { \vert \vert \mathbf { z } _ { \mathbf { x } } - \mathbf { z } _ { \mathbf { x } ^ { \prime } } \vert \vert _ { 2 } ^ { 2 } } { \sigma ^ { 2 } } \right) } \end{array}$ . We repeat this until we obtain $K$ pixels yielding a compact yet diverse subset $\mathcal { R }$ for each image $\dot { I }$ .

By restricting the search space for selecting pixels to an individual image, we reduce the size of candidates to $( H \times W )$ compared to $( N \times H \times W )$ . We obtain the initial global pool $\mathcal { M } _ { 0 }$ by merging the selected subset $\mathcal { R }$ for each image $I$ . This pool has size $( N \times K )$ , which is much smaller than $( N \times H \times W )$ . To further refine these candidates, we apply MaxHerding again across the entire merged set to select $M$ representative pixels, which form a candidate pool for the final $b$ pixels. The final global pool $\mathcal { M }$ of size $M$ thus achieves good coverage over all images collectively. Typically, $M \ll N \cdot H \cdot W$ .

Through this stage, we ensure that our final candidate set $\mathcal { M }$ is both diverse (capturing the data manifold effectively) and manageable in size, laying the foundation for more targeted selection via uncertainty in the next step.

# 3.3 Uncertainty-driven Selection

Diffusion-based Active Learning by Disagreement (DALD). From the diverse candidate pool $\mathcal { M }$ , we further refine our selection by identifying the most informative $b$ pixels using an uncertainty-based measure; refer to Line 9–13 in Algorithm 1. Our method uniquely exploits the structure of the diffusion model: each pixel x is associated with multiple feature vectors.

Inspired by the BALD objective in Eq. (1), we propose Diffusion-based Active Learning by Disagreement (DALD) that selects a new data point as follows:

$$
\mathbf { x } ^ { * } \in \underset { \mathbf { x } \in \mathcal { U } } { \operatorname { a r g m a x } } \ \operatorname { I } ( \hat { Y } ; Z \mid \mathbf { x } , s _ { \theta } , f )
$$

where $\hat { Y }$ denotes a random variable for the predicted label of a pixel $_ \textrm { x }$ and $Z$ denotes a random variable for the concatenated multi-scale features from x computed using Eq. (2). Note that the stochasticity of $Z$ comes from noise added to $_ \textrm { x }$ at $t _ { 1 } , \dots , t _ { T }$ timesteps. We define this conditional distribution of $Z$ given x as $q ( \cdot \mid \mathbf { x } ; f )$ . Furthermore, suppose $X$ denotes a random variable for a pixel x, then the computational probabilistic graphical model is defined as $X  Z  { \hat { Y } }$ , assuming that $X$ does not provide additional information about $\hat { Y }$ knowing $Z$ .

The motivation of DALD is to select a data point where information gain for a noised multi-scale feature $Z$ is maximized given a label $y$ . Intuitively, if the information gain of a multi-scale feature is close to 0, knowing the label $y$ does not help removing the ambiguity of the feature,1 while if the information gain of a multi-scale is high, knowing the label $y$ significantly removes the uncertainty of the noised feature.

The mutual information in Eq. (4) can be decomposed into the following two terms:

$$
\operatorname { I } ( { \hat { Y } } ; Z \mid \operatorname { x } , s _ { \theta } , f ) = \underbrace { \operatorname { H } ( { \hat { Y } } \mid \operatorname { x } , s _ { \theta } , f ) } _ { \operatorname { U n c o n d i t i o n a l ~ e n t r o p y } } - \underbrace { { \mathbb { E } } } _ { \mathbf { z } \sim q ( \cdot | \mathbf { x } ) } \left[ \underbrace { \operatorname { H } ( { \hat { Y } } \mid Z = \mathbf { z } , \mathbf { x } , s _ { \theta } ) } _ { \mathrm { C o n d i t i o n a l ~ e n t r o p y } } \right] .
$$

We compute the uncertainty of the predicted label $\hat { Y }$ instead of a multi-scale feature $Z$ to make computation easy.

The computation of conditional entropy is relatively more straightforward. As $\hat { Y }$ is conditionally independent to a clean pixel $_ \textrm { x }$ given a multi-scale feature $\mathbf { z }$ , the expected conditional entropy can be approximated using $M$ samples of $\mathbf { z }$ , as follows:

$$
\underset { \mathbf { z } \sim q ( \cdot | \mathbf { x } ) } { \mathbb { E } } \big [ \mathrm { H } ( \hat { Y } \mid Z = \mathbf { z } , \mathbf { x } ) \big ] \approx - \frac { 1 } { M } \sum _ { m = 1 } ^ { M } \sum _ { y \in \mathcal { D } } \hat { p } _ { \theta } ( y | \mathbf { z } ^ { ( m ) } ) \cdot \log \hat { p } _ { \theta } ( y | \mathbf { z } ^ { ( m ) } )
$$

where $\hat { p } _ { \boldsymbol { \theta } } ( y | \mathbf { z } ) = s _ { \boldsymbol { \theta } } ( \mathbf { z } ) _ { y }$ . Therefore, conditional entropy is approximated as the mean of entropy. In contrast, we compute the unconditional entropy as the entropy of the mean predictions as follows:

$$
\mathrm { H } ( \hat { Y } \mid \mathrm { x } , s _ { \theta } , f ) \approx - \sum _ { y \in \mathcal { Y } } \bar { p } _ { \theta } ( y | \mathrm { x } ) \cdot \log \bar { p } _ { \theta } ( y | \mathrm { x } ) , \mathrm { ~ w h e r e ~ } \bar { p } _ { \theta } ( y | \mathrm { x } ) = \frac { 1 } { M } \sum _ { m = 1 } ^ { M } \hat { p } _ { \theta } ( y | \mathbf { z } ^ { ( m ) } ) .
$$

Entropy-Augmented DALD (eDALD). Although disagreement-based selection has the advantage of being less sensitive to aleatoric (or irreducible) uncertainty, it also has a clear limitation: it does not account for the confidence of model predictions. For example, two different segmentation models may output identical mutual information for a given pixel, although one may produce a low entropy (high confidence) output, while the other yields a high entropy (low confidence) output. This discrepancy illustrates that disagreement alone may fail to capture the full picture of predictive uncertainty.

As a simple and computationally inexpensive remedy to this limitation, we introduce an additional entropy term based on a separate sample. Specifically, our selection objective becomes the following:

$$
\begin{array} { r } { \mathbf { x } ^ { * } = \underset { \mathbf { x } \in \mathcal { U } } { \mathrm { a r g m a x ~ } } \mathrm { e D A L D } ( \mathbf { x } ) , \mathrm { ~ w h e r e ~ } \mathrm { e D A L D } ( \mathbf { x } ) = \mathrm { I } \big ( \hat { Y } ; Z \mid \mathbf { x } , s _ { \theta } , f \big ) + \mathrm { H } \big ( \hat { Y } \mid \mathbf { z } ^ { ( 0 ) } , \mathbf { x } \big ) . } \end{array}
$$

where $\mathbf { z } ^ { ( 0 ) }$ denotes an independently drawn sample, separate from sample $m = 1 , 2 , \ldots , M$ used to estimate the mutual information. This extra entropy term highlights pixels where the model is less confident, further enhancing the sensitivity of acquisition to both disagreement and absolute uncertainty.

# 3.4 Overall Selection and Training Procedure

Our complete active learning pipeline is summarized in Algorithm 1. At each of the $R$ rounds, we (1) extract multi-scale diffusion features $\mathbf { z } _ { \mathrm { x } }$ for all unlabeled pixels $\mathrm { ~ x ~ } \in \mathcal { U }$ , (2) select $b$ pixels through our two-stage sampler (MaxHerding eDALD), (3) annotate their labels and update the labeled/unlabeled sets, and (4) train on the expanded labeled set.

During training, the segmentation head $s _ { \theta }$ is optimized via a cross-entropy loss computed over the up-to-date labeled set $\mathcal { L }$ :

$$
\theta ^ { * } \in \underset { \theta } { \operatorname { a r g m i n } } - \frac { 1 } { | \mathcal { L } | } \sum _ { ( \mathbf { x } , y ) \in \mathcal { L } } \log \hat { p } _ { \theta } ( y | \mathbf { x } , f ) .
$$

This cycle is repeated over $R$ rounds, allowing the model to progressively learn from a carefully curated and highly informative set of pixels while keeping the annotation costs minimal.
