# 3 Method

## Figure caption (what the figure must convey)

Figure 2: An overview of Multi-Model Contrastive Decoding. Our approach comprises two phases: the training stage and the inference stage. During the training phase, given a query and a response, the LLM generates multiple hallucinatory instances. We then separately optimize using Direct Preference Optimization (Eq. 6) and Contrary Direct Preference Optimization (Eq. 8) objectives to enhance factuality and induce hallucinations, resulting in a truthful model and an evil model. In the inference phase, the output probabilities from the trained evil and truthful models are contrasted with those of the original LLM, effectively reducing the presence of hallucinations. Finally, a dynamic hallucination detection module is employed to further identify and revise tokens that potentially contain hallucinations.

## Method section

# 3 Method

An overview of our proposed method is shown in Figure 2. Our approach constructs a more hallucinatory model by inducing hallucinations in the original LLM and derives a more truthful model by enhancing its factual consistency. Leveraging Multi-Model Contrastive Decoding amplifies the probability gap between hallucinatory tokens and factual tokens, substantially reducing the frequency of hallucinations. In addition, a hallucination detection mechanism operates during token-level generation to identify and revise potentially hallucinatory tokens, further alleviating hallucinations. Section 3.1 points out the shortcomings of contrastive decoding and the procedures for hallucination induction and factuality enhancement in detail, Section 3.2 presents the theoretical foundations of our Multi-Model Contrastive Decoding algorithm to maximize the decoding effect, and Section 3.3 describes the dynamic hallucination detection mechanism and the tree-based revise algorithm.

# 3.1 Inducing Hallucinations and Enhancing Factuality

In contrastive decoding, inducing model’s hallucinations is a critical step. Typically, a hallucinationprone model is introduced to decode alongside the original model, enabling contrastive comparisons that help suppress the original model’s hallucinations. The method presented in Equation 5 and conventional Direct Preference Optimization (DPO) mitigate hallucinations through preference alignment, guiding the model to prefer factual outputs while dispreferring hallucinatory ones. However, this method only addresses the distinction between individual hallucination tokens and target tokens, making it challenging to accurately approximate the desired preference distribution through single positive-negative sample pairs. In real-world scenarios, a single factual statement often corresponds to multiple plausible hallucinations. For instance, the factual sentence “NeurIPS 2024 was held in

Canada” may be paired with various hallucinatory alternatives such as “NeurIPS 2024 was held in China/Japan/India. . . ”. Therefore, amplifying the model’s exposure to a broader set of potential hallucinatory tokens is essential to improve its discrimination capability.

For fully inducing hallucinations, we select HaluEval [17] as the dataset for fine-tuning our model. A distinctive feature of this dataset is that each question corresponds to one correct answer and one hallucinatory answer. Leveraging this dataset, we generate multiple hallucinatory samples based on DeepSeek-V3 [18]. The generated hallucinatory samples differ solely in hallucinatory tokens, with other content remaining consistent. Thus, the model can effectively learn the distinctions between factual and hallucinatory samples without interference from other content. The resulting fine-tuning dataset $D$ can be formulated as $\mathcal { D } = \left\{ x ^ { ( i ) } , y _ { w } ^ { ( i ) } , \{ y _ { l i } ^ { ( i ) } \} \right\} _ { i = 1 } ^ { N }$ , where $x$ is the input prompt, $y _ { w }$ represent the preferred sample, and $\left\{ y _ { l i } \right\}$ represent the multiple potential hallucinatory samples. Therefore, Equation 5 requires employing a reverse preference alignment approach and aligning multiple positive-negative sample pairs:

$$
\begin{array} { l } { \displaystyle \prod _ { i = 1 } ^ { k } p ( y _ { l } \succ y _ { w } \mid x ) = \prod _ { i = 1 } ^ { k } \frac { \exp { ( r ( x , y _ { l i } ) ) } } { \exp { ( r ( x , y _ { l i } ) ) } + \exp { ( r ( x , y _ { w } ) ) } } } \\ { \displaystyle \qquad = \prod _ { i = 1 } ^ { k } \sigma \left( \beta \log { \frac { \pi _ { \theta } ( y _ { l i } \mid x ) } { \pi _ { \mathrm { r e f } } ( y _ { l i } \mid x ) } } - \beta \log { \frac { \pi _ { \theta } ( y _ { w } \mid x ) } { \pi _ { \mathrm { r e f } } ( y _ { w } \mid x ) } } \right) . } \end{array}
$$

By employing inverse preference alignment to align multiple pairs of positive and negative samples, hallucinations within the model can be further induced, thereby achieving improved performance in contrastive decoding. Consequently, the Contrary Direct Preference Optimization (CDPO) loss function based on Equations 6 and 7 is as follows:

$$
\mathcal { L } _ { \mathrm { C D P O } } ( \pi _ { \theta } ; \pi _ { \mathrm { r e f } } ) = - \mathbb { E } _ { ( x , y _ { l } , y _ { w } ) \sim D } \sum _ { i = 1 } ^ { k } \left[ \log \sigma \left( \beta \log \frac { \pi _ { \theta } ( y _ { l i } | x ) } { \pi _ { \mathrm { r e f } } ( y _ { l i } | x ) } - \beta \log \frac { \pi _ { \theta } ( y _ { w } | x ) } { \pi _ { \mathrm { r e f } } ( y _ { w } | x ) } \right) \right] .
$$

Based on Equations 7 and 8, a hallucination-prone model, termed the evil model, can be obtained by fine-tuning the original model. Similarly, the truthful model can be trained by adopting the inverse preference alignment strategy relative to the evil model.

# 3.2 Multi-Model Contrastive Decoding (MCD)

Existing contrastive decoding approaches typically rely on a single evil model for contrast, which may result in lower confidence scores for factual tokens (as illustrated in Figure 1 (b)). To address this issue, we propose Multi-Model Contrastive Decoding, which leverages truthful and evil models during contrastive decoding. This design further reduces the frequency of hallucinations and improves the model’s confidence in factual tokens (as shown in Figure 1 (c)).

From the perspective of model interpretability [19], it has been demonstrated that in Transformerbased language models, earlier layers tend to capture syntactic information, whereas deeper layers are more attuned to semantic content. Consequently, adding more Transformer layers can improve the model’s factual expressiveness. However, such modifications are impractical for large-scale pretrained language models. To overcome this limitation, we propose approximating deeper Transformer layers by extrapolating logits from existing layers, thereby strengthening the factual expressiveness of the truthful model. Additionally, we incorporate token-level constraints to improve efficiency.

Logits Extrapolating. We adopt a simple yet effective strategy for extrapolating logits. Unlike extrapolative decoding [12], our approach employs a linear regression model to infer the probabilities of key tokens relevant to the input query, as illustrated in Algorithm 1. Specifically, we consider the distributions from the final three layers of the model. If significant variation is observed across these distributions, we extrapolate the final-layer logits; otherwise, the final-layer logits are used as output directly. The variation in the distributions of the last three layers can be formally expressed as:

$$
d = \left\| \frac { \mathrm { J S D } ( \mathrm { p r o b } _ { \mathcal { L } - 1 } , \mathrm { p r o b } _ { \mathcal { L } - 2 } ) - \mathrm { J S D } ( \mathrm { p r o b } _ { \mathcal { L } - 2 } , \mathrm { p r o b } _ { \mathcal { L } - 3 } ) } { \mathrm { J S D } ( \mathrm { p r o b } _ { \mathcal { L } - 2 } , \mathrm { p r o b } _ { \mathcal { L } - 3 } ) } \right\| ,
$$

where $\mathrm { J S D } ( \cdot , \cdot )$ is the Jensen-Shannon divergence, $\mathcal { L }$ denotes the number of layers in the truthful model. When the variation exceeds a threshold, the extrapolation process is triggered. We first extract the top- $k$ tokens with the highest probabilities from the final layer and decode their original representations. Building on the findings from model interpretability research [19], we extract the semantic representations of the question $H _ { q }$ and the semantic representations of the $k$ selected tokens spliced after the previously generated token $\{ H _ { i } \} _ { i = 1 } ^ { k }$ using the hidden states from the final layer. We retain only semantically relevant tokens by computing the semantic similarity between each token sequence and the question. Subsequently, we collect the corresponding probability values of these tokens from the last three layers and train a linear regression model $\mathcal { M } _ { l r }$ to extrapolate the logits. Using the learned model $\mathcal { M } _ { l r }$ , the logits are extrapolated to a target inference layer $E _ { i }$ , and the resulting output defines the extrapolated probability distribution of the truthful model, denoted as:

$$
p _ { \theta ^ { + } } ^ { ' } ( y _ { t } \mid x , y _ { < t } ) = \operatorname { s o f t m a x } ( \operatorname { E } ( l o g i t s _ { \theta ^ { + } } ( y _ { t } \mid x , y _ { < t } ) ) ) ,
$$

where $\operatorname { E } ( \cdot )$ is the logits extrapolating. Therefore, the corresponding improvement of Equation 3 is:

$$
\mathcal { F } _ { M C D } ^ { ' } ( y _ { t } \mid x , y _ { < t } ) = \log p _ { \theta } ( y _ { t } \mid x , y _ { < t } ) - \alpha \log p _ { \theta ^ { - } } ( y _ { t } \mid x , y _ { < t } ) + \gamma \log p _ { \theta ^ { + } } ^ { ' } ( y _ { t } \mid x , y _ { < t } ) .
$$

Token Constraint. If all tokens are penalized, the quality of the generated text will be reduced [9]. Therefore, we introduce a token constraint strategy termed adaptive plausibility constraint to select a subset $V _ { s u b }$ of tokens for penalty:

$$
\begin{array} { r } { \mathcal { V } _ { \mathrm { s u b } } \big ( y _ { t } \mid x , y _ { < t } \big ) = \Big \{ y _ { t } \in \mathcal { V } : p _ { \theta } ( y _ { t } ) \geq \xi \operatorname* { m a x } _ { w } p _ { \theta } ( w ) \Big \} . } \end{array}
$$

Here, $\xi \in [ 0 , 1 ]$ is a hyperparameter that controls the strength of the constraint. This constraint enforces the model to select from high-probability tokens, thereby preventing low-probability tokens in the original distribution from being assigned high probabilities through contrastive decoding, which helps avoid unlikely predictions.

# 3.3 Dynamic Hallucination Detection

Assuming that at the current time step $t$ , the tokens generated so far are denoted by $y _ { < t }$ . Once the model produces the following $m$ tokens, we apply a weighted detection function to determine if any of these tokens are likely hallucinations. This function remains accurate even on incomplete outputs:

$$
\rho ( y _ { t } \mid x , y _ { < t } ) = \sum _ { s = 1 } ^ { m } w _ { s } ^ { t } \frac { \log p ^ { * } ( y _ { t } \mid x , y _ { < t } ) } { \mathcal { F } _ { M C D } ^ { \prime } ( y _ { t s } \mid y _ { < t } , y _ { t < s } ) } ,
$$

where the weights $w _ { s } ^ { t }$ diminish for later tokens, reflecting the greater contextual impact of earlier tokens on the continuation. $p ^ { * } ( \cdot )$ denotes the corresponding probability under the reference model $f ^ { * } ( \cdot )$ . We then compute an adaptive acceptance threshold $\begin{array} { r } { \dot { \gamma } _ { t } = \gamma _ { 0 } \dot { \sum _ { s = 1 } ^ { m } } w _ { s } ^ { t } , \gamma _ { 0 } \in [ 0 , 1 ] } \end{array}$ . If the monitored score of the $m$ new tokens meets or exceeds $\gamma _ { t }$ , they are appended to the output and decoding proceeds; otherwise, they are flagged for resampling.

Tree-Based Revision Mechanism. When a group of $m$ tokens fails the monitoring check, we initiate a tree-based revision to regenerate them. First, multiple candidate tokens are sampled to form branching paths. We then evaluate each path’s factuality via the same monitor function, pruning all but the Top-K scoring branches. We sample subsequent tokens multiple times for each surviving branch to preserve diversity. This expansion-and-pruning cycle continues until the final layer, when the single highest-scoring path is chosen as the corrected token sequence. This tree-structured sampling strategy balances broad exploration with rigorous fact verification. Algorithm 2 provides the exact procedural steps to fully illustrate the revision mechanism.
