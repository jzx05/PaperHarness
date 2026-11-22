# 3 Reasoning-Induced NR-IQA

## Figure caption (what the figure must convey)

Figure 2: System diagram of the proposed VisualQuality-R1 trained via RL2R. Given an image pair $( x _ { i } , x _ { j } )$ with a shared text prompt $c$ , VisualQuality-R1 generates $K$ responses. Following GRPO [36], each response includes a detailed reasoning process and a predicted quality score. To assess relative visual quality, we calculate the asymmetric comparative probability that image $x _ { i }$ is perceived better than $x _ { j }$ under the Thurstone model [41]. This involves subtracting the mean predicted score of $x _ { j }$ from the $k$ -th score of $x _ { i }$ , standardized by their sample variances. A fidelity reward is derived from human preference, providing continuous supervisory signals for policy optimization.

## Method section

# 3 Reasoning-Induced NR-IQA

To harness both the powerful reasoning-inducing capabilities of RL and the intrinsically relative nature of visual quality, we propose an NR-IQA model—VisualQuality-R1—and an RL2R method of training it that seamlessly integrates the Thurstone model within GRPO. Fig. 2 shows the system diagram of VisualQuality-R1.

Figure 2: System diagram of the proposed VisualQuality-R1 trained via RL2R. Given an image pair $( x _ { i } , x _ { j } )$ with a shared text prompt $c$ , VisualQuality-R1 generates $K$ responses. Following GRPO [36], each response includes a detailed reasoning process and a predicted quality score. To assess relative visual quality, we calculate the asymmetric comparative probability that image $x _ { i }$ is perceived better than $x _ { j }$ under the Thurstone model [41]. This involves subtracting the mean predicted score of $x _ { j }$ from the $k$ -th score of $x _ { i }$ , standardized by their sample variances. A fidelity reward is derived from human preference, providing continuous supervisory signals for policy optimization.

# 3.1 VisualQuality-R1 via RL2R

Given a text prompt $c$ and an image $x$ , our goal is to fine-tune a pre-trained VLM, with policy $\pi _ { \boldsymbol { \theta } } ( \cdot | c , x )$ , to produce a scalar quality score in the range of [1, 5], following a step-by-step reasoning process, encapsulated within specially designated tags for explicit instruction and enhanced interpretability. The complete structured text prompt is provided in Table 1.

More specifically, for a training batch of images $\{ x _ { 1 } , x _ { 2 } , \dots , x _ { B } \}$ , where $B$ is the minibatch size, we apply GRPO to generate $K$ quality predictions for $x _ { i }$ , $q ( x _ { i } ) = [ q _ { 1 } ( x _ { i } ) , q _ { 2 } ( x _ { i } ) , \ldots , q _ { K } ( x _ { i } ) ] ^ { \intercal }$ . This output naturally encodes predictive uncertainty, which is crucial for making reliable relative quality ranking. Under the Thurstone model [41], the visual quality of an image is assumed to follow a Gaussian distribution. Thus, we compute the asymmetric comparative probability for each of the $B \times ( B - 1 )$ ordered image pairs by subtracting the mean quality score of $x _ { j }$ from the $k$ -th quality score of $x _ { i }$ , standardized by their sample variances:

$$
p _ { k } ( x _ { i } , x _ { j } ) = \Phi \left( \frac { q _ { k } ( x _ { i } ) - \mu ( q ( x _ { j } ) ) } { \sqrt { \sigma ^ { 2 } ( q ( x _ { i } ) ) + \sigma ^ { 2 } ( q ( x _ { j } ) ) + \gamma } } \right) , \quad \mathrm { f o r } i \neq j ,
$$

where $\Phi ( \cdot )$ is the standard Gaussian cumulative distribution function. $\mu ( q ( x _ { j } ) )$ and $\sigma ^ { 2 } ( q ( x _ { j } ) )$ represent the mean and variance of the quality predictions for $x _ { j }$ , respectively. $\gamma$ is a small positive constant to avoid any potential division by zero. Compared to previous ranking-based NR-IQA models that fix the variance parameter in Eq. (1) to one, we explicitly leverage sample variances derived from GRPO. This gives us an opportunity to dynamically accommodate predictive uncertainty for different images. Meanwhile, using the sample mean for quality comparison stabilizes the asymmetric probability estimate and the subsequent reward calculation by appropriately penalizing outlier predictions.

The true preference $p ( x _ { i } , x _ { j } )$ is derived from human mean opinion scores (MOSs):

$$
p ( x , y ) = \left\{ { \begin{array} { l l } { 1 } & { { \mathrm { i f ~ } } \mathrm { M O S } ( x ) > \mathrm { M O S } ( y ) } \\ { 0 . 5 } & { { \mathrm { i f ~ } } \mathrm { M O S } ( x ) = \mathrm { M O S } ( y ) } \\ { 0 } & { { \mathrm { o t h e r w i s e } } } \end{array} } \right.
$$

An important aspect of our RL2R algorithm is that we define the reward function $r _ { k } ( x _ { i } )$ for each quality estimate $q _ { k } ( x _ { i } )$ as the fidelity measure [42]—a continuous analogue of the discretized binary

reward [13, 21], averaged across all $B - 1$ image pairs:

$$
r _ { k } ( x _ { i } ) = \frac { 1 } { B - 1 } \sum _ { j \neq i } \left( \sqrt { p ( x _ { i } , x _ { j } ) p _ { k } ( x _ { i } , x _ { j } ) } + \sqrt { ( 1 - p ( x _ { i } , x _ { j } ) ) ( 1 - p _ { k } ( x _ { i } , x _ { j } ) ) } \right) .
$$

This continuous reward feedback provides precise guidance during RL2R by capturing subtle variations in quality ranking, thus improving generalization across diverse distortion scenarios. We collect $K$ fidelity rewards for $x _ { i }$ into the vector $r ( x _ { i } ) = [ r _ { 1 } ( x _ { i } ) , r _ { 2 } ( x _ { i } ) , \ldots , r _ { K } ( x _ { i } ) ] ^ { \intercal }$ , and compute the relative advantage $a _ { k } ( x _ { i } )$ by standardizing rewards within group:

$$
a _ { k } ( x _ { i } ) = \frac { r _ { k } ( x _ { i } ) - \mu ( r ( x _ { i } ) ) } { \sigma ( r ( x _ { i } ) ) } .
$$

The final policy update of $\pi _ { \boldsymbol { \theta } } ( \cdot | c , x _ { i } )$ is guided by the regularized objective in GRPO:

$$
\begin{array} { l } { \displaystyle \ell ( \theta ) = \frac { 1 } { B K } \sum _ { i = 1 } ^ { B } \sum _ { k = 1 } ^ { K } \Bigg ( \operatorname* { m i n } \left( \frac { \pi _ { \theta } \left( o _ { k } | c , x _ { i } \right) } { \pi _ { \theta _ { \mathrm { o d } } } \left( o _ { k } | c , x _ { i } \right) } a _ { k } ( x _ { i } ) , \mathrm { c l i p } \left( \frac { \pi _ { \theta } \left( o _ { k } | c , x _ { i } \right) } { \pi _ { \theta _ { \mathrm { o d } } } \left( o _ { k } | c , x _ { i } \right) } , 1 - \epsilon , 1 + \epsilon \right) a _ { k } ( x _ { i } ) \right) } \\ { \displaystyle ~ - \beta D _ { \mathrm { K L } } \left( \pi _ { \theta } \left( o _ { k } | c , x _ { i } \right) \| \pi _ { \mathrm { r e f } } \left( o _ { k } | c , x _ { i } \right) \right) \Bigg ) . } \end{array}
$$

Here, $\pi _ { \theta _ { \mathrm { r e f } } } ( \cdot | c , x _ { i } )$ denotes the stable reference policy obtained after VLM pre-training, and $\pi _ { \theta _ { \mathrm { o l d } } } ( \cdot | c , x _ { i } )$ is the policy from the previous RL2R training epoch, from which we sample $K$ reasoning trajectories $o = \{ o _ { k } \} _ { k = 1 } ^ { K }$ . The second KL divergence term is approximated by

$$
D _ { \mathrm { K L } } \left( \pi _ { \theta } ( o _ { k } | c , x _ { i } ) \| \pi _ { \mathrm { r e f } } ( o _ { k } | c , x _ { i } ) \right) = \frac { \pi _ { \mathrm { r e f } } ( o _ { k } | c , x _ { i } ) } { \pi _ { \theta } ( o _ { k } | c , x _ { i } ) } - \log \frac { \pi _ { \mathrm { r e f } } ( o _ { k } | c , x _ { i } ) } { \pi _ { \theta } ( o _ { k } | c , x _ { i } ) } - 1 ,
$$

incorporated to ensure that the updated policy $\pi _ { \boldsymbol { \theta } } ( \cdot | c , x _ { i } )$ does not deviate excessively from $\pi _ { \mathrm { r e f } } ( { \cdot } | \boldsymbol { c } , x _ { i } )$ . $\epsilon$ is the clipping threshold to prevent large and potentially destabilizing updates to the policy. The coefficient $\beta$ serves as a balancing factor between the reward-weighted likelihood term and the KL regularization term.

We conclude this section by highlighting the key strengths of our VisualQuality-R1. First, VisualQuality-R1 inherits all the advantages of ranking-based NR-IQA models, enabling effective multi-dataset training, active fine-tuning, and continual model adaptation without requiring perceptual scale realignment [31], a feature notably absent in regression-based NR-IQA approaches. Second, trained via RL2R, VisualQuality-R1 mitigates the scalability and overfitting issues inherent in SFT-based models. Third, VisualQuality-R1 promises to both improve model generalizability and furnish contextually rich textual justifications alongside numerical quality scores, thereby boosting its practical relevance in real-world IQA applications.
