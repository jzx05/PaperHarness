# 3 Translation Calibration

## Figure caption (what the figure must convey)

Figure 1: The illustration of quality-aware decoding (top) and our calibration method (bottom). The former explores the decoding space by adding an extra step during test-time decoding, which involves multiple rounds of sampling followed by reranking or voting to select the highest-scoring output. Our method focuses on training-time optimization, aiming to calibrate the likelihoods of hypotheses to their corresponding quality scores, enabling effective approximated MAP decoding.

## Method section

# 3 Translation Calibration

Formally, given a parameterized auto-regressive language model $p _ { \theta }$ and a translation instruction $x$ , the log-likelihood of a translation hypothesis $y _ { i }$ is denoted as $z _ { \theta } ( y _ { i } | x ) = \log p _ { \theta } ( y _ { i } | x )$ . Meanwhile, the quality of this translation can be defined as $q ( y _ { i } | x )$ where $q$ represents any external quality evaluation model. When sampling hypotheses $y$ from $p _ { \theta }$ conditioned on $x$ , both $z _ { \theta } ( y | x )$ and $q ( y | x )$ can be viewed as random variables defined over the output space. Our goal is to calibrate the likelihoods of generated hypotheses with their quality to maximize the correlation between $z _ { \theta } ( y | x )$ and $q ( y | x )$ .

Here, we use the statistic, i.e., Pearson correlation coefficient $\rho ( a , b )$ , to quantify the correlation. Let $a , b : \mathcal { V } \to \mathbb { R }$ be two real-valued functions defined over a domain $\mathcal { V }$ . Their covariance with respect to a data distribution $p ( y )$ is defined as

$$
\mathrm { c o v } ( a , b ) = \mathbb { E } _ { y \sim p } \left[ ( a ( y ) - \mathbb { E } _ { y \sim p } [ a ( y ) ] ) \left( b ( y ) - \mathbb { E } _ { y \sim p } [ b ( y ) ] \right) \right] .
$$

The corresponding Pearson score between $a$ and $b$ is given by

$$
\rho ( a , b ) = \frac { \mathrm { c o v } ( a , b ) } { \sqrt { \mathrm { c o v } ( a , a ) \mathrm { c o v } ( b , b ) } } = \frac { \mathbb { E } _ { y \sim p } \left[ \left( a ( y ) - \mu _ { a } \right) \left( b ( y ) - \mu _ { b } \right) \right] } { \sigma _ { a } \sigma _ { b } } ,
$$

where $\mu _ { a } , \mu _ { b }$ and $\sigma _ { a } , \sigma _ { b }$ denote expectations and standard deviations, respectively. This formulation computes the correlation by normalizing the expected product of their centered values. Due to its scale-invariance and ability to capture trend consistency, the Pearson correlation coefficient is widely used in translation metric meta-evaluation.

In this study, we calculate and optimize $\rho$ with respect to the likelihood of hypotheses $z _ { \theta } ( y | x )$ and the quality score $q ( y | x )$ . Practically, given the intractably large decoding space, we employ Monte Carlo sampling for approximation. For each source sentence $x$ , we generate $k$ hypotheses $y _ { i }$ $( i \in \{ 1 , \ldots , k \} )$ ) by repeatedly prompting a large language model $\theta$ with nucleus sampling, and compute the corresponding $z _ { \theta } ( y _ { i } | x )$ and $q ( y _ { i } | x )$ , and estimate the corresponding $\mu _ { z } , \mu _ { q }$ and $\sigma _ { z } , \sigma _ { q }$

Notably, the standard definition of correlation assumes expectations under sampling from the full distribution, i.e., unweighted correlation. Here, however, we use nucleus sampling, which introduces a biased estimate by restricting sampling to high-probability regions. This approach is motivated by two factors: (1) uniform sampling over the output space is infeasible due to its vast size, and (2) following Ott et al. [2018], we focus on correlations among likely hypotheses. Accordingly, we define the Pearson-based loss using estimates under the nucleus-induced distribution $\tilde { p }$ as follows:

$$
\mathcal { L } _ { \mathrm { p e a r s o n } } = - \frac { 1 } { k } \sum _ { \substack { y _ { i } \sim \tilde { p } _ { \theta } ( \cdot \vert x ) } } ^ { k } \left( \frac { z _ { \theta } ( y _ { i } \vert x ) - \mu _ { z } } { \sigma _ { z } } \cdot \frac { q ( y _ { i } \vert x ) - \mu _ { q } } { \sigma _ { q } } \right) .
$$

We additionally introduce a supervised fine-tuning (SFT) term on the highest-scoring samples as a regularizer to ensure that the model’s likelihood distribution remains grounded in high-quality translations, since the Pearson objective alone enforces correlation but does not constrain the absolute scale. The final loss for calibration is formulated as $\mathcal { L } _ { \mathrm { c a l } } = \mathcal { L } _ { \mathrm { p e a r s o n } } + \mathcal { L } _ { \mathrm { s f t } }$ .

An off-policy formulation can be obtained by trivially replacing the current model $p _ { \theta }$ with an external model $p _ { \theta ^ { \ast } }$ for sampling. Overall, by minimizing $\mathcal { L } _ { \mathrm { c a l } }$ , we encourage the Pearson score between $z$ and $q$ to increase. In practice, we use a gradient-based optimizer, Adam, to optimize $\theta$ for this goal, with gradients propagated through $z _ { \theta }$ , $\mu _ { z }$ , and $\sigma _ { z }$ . Despite its simplicity, several important characteristics are captured in this formulation:

• It models hypothesis qualities from a holistic view, enabling the model to make finer-grained distinctions in translation quality within the decoding space. • It considers the value of translation quality by the metric function $q ( \cdot | x )$ , which is ignored in virtually all existing methods based on Bradley-Terry and Plackett-Luce, such as CPO. • Pearson’s correlation inherently applies normalization to a group of both likelihood and quality points. This normalization makes the objective invariant to scale and shift, thereby promoting stable and robust optimization across diverse input distributions. • The objective, i.e., the Pearson’s score itself, is inherently shared with that of translation metric meta-evaluation, offering a unified perspective for both quality optimization and estimation. Meanwhile, unlike other statistics like Spearman’s or Kendall’s scores, Pearson’s coefficient is differentiable and thus suitable for gradient-based optimization frameworks.

Overall, the Pearson loss can be reduced to a mere dot product between two sets of normalized points, see Appendix C.1. Despite extreme simplicity, we show in the next sections that it is highly effective in simultaneously optimizing translation quality and quality estimation within a single model.
