# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: VLA-Cache accelerates the VLA’s language decoding process across timesteps via the following two steps: (a) Dynamic Token Selection reuses static tokens across frames while preserving task-relevant ones; (b) Adaptive Token Caching dynamically adjusts reuse ratios per decoder layer based on attention patterns.

## Method section

# 3 Methodology

In robotic action prediction, most visual tokens remain static across frames except for key regions like the manipulator or target object. While this temporal redundancy enables token reuse, reusing all static tokens can harm accuracy when task-relevant regions subtly change. To address this, we propose a method that identifies visually static tokens and filters out semantically important ones based on attention scores from the VLA decoder. By avoiding redundant computation of unchanged static tokens between adjacent frames, our approach directly alleviates the computation bottleneck of language decoder in VLA models while preserving the accuracy of action prediction.

# 3.1 KV Cache for VLA Token Reusing

Key-Value (KV) caching is a widely adopted technique in large-scale autoregressive models to reduce both computation and memory footprint during decoding. Initially proposed in the Transformer architecture [37], KV caching enables the model to reuse previously computed key $( \mathbf { K } )$ and value $( \mathbf { V } )$ vectors for each token, thereby avoiding redundant computation across decoding steps. Concretely, given a sequence of input tokens $\mathbf { X }$ , the self-attention mechanism computes:

$$
\mathbf { Q } = \mathbf { X } W _ { Q } , \quad \mathbf { K } = \mathbf { X } W _ { K } , \quad \mathbf { V } = \mathbf { X } W _ { V } ,
$$

$$
{ \mathrm { A t t n } } ( \mathbf { Q } , \mathbf { K } , \mathbf { V } ) = { \mathrm { S o f t m a x } } \left( { \frac { \mathbf { Q } \mathbf { K } ^ { \top } } { \sqrt { d } } } \right) \mathbf { V } .
$$

During decoding, each new token’s $\mathbf { k } _ { \mathrm { n e w } }$ and $\mathbf { v } _ { \mathrm { n e w } }$ are appended to the $i$ -th cache:

$$
\mathbf { K } _ { i } = \operatorname { C o n c a t } ( \mathbf { K } _ { i - 1 } , \mathbf { k } _ { \mathrm { n e w } } ) , \quad \mathbf { V } _ { i } = \operatorname { C o n c a t } ( \mathbf { V } _ { i - 1 } , \mathbf { v } _ { \mathrm { n e w } } ) .
$$

While KV caching is effective for language decoding within a single query in vision-language models, this technique does not address redundancy in the visual stream, especially in Vision-Language-Action (VLA) models. In robotic manipulation, consecutive visual inputs often share large overlapping content, yet VLA models typically discard visual encodings after each step and recompute them from scratch. This is both wasteful and suboptimal for real-time control.

This inefficiency motivates a key question: can we selectively reuse static visual tokens across time with temporal KV Caching in VLA models? This idea forms the basis of our proposed VLA-Cache. In the following sections, we introduce its core mechanisms: static token selection, task-relevance filtering, and layer-adaptive reuse to accelerate VLA inference while preserving action accuracy.

# 3.2 Temporal Redundancy in Robotic Perception

In closed-loop robotic manipulation, consecutive visual frames often share large portions of static content. As illustrated in Figure 2, background regions and stationary objects typically exhibit negligible changes between adjacent frames. However, most existing Vision-Language-Action (VLA)

Figure 2: VLA-Cache accelerates the VLA’s language decoding process across timesteps via the following two steps: (a) Dynamic Token Selection reuses static tokens across frames while preserving task-relevant ones; (b) Adaptive Token Caching dynamically adjusts reuse ratios per decoder layer based on attention patterns.

models discard visual representations after each timestep and recompute all visual tokens from scratch, resulting in substantial redundancy and increased inference latency.

To address this inefficiency, we propose selectively reusing visual tokens that remain static across timesteps. Specifically, we identify and cache the representations of image regions with minimal visual change, allowing their Key-Value (KV) representations to be reused in the next frame. This strategy significantly reduces redundant computation in the VLA visual stream while preserving model performance.

Static Token Selection. Given an image $I \in \mathbb { R } ^ { H \times W \times 3 }$ , we divide it into $N \times N$ non-overlapping patches of size $p \times p$ , yielding a set of raw pixel patches $\mathcal { P } _ { t } = \{ \mathbf { P } _ { t } ^ { i , j } \}$ . For each patch $\mathbf { P } _ { t } ^ { i , j }$ in the current frame and its corresponding patch $\mathbf { P } _ { t - 1 } ^ { i , j }$ in the previous frame, we compute cosine similarity:

$$
\mathrm { S i m } \bigl ( \mathbf { P } _ { t } ^ { i , j } , \mathbf { P } _ { t - 1 } ^ { i , j } \bigr ) = \frac { \mathbf { P } _ { t } ^ { i , j } \cdot \mathbf { P } _ { t - 1 } ^ { i , j } } { \| \mathbf { P } _ { t } ^ { i , j } \| _ { 2 } \cdot \| \mathbf { P } _ { t - 1 } ^ { i , j } \| _ { 2 } } .
$$

A patch is considered visually static if its similarity exceeds a threshold $\tau$ . We further apply a Top- $k$ filter to retain the most stable tokens:

$$
\mathcal { P } _ { \mathrm { s t a t i c } } = \mathrm { T o p } . k \Big ( \{ \mathbf { P } _ { t } ^ { i , j } \ | \ \mathrm { S i m } ( \mathbf { P } _ { t } ^ { i , j } , \mathbf { P } _ { t - 1 } ^ { i , j } ) \geq \tau \} \Big ) .
$$

This simple yet effective approach accurately selects truly static tokens across consecutive frames, significantly reducing redundant computations and accelerating inference without compromising overall performance.

# 3.3 Retaining Task-Relevant Information

While visual similarity offers a practical signal for reusing static regions, not all visually static tokens are safe to reuse. In robotic control tasks, certain regions, such as the gripper or target object, though visually unchanged, are semantically dynamic and critical for precise action generation. Directly reusing all visually static tokens, without considering their semantic role, can lead to serious performance degradation. As shown in Table 1, naive static token reuse lowers the success rate from the OpenVLA baseline of $8 4 . 4 \%$ to just $7 4 . 2 \%$ .

Table 1: Comparison of VLA-Cache’s core token selection strategies on OpenVLA using the LIBERO Spatial benchmark.   
This degradation occurs because task-relevant tokens, though minimally changed at the pixel level, exhibit greater feature sensitivity to subtle environmental changes. Unlike vision-language models

1: Input: Frames $\{ I _ { t - 1 } , I _ { t } \}$ , thresholds $\tau$ , $\tau _ { \mathrm { t a s k } }$ , hyperparameter $k$   
2: Output: Reusable token indices $\mathcal { P } _ { \mathrm { f i n a l } }$   
3: ▷ Static Token Selection   
4: Patchify both frames $I _ { t - 1 } , I _ { t }$ and compute $\mathrm { S i m } ( \mathbf { P } _ { t } , \mathbf { P } _ { t - 1 } )$ among related patches   
5: Select $\mathcal { P } _ { \mathrm { s t a t i c } }$ where similarity $\geq \tau$   
6: Apply top- $k$ filtering to refine static token selection   
7: ▷ Evict Task-Relevant Tokens   
8: Compute text-to-vision attention scores Stask-relevance   
9: Select $\mathcal { P } _ { \mathrm { t a s k } }$ -relevant where attention $\geq \tau _ { \mathrm { t a s k } }$   
10: Compute reusable tokens: $\mathcal { P } _ { \mathrm { f i n a l } } = \mathcal { P } _ { \mathrm { s t a t i c } } \ \backslash$ Ptask-relevant   
11: return Pfinal   
1: Input: Token indices $\mathcal { P } _ { \mathrm { f i n a l } }$ , previous KV cache $\{ \mathbf { K } _ { t - 1 } ^ { l } , \mathbf { V } _ { t - 1 } ^ { l } \}$ , representations $\mathbf { H } _ { t } ^ { l }$   
2: Output: Updated KV cache $\{ \mathbf { K } _ { t } ^ { l } , \mathbf { V } _ { t } ^ { l } \}$   
3: Compute entropy $R _ { \mathrm { { c u m } } } ^ { l }$ , reuse ratio $\alpha ^ { l }$ , subset $\mathcal { P } _ { \mathrm { r e u s e } } \subseteq \mathcal { P } _ { \mathrm { f i n a l } }$   
4: for each layer $l$ and token $i$ do   
5: if $i \in \mathcal { P } _ { \mathrm { r e u s e } }$ then   
6: Reuse cached values: $\mathbf { K } _ { t } ^ { l } ( i ) = \mathbf { K } _ { t - 1 } ^ { l } ( i ) , \mathbf { V } _ { t } ^ { l } ( i ) = \mathbf { V } _ { t - 1 } ^ { l } ( i )$   
7: else   
8: Recompute: $\begin{array} { r } { \mathbf { K } _ { t } ^ { l } ( i ) = W _ { K } ^ { l } \mathbf { H } _ { t } ^ { l } ( i ) , } \\ { \mathbf { V } _ { t } ^ { l } ( i ) = W _ { V } ^ { l } \mathbf { H } _ { t } ^ { l } ( i ) } \end{array}$   
9: end if   
10: end for   
11: return $\{ \mathbf { K } _ { t } ^ { l } , \mathbf { V } _ { t } ^ { l } \}$

(VLMs), VLA models must track object states and interactions over time, making them more dependent on accurate visual encoding. Therefore, to ensure alignment with the latest environment state, task-relevant regions must be recomputed each step.

Evicting Task-Relevant Tokens. To avoid reusing semantically critical but visually static tokens, we propose a lightweight filtering mechanism using cross-attention scores from the language decoder. For each decoder layer $l$ , we extract the text-to-vision attention matrix $\mathbf { A } _ { \mathrm { v i s - t e x t } } ^ { l }$ from the full attention tensor $\mathbf { A } ^ { l } \in \mathbb { R } ^ { N _ { \mathrm { h e a d s } } \times N _ { \mathrm { t o k e n s } } \times N _ { \mathrm { t o k e n s } } }$ as:

$$
\mathbf { A } _ { \mathrm { v i s - t e x t } } ^ { l } = \mathbf { A } ^ { l } [ : , v _ { \mathrm { s t a r t } } : v _ { \mathrm { e n d } } , t _ { \mathrm { s t a r t } } : t _ { \mathrm { e n d } } ] ,
$$

where $v _ { \mathrm { s t a r t } } , v _ { \mathrm { e n d } }$ and $t _ { \mathrm { s t a r t } } , t _ { \mathrm { e n d } }$ are the indices of the vision and text tokens, respectively. To vision token as Alavg aggregate the attention scores across multiple heads, we compute the mean attention for each ${ \bf A } _ { \mathrm { a v g } } ^ { l } ~ = ~ \mathrm { M e a n } _ { \mathrm { h e a d s } } ( { \bf A } _ { \mathrm { v i s - t e x t } } ^ { l } )$ . For task relevance across multiple layers $\mathcal { L }$ , the final task relevance scores are obtained by averaging the scores across the selected layers as $\mathbf { S } _ { \mathrm { t a s k - r e l e v a n c e } } \ = \ \mathrm { M e a n } _ { l \in \mathcal { L } } ( \mathbf { A } _ { \mathrm { a v g } } ^ { l } )$ . Using these scores, we rank the vision tokens based on their task relevance and apply a threshold $\tau _ { \mathrm { t a s k } }$ to select the most task-relevant tokens:

$$
\mathcal { P } _ { \mathrm { t a s k - r e l e v a n t } } = \{ \mathbf { P } _ { t } ^ { i , j } \ | \ \mathbf { S } _ { \mathrm { t a s k - r e l e v a n c e } } [ i , j ] \geq \tau _ { \mathrm { t a s k } } \} .
$$

Finally, we combine the set of static tokens $\mathcal { P } _ { \mathrm { s t a t i c } }$ selected in the first step with the task-relevant tokens. Tokens that are both static and highly task-relevant are removed from the reusable token set to ensure they are recomputed in the current step:

$$
\mathcal { P } _ { \mathrm { r e u s e } } = \mathcal { P } _ { \mathrm { s t a t i c } } \quad \backslash \quad \mathcal { P } _ { \mathrm { t a s k - r e l e v a n t } } .
$$

By filtering out semantically significant tokens from the static reuse set, our method restores the degraded success rate from $7 4 . 2 \%$ to $8 2 . 6 \%$ , while maintaining the computational gains in FLOPs and latency. This balance between task fidelity and efficiency illustrates the value of cross-modal attention as a lightweight signal for safe token reuse in VLA models.

# 3.4 Layer Adaptive Token Reusing

While static token selection and task-relevance filtering eliminate a large portion of redundant computation, we observe that attention distributions within the VLA decoder vary significantly across different layers. This finding is consistent with observations reported by prior work FastV [29], indicating that both VLA and VLM decoders exhibit similar patterns of attention flow: early layers display dispersed attention, followed by fluctuations in intermediate layers, and eventually a partial rebound near the final layers.

To account for these differences, we propose a layer-adaptive strategy that adjusts the fraction of reused tokens based on each layer’s attention concentration. Specifically, we quantify the attention distribution at layer $l$ via an entropy measure, following the same mean-attention computation described in Eq. 6. Let $\mathcal { E } ^ { l }$ denote the resulting entropy. We then define an entropy ratio $R ^ { l } =$ $( \mathcal { E } ^ { l - 1 } - \mathcal { E } ^ { l } ) / \mathcal { E } ^ { l - 1 }$ , which captures how much more concentrated the attention is in layer $l$ compared to layer $l - 1$ .

A positive $R ^ { l }$ indicates that the attention distribution at layer $l$ is more focused than that of layer $l - 1$ . We accumulate these ratios across layers to obtain a cumulative score, which in turn determines the proportion $\alpha ^ { l }$ of static tokens (from $\mathcal { P } _ { \mathrm { f i n a l } } \dot { }$ ) that are reused at layer $l$ . Formally,

$$
\alpha ^ { l } = \operatorname * { m i n } \Bigl ( k \sum _ { j = 1 } ^ { l } R ^ { j } , 1 \Bigr ) ,
$$

where $k$ is a hyperparameter that governs the impact of attention concentration. Layers with larger cumulative entropy reduction are allowed to reuse a higher fraction of tokens, reflecting the insight that as attention becomes more focused, fewer tokens are likely to require recomputation.

In practice, this layer-adaptive mechanism dynamically adjusts token reuse based on the evolving attention patterns in the VLA decoder, effectively balancing computational efficiency with task accuracy. By selectively retaining only the most relevant tokens at each layer, our method significantly reduces redundant computations while maintaining reliable action prediction.
