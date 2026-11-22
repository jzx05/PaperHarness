# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of CDPruner. We first calculate the similarity between visual tokens conditioned on their relevance to the current instruction. Then, CDPruner uses a DPP to select the subset to keep. As a training-free and model-agnostic method, it ensures both the diversity and quality of the selected token subset, significantly reducing computational cost while maintaining considerable performance.

## Method section

# 3 Method

In this section, we first review visual token pruning in MLLMs in Section 3.1. Then, we model the feature similarity among visual tokens and their relevance to user instructions in Section 3.2 and Section 3.3. Finally, we present our CDPruner in Section 3.4, which maximizes the conditional diversity to obtain the optimal token subset. The overall design of CDPruner is shown in Figure 2.

# 3.1 Visual token pruning

Existing MLLMs [Liu et al., 2024a, Wang et al., 2024, Chen et al., 2024c] typically consist of three core components: a vision encoder $f _ { v }$ , a multimodal projector $g$ , and an LLM $f _ { \phi }$ . The vision encoder encodes the input image $X _ { v }$ into a sequence of visual tokens $H _ { v } = g ( f _ { v } ( X _ { v } ) ) \in \mathbb R ^ { n \times d }$ , whose length is significantly greater than that of their textual counterparts $H _ { q }$ . Visual token pruning aims to reduce the inference cost of MLLMs by decreasing the number of visual tokens:

$$
\tilde { { \cal H } _ { v } } ^ { * } = \underset { \tilde { { \cal H } _ { v } } \subseteq { \cal H } _ { v } , | \tilde { { \cal H } _ { v } } | = m } { \arg \operatorname* { m i n } } \mathcal { L } \left( f _ { \phi } ( [ \tilde { { \cal H } _ { v } } ; { \cal H } _ { q } ] ) , f _ { \phi } ( [ { \cal H } _ { v } ; { \cal H } _ { q } ] ) \right) .
$$

Here, $\mathcal { L }$ measures the discrepancy between the model outputs before and after visual token pruning, and $m$ is the number of visual tokens retained $( m < n )$ . Previous methods mainly rely on attention scores for pruning [Chen et al., 2024a, Xing et al., 2024, Zhang et al., 2024b, Shang et al., 2024, Yang et al., 2024b], which often leads to significant redundancy. Alvar et al. [2025] formulates the subset selection problem as a Max-Min Diversity Problem (MMDP) [Porumbel et al., 2011], but this approach overly focuses on extreme cases while neglecting global diversity.

# 3.2 DPP with token similarity

DPP was initially introduced to model fermion repulsion in quantum physics [Macchi, 1975], and has been widely applied in list-wise diversity modeling [Chen et al., 2018, Celis et al., 2018, Sun et al., 2025]. Formally, a DPP $\mathcal { P }$ on a discrete set $Z = \{ 1 , 2 , \dots , n \}$ is a probability measure defined on the power set $2 ^ { Z }$ . When $\mathcal { P }$ gives nonzero probability to the empty set, there exists a positive semi-definite (PSD) kernel matrix $\ b { L } \in \mathbb { R } ^ { n \times n }$ indexed by elements of $Z$ , such that for every subset $S \subseteq Z$ , the probability of sampling $S$ is:

$$
\mathcal { P } ( S ) = \frac { \operatorname* { d e t } \left( \boldsymbol { L } _ { S } \right) } { \operatorname* { d e t } \left( \boldsymbol { L } + \boldsymbol { I } \right) } \propto \operatorname* { d e t } \left( \boldsymbol { L } _ { S } \right) ,
$$

where $\mathbf { \Delta } _ { L _ { S } }$ is the principal submatrix of $\pmb { L }$ corresponding to the subset $S$ .

In the context of token pruning, we leverage DPP to model the diversity of the retained visual token subset. Given a sequence of visual tokens $\pmb { H } _ { v }$ , the kernel matrix $\pmb { L }$ is defined by the pairwise cosine

Figure 3: Visualization of relevance scores. We compute the relevance scores for several samples from the POPE benchmark using LLaVA-1.5-7B, with the instruction following the template: “Is there a {object} in the image?” Red indicates high relevance, while blue indicates low relevance.

similarity of visual features:

$$
\pmb { L } _ { i j } = \frac { \pmb { H } _ { v } ^ { i } \cdot \pmb { H } _ { v } ^ { j } } { \lVert \pmb { H } _ { v } ^ { i } \rVert \cdot \lVert \pmb { H } _ { v } ^ { j } \rVert } .
$$

According to the DPP sampling process, the optimal subset $\tilde { \pmb { H _ { v } } } ^ { * }$ is given by:

$$
S ^ { * } = \operatorname * { a r g m a x } _ { S \subseteq Z , | S | = m } \operatorname * { d e t } \left( \pmb { L } _ { S } \right) , \quad \tilde { H _ { v } } ^ { * } = \left\{ \pmb { H } _ { v } ^ { i } \ | \ i \in S ^ { * } \right\} .
$$

# 3.3 Instruction relevance

The above only considers the feature similarity among visual tokens, resulting in the same pruning result regardless of user instructions. We further introduce instruction relevance as a condition to achieve dynamic pruning. Given the visual embeddings $\pmb { H } _ { v } \in \mathbb { R } ^ { n \times d }$ extracted from the input image and the text embeddings $\bar { \pmb { H } } _ { q } \in \mathbb { R } ^ { d }$ derived from the user instruction, we calculate the cosine similarity to measure the relevance $\pmb { r } \in \mathbb { R } ^ { n }$ between each visual token and the instruction:

$$
r _ { i } = \frac { H _ { v } ^ { i } \cdot \bar { H } _ { q } } { \lVert H _ { v } ^ { i } \rVert \cdot \lVert \bar { H } _ { q } \rVert } .
$$

For MLLMs [Liu et al., 2023, 2024b, Li et al., 2024a] that employ visual encoders paired with corresponding text encoders (e.g., CLIP [Radford et al., 2021]), we use features extracted from both as visual and text embeddings, respectively. For MLLMs [Bai et al., 2025, Zhu et al., 2025] only contain dedicated visual encoders, we instead use the output of the multimodal projector as the visual embeddings, and take the average of all token embeddings corresponding to the instruction from the language model as the text embedding. For simplicity, we denote the visual and text embeddings obtained through both ways as $\pmb { H } _ { v }$ and $\bar { \pmb { H } } _ { q }$ . Figure 3 shows the relevance scores derived through the LLaVA-1.5-7B [Liu et al., 2024a] for several samples from the POPE benchmark [Li et al., 2023].

Furthermore, we apply min-max normalization to the obtained relevance scores to ensure the values are within the range of 0 to 1:

$$
\tilde { r } = \frac { r - \operatorname* { m i n } ( r ) } { \operatorname* { m a x } ( r ) - \operatorname* { m i n } ( r ) } .
$$

# 3.4 CDPruner

Finally, we integrate feature similarity and instruction relevance for visual token pruning, leading to our proposed CDPruner, as shown in Figure 2. Specifically, we modulate the original kernel matrix with the relevance scores to obtain a new conditional kernel matrix:

$$
\tilde { \boldsymbol { L } } = \operatorname { d i a g } \left( \tilde { \boldsymbol { r } } \right) \cdot \boldsymbol { L } \cdot \operatorname { d i a g } \left( \tilde { \boldsymbol { r } } \right) .
$$

The updated log-probability of the subset $S$ for DPP is:

$$
\log \operatorname * { d e t } \left( \tilde { L } _ { S } \right) = \sum _ { i \in S } \log \left( \tilde { r } _ { i } ^ { 2 } \right) + \log \operatorname * { d e t } \left( L _ { S } \right) .
$$

Table 1: Performance comparison of different pruning methods on LLaVA-1.5-7B. Here, Acc. denotes the average performance across 10 benchmarks, Rel. represents the average percentage of performance maintained. Attention-based methods are shown with red background, attention&similarity  
based methods with green background, and similarity-based methods with blue background.   
We then obtain the optimal subset via MAP inference. Although MAP inference for DPP is NPhard, there exists a greedy algorithm with polynomial-time complexity that guarantees a $( 1 - 1 / e )$ approximation [Chen et al., 2018]. By using Cholesky decomposition, the overall time complexity can be reduced to $\mathcal { O } ( n m ^ { 2 } )$ . The additional latency is negligible when $m \ll n$ , with less than $1 0 \mathrm { m s }$ per sample. The pseudocode for algorithm implementation is provided in the technical appendix.

# B.3 Comparison methods

# B.3.1 Text-based methods

FastV [Chen et al., 2024a] The first work to identify the inefficient visual attention phenomena in MLLMs. Based on this observation, FastV proposes a straightforward solution, that is, to prune the part of visual tokens with the lowest visual-text attention score after layer 2 of the model, thereby achieving MLLM inference acceleration in a training-free manner.

PyramidDrop [Xing et al., 2024] Building upon FastV, PyramidDrop further observes that pruning in shallow layers has a larger impact on model performance, while the redundancy of visual tokens tends to increase with model depth. Based on this insight, it proposes a hierarchical pruning strategy that divides the MLLM into multiple stages and prunes a certain proportion of visual tokens at the end of each stage, leading to improved performance.

SparseVLM [Zhang et al., 2024b] Similar to PyramidDrop, SparseVLM also adopts a multi-stage token pruning strategy. However, unlike previous approaches, it focuses on the impact of the instruction tokens on vision-language attention. It argues that not all text tokens contribute to the visual token pruning, only those highly relevant to the visual content are important. Therefore, it first selects the text tokens most related to the visual input as raters, and uses their attention to the visual tokens to guide the pruning process, leading to further performance improvements.

# B.3.2 Vision-based methods

LLaVA-Prumerge [Shang et al., 2024] The first work to perform token pruning solely based on visual information. It first selects important visual tokens using attention scores from the visual encoder, and then merges each of the remaining tokens with its most similar selected token through a clustering-based approach. Building on this, LLaVA-Prumerge $^ +$ introduces spatially uniform sampling to further enhance performance.

TRIM [Song et al., 2024] Pruning only based on visual information while ignoring user instructions may lead to suboptimal performance. TRIM addresses this by leveraging CLIP metrics for pruning. Specifically, it computes the cosine similarity between image tokens from the visual encoder and text tokens from the text encoder, and uses these similarities to estimate the importance of each visual token. Tokens with lower similarity scores are pruned to accelerate inference.

VisionZip [Yang et al., 2024b] Similar to LLaVA-Prumerge, VisionZip also relies on visual information for token pruning. It observes that attention within the visual encoder is highly concentrated, and therefore first selects several dominant tokens based on visual attention. Then, among all the remaining tokens, a set of contextual tokens is obtained through clustering. These two groups are combined and fed into the language model, aiming to preserve as much visual information as possible.

# B.3.3 Similarity-based methods

DART [Wen et al., 2025b] This work argues that in token pruning, duplication matters more than importance. Based on this insight, it first selects a small set of pivot tokens, and then iteratively retains the most diverse tokens from the remaining ones by selecting those with the lowest similarity to the already selected tokens. Finally, a group of the most diverse visual tokens is obtained.

DivPrune [Alvar et al., 2025] This work also focuses on token diversity. However, unlike previous approaches, DivPrune reformulates the token pruning problem as a MMDP, aiming to retain the most diverse subset by maximizing the minimum pairwise distance among the selected tokens.

# B.4 Implementation details

For image benchmarks, we use the official implementation of LLaVA3. For video benchmarks, we adopt the official codebase of $\mathrm { L L a V A – N e X T ^ { 4 } }$ for the model architecture and utilize lmms-eval5 for evaluation. For advanced architectures like Qwen2.5-VL, we employ VLMEvalKit6 for evaluation.

Table 7: Performance comparison of different pruning methods on LLaVA-1.5-13B. Acc. denotes the average performance across 10 benchmarks, Rel. represents the average percentage of performance maintained. Attention-based methods are shown with red background, attention&similarity  
based methods with green background, and similarity-based methods with blue background.   
![](images/328417facda5dc8e5806a6c9b62992d1dca87a1f16877b191f19fbd0c82e0de2.jpg)
