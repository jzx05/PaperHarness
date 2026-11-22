# 3 Tensor Product Attention

## Figure caption (what the figure must convey)

Figure 1: Tensor Product Attention (TPA) within the Tensor ProducT ATTenTion Transformer (T6). In each TPA layer, the input hidden state $\mathbf { x } _ { t }$ is processed by linear layers to produce latent factor matrices for query (e.g., $\mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) , \mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) )$ , key (e.g., ${ \bf A } _ { K } ( { \bf x } _ { t } )$ , $\mathbf { B } _ { K } ( \mathbf { x } _ { t } ) )$ , and value (e.g., $\mathbf { A } _ { V } ( \mathbf { x } _ { t } ) , \mathbf { B } _ { V } ( \mathbf { x } _ { t } ) )$ . Rotary Position Embedding (RoPE) is applied to the $\mathbf { B } _ { Q } ( \mathbf { x } _ { t } )$ and ${ \bf B } _ { K } ( { \bf x } _ { t } )$ factors. The query, key, and value tensors for each attention head are then formed by the tensor product of these factor matrices (e.g., $\begin{array} { r } { \mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) ^ { \top } \mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) ) } \end{array}$ . Finally, the TPA output is computed using scaled dot-product attention, followed by a linear projection of the concatenated results from all heads.

## Method section

# Tensor Product Attention Is All You Need

Yifan Zhang $^ { * } \circ 1 , 4$ Yifeng Liu∗3 Huizhuo Yuan3 Zhen Qin Yang Yuan1,2 Quanquan $\mathbf { G u ^ { 3 } }$ Andrew Chi-Chih Yao1,2†

1IIIS, Tsinghua University 2Shanghai Qi Zhi Institute 3University of California, Los Angeles 4Princeton University yifzhang@princeton.edu, liuyifeng@cs.ucla.edu qgu@cs.ucla.edu, andrewcyao@tsinghua.edu.cn

# Abstract

Scaling language models to handle longer input sequences typically necessitates large key-value (KV) caches, resulting in substantial memory overhead during inference. In this paper, we propose Tensor Product Attention (TPA), a novel attention mechanism that uses tensor decompositions to represent queries, keys, and values compactly, substantially shrinking the KV cache size at inference time. By factorizing these representations into contextual low-rank components and seamlessly integrating with Rotary Position Embedding (RoPE), TPA achieves improved model quality alongside memory efficiency. Based on TPA, we introduce the Tensor ProducT ATTenTion Transformer (T6), a new model architecture for sequence modeling. Through extensive empirical evaluation on language modeling tasks, we demonstrate that T6 surpasses or matches the performance of standard Transformer baselines, including Multi-Head Attention (MHA), Multi-Query Attention (MQA), Grouped-Query Attention (GQA), and Multi-Head Latent Attention (MLA) across various metrics, including perplexity and a range of established evaluation benchmarks. Notably, TPA’s memory efficiency and computational efficiency at the decoding stage enable processing longer sequences under fixed resource constraints, addressing a critical scalability challenge in modern language models. Project Page: https://github.com/tensorgi/TPA.

# 3 Tensor Product Attention

In this section, we provide a detailed description of our proposed Tensor Product Attention (TPA), which enables contextual low-rank factorization for queries, keys, and values. First, we explain how TPA factorizes these components, specifying tensor shapes. Next, we describe TPA’s integration into the multi-head attention framework and its benefits for reducing KV cache memory consumption during inference. Finally, we demonstrate RoPE’s seamless integration with TPA, including a pre-rotated variant for efficiency.

# 3.1 Tensor Factorization of Queries, Keys, and Values

Let $\mathbf { x } _ { t } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } }$ for $t = 1 , \dots , T$ be the hidden-state vector corresponding to the $t$ -th token in a sequence of length $T$ . A typical multi-head attention block has $h$ heads, each of dimension $d _ { h }$ , satisfying $d _ { \mathrm { m o d e l } } = h \times d _ { h }$ . Standard attention projects the entire sequence into three tensors, $\mathbf { Q }$ , K, $\breve { \mathbf { V } } \in \mathbb { R } ^ { T \times h \times d _ { h } }$ , where $\mathbf { Q } _ { t } , \mathbf { K } _ { t } , \mathbf { V } _ { t } \in \mathbb { R } ^ { h \times \mathbf { \bar { d } } _ { h } }$ denote the slices for the $t$ -th token.

Contextual Factorization. Instead of forming each head’s query, key, or value via a single linear map, TPA factorizes each $\mathbf { Q } _ { t } , \mathbf { K } _ { t } , \mathbf { V } _ { t }$ into a sum of (contextual) tensor products whose ranks are $R _ { q } , R _ { k }$ , and $R _ { v }$ , respectively and may differ. Specifically, for each token $t$ , with a small abuse of notation, we define:

$$
\begin{array} { r l r } { \mathbf { Q } _ { t } = \displaystyle \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) , } & { } & { \mathbf { K } _ { t } = \displaystyle \frac { 1 } { R _ { K } } \sum _ { r = 1 } ^ { R _ { K } } \mathbf { a } _ { r } ^ { K } ( \mathbf { x } _ { t } ) \otimes \mathbf { b } _ { r } ^ { K } ( \mathbf { x } _ { t } ) , } \\ { \mathbf { V } _ { t } = \displaystyle \frac { 1 } { R _ { V } } \sum _ { r = 1 } ^ { R _ { V } } \mathbf { a } _ { r } ^ { V } ( \mathbf { x } _ { t } ) \otimes \mathbf { b } _ { r } ^ { V } ( \mathbf { x } _ { t } ) , } & { } & \end{array}
$$

where $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) , \mathbf { a } _ { r } ^ { K } ( \mathbf { x } _ { t } ) , \mathbf { a } _ { r } ^ { V } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { h } , \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) , \mathbf { b } _ { r } ^ { K } ( \mathbf { x } _ { t } ) , \mathbf { b } _ { r } ^ { V } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { h } }$ . Hence, for queries, each tensor product $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \colon \mathbb { R } ^ { h } \times \mathbb { R } ^ { d _ { h } } \to \mathbb { R } ^ { h \times d _ { h } }$ (an outer product) contributes to the query slice $\mathbf { Q } _ { t } \in \mathbb { R } ^ { h \times d _ { h } }$ . Analogous definitions apply to the key slice $\mathbf { K } _ { t }$ and value slice $\mathbf { V } _ { t }$ .

Latent Factor Maps. Each factor in the tensor product depends on the token’s hidden state $\mathbf { x } _ { t }$ . For example, for queries, we can write:

$$
\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) = \pmb { W } _ { r } ^ { a ^ { Q } } \mathbf { x } _ { t } \in \mathbb { R } ^ { h } , \quad \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) = \pmb { W } _ { r } ^ { b ^ { Q } } \mathbf { x } _ { t } \in \mathbb { R } ^ { d _ { h } } ,
$$

where $W _ { r } ^ { a ^ { Q } } \in \mathbb { R } ^ { h \times d _ { \mathrm { m o d e l } } }$ and $W _ { r } ^ { b ^ { Q } } \in \mathbb { R } ^ { d _ { h } \times d _ { \mathrm { m o d e l } } }$ are learnable weight matrices. Similar linear maps produce the factors for keys and values.

One often merges the rank index into a single output dimension. For instance, for queries:

$$
\mathbf { a } ^ { Q } ( \mathbf { x } _ { t } ) = \pmb { W } ^ { a ^ { Q } } \mathbf { x } _ { t } \in \mathbb { R } ^ { R _ { q } \cdot h } , ~ \mathbf { b } ^ { Q } ( \mathbf { x } _ { t } ) = \pmb { W } ^ { b ^ { Q } } \mathbf { x } _ { t } \in \mathbb { R } ^ { R _ { q } \cdot d _ { h } } ,
$$

which are then reshaped into $\mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { R _ { Q } \times h }$ and $\mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { R _ { Q } \times d _ { h } }$ (where each row of $\mathbf { A } _ { Q } ( \mathbf { x } _ { t } )$ corresponds to an $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) ^ { \top }$ and each row of $\mathbf { B } _ { Q } ( \mathbf { x } _ { t } )$ to a ${ \mathbf b } _ { r } ^ { Q } ( { \mathbf x } _ { t } ) ^ { \top } .$ ). The query tensor for token $t$ can then be expressed as:

$$
\mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) ^ { \top } \mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { h \times d _ { h } } .
$$

This operation is equivalent to $\begin{array} { r } { \mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) ( \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) ) ^ { \top } } \end{array}$ , where $\mathbf { a } _ { r } ^ { Q }$ is the $r$ -th column of ${ \mathbf { A } } _ { Q } ( \mathbf { x } _ { t } ) ^ { \top }$ and $(  { \mathbf { b } } _ { r } ^ { Q } ) ^ { \top }$ is the $r$ -th row of $\mathbf { B } _ { Q } ( \mathbf { x } _ { t } )$ . Repeating for all tokens reconstitutes $\mathbf { Q } \in$ $\mathbb { R } ^ { T \times h \times d _ { h } }$ . Similar procedures are applied to obtain $\mathbf { K }$ and $\mathbf { V }$ with ranks $R _ { K }$ and $R _ { V }$ , respectively.

Scaled Dot-Product Attention. Once $\mathbf { Q } , \mathbf { K } , \mathbf { V }$ are factorized, multi-head attention proceeds as in standard Transformers. For each head $i \in \{ 1 , \ldots , h \}$ :

$$
\begin{array} { r } { \mathbf { h e a d } _ { i } = \operatorname { S o f t m a x } \left( \frac { 1 } { \sqrt { d _ { h } } } \mathbf { Q } _ { i } \left( \mathbf { K } _ { i } \right) ^ { \top } \right) \mathbf { V } _ { i } , } \end{array}
$$

where $\mathbf { Q } _ { i } , \mathbf { K } _ { i } , \mathbf { V } _ { i } \in \mathbb { R } ^ { T \times d _ { h } }$ are the slices along the head dimension. Concatenating these $h$ heads along the last dimension yields an $\mathbb { R } ^ { T \times ( h \cdot d _ { h } ) }$ tensor, which is projected back to $\bar { \mathbb { R } } ^ { T \times d _ { \mathrm { m o d e l } } }$ by an output weight matrix W O ∈ R(h·dh)×dmodel :

$$
\mathrm { T P A } ( \mathbf { Q } , \mathbf { K } , \mathbf { V } ) = \mathrm { C o n c a t } \big ( \mathbf { h e a d } _ { 1 } , \dots , \mathbf { h e a d } _ { h } \big ) { \cal W } ^ { \cal O } .
$$

Parameter Initialization. We use Xavier initialization [15] for the factor weight matrices; details are in the Appendix G.

# 3.2 RoPE Compatibility and Acceleration

In a typical workflow of adding RoPE to standard multi-head attention, one first computes $\mathbf { Q } _ { t } , \mathbf { K } _ { s } \in$ $\mathbb { R } ^ { h \times \bar { d } _ { h } }$ of the $t$ -th token and $s$ -th token and then applies:

$$
\mathbf { Q } _ { t } \mapsto \widetilde { \mathbf { Q } _ { t } } = \mathrm { R o P E } _ { t } ( \mathbf { Q } _ { t } ) , \qquad \mathbf { K } _ { s } \mapsto \widetilde { \mathbf { K } _ { s } } = \mathrm { R o P E } _ { s } ( \mathbf { K } _ { s } ) .
$$

Direct Integration. A useful optimization is to integrate RoPE directly into the TPA factorization. For example, one can pre-rotate the token-dimension factors:

$$
\widetilde { \mathbf { B } } _ { K } ( \mathbf { x } _ { t } ) \longleftarrow \mathrm { R o P E } _ { t } \big ( \mathbf { B } _ { K } ( \mathbf { x } _ { t } ) \big ) ,
$$

yielding a pre-rotated key representation:

$$
\widetilde { \mathbf { K } } _ { t } = \frac { 1 } { R _ { K } } \sum _ { r = 1 } ^ { R _ { K } } \mathbf { a } _ { ( r ) } ^ { K } ( \mathbf { x } _ { t } ) \otimes \mathrm { R o P E } _ { t } \bigl ( \mathbf { b } _ { ( r ) } ^ { K } ( \mathbf { x } _ { t } ) \bigr ) = \frac { 1 } { R _ { K } } \mathbf { A } _ { K } ( \mathbf { x } _ { t } ) ^ { \top } \mathrm { R o P E } _ { t } \bigl ( \mathbf { B } _ { K } ( \mathbf { x } _ { t } ) \bigr ) .
$$

Here, $\mathrm { R o P E } _ { t }$ is applied to each row of ${ \bf B } _ { K } ( { \bf x } _ { t } )$ (i.e., to each $\mathbf { b } _ { ( r ) } ^ { K } ( \mathbf { x } _ { t } )$ vector). Thus, each $\mathbf { K } _ { t }$ is effectively rotated before caching. This removes the need for explicit rotation at decoding time, accelerating autoregressive inference. Depending on hardware and performance requirements, different RoPE integration strategies can be adopted for training and inference.

Theorem 3.1 (RoPE’s Compatibility with TPA). Let $\mathbf { Q } _ { t }$ be factorized by TPA as

$$
\mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) ^ { \top } \mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) \ \in \mathbb { R } ^ { h \times d _ { h } } ,
$$

where $\mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { R _ { Q } \times h }$ and $\mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { R _ { Q } \times d _ { h } }$ . Then we have:

$$
\mathrm { R o P E } ( \mathbf { Q } _ { t } ) = \frac { 1 } { R _ { Q } } \mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) ^ { \top } \widetilde { \mathbf { B } } _ { Q } ( \mathbf { x } _ { t } ) ,
$$

where $\widetilde { \mathbf { B } } _ { Q } ( \mathbf { x } _ { t } ) = \mathrm { R o P E } _ { t } \big ( \mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) \big )$ (RoPE applied row-wise to $\mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) )$ ). Furthermore, let $\mathbf { Q } _ { t }$ and ${ \bf K } _ { s }$ be factorized by TPA. Let $\widetilde { \mathbf { Q } } _ { t } = \mathrm { R o P E } _ { t } ( \mathbf { Q } _ { t } )$ and $\widetilde { \mathbf { K } } _ { s } = \mathrm { R o P E } _ { s } ( \mathbf { K } _ { s } )$ be their RoPE-transformed versions. The relative positional encoding property of RoPE is preserved:

$$
\mathrm { R o P E } _ { t - s } ( \mathbf { Q } _ { t } ) \mathbf { K } _ { s } ^ { \top } = \widetilde { \mathbf { Q } } _ { t } \widetilde { \mathbf { K } } _ { s } ^ { \top } ,
$$

where $\mathrm { R o P E } _ { t - s }$ denotes applying RoPE with relative position $t - s$ . Focusing on individual heads $i$ , if $\mathbf { q } _ { t , i }$ and $\mathbf { k } _ { s , i }$ are the $i$ -th head vectors from $\mathbf { Q } _ { t }$ and ${ \bf K } _ { s }$ respectively (as column vectors of dimension $d _ { h } )$ ), and $\widetilde { \mathbf { q } } _ { t , i } = \mathrm { R o P E } ( \mathbf { q } _ { t , i } , t )$ and $\widetilde { \mathbf { k } } _ { s , i } = \mathrm { R o P E } ( \mathbf { k } _ { s , i } , s )$ , then the dot product for attention scores satisfies:

$$
\widetilde { \mathbf { q } } _ { t , i } ^ { \top } \widetilde { \mathbf { k } } _ { s , i } = \mathbf { q } _ { t , i } ^ { \top } \mathrm { R o P E } ( \cdot , t - s ) \mathbf { k } _ { s , i } .
$$

Theorem 3.1 indicates that TPA does not break RoPE’s relative translational property. We prove it in the Appendix D.1.

# 3.3 KV Caching and Memory Reduction

In autoregressive decoding, standard attention caches $\mathbf { K } _ { t } , \mathbf { V } _ { t } \in \mathbb { R } ^ { h \times d _ { h } }$ for each past token $t$ . This accumulates to $\mathbb { R } ^ { T \times h \times d _ { h } }$ for keys and $\mathbb { R } ^ { T \times h \times d _ { h } }$ for values, i.e., $2 T h d _ { h }$ total.

TPA Factorized KV Caching. Instead of storing the full $\mathbf { K } _ { t }$ and $\mathbf { V } _ { t }$ , TPA stores only their factor components. Specifically, for each past token $t$ , we cache:

$$
\mathbf { A } _ { K } ( \mathbf { x } _ { t } ) , \widetilde { \mathbf { B } } _ { K } ( \mathbf { x } _ { t } ) \quad \mathrm { a n d } \quad \mathbf { A } _ { V } ( \mathbf { x } _ { t } ) , \mathbf { B } _ { V } ( \mathbf { x } _ { t } ) ,
$$

where $\mathbf { A } _ { K } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { R \times \times h }$ , $\widetilde { \bf B } _ { K } ( { \bf x } _ { t } ) \in \mathbb { R } ^ { R _ { K } \times d _ { h } }$ (pre-rotated), $\mathbf { A } _ { V } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { R _ { V } \times h }$ , ${ \bf B } _ { V } ( { \bf x } _ { t } ) \in  \bf$ $\mathbb { R } ^ { R _ { V } \times d _ { h } }$ .

Hence, the memory cost per token is $R _ { K } ( h + d _ { h } ) \ + \ R _ { V } ( h + d _ { h } ) \ = \ ( R _ { K } + R _ { V } ) \big ( h + d _ { h } \big ) .$ {zfor K {zfor V

Compared to the standard caching cost of $2 h d _ { h }$ , the ratio is $\frac { \left( R _ { K } + R _ { V } \right) \left( h + d _ { h } \right) } { 2 h d _ { h } }$ . For large $h$ and $d _ { h }$ (typically $d _ { h } = 6 4$ or 128), setting $R _ { K } , R _ { V } \ll h$ (e.g., rank 1 or 2) often yields substantial reduction of KV cache size. Table 1 provides a comparative overview of different attention mechanisms, including TPA and its variants, focusing on KV cache size per token and the number of parameters in an attention layer.

Table 1: Comparison of different attention mechanisms. Here, $R _ { Q }$ , $R _ { K }$ , and $R _ { V }$ denote the ranks for queries, keys, and values in TPA, respectively. Variants of TPA, such as TPA (KVonly), TPA (Non-contextual A), and TPA (Non-contextual B), are detailed in the Appendix G. For MLA, $d _ { h } ^ { R }$ and $d _ { h }$ are the dimensions for RoPE and non-RoPE parts; $d _ { c } ^ { \prime }$ and $d _ { c }$ are the dimensions of compressed vectors for query and key-value, respectively.   
# C Higher-Order Tensor Product Attention

All prior discussions have focused on TPA where the query, key, and value matrices (e.g., $\mathbf { Q } _ { t } \in$ $\mathbb { R } ^ { h \times d _ { h } } )$ are formed as a sum of $R _ { Q }$ components. Each component is an outer product of two context-dependent vectors, one spanning the head dimension $( \mathbb { R } ^ { h } )$ and the other spanning the featureper-head dimension $( \mathbb { R } ^ { d _ { h } } )$ , as detailed in Section 3.1 (e.g., $\begin{array} { r } { \mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \mathbf { A } _ { Q } ( \mathbf { x } _ { t } \mathbf { \bar { \Pi } } ) ^ { \top } \mathbf { B } _ { Q } \mathbf { \bar { ( } x } _ { t } ) } \end{array}$ implies $\begin{array} { r } { \mathbf Q _ { t } = \sum _ { r } \mathbf a _ { r } \pmb b _ { r } ^ { \top } } \end{array}$ where ${ \bf a } _ { r }$ are columns of $\mathbf { A } _ { Q } ^ { \top }$ and $ { b _ { r } ^ { \top } }$ are rows of $\mathbf { B } _ { Q }$ ). We now generalize this by introducing additional latent factors in the construction of the feature-per-head vectors, leading to what we term higher-order TPA. This approach allows for more complex interactions in forming these feature vectors.

For instance, in a third-order factorization, the query tensor $\mathbf { Q } _ { t } \in \mathbb { R } ^ { h \times d _ { h } }$ for a single token $t$ is constructed as:

$$
\mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathrm { v e c } \bigl ( \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \bigr ) ,
$$

where $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { h }$ . The term $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { b } }$ and the newly introduced factor $\mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { c } }$ first form a matrix $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { b } \times d _ { c } }$ via an outer product (as defined in Section 2). This matrix is then vectorized by $\mathrm { v e c } ( \cdot )$ into a column vector of dimension $d _ { h } = d _ { b } d _ { c }$ . The final query $\mathbf { Q } _ { t }$ is formed by the sum of outer products between $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ and these resulting $d _ { h }$ -dimensional vectors. Analogous expansions apply to $\mathbf { K } _ { t }$ and $\mathbf { V } _ { t }$ .

The additional factor $\mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ can be viewed as a learnable, context-dependent modulation or gating term for the features generated by $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ .

$$
\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { b } } , \quad \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { c } } , \quad d _ { h } = d _ { b } d _ { c } .
$$

This higher-order construction can enhance expressiveness. While introducing $\mathbf { c } _ { r } ^ { Q }$ increases the parameter count for the factors, it might allow for the use of smaller base ranks $( R _ { Q } , R _ { K } , R _ { V } )$ t o achieve comparable representational power, thus offering a different design choice. One could also explore tying or sharing $\mathbf { c } _ { r } ^ { Q }$ across queries, keys, and values to manage parameter overhead.

From a memory perspective, during inference, higher-order TPA maintains the benefit of factorized KV caching. Only the constituent factors $\mathbf { a } _ { K } ( \bar { \mathbf { x } _ { t } } ) , \mathbf { b } _ { K } ( \mathbf { x } _ { t } ) , \mathbf { c } _ { K } ( \mathbf { x } _ { t } )$ (and similarly for values) for each past token need to be stored. A trade-off arises between model capacity and the overhead of memory and computation. Higher-order tensor decompositions can provide additional flexibility and potentially increased capacity.

# C.1 RoPE Compatibility in Higher-Order TPA

Rotary positional embeddings (RoPE) remain compatible with higher-order factorizations. In secondorder TPA, RoPE applies rotations to the $d _ { h }$ -dimensional feature vectors. This compatibility extends to higher-order TPA. Consider the case where RoPE is intended to primarily rotate feature pairs derived from the $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ components, while the structural influence of $\mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ components on the $d _ { h }$ -dimensional vector is preserved. More formally, RoPE acts on the $d _ { h }$ -dimensional vector $\mathrm { v e c } (  { \mathbf { b } } _ { r } ^ { Q } \otimes  { \mathbf { c } } _ { r } ^ { Q } )$ such that the transformation is equivalent to rotating $\mathbf { b } _ { r } ^ { Q }$ to $\widetilde { \mathbf { b } } _ { r } ^ { Q } = \mathbf { R } _ { t } \mathbf { b } _ { r } ^ { Q }$ (where $\mathbf { R } _ { t }$ is the RoPE rotation matrix for $d _ { b }$ dimensions) and then forming $\sec ( \widetilde { \mathbf { b } } _ { r } ^ { Q } \otimes \mathbf { c } _ { r } ^ { Q } )$ . This is achieved by a specific RoPE transformation matrix $\mathbf { T } _ { t }$ acting on the full $d _ { h }$ -dimensional vector, as stated in the following theorem.

Theorem C.1 (RoPE Compatibility in Higher-Order TPA). Consider the higher-order (3-order) Tensor Product Attention (TPA) query factorization

$$
\mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathrm { v e c } \bigl ( \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \bigr ) \in \mathbb { R } ^ { h \times d _ { h } } ,
$$

where $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { h }$ , $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { b } }$ , $\mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \in \mathbb { R } ^ { d _ { c } }$ , with $d _ { h } = d _ { b } d _ { c }$ . Define the RoPE-transformed query as $\widetilde { { \mathbf Q } } _ { t } = \mathrm { R o P E } _ { t } \big ( { \mathbf Q } _ { t } \big ) = { \mathbf Q } _ { t } { \mathbf T } _ { t }$ , where

$$
\mathbf T _ { t } = \mathbf I _ { d _ { c } } \otimes ( \mathbf R _ { t } ) ^ { \top } = \left( \begin{array} { c c c c } { ( \mathbf R _ { t } ) ^ { \top } } & { \cdots } & { \mathbf 0 } & { \mathbf 0 } \\ { \mathbf 0 } & { ( \mathbf R _ { t } ) ^ { \top } } & { \cdots } & { \mathbf 0 } \\ { \vdots } & { \vdots } & { \ddots } & { \vdots } \\ { \mathbf 0 } & { \mathbf 0 } & { \cdots } & { ( \mathbf R _ { t } ) ^ { \top } } \end{array} \right) \in \mathbb { R } ^ { d _ { h } \times d _ { h } } ,
$$

$\mathbf { I } _ { d _ { c } }$ is the identity matrix of size $d _ { c } \times d _ { c }$ , and $\mathbf { R } _ { t } \in \mathbb { R } ^ { d _ { b } \times d _ { b } }$ $d _ { b } \in \mathbb { Z } _ { + }$ is even) is the standard RoPE block-diagonal matrix composed of $2 \times 2$ rotation matrices:

$$
\mathbf { R } _ { t } = \left( \begin{array} { c c c c c c } { \cos ( t \theta _ { 1 } ) } & { - \sin ( t \theta _ { 1 } ) } & & & & \\ { \sin ( t \theta _ { 1 } ) } & { \cos ( t \theta _ { 1 } ) } & & & & \\ & & { \cos ( t \theta _ { 2 } ) } & { - \sin ( t \theta _ { 2 } ) } & & \\ & & { \sin ( t \theta _ { 2 } ) } & { \cos ( t \theta _ { 2 } ) } & & \\ & & & { \ddots } & & \\ & & & & { \cos ( t \theta _ { d _ { b } / 2 } ) } & { - \sin ( t \theta _ { d _ { b } / 2 } ) } \\ & & & & { \sin ( t \theta _ { d _ { b } / 2 } ) } & { \cos ( t \theta _ { d _ { b } / 2 } ) } \end{array} \right) ,
$$

for $t \in \{ 1 , \ldots , T \}$ and $j \in \{ 1 , \dots , d _ { b } / 2 \}$ . The transformation $\mathbf { T } _ { t } = \mathbf { I } _ { d _ { c } } \otimes ( \mathbf { R } _ { t } ) ^ { \top }$ operates on the $d _ { h }$ -dimensional vectorized features by post-multiplication. This structure of $\mathbf { T } _ { t }$ ensures that the rotation effectively applied to the $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ component (which is a column vector) corresponds to a pre-multiplication by $\mathbf { R } _ { t }$ , as detailed in the proof (Appendix D.2). This preserves the structure induced by $\mathbf { \dot { c } } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ while rotating $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ .

Under these conditions, the RoPE-transformed query $\mathrm { R o P E } _ { t } ( \mathbf { Q } _ { t } )$ admits a higher-order TPA factorization of the same rank $R _ { Q }$ :

$$
\frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathrm { v e c } \Big ( \widetilde { \mathbf { b } } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \Big ) = \mathrm { R o P E } _ { t } \big ( \mathbf { Q } _ { t } \big ) ,
$$

where $\widetilde { \mathbf { b } } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) = \mathbf { R } _ { t } \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$

Please see Appendix D.2 for the proof. For fourth-order or higher, this result still holds.

To assess its empirical performance, we implemented third-order TPA. Table 4 lists the evaluation results for a small model. These results provide an initial indication of its viability. A comprehensive comparison with second-order TPA variants of similar parameter counts or ranks would be necessary to fully evaluate the trade-offs.

Table 4: The evaluation results of small models with third-order TPA pre-trained using FineWebEdu 100B dataset with lm-evaluation-harness. Abbreviations: HellaSw. $=$ HellaSwag, W.G. $=$ WinoGrande.   
# D Proofs of Theorems

# D.1 Proof of Theorem 3.1

Proof. Because RoPE is a linear orthogonal transform, we can write

$$
\widetilde { \mathbf { Q } } _ { t } = \mathbf { Q } _ { t } \mathbf { T } _ { t } = \frac { 1 } { R _ { Q } } \big ( \mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) ^ { \top } \mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) \big ) \mathbf { T } _ { t } = \frac { 1 } { R _ { Q } } \mathbf { A } _ { Q } ( \mathbf { x } _ { t } ) ^ { \top } \big ( \mathbf { B } _ { Q } ( \mathbf { x } _ { t } ) \mathbf { T } _ { t } \big ) ,
$$

where $\mathbf { T } _ { t }$ is the block-diagonal matrix encoding RoPE. This allows us to define

$$
\widetilde { \bf B } _ { Q } ( { \bf x } _ { t } ) = { \bf B } _ { Q } ( { \bf x } _ { t } ) { \bf T } _ { t } ,
$$

thereby obtaining

$$
\mathrm { R o P E } ( { \bf Q } _ { t } ) = \frac { 1 } { R _ { Q } } { \bf A } _ { Q } ( { \bf x } _ { t } ) ^ { \top } \widetilde { { \bf B } } _ { Q } ( \mathbf { x } _ { t } ) .
$$

Similarly, for the key tensor ${ \bf K } _ { s }$ , we have

$$
\widetilde { \bf K } _ { s } = { \bf K } _ { s } { \bf T } _ { s } = \frac { 1 } { R _ { K } } \big ( { \bf A } _ { K } ( { \bf x } _ { s } ) ^ { \top } { \bf B } _ { K } ( { \bf x } _ { s } ) \big ) { \bf T } _ { s } = \frac { 1 } { R _ { K } } { \bf A } _ { K } ( { \bf x } _ { s } ) ^ { \top } \big ( { \bf B } _ { K } ( { \bf x } _ { s } ) { \bf T } _ { s } \big ) ,
$$

which defines

$$
\widetilde { \bf B } _ { K } ( { \bf x } _ { s } ) = { \bf B } _ { K } ( { \bf x } _ { s } ) { \bf T } _ { s } ,
$$

and thus

$$
\mathrm { R o P E } ( \mathbf { K } _ { s } ) = \frac { 1 } { R _ { K } } \mathbf { A } _ { K } ( \mathbf { x } _ { s } ) ^ { \top } \widetilde { \mathbf { B } } _ { K } ( \mathbf { x } _ { s } ) .
$$

Now, consider the product of the rotated queries and keys:

$$
\begin{array} { l } { { \displaystyle { \widetilde { \bf Q } _ { t } } { \widetilde { \bf K } } _ { s } ^ { \top } = \frac { 1 } { R _ { Q } R _ { K } } \left( { \bf A } _ { Q } ( { \bf x } _ { t } ) ^ { \top } { \widetilde { \bf B } } _ { Q } ( { \bf x } _ { t } ) \right) \left( { \bf A } _ { K } ( { \bf x } _ { s } ) ^ { \top } { \widetilde { \bf B } } _ { K } ( { \bf x } _ { s } ) \right) ^ { \top } } } \\ { { \displaystyle ~ = \frac { 1 } { R _ { Q } R _ { K } } { \bf A } _ { Q } ( { \bf x } _ { t } ) ^ { \top } { \widetilde { \bf B } } _ { Q } ( { \bf x } _ { t } ) { \widetilde { \bf B } } _ { K } ( { \bf x } _ { s } ) ^ { \top } { \bf A } _ { K } ( { \bf x } _ { s } ) } , } \end{array}
$$

Since $\mathbf { T } _ { t }$ and $\mathbf { T } _ { s }$ encode positional rotations, the product $\mathbf { T } _ { t } \mathbf { T } _ { s } ^ { \top }$ corresponds to a relative rotation $\mathbf { T } _ { t - s }$ . Therefore, we can express the above as

$$
\begin{array} { l } { { \displaystyle { { \tilde { \bf Q } } } _ { t } { { \widetilde { \bf K } } } _ { s } ^ { \top } = \frac { 1 } { R _ { Q } R _ { K } } { \bf A } _ { Q } ( { \bf x } _ { t } ) ^ { \top } \left( { \bf B } _ { Q } ( { \bf x } _ { t } ) { \bf T } _ { t } { \bf T } _ { s } ^ { \top } { \bf B } _ { K } ( { \bf x } _ { s } ) ^ { \top } \right) { \bf A } _ { K } ( { \bf x } _ { s } ) } \ ~ } \\ { { \displaystyle ~ = \frac { 1 } { R _ { Q } R _ { K } } { \bf A } _ { Q } ( { \bf x } _ { t } ) ^ { \top } \left( { \bf B } _ { Q } ( { \bf x } _ { t } ) { \bf T } _ { t - s } { \bf B } _ { K } ( { \bf x } _ { s } ) ^ { \top } \right) { \bf A } _ { K } ( { \bf x } _ { s } ) } \ ~ } \\ { { \displaystyle ~ = \frac { 1 } { R _ { Q } R _ { K } } { \bf A } _ { Q } ( { \bf x } _ { t } ) ^ { \top } \left( { \bf B } _ { Q } ( { \bf x } _ { t } ) { \bf T } _ { t - s } \right) \left( { \bf B } _ { K } ( { \bf x } _ { s } ) ^ { \top } { \bf A } _ { K } ( { \bf x } _ { s } ) \right) } \ ~ } \\  { \displaystyle ~ = \left( \frac { 1 } { R _ { Q } } { \bf A } _ { Q } ( { \bf x } _ { t } ) ^ { \top } { \bf B } _ { Q } ( { \bf x } _ { t } ) { \bf T } _ { t - s } \right) \left( \frac { 1 } { R _ { K } } { \bf A } _ { K } ( { \bf x } _ { s } ) ^ { \top } { \bf B } _ { K } ( { \bf x } _ { s } ) \right) ^ { \top } , } \end{array}
$$

This shows that

$$
\mathrm { R o P E } _ { t - s } ( \mathbf { Q } _ { t } ) \mathbf { K } _ { s } ^ { \top } = \widetilde { \mathbf { Q } } _ { t } \widetilde { \mathbf { K } } _ { s } ^ { \top } ,
$$

Focusing on individual heads $i$ , the above matrix equality implies:

$$
\mathrm { R o P E } _ { t - s } ( \mathbf { q } _ { t , i } ) ^ { \top } \mathbf { k } _ { s , i } = \widetilde { \mathbf { q } } _ { t , i } ^ { \top } \widetilde { \mathbf { k } } _ { s , i } ,
$$

where

$$
\begin{array} { r } { \widetilde { \mathbf { q } } _ { t , i } = \mathrm { R o P E } ( \mathbf { q } _ { t , i } ) = \mathbf { T } _ { t } \mathbf { q } _ { t , i } \in \mathbb { R } ^ { d _ { h } } , \quad \widetilde { \mathbf { k } } _ { s , i } = \mathrm { R o P E } ( \mathbf { k } _ { s , i } ) = \mathbf { T } _ { s } \mathbf { k } _ { s , i } \in \mathbb { R } ^ { d _ { h } } . } \end{array}
$$

This equality confirms that the relative positional encoding between queries and keys is preserved under TPA’s factorization and RoPE’s rotation. Thus, TPA maintains compatibility with RoPE. This completes the proof of Theorem 3.1. □

# D.2 Proof of Theorem C.1

Theorem C.1 addresses the compatibility of RoPE with higher-order (specifically, 3rd-order) Tensor Product Attention. The theorem considers the query factorization:

$$
\mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathrm { v e c } \bigl ( \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \bigr ) \in \mathbb { R } ^ { h \times d _ { h } } ,
$$

where $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \ \in \ \mathbb { R } ^ { h }$ (column vector), $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \ \in \ \mathbb { R } ^ { d _ { b } }$ (column vector), $\mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \ \in \ \mathbb { R } ^ { d _ { c } }$ (column vector), and $d _ { h } \ = \ d _ { b } d _ { c }$ . The term $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ is interpreted as the matrix $\mathbf { M } _ { r } ~ =$ $\mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) ( \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) ) ^ { \top } \in \mathbb { R } ^ { d _ { b } \times d _ { c } }$ . The notation a $\otimes { \mathbf { v } }$ for $\mathbf { a } \in \mathbb { R } ^ { h }$ and $\mathbf { v } \in \mathbb { R } ^ { d _ { h } }$ (column vectors) implies the outer product av⊤. Thus, Qt = 1RQ PRQr=1 aQr (xt)(vec(Mr))⊤.

The RoPE-transformed query is defined as $\widetilde { { \mathbf Q } } _ { t } = \mathrm { R o P E } _ { t } \big ( { \mathbf Q } _ { t } \big ) = { \mathbf Q } _ { t } { \mathbf T } _ { t }$ . Crucially, for the theorem’s conclusion to hold as intended (i.e., that the $\mathbf { b } _ { r } ^ { Q }$ component is transformed by pre-multiplication with the standard RoPE matrix $\mathbf { R } _ { t }$ ), the global transformation matrix $\mathbf { T } _ { t } \in \mathbb { R } ^ { d _ { h } \times d _ { h } }$ (that post-multiplies $\mathbf { Q } _ { t } )$ is given by:

$$
\mathbf { T } _ { t } = \mathbf { I } _ { d _ { c } } \otimes ( \mathbf { R } _ { t } ) ^ { \top } ,
$$

where $\mathbf { I } _ { d _ { c } }$ is the $d _ { c } \times d _ { c }$ identity matrix, and $\mathbf { R } _ { t } \in \mathbb { R } ^ { d _ { b } \times d _ { b } }$ is the standard RoPE block-diagonal matrix that pre-multiplies $d _ { b }$ -dimensional column vectors (as defined explicitly in the theorem statement in Section C).

The theorem claims that, under these conditions, $\widetilde { \mathbf { Q } } _ { t }$ admits a higher-order TPA factorization:

$$
\widetilde { \mathbf { Q } } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathrm { v e c } \Big ( \widetilde { \mathbf { b } } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \otimes \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) \Big ) ,
$$

where $\widetilde { \mathbf { b } } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) = \mathbf { R } _ { t } \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$

Proof. Let $\mathbf { a } _ { r } ^ { Q } \equiv \mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ , $\mathbf { b } _ { r } ^ { Q } \equiv \mathbf { b } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ , and $\mathbf { c } _ { r } ^ { Q } \equiv \mathbf { c } _ { r } ^ { Q } ( \mathbf { x } _ { t } )$ for brevity. Let $\mathbf { M } _ { r } = \mathbf { b } _ { r } ^ { Q } ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } \in$ $\mathbb { R } ^ { d _ { b } \times d _ { c } }$ . Let $\mathbf { v } _ { r } = \mathrm { v e c } ( \mathbf { M } _ { r } ) \in \mathbb { R } ^ { d _ { h } }$ be the column vector obtained by stacking the columns of ${ { \bf { M } } _ { r } }$ . The query tensor is $\begin{array} { r } { \mathbf { Q } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } ( \mathbf { v } _ { r } ) ^ { \top } } \end{array}$ .

The RoPE transformation is $\widetilde { \mathbf { Q } } _ { t } = \mathbf { Q } _ { t } \mathbf { T } _ { t }$ . Substituting the factorization and the revised definition of $\mathbf { T } _ { t }$ :

$$
\begin{array} { c } { { { \displaystyle { \widetilde { \bf Q } } _ { t } = \left( \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } { \bf a } _ { r } ^ { Q } ( { \bf v } _ { r } ) ^ { \top } \right) ( { \bf I } _ { d _ { c } } \otimes ( { \bf R } _ { t } ) ^ { \top } ) } } } \\ { { { } } } \\ { { { \displaystyle { \bf \Lambda } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } { \bf a } _ { r } ^ { Q } \left( ( { \bf v } _ { r } ) ^ { \top } ( { \bf I } _ { d _ { c } } \otimes ( { \bf R } _ { t } ) ^ { \top } ) \right) } . } } \end{array}
$$

Let’s analyze the transformed vector part for the $r$ -th component: $( \mathbf { v } _ { r } ) ^ { \top } ( \mathbf { I } _ { d _ { c } } \otimes ( \mathbf { R } _ { t } ) ^ { \top } )$ . This row vector is the transpose of $\bigl ( \bigl ( \mathbf { I } _ { d _ { c } } \otimes \bigl ( \mathbf { R } _ { t } \bigr ) ^ { \intercal } \bigr ) ^ { \intercal } \mathbf { v } _ { r } \bigr )$ . Let’s compute the pre-multiplying matrix:

$$
( ( \mathbf { I } _ { d _ { c } } \otimes ( \mathbf { R } _ { t } ) ^ { \top } ) ^ { \top } = ( \mathbf { I } _ { d _ { c } } ) ^ { \top } \otimes ( ( \mathbf { R } _ { t } ) ^ { \top } ) ^ { \top } = \mathbf { I } _ { d _ { c } } \otimes \mathbf { R } _ { t } .
$$

So, the column vector transformation is $( \mathbf { I } _ { d _ { c } } \otimes \mathbf { R } _ { t } ) \mathbf { v } _ { r }$ . Substitute $\mathbf { v } _ { r } = \mathrm { v e c } ( \mathbf { M } _ { r } ) = \mathrm { v e c } ( \mathbf { b } _ { r } ^ { Q } ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } )$ :

$$
\begin{array} { r } { ( \mathbf { I } _ { d _ { c } } \otimes \mathbf { R } _ { t } ) \operatorname { v e c } ( \mathbf { b } _ { r } ^ { Q } ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } ) . } \end{array}
$$

We use the Kronecker product identity: $( \mathbf { B _ { 0 } } ^ { \top } \otimes \mathbf { A _ { 0 } } ) \operatorname { v e c } ( \mathbf { X _ { 0 } } ) = \operatorname { v e c } ( \mathbf { A _ { 0 } } \mathbf { X _ { 0 } } \mathbf { B _ { 0 } } )$ . To match our expression $\left( \mathbf { I } _ { d _ { c } } \otimes \mathbf { R } _ { t } \right) \mathrm { v e c } ( \mathbf { M } _ { r } )$ , we identify: ${ \bf A _ { 0 } } = { \bf R } _ { t }$ , ${ \bf B _ { 0 } } ^ { \top } = { \bf I } _ { d _ { c } } \implies { \bf B _ { 0 } } = { \bf I } _ { d _ { c } }$ , ${ \bf X _ { 0 } } = { \bf M } _ { r } = { \bf \Phi }$ $ { \mathbf { b } } _ { r } ^ { Q } (  { \mathbf { c } } _ { r } ^ { Q } ) ^ { \top }$ . Applying the identity, we get:

$$
\begin{array} { r } { \mathrm { v e c } \left( \mathbf { R } _ { t } ( { \mathbf { b } _ { r } ^ { Q } ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } } ) \mathbf { I } _ { d _ { c } } \right) = \mathrm { v e c } \left( ( \mathbf { R } _ { t } \mathbf { b } _ { r } ^ { Q } ) ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } \right) . } \end{array}
$$

Let $\widetilde { \mathbf { b } } _ { r } ^ { Q } = \mathbf { R } _ { t } \mathbf { b } _ { r } ^ { Q }$ . This is precisely the transformation for the $\mathbf { b } _ { r } ^ { Q }$ component as claimed in the theorem. So the transformed column vector is $\mathrm { v e c } ( \widetilde { \mathbf { b } } _ { r } ^ { Q } ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } )$ . The corresponding row vector in the sum for $\widetilde { \mathbf { Q } } _ { t }$ is therefore $\big ( \mathrm { v e c } ( \widetilde { \mathbf { b } } _ { r } ^ { Q } ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } ) \big ) ^ { \top }$ .

Substituting this back into the expression for $\widetilde { \mathbf { Q } } _ { t }$ :

$$
\widetilde { \mathbf { Q } } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } \big ( \mathrm { v e c } \big ( \widetilde { \mathbf { b } } _ { r } ^ { Q } ( \mathbf { c } _ { r } ^ { Q } ) ^ { \top } \big ) \big ) ^ { \top } .
$$

This is equivalent to the theorem’s claimed factorization, using the definition a $\otimes$ col_vec $=$ $\mathbf { a } ( \mathbf { c o l \_ v e c } ) ^ { \top }$ :

$$
\widetilde { \mathbf { Q } } _ { t } = \frac { 1 } { R _ { Q } } \sum _ { r = 1 } ^ { R _ { Q } } \mathbf { a } _ { r } ^ { Q } \otimes \mathrm { v e c } \big ( \widetilde { \mathbf { b } } _ { r } ^ { Q } \otimes \mathbf { c } _ { r } ^ { Q } \big ) ,
$$

where $\widetilde { \mathbf { b } } _ { r } ^ { Q } = \mathbf { R } _ { t } \mathbf { b } _ { r } ^ { Q }$ . This completes the proof, showing that RoPE can be consistently applied to higher-order TPA representations if the global RoPE transformation matrix $\mathbf { T } _ { t }$ (that post-multiplies $\mathbf { Q } _ { t } )$ is appropriately defined as $\mathbf { I } _ { d _ { c } } \otimes ( \mathbf { \check { R } } _ { t } ) ^ { \top }$ , ensuring that the standard RoPE matrix $\mathbf { R } _ { t }$ effectively pre-multiplies the $\dot { \mathbf { b } } _ { r } ^ { Q }$ component. □

# E More Related Work

Transformers and Attention. As a sequence-to-sequence architecture, Transformer [60] introduced Multi-Head Attention (MHA), enabling more effective capture of long-range dependencies. Subsequent work has explored a variety of attention mechanisms aimed at improving scalability and efficiency, including sparse patterns [10, 49, 16, 30, 27, 31], kernel-based projections [11], and linearized transformers [59, 25, 44, 69, 54, 67]. To decrease memory usage and circumvent the limitation of memory bandwidth in training, [46] proposed Multi-Query Attention (MQA) where multiple query heads share the same key head and value head. To tackle the issue of quality degradation and instability in training, Grouped-Query Attention (GQA) [2] divides queries into several groups, and each group of queries shares a single key head and value head. Recently, DeepSeek-V2 [32] applied multihead latent attention (MLA) to achieve better performance than MHA while reducing KV cache in inference time by sharing the same low-rank representation of key and value. Concurrently, [21] proposed Multi-matrix Factorization Attention (MFA), which can be simply seen as MQA with lowrank factorized Q. Compared to the approaches above, TPA applied contextual tensor decompositions to represent queries, keys, and values activations compactly, achieving better reduction on the size of KV cache with improved performance.

KV Cache Optimization. During the auto-regressive inference of Transformers, key and value (KV) tensors from previous tokens are cached to avoid recomputation, a technique first proposed by [40]. This Key-Value (KV) cache, while crucial for efficiency, consumes significant memory and can introduce latency bottlenecks due to memory bandwidth limitations [1]. Consequently, various studies have explored methods to mitigate these issues. These include KV cache eviction strategies that discard less significant tokens [70, 62, 8, 1], dynamic sparse attention mechanisms focusing on selected keys and values [42, 55, 50], offloading the KV cache to CPU memory [17, 26, 53], and quantizing the KV cache [61, 34, 19]. In contrast to these approaches, TPA focuses on reducing the intrinsic size of the KV cache by employing tensor-decomposed key and value representations.

Low-Rank Factorizations. Low-rank approximations are widely used to compress model parameters and reduce computational complexity. Notable examples include LoRA [20], which factorizes weight updates during fine-tuning, and its derivatives tailored for various training scenarios such as efficient pretraining (ReLoRA [28], MoRA [22]), long-context training (LongLoRA [9], SinkLoRA [66]), and continual training (InfLoRA [29], GS-LoRA [71], I-LoRA [41]). These methods generally produce static low-rank expansions that are independent of the input context. Theoretical justifications for the expressiveness of low-rank approximations have been provided by [38, 65]. Initialization strategies for these factorization matrices have also been explored: OLoRA [7] utilizes QR-decomposition of pretrained weights for improved language model performance, while LoLDU [48] employs LDU-decomposition to accelerate LoRA training. Furthermore, AdaLoRA [68] uses Singular Value Decomposition (SVD) on pretrained weights and introduces parameter importance scores to dynamically adjust ranks. TPA, in contrast, constructs Q, K, and V tensors using contextually-aware factorizations, allowing for dynamic adaptation based on the input.

# F More on Attention Mechanisms

# F.1 Multi-Query Attention (MQA)

Multi-Query Attention (MQA) [46] significantly reduces memory usage, particularly for the KV cache, by sharing a single key and value projection across all attention heads, while each head maintains a unique query projection. Given a sequence of input embeddings $\dot { \mathbf { X } } \in \mathbb { R } ^ { T \times d _ { \mathrm { m o d e l } } }$ , the query, shared key, and shared value tensors are computed as:

$$
\mathbf { Q } _ { i } = \mathbf { X } W _ { i } ^ { Q } , \quad \mathbf { K } _ { \mathrm { s h a r e d } } = \mathbf { X } W _ { \mathrm { s h a r e d } } ^ { K } , \quad \mathbf { V } _ { \mathrm { s h a r e d } } = \mathbf { X } W _ { \mathrm { s h a r e d } } ^ { V } .
$$

Thus, each head $i$ uses a distinct query projection $\mathbf { Q } _ { i } \in \mathbb { R } ^ { T \times d _ { h } }$ but shares the common key ${ \bf K } _ { \mathrm { s h a r e d } } \in$ $\mathbb { R } ^ { T \times d _ { h } }$ and value $\mathbf { V } _ { \mathrm { s h a r e d } } \in \mathbb { R } ^ { T \times \mathbf { \dot { d } } _ { h } }$ tensors. The weight matrices are:

$$
\pmb { W } _ { i } ^ { Q } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { h } } , \quad \pmb { W } _ { \mathrm { s h a r e d } } ^ { K } , \pmb { W } _ { \mathrm { s h a r e d } } ^ { V } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { h } } .
$$

The resulting MQA operation is:

$$
\operatorname { M Q A } ( \mathbf { X } ) = \operatorname { C o n c a t } \left( \mathbf { h e a d } _ { 1 } , \dots , \mathbf { h e a d } _ { h } \right) W ^ { O } ,
$$

where

$$
\mathbf { h e a d } _ { i } = \mathrm { A t t e n t i o n } \big ( \mathbf { Q } _ { i } , \mathbf { K } _ { \mathrm { s h a r e d } } , \mathbf { V } _ { \mathrm { s h a r e d } } \big ) .
$$

By sharing key and value projections, MQA substantially reduces memory demands, especially for the KV cache during autoregressive inference. However, this comes at the cost of reduced model expressivity, as all heads must utilize the same key and value representations.

# F.2 Grouped Query Attention (GQA)

Grouped Query Attention (GQA) [2] generalizes Multi-Head Attention (MHA) and MQA by dividing the total $h$ attention heads into $G$ groups. Within each group, heads share a common key and value projection, while each head maintains its own unique query projection. Formally, let $g ( i )$ denote the group index for head $i \in \{ 1 , \ldots , h \}$ , where $g ( i ) \bar { \in } \{ 1 , . . . , \bar { G } \}$ . The projections are:

$$
\mathbf { K } _ { g ( i ) } = \mathbf { X } W _ { g ( i ) } ^ { K } , \quad \mathbf { V } _ { g ( i ) } = \mathbf { X } W _ { g ( i ) } ^ { V } , \quad \mathbf { Q } _ { i } = \mathbf { X } W _ { i } ^ { Q } ,
$$

and

$$
\begin{array} { r } { \mathtt { h e a d } _ { i } = \mathrm { A t t e n t i o n } \Big ( \mathbf { Q } _ { i } , \mathbf { K } _ { g ( i ) } , \mathbf { V } _ { g ( i ) } \Big ) . } \end{array}
$$

$W _ { g } ^ { K }$ and s the $W _ { g } ^ { V }$ are the shared weight y weight matrix for head atrices for group . The complete ou $g$ , each in put is aga $\mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { h } }$ , and tenati $W _ { i } ^ { Q } \in$ $\mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { h } }$ $i$ heads:

$$
\operatorname { G Q A } ( \mathbf { X } ) = \operatorname { C o n c a t } \left( \operatorname { h e a d } _ { 1 } , \ldots , \operatorname { h e a d } _ { h } \right) W ^ { O } .
$$

By varying $G$ from 1 (equivalent to MQA) to $h$ (equivalent to MHA), GQA offers a trade-off between memory efficiency and model capacity.

# F.3 Multi-head Latent Attention (MLA)

Multi-head Latent Attention (MLA), as used in DeepSeek-V2 [32] and DeepSeek-V3 [33], introduces low-rank compression for keys and values to reduce KV caching costs during inference.

$$
\begin{array} { c } { { \mathbf { C } ^ { K V } = \mathbf { X } W ^ { D K V } , } } \\ { { \ } } \\ { { \mathrm { C o n c a t } \bigl ( \mathbf { K } _ { 1 } ^ { C } , \mathbf { K } _ { 2 } ^ { C } , \ldots , \mathbf { K } _ { h } ^ { C } \bigr ) = \mathbf { K } ^ { C } = \mathbf { C } ^ { K V } W ^ { U K } , } } \\ { { \mathbf { K } ^ { R } = \mathrm { R o P E } \bigl ( \mathbf { X } W ^ { K R } \bigr ) , } } \\ { { \mathbf { K } _ { i } = \mathrm { C o n c a t } \bigl ( \mathbf { K } _ { i } ^ { C } , \mathbf { K } ^ { R } \bigr ) , } } \\ { { \ } } \\ { { \mathrm { C o n c a t } \bigl ( \mathbf { V } _ { 1 } ^ { C } , \mathbf { V } _ { 2 } ^ { C } , \ldots , \mathbf { V } _ { h } ^ { C } \bigr ) = \mathbf { V } ^ { C } = \mathbf { C } ^ { K V } W ^ { U V } , } } \end{array}
$$

Here, $W ^ { D K V } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { c } }$ projects to a compressed dimension $d _ { c }$ , $W ^ { U K } \in \mathbb { R } ^ { d _ { c } \times ( d _ { h } h ) }$ up-projects the compressed keys, $W ^ { K R } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { h } ^ { R } }$ projects to a residual key component for RoPE, and $W ^ { U V } \in \mathbb { R } ^ { d _ { c } \times ( d _ { h } h ) }$ up-projects the compressed values. $\mathbf { C } ^ { K V } \in \mathbb { R } ^ { T \times d _ { c } }$ is the shared compressed KV latent (where $d _ { c } \ll d _ { h } h \rangle$ . The RoPE transformation is applied to a separate key embedding $\mathbf { K } ^ { R } \in \mathbb { R } ^ { T \times d _ { h } ^ { R } }$ . Thus, only $\mathbf { C } ^ { K V }$ and $\mathbf { K } ^ { R }$ are cached, reducing KV memory usage while largely preserving performance compared to standard MHA [60].

MLA also compresses the queries, lowering their training-time memory footprint:

$$
\begin{array} { c } { { { \bf C } ^ { Q } = { \bf X } W ^ { D Q } , } } \\ { { \mathrm { C o n c a t } \bigl ( { \bf Q } _ { 1 } ^ { C } , { \bf Q } _ { 2 } ^ { C } , \ldots , { \bf Q } _ { h } ^ { C } \bigr ) = { \bf Q } ^ { C } = { \bf C } ^ { Q } W ^ { U Q } , } } \\ { { \mathrm { C o n c a t } \bigl ( { \bf Q } _ { 1 } ^ { R } , { \bf Q } _ { 2 } ^ { R } , \ldots , { \bf Q } _ { h } ^ { R } \bigr ) = { \bf Q } ^ { R } = \mathrm { R o P E } \bigl ( { \bf C } ^ { Q } W ^ { Q R } \bigr ) , } } \\ { { { \bf Q } = \mathrm { C o n c a t } \bigl ( { \bf Q } ^ { C } , { \bf Q } ^ { R } \bigr ) . } } \end{array}
$$

The weight matrices are $W ^ { D Q } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } \times d _ { c } ^ { \prime } }$ , $W ^ { U Q } \in \mathbb { R } ^ { d _ { c } ^ { \prime } \times ( d _ { h } h ) }$ , and $W ^ { Q R } \in \mathbb { R } ^ { d _ { c } ^ { \prime } \times ( d _ { h } ^ { R } h ) }$ . Here, $\mathbf { C } ^ { Q } \in \mathbb { R } ^ { \mathbf { \bar { \cal T } } \times d _ { c } ^ { \prime } }$ (where $d _ { c } ^ { \prime } \ll d _ { h } h )$ is the compressed query latent. The final query $\mathbf { Q } _ { i }$ for each head, formed by concatenating $\mathbf { Q } _ { i } ^ { C }$ and $\mathbf { Q } _ { i } ^ { R }$ , has a dimension of $d _ { h } + d _ { h } ^ { R }$ .

Given compressed queries, keys, and values, the final attention output for the $t { \cdot }$ -th token is:

$$
\begin{array} { r l } & { \mathbf { O } _ { i } = \mathrm { S o f t m a x } \left( \frac { \mathbf { Q } _ { i } \mathbf { K } _ { i } ^ { \top } } { \sqrt { d _ { h } + d _ { h } ^ { R } } } \right) \mathbf { V } _ { i } ^ { C } , } \\ & { \mathbf { U } = \mathrm { C o n c a t } \left( \mathbf { O } _ { 1 } , \mathbf { O } _ { 2 } , \ldots , \mathbf { O } _ { h } \right) \mathbf { W } ^ { O } , } \end{array}
$$

where $\mathbf { V } _ { i }$ is typically $\mathbf { V } _ { i } ^ { C }$ as no residual value component is explicitly defined, and $W ^ { O } \in$ $\mathbb { R } ^ { ( d _ { h } h ) \times d _ { \mathrm { m o d e l } } }$ is the output projection.

During inference, $\mathbf { C } ^ { K V }$ and $\mathbf { K } ^ { R }$ are cached to accelerate decoding. In detail, if RoPE were ignored for the compressed components, the inner product $\mathbf { q } _ { t , i } ^ { \top } \mathbf { k } _ { s , i }$ (where $\mathbf { q } _ { t , i } , \mathbf { k } _ { s , i } \in \mathbb { R } ^ { d _ { h } } ,$ ) of the $i$ -th head between $t$ -th token query and $s$ -th token key could be calculated using the current hidden state $\mathbf { x } _ { t } \in \mathbb { R } ^ { d _ { \mathrm { m o d e l } } }$ and the cached latent state $\mathbf { c } _ { s } ^ { K V } \doteq \mathbb { R } ^ { d _ { c } }$ for the $s$ -th token:

$$
\begin{array} { r l } & { \mathbf { q } _ { t , i } ^ { \top } \mathbf { k } _ { s , i } = [ ( W _ { i } ^ { U Q } ) ^ { \top } ( W _ { i } ^ { D Q } ) ^ { \top } \mathbf { x } _ { t } ] ^ { \top } [ ( W _ { i } ^ { U K } ) ^ { \top } \mathbf { c } _ { s } ^ { K V } ] } \\ & { \quad \quad \quad = \mathbf { x } _ { t } ^ { \top } [ W _ { i } ^ { D Q } W _ { i } ^ { U Q } ( W _ { i } ^ { U K } ) ^ { \top } ] \mathbf { c } _ { s } ^ { K V } , } \end{array}
$$

where $W _ { i } ^ { ( \cdot ) }$ denotes the $i$ -th head’s portion of the respective weight matrix. The term $[ W _ { i } ^ { D Q } W _ { i } ^ { U Q } ( W _ { i } ^ { U K } ) ^ { \top } ]$ could be pre-computed for faster decoding. However, as noted by [51], this pre-computation strategy is not directly compatible with RoPE if RoPE were applied to these compressed representations. RoPE applies a rotation matrix $\mathbf { T } _ { t } \in \mathbb { R } ^ { d _ { h } \times d _ { h } }$ based on position $t$ (see Section F.5), satisfying $\mathbf { T } _ { t } \mathbf { T } _ { s } ^ { \top } = \mathbf { T } _ { t - s }$ (Equation F.4). If RoPE were applied to the up-projected $\dot { Q } ^ { C }$ and $K ^ { C }$ :

$$
\begin{array} { r l } & { \mathbf { q } _ { t , i } ^ { \top } \mathbf { k } _ { s , i } = [ { \mathbf { T } _ { t } } ^ { \top } ( { \pmb { W } } _ { i } ^ { U Q } ) ^ { \top } ( { \pmb { W } } _ { i } ^ { D Q } ) ^ { \top } { \mathbf { x } } _ { t } ] ^ { \top } [ { \mathbf { T } _ { s } } ^ { \top } ( { \pmb { W } } _ { i } ^ { U K } ) ^ { \top } \mathbf { c } _ { s } ^ { K V } ] } \\ & { \qquad = \mathbf { x } _ { t } ^ { \top } [ { \pmb { W } } _ { i } ^ { D Q } { \pmb { W } } _ { i } ^ { U Q } { \mathbf { T } _ { t - s } } ( { \pmb { W } } _ { i } ^ { U K } ) ^ { \top } ] \mathbf { c } _ { s } ^ { K V } . } \end{array}
$$

Unlike Equation (F.2), acceleration by pre-computing the term $[ { W _ { i } ^ { D Q } } { W _ { i } ^ { U Q } } { \bf { T } } _ { t - s } ( { W _ { i } ^ { U K } } ) ^ { \top } ]$ is not possible because it depends on the relative position $( t - s )$ and thus varies for different $( t , s )$ pairs. To maintain RoPE compatibility while benefiting from compression, MLA introduces an additional, smaller key component $\mathbf { K } ^ { \tilde { R } }$ (and similarly $\breve { \mathbf { Q } } ^ { R }$ ) to which RoPE is applied, while the main compressed components $\mathbf { K } ^ { C }$ and $\Dot { \mathbf { V } } ^ { C }$ (derived from $\mathbf { \vec { C } } ^ { K V }$ ) remain RoPE-free. As we will demonstrate in Section 3.2 of the main paper, TPA offers a different approach to integrate RoPE efficiently with factorized attention through its tensor product formulation.

# F.4 Multi-matrix Factorization Attention (MFA)

[21] proposed Multi-matrix Factorization Attention (MFA), which can be conceptualized as a variation of MQA where the shared key and value projections have a dimension $d _ { c }$ , and the query projection for each head is low-rank factorized:

$$
\mathbf { Q } _ { i } = \mathbf { X } W ^ { D Q } W _ { i } ^ { U Q } , \quad \mathbf { K } _ { \mathrm { s h a r e d } } = \mathbf { X } W _ { \mathrm { s h a r e d } } ^ { K } , \quad \mathbf { V } _ { \mathrm { s h a r e d } } = \mathbf { X } W _ { \mathrm { s h a r e d } } ^ { V } ,
$$

where

$$
\begin{array} { r } { W ^ { D Q } \in \mathbb { R } ^ { d _ { \operatorname* { m o d } } \times d _ { c } } , \quad W _ { i } ^ { U Q } \in \mathbb { R } ^ { d _ { c } \times d _ { c } } , \quad W _ { \mathrm { s h a r e d } } ^ { K } , W _ { \mathrm { s h a r e d } } ^ { V } \in \mathbb { R } ^ { d _ { \operatorname* { m o d } \times } \times d _ { c } } . } \end{array}
$$

# F.5 Rotary Position Embedding $\left( \mathbf { R o P E } \right)$ )

Many recent LLMs use rotary position embedding (RoPE; 52) to encode positional information in the query/key vectors. Specifically, for a vector at position $t$ , RoPE applies a rotation matrix $\mathbf { T } _ { t } \in \mathbb { R } ^ { d \times d }$ (where $d$ is the dimension of the query/key vectors, typically $d _ { h }$ per head). $\mathbf { T } _ { t }$ is a block-diagonal matrix composed of $d / 2$ rotation blocks of the form $\left( \begin{array} { c c } { \cos ( t \theta _ { j } ) } & { - \sin ( t \theta _ { j } ) } \\ { \sin ( t \theta _ { j } ) } & { \cos ( t \theta _ { j } ) } \end{array} \right)$ for $j \in \{ 1 , \dots , d / 2 \}$ . The frequencies $\{ \theta _ { j } \}$ are typically defined as $\theta _ { j } = \mathrm { b a s e } ^ { - 2 j / d }$ , with a common base like 10000. If $\mathbf { q } _ { t } \in \mathbb { R } ^ { d }$ is a query (or key) row vector for a specific head at position $t$ , RoPE is applied as:

$$
\mathrm { R o P E } ( { \bf q } _ { t } ) \triangleq { \bf q } _ { t } { \bf T } _ { t } .
$$

A key property of RoPE is that the inner product between RoPE-transformed vectors depends only on their relative position. For a query $\mathbf { q } _ { t }$ and key ${ \bf k } _ { s }$ : $( \mathbf { q } _ { t } \mathbf { T } _ { t } ) ( \mathbf { k } _ { s } \mathbf { T } _ { s } ) ^ { \top } = \mathbf { q } _ { t } \mathbf { T } _ { t } \mathbf { T } _ { s } ^ { \top } \mathbf { k } _ { s } ^ { \top } = \mathbf { \dot { q } } _ { t } \mathbf { T } _ { t - s } \mathbf { k } _ { s } ^ { \top }$ . This relies on the property:

$$
\mathbf { T } _ { t } \mathbf { T } _ { s } ^ { \top } = \mathbf { T } _ { t - s } ,
$$

which embeds relative positional information $( t - s )$ into the attention scores.

# G More on TPA

Parameter Initialization for TPA Factors. We initialize the weight matrices for TPA factors, such as $W _ { r } ^ { a ^ { Q } }$ , $W _ { r } ^ { a ^ { K } }$ , $W _ { r } ^ { a ^ { V } }$ , $W _ { r } ^ { b ^ { Q } }$ , $\boldsymbol { W } _ { r } ^ { b ^ { K } }$ , and $W _ { r } ^ { b ^ { V } }$ (or their combined forms $W ^ { a ^ { Q } }$ , $W ^ { b ^ { Q } }$ , etc.), using Xavier initialization [15]. Specifically, each entry of a weight matrix is drawn from a uniform distribution $\mathcal { U } ( - b o u n d , b o u n d )$ , where $b o u n d = \sqrt { 6 / ( n _ { \mathrm { i n } } + n _ { \mathrm { o u t } } ) }$ . Here, $n _ { \mathrm { i n } }$ and $n _ { \mathrm { o u t } }$ are the input and output dimensions of the respective weight matrix. This initialization strategy is chosen to help maintain the variance of activations and gradients as they propagate through the network layers, contributing to stable training.

TPA with Non-contextual B. In Section 4.1, we have introduced TPA with non-contextual A, where head-dimension factors $\mathbf { a } _ { r } ^ { Q } , \mathbf { a } _ { r } ^ { K } , \mathbf { a } _ { r } ^ { V } \in \mathbb { R } ^ { h }$ are fixed. Conversely, one may fix the token-dimension factors $\mathbf { b } _ { r } ^ { Q } , \mathbf { b } _ { r } ^ { K } , \mathbf { b } _ { r } ^ { V } \in \mathbb { R } ^ { d _ { h } }$ as learned parameters, while allowing $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) , \mathbf { a } _ { r } ^ { K } ( \mathbf { x } _ { t } ) , \mathbf { a } _ { r } ^ { V } ( \mathbf { x } _ { t } )$ to adapt to the input token $\mathbf { x } _ { t }$ . The key tensor for token $t$ , $\mathbf { K } _ { t } \in \mathbb { R } ^ { h \times d _ { h } }$ , would then be constructed as:

$$
\mathbf { K } _ { t } = \frac { 1 } { R _ { K } } \sum _ { r = 1 } ^ { R _ { K } } \mathbf { a } _ { r } ^ { K } ( \mathbf { x } _ { t } ) \otimes \mathbf { b } _ { r } ^ { K } .
$$

A similar formulation applies to values. This configuration might be effective if the fundamental token-level features (captured by ${ \bf b } _ { r }$ ) are relatively stable, while their combination across heads (captured by ${ \bf a } _ { r } ( { \bf x } _ { t } ) )$ ) needs to adapt to the context. Performance comparisons for TPA with noncontextual A factors versus non-contextual B factors on small and medium-sized models are presented in Tables 5, 6, 7, and 8.

Table 5: Evaluation results of small models with TPA using non-contextual A or B factors, pre-trained on FineWeb-Edu 100B dataset (0-shot with lm-evaluation-harness). Abbreviations: HellaSw. $=$ HellaSwag, W.G. $=$ WinoGrande.   
Table 6: Evaluation results of small models with TPA using non-contextual A or B factors, pre-trained on FineWeb-Edu 100B dataset (2-shot with lm-evaluation-harness). Abbreviations: HellaSw. $=$ HellaSwag, W.G. $=$ WinoGrande.

Table 7: Evaluation results of medium models with TPA using non-contextual A or B factors, pretrained on FineWeb-Edu 100B dataset (0-shot with lm-evaluation-harness). Abbreviations: HellaSw. $=$ HellaSwag, W.G. $=$ WinoGrande.

TPA KV Only. A simpler variant involves using a standard linear projection for queries,

$$
\mathbf { Q } _ { t } = \mathbf { W } ^ { Q } \mathbf { x } _ { t } \in \mathbb { R } ^ { h \times d _ { h } } ,
$$

and factorize only the key and value tensors $( \mathbf { K } _ { t } , \mathbf { V } _ { t } )$ . This approach, termed TPA-KVonly, maintains the standard query projection mechanism but still achieves significant KV cache reduction through factorized key and value representations.

Table 8: Evaluation results of medium models with TPA using non-contextual A or B factors, pretrained on FineWeb-Edu 100B dataset (2-shot with lm-evaluation-harness). Abbreviations: HellaSw. $=$ HellaSwag, W.G. $=$ WinoGrande.   
TPA KV with Shared B. Further parameter reduction can be achieved by sharing the tokendimension factors ${ \bf b } _ { r }$ between keys and values:

$$
\mathbf { b } _ { r } ^ { K } ( \mathbf { x } _ { t } ) = \mathbf { b } _ { r } ^ { V } ( \mathbf { x } _ { t } ) \quad ( \mathrm { i f ~ c o n t e x t u a l } ) , \quad \mathrm { o r } \quad \mathbf { b } _ { r } ^ { K } = \mathbf { b } _ { r } ^ { V } \quad ( \mathrm { i f ~ n o n - c o n t e x t u a l } ) .
$$

This sharing reduces both parameter count and the KV cache footprint. Although it constrains $\mathbf { K } _ { t }$ and $\mathbf { V } _ { t }$ to be constructed from the same token-level basis vectors, this variant can still offer strong performance with additional memory savings.

Nonlinear Head Factors. Instead of using purely linear transformations to derive the contextual head-dimension factors $\mathbf { a } _ { r } ^ { Q } ( \mathbf { x } _ { t } ) , \mathbf { a } _ { r } ^ { K } ( \mathbf { x } _ { t } ) , \mathbf { a } _ { r } ^ { V } ( \mathbf { \bar { x } } _ { t } )$ , one can introduce element-wise nonlinearities (e.g., sigmoid $\sigma ( \cdot )$ or softmax). Applying softmax, for instance, to the coefficients that generate ${ \bf a } _ { r } ( { \bf x } _ { t } )$ could be interpreted as a form of Mixture-of-Heads, where the network learns to dynamically weight different head configurations based on the input context.

Discussion. These variants highlight the flexibility of the TPA framework, allowing for different trade-offs between memory efficiency, computational cost, and model expressiveness. By carefully choosing which factor components (head-dimension or token-dimension) are contextual versus noncontextual, and by adjusting the ranks $( R _ { Q } , R _ { K } , R _ { V } )$ , TPA can not only unify existing mechanisms like MHA, MQA, and GQA but also significantly reduce KV cache size—potentially by an order of magnitude—during autoregressive inference.
