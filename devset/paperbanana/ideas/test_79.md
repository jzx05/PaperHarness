# 5 Method

## Figure caption (what the figure must convey)

Figure 2: An overview of our DROPOUT DECODING. The method includes uncertainty measurement of visual tokens (under “Before Decoding”) and uncertainty-guided visual context dropout decoding algorithm (under “Decoding Time”). The pseudocode is in Algorithm 1.

## Method section

# 5 Method

We propose DROPOUT DECODING, which leverages visual uncertainty to selectively drop out visual tokens and guide decoding. As shown in Fig. 2 and Algorithm 1, our approach comprises two stages: uncertainty quantification (§5.1) before decoding and uncertainty-guided token generation (§5.2) for decoding.

# 5.1 Uncertainty Quantification Before Decoding

Average visual-textual distribution. We begin by defining the averaged distribution $q ^ { \mathrm { p r o j } }$ , which represents the overall projection of the entire visual input (e.g. an image) into the text space. Using the projected distribution defined in Eq. (3), we define the average projection distribution over all

Figure 2: An overview of our DROPOUT DECODING. The method includes uncertainty measurement of visual tokens (under “Before Decoding”) and uncertainty-guided visual context dropout decoding algorithm (under “Decoding Time”). The pseudocode is in Algorithm 1.

visual tokens as:

$$
q ^ { \mathrm { p r o j } } = \mathbb { E } _ { i } [ q _ { i } ^ { \mathrm { p r o j } } ] = \frac { 1 } { N } \sum _ { i } ^ { N } q _ { i } ^ { \mathrm { p r o j } }
$$

where $q _ { i } ^ { \mathrm { p r o j } }$ represents the text-space projection of the $i$ -th visual token, and $N$ is the total number of visual tokens. Note that the subscript $i$ indicates different distributions rather than elements within a single distribution. This provides us with a “baseline” representation of the visual input, against which we can quantify the surprisal of a specific visual token. This idea is grounded in classical uncertainty decomposition where a Bayesian average distribution is needed to quantify epistemic uncertainty [31, 32].

Uncertainty measurement for visual tokens. We aim to quantify the uncertainty associated with each visual token at inference time. To distinguish from those uncertainty terms in classical settings as introduced in $\ S 3 . 2$ , we refer to ours as perception uncertainty. We start by quantifying the perception total uncertainty of the visual input as the entropy of the average visual-textual distribution $\mathbb { H } \left[ \boldsymbol { \dot { q } } ^ { \mathrm { p r o j } } \right]$ . Then, to attribute this total uncertainty to individual visual tokens, we decompose it (details in Appendix A) by:

$$
U _ { \mathrm { t o t a l } } = \mathbb { H } \left[ q ^ { \mathrm { p r o j } } \right] = \mathbb { E } _ { i } \left[ \mathrm { C E } \left( q _ { i } ^ { \mathrm { p r o j } } , q ^ { \mathrm { p r o j } } \right) \right]
$$

Further decomposing the cross-entropy (CE), the perception total uncertainty can be expressed as:

$$
\begin{array} { r l } & { U _ { \mathrm { t o t a l } } = \mathbb { E } _ { i } \left[ \mathbb { H } \left[ q _ { i } ^ { \mathrm { p r o j } } \right] + D _ { \mathrm { K L } } \left( q _ { i } ^ { \mathrm { p r o j } } \parallel q ^ { \mathrm { p r o j } } \right) \right] } \\ & { \quad \quad = \mathbb { E } _ { i } \left[ U _ { \mathrm { a l e } } ( i ) + U _ { \mathrm { e p i } } ( i ) \right] } \end{array}
$$

Here we have the perception aleatoric uncertainty of the $i$ -th visual token $U _ { \mathrm { a l e } } ( i ) = \mathbb { H } \left[ q _ { i } ^ { \mathrm { p r o j } } \right]$ , capturing the inherent noise or ambiguity of the $i$ -th token, and the perception epistemic uncertainty—

$$
U _ { \mathrm { e p i } } ( i ) = D _ { \mathrm { K L } } \left( q _ { i } ^ { \mathrm { p r o j } } \parallel q ^ { \mathrm { p r o j } } \right)
$$

quantifying the divergence between the visual token’s textual projection and the overall projection. It indicates how much the model’s belief about this token differs from its belief about the entire visual input. A higher $U _ { \mathrm { e p i } } ( i )$ suggests that the $i$ -th visual token conveys information that is surprising or not well-represented in the overall visual content, which can be critical for identifying tokens that might introduce uncertainty in the decoding process.

# 5.2 Uncertainty-Guided Decoding

During the text decoding process, we leverage the computed uncertainty measures to guide the generation of each token. Our method involves two main steps for each generated text token: (1) identifying relevant visual tokens (optional), and (2) performing token dropout with uncertaintyguided masking. The first step is optional, designed to enhance decoding by retaining more relevant visual tokens.

Identifying relevant visual tokens (optional). We selectively retain only the most relevant visual tokens from the context, which are excluded for dropout. When generating each output text token, $y _ { j }$ , we first perform a preliminary forward pass to generate an initial prediction token $y _ { j } ^ { \mathrm { i n i t } }$ :

$$
y _ { j } ^ { \mathrm { i n i t } } \sim p _ { \theta } \big ( \cdot \mid x ^ { v } , x ^ { t } , y _ { < j } \big )
$$

Next, we determine the set of visual tokens that are relevant to this initial prediction. Specifically, a visual token $x _ { i } ^ { v }$ is considered relevant if the initial prediction $y _ { j } ^ { \mathrm { i n i t } }$ appears among the top- $k$ tokens of its visual-textual projection $q _ { i } ^ { \mathrm { p r o j } }$ . Formally, the set of relevant visual tokens for the $j$ -th generation is:

$$
S _ { j } = \left\{ x _ { i } ^ { v } \bigg | y _ { j } ^ { \mathrm { i n i t } } \in \mathrm { T o p K } ( q _ { i } ^ { \mathrm { p r o j } } ) \right\}
$$

where $\mathrm { T o p K } ( \cdot )$ denotes the function returning the top- $k$ entries of a given distribution.

To illustrate the intuition behind this step, consider an image depicting a cat. Suppose the model correctly predicts the token “cat” during the preliminary forward pass. In that case we retain the visual tokens associated with “cat” and drop out among the remaining visual content. Conversely, if the model incorrectly predicts “dog” or unrelated tokens irrelevant to an object, these predictions will not align with the top text projections of any $q _ { i } ^ { \mathrm { p r o j } }$ if the visual interpretation is accurate. In such cases, no visual tokens are retained due to a lack of clear relevance, and dropout is applied across the entire visual context as the best alternative.

It is worth noting that this step is optional. Omitting it can improve efficiency by reducing the computational overhead of the preliminary forward pass. As shown by the ablation studies in $^ { \ S 7 }$ , while skipping this step may lower performance on certain benchmarks like THRONE [34], it still achieves comparable results on others such as CHAIR [33].

Visual token dropout with uncertainty guidance. Using the epistemic uncertainty measurements $U _ { \mathrm { e p i } } ( i )$ from Eq. (6), we introduce dropout masks over visual tokens. As illustrated in Fig. 4, the projected visual-textual distributions sometimes misalign with the image content, and regions of high information can lead to substantial errors, resulting in hallucinations. Based on this intuition, we selectively target visual tokens with high epistemic uncertainties for dropout.

Specifically, we formulate a controllable series of sample distributions for visual token dropout based on $U _ { \mathrm { e p i } } ( i )$ , for each visual position $i$ :

$$
P _ { \mathrm { d r o p o u t } } ^ { ( k ) } ( x _ { i } ^ { v } ) = \gamma ^ { ( k ) } \left( \frac { U _ { \mathrm { e p i } } ( i ) - U _ { \mathrm { e p i } } ^ { \mathrm { m i n } } } { U _ { \mathrm { e p i } } ^ { \mathrm { m a x } } - U _ { \mathrm { e p i } } ^ { \mathrm { m i n } } } \right) + \delta ^ { ( k ) }
$$

where U min, $U _ { \mathrm { e p i } } ^ { \mathrm { m i n } } , U _ { \mathrm { e p i } } ^ { \mathrm { m a x } }$ are the minimum and maximum epistemic uncertainty values across all visual tokens, and $\gamma ^ { ( k ) }$ and $\delta ^ { ( k ) }$ are hyperparameters controlling the probability range of the dropout. By adjusting the values of $\gamma ^ { ( k ) }$ and $\delta ^ { ( \bar { k } ) }$ , we can modulate the intensity of visual token dropout. For further discussion on hyperparameters, see $\ S 7 . 2$ .

With the dropout distributions, we can sample dropout masks for each visual token independently. Denote the binary mask as $M ^ { ( k ) } \in \{ 0 , 1 \} ^ { N }$ , consisting of a binary indicator $M _ { i } ^ { ( k ) }$ for each visual token The d $x _ { i } ^ { v }$ , where the conrrespondingout mask sampling follows $M _ { i } ^ { ( k ) } = 1$ , and de samp ped if  is do $M _ { i } ^ { ( k ) } = 0$ $P ( M _ { i } ^ { ( k ) } = 0 ) = P _ { \mathrm { d r o p o u t } } ^ { ( k ) } ( x _ { i } ^ { v } )$ visual token position independently. A higher value of $P _ { \mathrm { d r o p o u t } } ( x _ { i } ^ { v } )$ indicates that $x _ { i } ^ { v }$ is more likely to be dropped out. If we performed the optional preliminary forward pass to identify relevant visual token set $S _ { j }$ , these visual tokens are never dropped, i.e.,, $\forall x _ { i } ^ { v } \in S _ { j }$ , set $M _ { i } ^ { ( k ) } = 1$ directly.

Ensemble-based reliable generation. Our inference-time context dropout introduces stochasticity, so we employ an ensemble decoding approach by independently sampling $K$ distinct dropout masks, $\{ M ^ { ( k ) } \} _ { k = 1 } ^ { \bar { K } }$ , to enhance generation quality. Since the masks are independent, the text generative distribution from masks can be efficiently computed in a parallel forward pass

$$
y _ { j } ^ { ( k ) \mathrm { { \scriptsize ~ D e c o d i n g } } } p _ { \theta } ( \cdot \mid x _ { / M ^ { ( k ) } } ^ { v } , x ^ { t } , y _ { < j } )
$$

where xv/M(k) denotes the visual tokens after applying dropout mask $M ^ { ( k ) }$ , and $\mathrm { \Delta D e c o d i n g ~ }$ denotes invariance to the decoding algorithm used (e.g., greedy search in our implementation, though others are applicable).

# Algorithm 1 Pseudocode of DROPOUT DECODING.

1: Input: visual tokens $x ^ { v }$ , Text tokens $x ^ { t }$ , Number of dropout masks $K$ , Generation length $L$   
2: Output: Generated sequence $_ y$   
3:   
4: Before Decoding:   
5: Obtain visual text projecting distributions $q _ { i } ^ { \mathrm { p r o j } }$ . {Eq (3)}   
6: Compute average distribution $q ^ { \mathrm { p r o j } }$ . {Eq. (4)}   
7: Compute epistemic uncertainty $U _ { \mathrm { e p i } } ( i )$ . {Eq. (6)}   
8: for $j = 1$ to $L$ do   
9: Identifying relevant visual tokens (optional):   
10: Generate preliminary token $y _ { j } ^ { \mathrm { i n i t } }$ . {Eq. (7)}   
11: Get relevant tokens $S _ { j }$ with $y _ { j } ^ { \mathrm { i n i t } }$ and $q _ { i } ^ { \mathrm { p r o j } }$ . {Eq. (8)}   
12: Visual token dropout with uncertainty-guidance:   
13: Get $K$ dropout prob $P ^ { ( k ) }$ with $U _ { \mathrm { e p i } } ( i )$ . {Eq. (9)}   
14: Generate $K$ dropout masks $M ^ { ( k ) }$ based on $P ^ { ( k ) }$ while retain relevant tokens $S _ { j }$ .   
15: Forward candidates $y _ { j } ^ { ( k ) }$ with masks $M ^ { ( k ) }$ . {Eq. (10)}   
16: Majority voting on $y _ { j } ^ { ( k ) }$ and get $y _ { j }$ .   
17: end for   
18: Return Generated sequence $_ y$

Each y(k)j s erves as a candidate prediction for the next text token, with the final token $y _ { j }$ selected via majority voting among the $K$ masked inputs. In case of a tie, we choose the prediction from the forward pass with the fewest dropped tokens, as it retains the most information and is deemed more reliable. By forming an ensemble of predictions derived from various subsets of the visual input, enabled through token dropout, we diversify the model’s perspective on the visual content. This diversity mitigates the impact of any single misinterpretation, ultimately leading to more reliable and robust generation, which is also observed in other ensemble-based methods [24, 55, 56, 57, 58].
