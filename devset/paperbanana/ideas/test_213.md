# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: An overview of SAEMARK.

## Method section

# 3 Methodology

We present a general framework for post-hoc, multi-bit watermarking via feature-based rejection sampling. The key observation is that different LLM generations produce distinct values of deterministic feature statistics computed over domain-appropriate units, and these statistics can be steered by selecting among naturally generated candidates, without modifying model logits, parameters or generated texts. We structure the section as follows: (1) a general framework that is extractor-agnostic, (2) theoretical guarantees with an emphasis on worst-case bounds, and (3) an effective instantiation using sparse autoencoders as feature extractors.

# 3.1 Task Definition

We adopt a multi-bit view of attribution: beyond binary detection, the objective is to encode a message $m \in \{ \bar { 0 } , 1 \} ^ { b }$ that is recoverable at detection. Personalized attribution is a special case where $m$ encodes a user identifier bound to a key.

Generation (multi-bit). Given a base LLM $\mathcal { M }$ , watermark key $k \in \mathcal { K }$ , input $\mathbf { x }$ , and message $m \in \{ 0 , 1 \} ^ { b }$ , the algorithm produces y by post-hoc selection over $\mathcal { M }$ ’s outputs (black-box/APIcompatible; no access to logits or parameters; cf. black-box watermarking [?, ?]):

$$
\mathbf { y } = \mathbf { M a r k } ( \mathcal { M } , \mathbf { x } , k , m ) .
$$

Detection (multi-bit). For any text $\mathbf { y } ^ { \prime }$ and key $k$ , the detection algorithm outputs a decoded message or reject:

$$
\operatorname { D e t e c t } ( k , \mathbf { y } ^ { \prime } ) \to m \ \mathrm { ~ o r ~ } \ \perp \ .
$$

Threat model and scope: The scheme targets three properties: key privacy (deriving $k$ from watermarked outputs is hard), verifier-held detectability (any party holding $k$ can verify), and collusion resistance (multiple keys should not facilitate forgery). Our focus is attribution without storing LLM generated text. This work does not claim cryptographic unforgeability when keys are known; preventing adversarial forgeries is an important direction for security-focused follow-ups.

# 3.2 General Framework for Feature-based Watermarking

Our approach operates on a simple intuition: suppose we have a deterministic feature extractor that maps any text sequence into a scalar value, where such values follow a predictable distribution (e.g., approximately normal) for naturally generated text. Given a watermark key $k$ encoding multi-bit information, we can derive a sequence of target scalar values from this key. During generation, we produce text chunk by chunk, ensuring each chunk yields a scalar value with the smallest difference to its corresponding target—effectively implementing rejection sampling guided by our feature-based reward function. This process steers generation toward key-dependent patterns without modifying the underlying language model.

# Algorithm 1: Watermark generation

# Algorithm 2: Watermark detection

Figure 2: Pseudocode for SAEMARK: generation and detection.

Text segmentation. We segment text into smaller units $\{ u _ { i } \} _ { i = 1 } ^ { M }$ such as sentences for natural language or function blocks for code. Each unit will carry one symbol of the watermark signal.

Feature extraction. A deterministic feature extractor $\phi : \mathcal { U } \to \mathbb { R } ^ { d }$ maps each text unit to a feature vector, from which we compute a scalar statistic $s ( u ) = g ( \phi ( u ) ) \in \mathbb { R }$ . Crucially, we assume that this statistic follows a predictable distribution when computed over naturally generated text units.

Statistical normalization. To enable analysis independent of the specific feature extractor, we normalize the statistic $s ( u )$ to a standard range $[ 0 , 1 ]$ using its empirical distribution. Specifically, we estimate the cumulative distribution function $F _ { S }$ from natural text, then map each unit’s statistic via $z ( u ) = \hat { F } ( s ( u ) )$ where $\hat { F }$ is the empirical CDF. This ensures $z ( u )$ values are approximately uniformly distributed for natural text.

Watermark generation process. Given a watermark key $k$ encoding multi-bit information, we first randomly generate a sequence of target values $\{ \tau _ { i } \} _ { i = 1 } ^ { M }$ by seeding a PRNG generator with $k$ and sampling each $\tau _ { i }$ from a suitable range deterministically. Then, for each position $i$ , we generate $N$ candidate text units from the LLM and select the candidate $c ^ { * }$ whose normalized statistic $z ( c ^ { * } )$ is closest to the target $\tau _ { i }$ .

Watermark detection process. To detect a watermark in input text, we segment it into units, compute the normalized statistic $z ( u )$ for each unit, and compare the resulting sequence $\left\{ z _ { i } \right\}$ against target sequences derived from candidate keys. We apply a two-stage CheckAlignment process to verify sequence before statistical testing.

The CheckAlignment process employs two critical filters to ensure the observed sequence $\{ z _ { i } \} _ { i = 1 } ^ { M }$ and expected target sequence $\{ \tau _ { i } \} _ { i = 1 } ^ { M }$ are sufficiently similar:

Range Similarity Filter: This constraint ensures the dynamic ranges of observed and target sequences are similar:

$$
R _ { \operatorname* { m i n } } < \frac { z _ { \operatorname* { m a x } } - z _ { \operatorname* { m i n } } } { \tau _ { \operatorname* { m a x } } - \tau _ { \operatorname* { m i n } } } < R _ { \operatorname* { m a x } }
$$

where $z _ { \operatorname* { m a x } } = \operatorname* { m a x } _ { i } z _ { i }$ , $z _ { \mathrm { m i n } } = \operatorname* { m i n } _ { i } z _ { i }$ , and similarly for $\tau$ . We set $R _ { \mathrm { m i n } } = 0 . 9 5$ , $R _ { \mathrm { m a x } } = 1 . 0 5$ .

Overlap Rate Filter: This constraint ensures sufficient overlap between the value ranges of both sequences:

$$
\frac { | \{ i : \tau _ { i } \in [ z _ { \operatorname* { m i n } } , z _ { \operatorname* { m a x } } ] \} | } { M } \geq O _ { \operatorname* { m i n } }
$$

where $M$ denotes the number of textual units in the sequence and $O _ { \operatorname* { m i n } { \bf \rho } } = 0 . 9 5$ ensures that at least $9 5 \%$ of target values fall within the observed range. These two filters aim to eliminate spurious matches: the range similarity filter prevents matching sequences with fundamentally different statistical properties, while the overlap rate filter ensures meaningful correspondence between target and observed values. Only after passing both alignment checks do we apply Student’s t-test for statistical significance. The key with the highest significance score is returned if it passes the threshold; otherwise, we classify the text as unwatermarked.

# 3.3 Theoretical Analysis and Guarantees

We provide theoretical guarantees on watermark embedding success that enable reliable detection by a conservative bound. For clarity, we present our analysis for a single textual unit and refer to our experiments for empirical validation of multi-unit performance with CheckAlignment process.

Embedding success under Gaussian assumption. Let target values $\tau$ be sampled from the feasible range $[ \mu - 2 \sigma , \mu + 2 \sigma ]$ where the feature statistic follows $S \sim { \mathcal { N } } ( \mu , \sigma ^ { 2 } )$ . Given $N$ candidate generations with feature statistics $S _ { 1 } , S _ { 2 } , \ldots , S _ { N }$ , we seek the probability of finding at least one candidate within relative tolerance $k$ of our target:

$$
\mathbb { P } ( \exists j : | S _ { j } - \tau | \le k \tau ) \ge 1 - ( 1 - p _ { \operatorname* { m i n } } ) ^ { N }
$$

Worst-case analysis and bounds. To derive conservative guarantees, consider the worst-case target $\tau = \mu + 2 \sigma$ at the boundary of the feasible range. The single-candidate success probability becomes:

$$
\operatorname* { m i n } = \mathbb { P } ( ( 1 - k ) \tau \leq S _ { j } \leq ( 1 + k ) \tau ) = \Phi \left( { \frac { ( 1 + k ) ( \mu + 2 \sigma ) - \mu } { \sigma } } \right) - \Phi \left( { \frac { ( 1 - k ) ( \mu + 2 \sigma ) - \mu } { \sigma } } \right)
$$

where $\Phi$ denotes the standard normal CDF and $p _ { \operatorname* { m i n } } = \Phi ( 2 ( 1 + k ) + k \mu / \sigma ) - \Phi ( 2 ( 1 - k ) - k \mu / \sigma ) .$

The fundamental insight is that observed feature statistics are tightly bounded to target values. Setting strict tolerance $k$ guarantees strong detection accuracy: embedding succeeds with high probability $1 - ( 1 - p _ { \operatorname* { m i n } } ) ^ { N }$ even with conservative parameters, while detection maintains precision because legitimate watermarks exhibit tight statistical binding that unwatermarked text cannot match. This framework provides exponential improvement with candidate count $N$ , enabling principled computeaccuracy tradeoffs validated empirically across diverse tasks.

# 3.4 Sparse Autoencoder Instantiation

What concrete feature extractor should we use? We need statistics that are deterministic, semantically meaningful, and statistically regular. Sparse autoencoders—interpretability tools designed to understand language model internals—provide an ideal solution. They decompose language representations into interpretable semantic components (e.g. “technical writing,” “math symbols”) that exhibit distinctly different activation patterns across generations. By applying the SAE to a separate “anchor” model, our approach remains compatible with any target language model, including API services, while extracting the discriminative yet predictable statistics our framework requires.

The Feature Concentration Score intuition. Rather than using raw sparse autoencoder outputs, we compute a Feature Concentration Score (FCS) that captures a fundamental property of coherent text: semantic focus. The key insight is that well-formed text tends to concentrate its semantic activation on a consistent set of relevant features, while unfocused or incoherent text spreads activation more uniformly. For example, a technical manual concentrates activation on features related to formal language and domain expertise, while creative writing focuses on narrative and stylistic features.

Figure 3: Distribution analysis of FCS. FCS distribution with density estimation (left) and Q-Q plot (right); statistical tests support approximate normality.

This concentration pattern provides an ideal watermark signal—we can steer generation toward specific concentration levels without affecting text quality, since both high and low concentration can correspond to natural, well-written text in different contexts. The FCS measures this by identifying the most salient feature activated by each token, then computing what fraction of the total activation mass concentrates in these important features:

$$
\operatorname { F C S } ( T ) = \frac { \sum _ { t = 1 } ^ { n } \sum _ { i \in S } \phi _ { t , i } } { \sum _ { t = 1 } ^ { n } \| \phi _ { t } \| _ { 1 } } ,
$$

where $S = \{ \arg \operatorname* { m a x } _ { i } ( \phi _ { t , i } \odot m _ { i } ) : t = 1 , \ldots , n \}$ contains the indices of the most salient features across all tokens, after applying the background mask $m$ and deduplication. This provides our framework’s statistic $s ( u ) = \operatorname { F C S } ( u )$ , which empirically follows approximately normal distributions across different domains and languages, validating our theoretical assumptions. We provide illustration and detailed analysis of this process in Appendix D.

Implementation details. Two practical optimizations bridge the gap between our theoretical framework and robust empirical performance. First, the CheckAlignment algorithm’s eliminate spurious statistical matches that would otherwise compromise detection accuracy. Second, background feature masking ensures FCS calculations focus on discriminative semantic patterns rather than ubiquitous surface features. We precompute a mask excluding "background" SAE features, like those related to punctuation or basic grammar, to focus on discriminative semantic patterns. With empirically observed parameters $\mu = 0 . 1 4 2$ , $\sigma = 0 . 0 2 9$ , and tolerance $\epsilon = 0 . 1$ , our bounds yield concrete success probabilities: $N = 5 0$ achieves $> 9 9 \%$ per-unit success, $N = 2 0$ maintains $\mathrm { \dot { 8 } 5 . 3 2 \% }$ , and $N = 1 0$ achieves $6 1 \%$ . Since each generation involves multiple units, overall success rates significantly exceed these per-unit bounds. Modern inference engines support parallel generation of $N$ candidates simultaneously, making the approach practically efficient despite these extra compute overhead. We have extensive ablations and empirical results in the following experiments.
