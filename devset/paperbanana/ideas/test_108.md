# 4 Spatial Speculative Decoding

## Figure caption (what the figure must convey)

Figure 2: An overview of our Hawk method is presented. During each iteration of the inference process, horizontal and vertical speculations are generated using the draft head. The vertical speculations are stored in the Speculation Cache for future use when processing subsequent lines. Meanwhile, the horizontal speculations are combined with the previous vertical speculations to create the speculation sampling pool. From this pool, tree decoding candidates are generated, followed by a verification step akin to tree speculative decoding.

## Method section

# 4 Spatial Speculative Decoding

In this section, we first analyze the unique characteristics of the attention sinking phenomenon in autoregressive image generation and observe its reliance on spatial information. We then introduce our proposed Hawk method.

# 4.1 Preliminary Experiments

To analyze the differences in inference dependencies between image and text autoregressive generation, we conduct an attention sinking experiment to compare the attention focus of different models during the generation process. This analysis helps us identify potential strategies for inference acceleration. Our experiment compares the average attention logits across different models to highlight their attention patterns during generation. For the Lumina-mGPT model, we generate a $4 8 \times 4 8$ image and examine the average attention logits at its central point. For the text model, we use LLaMA 2 [39], instructing it to generate the same number of tokens as the image central point while observing the average attention logits at the most recently generated token. Our findings reveal that, in image generation, attention is not solely concentrated on inference-neighboring points but also extends to Spatial-neighboring points within the image space. Figure 1 illustrates this relationship.

Figure 1: The difference in average attention logits between image generation and text generation, displayed with Lumina-mGPT in a 1D raster order (top), LlaMA 2 (bottom). The average attention logits of the image generation model exhibit a strong dependency on spatially neighboring points. The red box highlights the previous row in the image generation process.

The figure clearly shows that in text generation, attention primarily focuses on inference-neighboring points, with attention scores dropping sharply after approximately five tokens from the current point. In contrast, for image generation, attention extends beyond the immediate tokens to include spatially adjacent tokens from previous rows, resulting in attention logits with multiple peaks. The red box in the figure highlights the previous row of the image generation. Notably, when inferring the current row, the average attention logits from the previous row surpass those from the current row, suggesting that attention from the preceding row plays a crucial role in image autoregressive inference, even contributing to the majority of the attention. This phenomenon underscores the distinctive dependencies in image generation as compared to text generation.

Figure 2: An overview of our Hawk method is presented. During each iteration of the inference process, horizontal and vertical speculations are generated using the draft head. The vertical speculations are stored in the Speculation Cache for future use when processing subsequent lines. Meanwhile, the horizontal speculations are combined with the previous vertical speculations to create the speculation sampling pool. From this pool, tree decoding candidates are generated, followed by a verification step akin to tree speculative decoding.

Speculative sampling employs speculation heads to predict future tokens, but these heads often result in a performance drop compared to the original model’s inference. We attribute this performance degradation to insufficient attention information. For text models, key attention information is primarily concentrated around the current inference point. In text-based speculative generation, when attempting to predict tokens farther away, much of the critical attention information is lost, leading to poor performance. In contrast, for image generation models, important information also resides in the spatially adjacent regions around the speculative point. Therefore, even when speculating on distant points (e.g., $T +$ Image Width), the existing inference information from the current row (highlighted by the red box in our attention sinking experiment) helps mitigate the speculation loss. As a result, the draft heads can still maintain relatively good performance despite the absence of some neighboring information. Additional experiments on the attention sinking phenomenon are provided in Appendix B.

# 4.2 Enhancing Speculative Decoding with Spatial Information

Analysis. To achieve better speculative inference acceleration, we aim to expand the sampling space of the draft model, increasing its candidate selection options. With a larger sampling space, the likelihood of a smaller model successfully aligning with the sampling distribution of a larger model improves. Simply increasing the number of candidates for speculative decoding in a one-dimensional manner does not inherently enhance sampling diversity, as its effectiveness remains constrained by the limited information available within a single-dimensional space.

Our preliminary experiment demonstrates that directly speculating on tokens below can yield promising results. A potential approach to expand the sampling direction of draft heads is to introduce additional draft heads in speculative sampling, enabling the prediction of the next row or even multiple subsequent rows. By adopting this approach, we effortlessly double the sampling space dimension of the draft model.

Specifically, our strategy consists of three key steps: First, we use dual-direction draft heads to generate an additional sampling space and cache the vertical sample space for use in subsequent inferences. During the speculation process, we combine the cached vertical sampling space from the previous row with the horizontal sampling space at the current speculative point to form a spatial sampling pool, from which we generate our speculative candidates. In this generation process, a tree structure is employed to expand the number of candidates that can be verified simultaneously. Finally, speculative sampling and tree decoding are applied to verify whether the forward pass produces an acceptable speculative result. Figure 2 provides an overview of the method.

Dual Direction Drafting Heads. To more effectively explore the target model’s sampling space, we believe incorporating spatial information is crucial. We use Dual Direction Drafting Heads to simultaneously speculate in both vertical and horizontal directions, thereby expanding the sampling capacity of our draft heads and improving the success rate of our speculation. Let $T$ represent the current inference position along the horizontal axis (e.g., the current image token in a row). Instead of speculating horizontally on positions $T + 1 , T + 2 , \dots , T + n$ , where $n$ is the horizontal speculation length, Hawk also makes predictions for positions further down the vertical axis. Specifically, we introduce an additional drafter heads that target positions of the form:

$$
T + \mathrm { I W } \times \mathrm { V S D }
$$

Where Vertical Speculation Depth (VSD) refers to the number of rows below the current position that are explored, and Image Width (IW) represents the number of tokens per row in the generated image. In practical usage, we need to follow the raster order for image generation. As a result, the outputs from the vertical draft heads are not utilized immediately; instead, we maintain a cache of size

$$
\mathbf { I W } \times \left( \mathbf { V S D } \times \left( \mathbf { V S D } + 1 \right) \right) / 2
$$

to store vertically speculative predictions, which will be utilized in the generation of vertical sampling space for subsequent inferences.

Spatial Sampling Pool. To optimize our draft sampling space and better align it with the target sampling space, we build a candidate sampling pool using two-dimensional speculating information at each speculation point. We reuse vertical predictions already computed from cache when speculating horizontally to point $T + n$ in the candidates generation step.

When the model computes speculative outputs for $T + n$ , it utilizes vertical predictions from up to Vertical Speculation Length subsequent rows at $T + n - I W \times \Delta _ { v }$ position, where $\Delta _ { v }$ represents the subsequent row number. The prediction results at these positions will be combined to form our vertical sampling space.

$$
\mathrm { V e r t S p e c } ( T + n ) = \{ \mathrm { C a c h e } ( T + n , \Delta _ { v } , d ) \mid d = \Delta _ { v } , \Delta _ { v } \in \{ 1 , 2 , \ldots , \mathrm { V S D } \} \}
$$

Here, $d$ represents the depth index of the vertical speculation. Specifically, for the vertical speculation results of the previous $k _ { t h }$ row, we utilize the speculative result with a depth of $k$ at that position. Although these speculative results have different speculation depths and come from different previous rows, all of them point to the same current inference point. These predictions are retrieved from the cache, which we maintained in the previous inference. For constructing the horizontal sampling space, we directly use the speculation from the current point to the $T + n$ point.

$$
{ \mathrm { H o r i z S p e c } } ( T + n ) = P _ { \mathrm { h o r i z } } ( x _ { T + n } | x \leq T )
$$

When speculation point $T + n$ , we combine the vertical sampling space and the horizontal sampling space to form a two-dimensional spatial sampling pool of next-step candidates. We merge:

$$
\underbrace { \mathrm { H o r i z S p e c } ( T + n ) } _ { \mathrm { ~ } } + \underbrace { \mathrm { V e r t } \mathrm { S p e c } ( T + n ) } _ { \mathrm { ~ } }
$$

This merged set forms the new candidate pool at the speculation location $T + n$ , incorporating the candidate tree expansion. The candidate tree is generated using the Cartesian product of the sampling results from the sampling pool at each speculation position. By adopting this approach, each newly expanded node in the candidate tree benefits from both the current horizontal speculation and the cached vertical speculation, enabling a more comprehensive exploration of the image space and resulting in richer, more diverse candidate generation.

Sampling and Verification. The core principle of speculative decoding lies in preserving the distribution of the original model. Our algorithm focuses on validating this design through a verification-based decoding process. Specifically, we employ a tree-structured decoding strategy (step-3 in Figure 2) to generate and verify speculative drafts.

For each draft result, candidates at the same depth (e.g., $t { + } 1 , t { + } 2 , \ldots , t { + } n )$ are verified sequentially. If a candidate passes verification, decoding proceeds to the next depth; otherwise, the target distribution is updated iteratively. Specifically, if $\mathbf { k }$ candidates are consecutively rejected, we perform $\mathbf { k }$ updates:

$$
p _ { \mathtt { t a r g e t } } ^ { ( i + 1 ) } ( x ) = \mathtt { n o r m } \big ( \operatorname* { m a x } ( 0 , p _ { \mathtt { t a r g e t } } ^ { ( i ) } ( x ) - q _ { \mathtt { d r a f t } } ( x ) ) \big ) , \quad i = 0 , \dots , k - 1 ,
$$

and resample from the last refined distribution $p _ { \mathtt { t a r g e t } } ^ { ( k ) }$ , where $q _ { \mathrm { d r a f t } }$ may come from either the horizontal or vertical draft head. Despite involving two distinct draft sampling distributions, our approach still preserves the statistical behavior of the original model (see Appendix A for proof). Formally, our final formulation for approximating the original distribution is expressed as:

$$
p ( x ) = \sum _ { i = 1 } ^ { a + b } \left( \prod _ { j = 1 } ^ { i - 1 } \left( 1 - \alpha _ { j } ( x ) \right) \cdot q _ { i } ( x ) \cdot \alpha _ { i } ( x ) \right) + \left( \prod _ { j = 1 } ^ { a + b } \left( 1 - \alpha _ { j } ( x ) \right) \right) \cdot p _ { \mathrm { r e s i d } } ( x )
$$

where $a$ and $b$ denote the numbers of samples drawn from the two sampling spaces, and $\alpha$ represents the acceptance rate at each verification step.

Here, $p _ { \mathrm { r e s i d } } ( x )$ denotes the residual probability of failure after all candidates have been evaluated. In conventional speculative sampling, multiple candidates are drawn from a single latent space, yielding identical candidate distributions. As a result, when all candidates fail verification, the residual probability $p _ { \mathrm { r e s i d } } ( x )$ cannot be further reduced. In contrast, by introducing multiple sampling heads that operate on distinct spaces, our approach diversifies the verification distributions, thereby mitigating the residual probability and improving overall sampling efficiency.
