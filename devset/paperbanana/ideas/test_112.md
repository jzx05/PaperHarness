# 4 HoPE: Hybrid of Position Embedding for Long Context VLMs

## Figure caption (what the figure must convey)

Figure 1: Comparison of our HoPE and existing methods. Upper plots illustrate the frequency allocation strategies in different RoPE variants. Here, frequency decreases along the diagonal. (d) HoPE sets the lowest frequencies to zero for reliable long-range semantic modeling. Lower plots demonstrate different temporal scaling mechanisms. (d) HoPE proposes dynamic and bidirectional scaling to learn temporal dynamics at multiple scales, facilitating robustness to various video speeds.

## Method section

# 4 HoPE: Hybrid of Position Embedding for Long Context VLMs

To address the above challenges, we propose HoPE, a Hybrid of Position Embedding designed to improve the long-context capability of VLMs. As illustrated in Figure 1 and Figure 2, HoPE first introduces a hybrid frequency allocation (HFA) strategy to better preserve the semantic preference property (Definition 3.1) in long-context modeling. Under this strategy, spatial information will be encoded with higher frequencies to capture local semantics, while the lowest frequencies will be set to zero (as in NoPE [30]) to facilitate long-range semantic modeling. Second, HoPE develops a dynamic temporal scaling (DTS) mechanism to enhance VLMs’ robustness to various video speeds and enable flexible inference under diverse context lengths. We will detail these strategies as follows:

# 4.1 Hybrid Frequency Allocation Strategy

To extend vanilla RoPE to multimodal scenarios, a common approach is to allocate different frequencies to encode different positional components $( t , x , y )$ . For example, M-RoPE [2] assigns the highest frequencies for temporal modeling and lower frequencies for spatial encoding. In contrast, VideoRoPE [28] allocates the lowest frequencies for temporal modeling, achieving better empirical results. However, in Theorem 3.1, we theoretically prove that, despite using lower frequencies being more ideal for semantic modeling, none of these frequency allocation strategies can maintain the ideal semantic preference property (Definition 3.1) over extended contexts.

To provide a stronger theoretical guarantee for the semantic preference property, we propose a hybrid frequency allocation strategy. As shown in Figure 1, we encode spatial information $( x , y )$ with high frequencies, as high frequencies are more sensitive to positional differences and thereby better at capturing local semantics [28, 38]. Following existing work [28], $x$ and $y$ are encoded in an interleaved manner to prevent biased spatial encoding. More importantly, unlike existing methods [23, 28, 2], we directly set the lowest frequencies to zero (as in NoPE [30]) to provide a stronger guarantee for the semantic preference property (Definition 3.1), as shown in Figure 2. Specifically, for $d = 1 2 8$ , we interleave $x$ and $y$ positions in the first 96 dimensions of the rotation matrix and set the frequencies in the remaining 32 dimensions to zero, which corresponds to an identity matrix:

$$
\begin{array} { r } { R _ { \Delta x , \Delta y } = \mathrm { d i a g } ( \left( \begin{array} { c c c c c c c c } { \cos \theta _ { 0 } \Delta x - \sin \theta _ { 0 } \Delta x } & { 0 } & { 0 } & { \cdots } & { 0 } & { 0 } & { 0 } & { 0 } \\ { \sin \theta _ { 0 } \Delta x - \cos \theta _ { 0 } \Delta x } & { \cos \theta _ { 0 } \Delta y - \sin \theta _ { 1 } \Delta y } & { \cos \theta _ { 1 } \Delta y } & { 0 } & { 0 } & { 0 } & { 0 } \\ { 0 } & { 0 } & { 0 } & { 0 } & { \cdots } & { 0 } & { 0 } & { 0 } & { 0 } \\ { 0 } & { 0 } & { \sin \theta _ { 1 } \Delta y } & { \cos \theta _ { 1 } \Delta y } & { \cdots } & { 0 } & { 0 } & { 0 } & { 0 } \\ { \vdots } & { \vdots } & { \vdots } & { \vdots } & { \ddots } & { \vdots } & { \vdots } & { \vdots } & { \vdots } \\ { 0 } & { 0 } & { 0 } & { 0 } & { \cdots } & { \cos \theta _ { 4 6 } \Delta x - \sin \theta _ { 4 6 } \Delta x } & { 0 } & { 0 } & { 0 } \\ { 0 } & { 0 } & { 0 } & { 0 } & { \cdots } & { \sin \theta _ { 4 6 } \Delta x } & { \cos \theta _ { 4 6 } \Delta x } & { 0 } & { 0 } \\ { 0 } & { 0 } & { 0 } & { 0 } & { \cdots } & { 0 } & { 0 } & { \sin \theta _ { 4 7 } \Delta y - \sin \theta _ { 4 7 } \Delta y } \\ { 0 } & { 0 } & { 0 } & { 0 } & { \cdots } & { 0 } & { 0 } & { \sin \theta _ { 4 7 } \Delta y } & { \cos \theta _ { 4 7 } \Delta y } \end{array} \right) , \quad J _ { 3 2 } ) } \end{array}
$$

We now provide a theoretical analysis of how this hybrid strategy helps the attention mechanism to capture long-range semantic similarities. Building on Definition 3.1 and Theorem 3.1, we first formalize the condition under which semantic preference is preserved in multimodal RoPE.

(a) High frequencies for temporal modeling in M-RoPE.   
(b) Low frequencies for temporal (c) Zero frequencies for temporal modeling in VideoRoPE. modeling in HoPE (ours).   
Figure 2: Multimodal RoPEs use different frequencies for temporal modeling. M-RoPE uses the highest frequencies, which are suboptimal for long-context modeling. VideoRoPE utilizes the lowest frequencies for more stable semantic modeling. Our HoPE, employing zero frequencies for temporal modeling, establishes the upper bound of semantic modeling capabilities across all strategies.

In particular, Lemma 4.1 establishes a clear theoretical criterion for maintaining semantic preference with multimodal RoPE. It directly follows from our analysis in Theorem 3.1 and Appendix A.2, providing the theoretical foundation for our proposed method.

Lemma 4.1 (Necessary Condition for Semantic Preference). For a multimodal RoPE with rotation matrix $\mathbf { R } _ { t , x , y } = \mathrm { d i a g } ( \mathbf { R } _ { t } , \mathbf { R } _ { x } , \mathbf { R } _ { y } )$ , the semantic preference property (Definition 3.1) holds if, for all possible relative distances,

$$
\sum _ { i \in i _ { t } } 2 \sigma ^ { 2 } \mathrm { c o s } ( \Delta t \cdot \theta _ { i } ) + \sum _ { i \in i _ { x } } 2 \sigma ^ { 2 } \mathrm { c o s } ( \Delta x \cdot \theta _ { i } ) + \sum _ { i \in i _ { y } } 2 \sigma ^ { 2 } \mathrm { c o s } ( \Delta y \cdot \theta _ { i } ) \ge 0 ,
$$

where $\sigma ^ { 2 }$ is the variance of each component in the query/key vector, $i _ { t } , i _ { x } , i _ { y }$ are dimensions allocated to $t , x , y ,$ , and $\Delta t \in \{ 0 , 1 , \ldots , L - 1 \}$ , $\Delta x \in \{ 0 , 1 , \ldots , H \}$ , $\Delta y \in \{ 0 , 1 , \ldots , W \}$ .

Based on this Lemma, we now prove how our hybrid frequency allocation strategy provides stronger guarantees for the semantic preference property over extended contexts. Specifically, HFA set $\theta _ { i } = 0$ for all $i \in i _ { t }$ . Hence, the temporal terms in Lemma 4.1 reduce to $\textstyle \sum _ { i \in i _ { t } } 2 \sigma ^ { 2 } \cdot 1$ , noting that $\begin{array} { r } { \sum _ { i \in i _ { t } } 2 \sigma ^ { 2 } \cdot 1 \ge \sum _ { i \in i _ { t } } 2 \sigma ^ { 2 } \cos ( \Delta t \cdot \theta _ { i } ) } \end{array}$ holds for any choice of temporal frequencies $\theta _ { i }$ . Adding the identical spatial terms on both sides, we obtain:

$$
\begin{array} { r l } & { \displaystyle \sum _ { i \in i _ { t } } 2 \sigma ^ { 2 } \cdot 1 + \sum _ { i \in i _ { x } } 2 \sigma ^ { 2 } \cos ( \Delta x \cdot \theta _ { i } ) + \sum _ { i \in i _ { y } } 2 \sigma ^ { 2 } \cos ( \Delta y \cdot \theta _ { i } ) } \\ & { \geq \displaystyle \sum _ { i \in i _ { t } } 2 \sigma ^ { 2 } \cos ( \Delta t \cdot \theta _ { i } ) + \sum _ { i \in i _ { x } } 2 \sigma ^ { 2 } \cos ( \Delta x \cdot \theta _ { i } ) + \sum _ { i \in i _ { y } } 2 \sigma ^ { 2 } \cos ( \Delta y \cdot \theta _ { i } ) . } \end{array}
$$

This shows that our HFA strategy, by setting the lowest frequencies to zero, dominates any other choice of temporal frequencies and provides a stronger guarantee for preserving the semantic preference property under long-context scenarios, as in Theorem 4.1.

Theorem 4.1. For multimodal position embeddings with dimensions allocated across temporal $( i _ { t } ) _ { : }$ and spatial components $( i _ { x } , i _ { y } )$ , setting $\theta _ { i } = 0$ for all temporal dimensions $i \in i _ { t }$ maximizes the semantic preference guarantee in Definition 3.1, compared to any alternative frequency allocation strategy, particularly under extended context lengths.

Another interesting finding is that, if we set $| i _ { t } | = d / 4$ , $| i _ { x } | = | i _ { y } | = d / 8$ and $\theta _ { i } = 0 , i \in i _ { t }$ , for any context length $t$ and spatial size $x , y$ , semantic preference property invariably holds, as Lemma 4.1 reduces to Pd/8−i=0 $\begin{array} { r } { \sum _ { i = 0 } ^ { d / 8 - 1 } 2 \sigma ^ { 2 } ( 2 + \cos ( \Delta x \cdot \theta _ { 2 i } ) + \cos ( \Delta y \cdot \theta _ { 2 i + 1 } ) ) \geq 0 . } \end{array}$ . However, the empirical results of this approach are inferior to our proposed HoPE, probably due to the decreased number of frequencies for spatial modeling. More discussions are provided in Appendix B.3.

# 4.2 Dynamic Temporal Scaling Mechanism

Considering the distinct information densities of text and visual tokens, HoPE introduces a dynamic temporal scaling mechanism that adjusts the temporal strides of visual inputs. Specifically, we first define a set of scaling factors, e.g., $\Gamma = \{ 0 . 5 , \bar { 0 . 7 } 5 , 1 , 1 . 2 5 , 1 . 5 \}$ , which includes both stretching $( \gamma > 1 )$ ) and compressing $( \gamma < 1 )$ operations. During training, the scaling factor $\gamma$ is randomly selected from $\Gamma$ and applied to each video. This allows the model to learn temporal relationships at multiple scales, making it more robust to variations in video speed, which are common in real-world scenarios. Consider a multimodal input $( t e x t , v i d e o , t e x t )$ of length $L _ { t }$ , $L _ { v }$ , and $L _ { e }$ , respectively. The position indices $( t , x , y )$ for each token with our dynamic scaling factor $\gamma$ are:

$$
\begin{array}{c} \begin{array} { r } { ( t , x , y ) = \{ \begin{array} { l l } { ( l , l , l ) , } & { \mathrm { ~ } 0 \leq l < L _ { t } } \\ { \quad } \\ { \quad } \\ { ( L _ { t } + \gamma ( l - L _ { t } ) , } \\ { L _ { t } + \gamma ( l - L _ { t } ) + w - \frac { W } { 2 } , } \\ { \quad } \\ { L _ { t } + \gamma ( l - L _ { t } ) + h - \frac { H } { 2 } } \end{array} ) , } & { L _ { t } \leq l < L _ { t } + L _ { v } } \\ { \quad } \\ { ( ( \gamma - 1 ) L _ { v } + l , ) , } & { \quad } \\ { \quad } \\ { ( \gamma - 1 ) L _ { v } + l , } \\ { \quad } \\ { ( \gamma - 1 ) L _ { v } + l } \end{array}  .  \end{array}  .
$$

Note that for visual tokens $( L _ { t } \leq l < L _ { t } + L _ { v } )$ ), $l - L _ { t }$ indicates the distance of the current frame from the start frame. During inference, scaling factors can be flexibly selected from the set to accommodate videos of different lengths. It is worth noting that unlike existing methods, which do not consider temporal scaling for visual tokens [1, 2, 4, 5] or just apply a fixed and unidirectional scaling factor for both training and testing [28], our methods not only help the model learn temporal relationships at multiple scales, but also offer flexibility during inference to accommodate various context lengths.
