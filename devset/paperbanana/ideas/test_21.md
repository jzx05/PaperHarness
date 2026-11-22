# 3 The AutoSciDACT Pipeline

## Figure caption (what the figure must convey)

Figure 1: Illustration of the scientific method (top row) and the AutoSciDACT pipeline (bottom row), emphasizing the corresponding methodological steps implemented within AutoSciDACT.

## Method section

# 3 The AutoSciDACT Pipeline

The AutoSciDACT pipeline consists of two phases: pre-training and discovery. The aim of the pre-training phase is to learn an expressive, low-dimensional representation of a scientific dataset that retains key semantic features while reducing potentially hundreds or thousands of input dimensions to a handful. The discovery phase uses these embeddings in the NPLM anomaly detection and hypothesis testing framework to search for novelty in a scientific dataset. AutoSciDACT is designed for discovering statistically significant anomalies, prioritizing detection of distributional shifts (e.g. overdensities, distortions, outlier clusters) with respect to a background-only hypothesis, rather than instance-level anomalies. The power of NPLM (and any statistical test) degrades with data dimensionality, quickly requiring prohibitively large sample sizes to make statistically significant observations of small signals. As such, the reduction in the pre-training phase is critical. The bottom row of Fig. 1 summarizes the key steps and features of AutoSciDACT.

# 3.1 Pre-Training: Contrastive Embeddings

The backbone of our pipeline is an encoder $f _ { \theta } : \mathcal { X }  \mathbb { R } ^ { d }$ trained with contrastive learning to map raw data from its high-dimensional input space $\mathcal { X }$ to a low-dimensional representation in $\mathbb { R } ^ { d }$ . Contrastive objectives are designed to maximize alignment between like inputs (positive pairs) while separating unlike inputs (negative pairs) in the learned space. We use the SimCLR framework [5], which trains an encoder $f _ { \theta }$ alongside a projection head $g _ { \phi }$ (typically a small MLP) with the following contrastive loss:

$$
\mathcal { L } _ { \mathrm { S i m C L R } } = - \sum _ { i \in { \cal B } } \log \frac { \exp ( \sin ( \mathbf { z } _ { i } , \tilde { \mathbf { z } } _ { i } ) / \tau ) } { \sum _ { j \ne i } \exp ( \sin ( \mathbf { z } _ { i } , \mathbf { z } _ { j } ) / \tau ) } ,
$$

where $\mathbf { z } = g _ { \phi } ( f _ { \theta } ( \mathbf { x } ) )$ , $\left( \mathbf { z } _ { i } , \tilde { \mathbf { z } } _ { i } \right)$ are a positive pair, $\sin ( \cdot , \cdot )$ is the cosine similarity, $\tau$ is a configurable temperature, and the sum in the denominator runs over all other pairings in a batch $\boldsymbol { B }$ . Traditionally, positive pairs $\left( \mathbf { x } _ { i } , \tilde { \mathbf { x } } _ { i } \right)$ are constructed on-the-fly from inputs $\mathbf { x } _ { i } \in \boldsymbol { B }$ using random augmentations that preserve semantic meaning. The projection head $g _ { \phi }$ is discarded after training, with embeddings $\mathbf { h } = f _ { \theta } ( \mathbf { x } )$ used for downstream tasks.

In AutoSciDACT we use supervised contrastive learning (SupCon) [9], which leverages labeled training data to create positive pairs from the same class and negative pairs from different classes. The training objective is a simple generalization of the SimCLR loss:

$$
\mathcal { L } _ { \mathrm { S u p C o n } } = - \sum _ { i \in \mathcal { B } } \frac { 1 } { | P ( i ) | } \sum _ { p \in P ( i ) } \log \frac { \exp ( \sin ( \mathbf { z } _ { i } , \mathbf { z } _ { p } ) / \tau ) } { \sum _ { j \ne i } \exp ( \sin ( \mathbf { z } _ { i } , \mathbf { z } _ { j } ) / \tau ) } ,
$$

where $P ( i )$ is the set of all positive (same-class) pairs of input $i$ in the batch. Using labels to define $P ( i )$ encodes a much richer notion of similarity from the full spectrum of a given input class, rather than having to indirectly learn (or fail to learn) important features from views of individual inputs. This also avoids the ill-defined question of identifying the "best" augmentations that promote expressive learned features. Practitioners in many scientific domains have ready access to large quantities of labeled training data from high-quality simulations or expert-labeled databases, so requiring labels is not often a significant bottleneck. When augmentations are desirable to encourage learning scientifically relevant meta-features (e.g. Lorentz invariance for particle physics datasets), or if class labels are unavailable, SupCon can easily incorporate augmented views in the positive set $P ( i )$ . In conjunction with labels, this offers a way to inject additional scientific domain knowledge via tailored augmentations.

In addition to the contrastive objective ${ \mathcal { L } } _ { \mathrm { { S u p C o n } } }$ we include an optional supervised cross-entropy loss $\mathcal { L } _ { \mathrm { C E } }$ , which we found beneficial for learning embeddings with a more regular structure and class separation. Our full loss function is thus

$$
\begin{array} { r } { \mathcal { L } = \mathcal { L } _ { \mathrm { S u p C o n } } + \lambda _ { \mathrm { C E } } \mathcal { L } _ { \mathrm { C E } } , } \end{array}
$$

where $\lambda _ { \mathrm { C E } } \sim 0 . 1 \textrm { - } 0 . 5$ is set to make the classification objective sub-dominant.

# 3.2 Discovery: Anomaly Detection & Hypothesis Testing

In the discovery phase we use the embedding $f _ { \theta }$ to process unseen datasets and search for anomalous clusters, overdensities, or outliers in the low-dimensional space. The search process is a classic scientific hypothesis test: a reference dataset $\mathcal { R }$ composed of known backgrounds is compared to an observed dataset $\mathcal { D }$ of unknown composition, and we seek to accept or reject the null hypothesis that $\mathcal { R }$ and $\mathcal { D }$ are identically distributed (i.e. there are no new phenomena in the observed data). We implement this test with NPLM, which in conjunction with the expressive learned embeddings enables extraordinary sensitivity to new signals.

The NPLM algorithm NPLM builds on the classical likelihood ratio test introduced by Neyman et al. [52], using a test statistic defined as:

$$
t ( \mathcal { D } ) = 2 \operatorname* { m a x } _ { w } \sum _ { x \in \mathcal { D } } \log \frac { \mathcal { L } ( x | \mathcal { H } _ { w } ) } { \mathcal { L } ( x | \mathcal { H } _ { \mathbf { 0 } } ) } .
$$

A trainable model $f _ { w } ( x )$ parametrizes a family of alternative hypotheses $\mathcal { H } _ { w }$ with respect to the null $\mathcal { H } _ { \mathbf { 0 } }$ on inputs $x \in \mathbb { R } ^ { d }$ , with a corresponding alternative density of the form:

$$
\begin{array} { r } { p ( x | \mathcal { H } _ { w } ) = p ( x | \mathcal { H } _ { 0 } ) \exp [ f _ { w } ( x ) ] . } \end{array}
$$

This formulation enables a signal-agnostic approach: instead of specifying a particular signal model, the algorithm learns the deviation directly from data by solving a maximum likelihood problem reframed as a machine learning task. We follow the model introduced in [4], where the problem is

solved as a binary classification between the data of interest $\mathcal { D }$ , labeled $y = 1$ , and the reference sample $\mathcal { R }$ , labeled $y = 0$ . The model is a Nyström approximated kernel method

$$
f _ { w } = \sum _ { i = 1 } ^ { \mathrm { M } } w _ { i } k _ { i } ( x )
$$

with $\mathrm { M } \sim \sqrt { | \mathcal { D } | + | \mathcal { R } | }$ Gaussian kernels $k _ { i }$ and trainable mixture coefficients $\{ w _ { i } \in \mathbb { R } \} _ { i = 1 } ^ { \mathrm { M } }$ , and minimizing a regularized weighted binary cross-entropy

$$
\mathcal { L } _ { \mathrm { N P L M } } [ f _ { w } ] = \sum _ { ( x , y ) } \left[ w _ { \mathcal { R } } ( 1 - y ) \log \left( 1 + e ^ { f _ { w } } \right) + y \log \left( 1 + e ^ { - f _ { w } } \right) \right] + \lambda \sum _ { i , j } w _ { i } w _ { j } k _ { i } ( x _ { j } )
$$

To ensure robustness, the size of the reference sample $| \mathcal { R } |$ is chosen to be substantially larger than the data $| \mathcal D |$ and is reweighted so that the expected yield under $\mathcal { H } _ { \mathrm { 0 } }$ matches the expected experimental one, which may differ from the observed size $| \mathcal D |$ . This design choice makes the test sensitive to both shape and normalization deviations.1

Once the training is complete, the test statistic is estimated from the solution $f _ { \hat { w } }$ as

$$
t _ { \mathrm { N P } } ( \mathcal D ) = - 2 \left( \sum _ { ( x , y ) } w _ { \mathcal R } ( 1 - y ) \left( e ^ { f _ { \hat { w } } ( x ) } - 1 \right) - y f _ { \hat { w } } ( x ) \right)
$$

To calibrate the test, we estimate the distribution $p ( t _ { \mathrm { N P } } | \mathcal { H } _ { 0 } )$ via pseudo-experiments ("toys"), generating (i.e. sampling from a larger pool) datasets under the null hypothesis and computing the corresponding test statistics to form an empirical distribution $\mathcal { T } _ { 0 }$ . The $p$ -value is then evaluated empirically as:

$$
p = \frac { 1 } { | \mathcal { T } _ { 0 } | } \sum _ { t \in \mathcal { T } _ { 0 } } \mathbb { I } [ t > t ( \mathcal { D } ) ] .
$$

It can also be estimated asymptotically from the distribution of $\mathcal { T } _ { 0 }$ , which can be fit to a suitable $\chi ^ { 2 }$ distribution [4]. The asymptotic estimate is useful in cases where the deviation of $\mathcal { D }$ with respect to $\mathcal { R }$ is large (e.g. $Z = 5 \sigma$ ), in which case the number of toys required for the empirical estimate would be prohibitively large.

The power of the NPLM test strongly depends on the choice of the kernels’ width, as it determines the scale of distortions the model is sensitive to. To mitigate this feature and make the model more robust, we adopt an extended version of the algorithm introduced in [53], where multiple widths are considered and combined to obtain a final $p$ -value. The authors of [53] explore several options for combining the tests based on "local" $p$ -values, but in this work we choose the average of $p$ -values as a rule. The average score is typically less powerful than the single "optimal" kernel, which can be considered a kind of "look-elsewhere" effect accounting for various kernel hypotheses.

We consider six different kernel widths for our experiments, with their precise numerical values chosen according to the distribution of pairwise distances between data points in the embedding space. More precisely, the first five values are the 1st, 25th, 50th, 75th, and 99th percentiles of the empirical pairwise distance distribution (computed with a subset data points from the training set); the last value is twice the 99th percentile, and it ensures sensitivity to out-of-distribution anomalies. This choice means the numerical kernel widths vary among datasets, so we denote them by their corresponding quantiles: $\sigma _ { \mathrm { k e r } } \in \left\{ q _ { 1 } , q _ { 2 5 } , q _ { 5 0 } , q _ { 7 5 } , q _ { 9 9 } , 2 q _ { 9 9 } \right\}$ .

The NPLM procedure provides a flexible, multivariate, unbinned likelihood-ratio test that is agnostic to the source of the anomaly, making it well-suited for unsupervised anomaly detection tasks. Comparisons with alternative GoF approaches presented in [50] show the impressive sensitivity of the method to subtle distortions of the data density distribution. As for any GoF approach relying on density estimation from empirical samples, limitations arise when scaling the data dimensionality. In this work, we target the curse of dimensionality by compressing high-dimensional raw data with contrastive embeddings.
