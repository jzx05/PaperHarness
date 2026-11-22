# 3 Proposed Method

## Figure caption (what the figure must convey)

Figure 2: Illustration of our AsymKV mechanism. Left: Conventional approaches that uniformly merge both keys and values lead to information loss. Middle: We merge adjacent homogeneous keys for minimal loss. Right: We preserve their heterogeneous values through cardinality-aware normalization.

## Method section

# 3 Proposed Method

Building on the key-value asymmetry, we propose AsymKV. Our main idea is to shift the information loss from heterogeneous values to homogeneous keys during merging, thereby minimizing the loss. We show the key intuition and framework of AsymKV in Figure 2. (Left) Previous approaches that apply identical merging strategies to both keys and values suffer from significant information loss, especially considering the heterogeneous nature of values. In contrast, we leverage the asymmetry between keys and values in the attention mechanism. Our method compresses keys with minimal information loss $( \ S 3 . 1 )$ due to their local homogeneity nature, while preserving the distinct characteristics of heterogeneous values through cardinality-aware normalization $( \ S \ 3 . 2 )$ .

Figure 2: Illustration of our AsymKV mechanism. Left: Conventional approaches that uniformly merge both keys and values lead to information loss. Middle: We merge adjacent homogeneous keys for minimal loss. Right: We preserve their heterogeneous values through cardinality-aware normalization.

# 3.1 Homogeneous Key Merging

Our primary goal of adjacent token compression is to convert the original $n$ tokens in the KV cache into $n - 1$ by merging a pair of adjacent positions $m , m + 1$ .

First, consider the key merging. Based on our observation of adjacent key homogeneity, we can merge adjacent keys without significantly affecting model performance. Given key vectors $\mathbf K =$ $[ \mathbf { k } _ { 1 } , \mathbf { k } _ { 2 } , \ldots , \mathbf { k } _ { n } ]$ from the KV cache and a pair of adjacent positions $m , m + 1$ to be merged, let $\mathcal { L } ( \mathbf { K } )$ denote the language modeling loss. After compressing $\mathbf { k } _ { m } , \mathbf { k } _ { m + 1 }$ into one embedding $\mathbf { k }$ , we denote the new loss as:

$$
\mathcal { L } ( [ \mathbf { K } _ { < m } , \mathbf { k } , \mathbf { K } _ { > m + 1 } ] )
$$

where $\mathbf { K } _ { < i }$ denotes the sequence $[ \mathbf { k } _ { 1 } , \hdots , \mathbf { k } _ { i - 1 } ]$ , and $\mathbf { K } _ { > i }$ denotes $[ \mathbf { k } _ { i + 1 } , \ldots , \mathbf { k } _ { n } ]$ . Our objective of optimal key compression is to find $\mathbf { k }$ that minimizes the information loss.

Due to the dimensional mismatch between the original $\mathbf { K }$ and $\left[ \mathbf { K } _ { < m } , \mathbf { k } , \mathbf { K } _ { > m + 1 } \right]$ in Eq. (1) $( n \times d \to$ $( n - 1 ) \times d )$ , our cache merging takes two steps: 1. Find a pair of identical embeddings $( \mathbf { k } ^ { * } , \mathbf { k } ^ { * } )$ to replace $\left( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } \right)$ while preserving dimensionality, which is mathematically tractable. 2. Leverage attention properties to merge the two tokens.

We first find optimal embeddings $\mathbf { k }$ that minimize $\mathcal { L } ( [ \mathbf { K } _ { < m } , \mathbf { k } , \mathbf { k } , \mathbf { K } _ { > m + 1 } ] )$ while keeping the dimensionality. For simplification, we denote it as $\mathcal { L } ( \mathbf { k } , \mathbf { k } )$ , and the optimal $\mathbf { k }$ as $\mathbf { k } ^ { * }$ : $\mathbf { k } ^ { * } =$ arg $\mathrm { ; m i n _ { \mathbf { k } } } \mathcal { L } ( \mathbf { k } , \mathbf { k } )$ .

We approach this optimization problem using a Newton-like method. By applying a second-order Taylor expansion of $\mathcal { L } ( \mathbf { x } , \mathbf { y } )$ around $\left( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } \right)$ :

$$
\begin{array} { r } { \mathcal { L } ( \mathbf { x } , \mathbf { y } ) \approx \mathcal { L } ( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } ) + \nabla \mathcal { L } ( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } ) ^ { \top } \left[ \mathbf { y } - \mathbf { k } _ { m } \right] + \frac { 1 } { 2 } \left[ \mathbf { y } - \mathbf { k } _ { m + 1 } \right] ^ { \top } \mathbf { H } \left[ \mathbf { x } - \mathbf { k } _ { m } \right] } \end{array}
$$

where $\mathbf { H }$ is the Hessian matrix at $\left( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } \right)$ . We denote the Hessian matrix $\mathbf { H }$ as:

$$
\mathbf { H } = \left[ \mathbf { H } ^ { 1 1 } \quad \mathbf { H } ^ { 1 2 } \right]
$$

Each submatrix $\mathbf { H } ^ { a b }$ is a $d \times d$ matrix. To minimize $\displaystyle \mathcal { L } ( \mathbf { k } , \mathbf { k } )$ , we set $\mathbf { x } = \mathbf { k } , \mathbf { y } = \mathbf { k }$ and substitute into our quadratic approximation:

$$
: ( \mathbf { k } , \mathbf { k } ) \approx \mathcal { L } ( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } ) + \nabla \mathcal { L } ( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } ) ^ { \top } \left( \begin{array} { l } { \mathbf { k } - \mathbf { k } _ { m } } \\ { \mathbf { k } - \mathbf { k } _ { m + 1 } } \end{array} \right) + \frac { 1 } { 2 } \left( \begin{array} { l } { \mathbf { k } - \mathbf { k } _ { m } } \\ { \mathbf { k } - \mathbf { k } _ { m + 1 } } \end{array} \right) ^ { \top } \mathbf { H } \left( \mathbf { k } - \mathbf { k } _ { m + 1 } \right)
$$

Following the Newton method, we find the critical point by setting the gradient of this quadratic approximation to zero. This yields the optimal solution (details in Appendix C):

$$
\mathbf { k } ^ { * } = ( \mathbf { H } ^ { 1 1 } + 2 \mathbf { H } ^ { 1 2 } + \mathbf { H } ^ { 2 2 } ) ^ { - 1 } [ \mathbf { H } ^ { 1 1 } \mathbf { k } _ { m } + \mathbf { H } ^ { 1 2 } ( \mathbf { k } _ { m } + \mathbf { k } _ { m + 1 } ) + \mathbf { H } ^ { 2 2 } \mathbf { k } _ { m + 1 } - ( \mathbf { g } _ { m } + \mathbf { g } _ { m + 1 } ) ]
$$

where ${ \bf g } _ { m } = \nabla _ { { \bf k } _ { m } } \mathcal { L }$ and $\mathbf { g } _ { m + 1 } = \nabla _ { \mathbf { k } _ { m + 1 } } { \mathcal { L } }$

To efficiently compute the Hessian matrix $\mathbf { H }$ , we use the Fisher information matrix as an approximation, which is a common technique in second-order optimization methods. Following the approach in neural network pruning [12], we assume that the interactions between parameters are negligible and approximate the Fisher information matrix as a diagonal matrix. The diagonal elements can be efficiently computed using their gradients:

$$
\mathbf { H } _ { i i } = F _ { i i } = \nabla \mathcal { L } ( \mathbf { k } _ { m } , \mathbf { k } _ { m + 1 } ) _ { i } ^ { 2 }
$$

In our empirical analysis, we discover that the magnitude of gradient terms $\mathbf { g } _ { m }$ and $\mathbf { g } _ { m + 1 }$ can exceed that of $\mathbf { H }$ by six orders of magnitude in Eq. (5). This is a known issue in Newton-like methods when the function is far from its minimum or when the curvature is very small. To stabilize the optimization and maintain $\mathbf { k } ^ { * }$ as a valid key, we adopt a modified Newton approach by dropping the gradient terms from Eq. (5), effectively using only the curvature information to guide our solution.

Compression Position Selection To minimize information loss during merging, we select positions $m , m + 1$ with the lowest sum of attention scores, where positions receiving minimal attention have the least impact on the model’s attention mechanism.

# 3.2 Cardinality Normalization for Lossless Value Merging

After replacing adjacent keys with identical embeddings, two challenges remain: (1) how to reduce input tokens $( \bar { \mathbf { k } } ^ { * } , \bar { \mathbf { k } } ^ { * } )  \mathbf { k } ^ { * }$ to improve computing efficiency; (2) how to merge their corresponding values. We elaborate how to extend the attention mechanism to address both challenges while maintaining output equivalence.

In the original attention mechanism, the output for query $\mathbf { q }$ is:

$$
{ \mathrm { A t t e n t i o n } } ( \mathbf { q } , \mathbf { K } , \mathbf { V } ) = \sum _ { i = 1 } ^ { | \mathbf { K } | } { \frac { \exp ( \mathbf { q } \cdot \mathbf { k } _ { i } ) } { \sum _ { j = 1 } ^ { | \mathbf { K } | } \exp ( \mathbf { q } \cdot \mathbf { k } _ { j } ) } } \mathbf { v } _ { i }
$$

After key compression where $\mathbf { k } _ { m } = \mathbf { k } _ { m + 1 } = \mathbf { k } ^ { * }$ in $\ S \ 3 . 1$ , we have:

$$
\operatorname { A t t e n t i o n } ( \mathbf { q } , \mathbf { K } , \mathbf { V } ) = \sum _ { i \in [ 1 , n ] \setminus \{ m , m + 1 \} } { \frac { \exp ( \mathbf { q } \cdot \mathbf { k } _ { i } ) } { \sum _ { j = 1 } ^ { | \mathbf { K } | } \exp ( \mathbf { q } \cdot \mathbf { k } _ { j } ) } } \mathbf { v } _ { i } + \ \underbrace { \frac { \exp ( \mathbf { q } \cdot \mathbf { k } ^ { * } ) } { \sum _ { j = 1 } ^ { n } \exp ( \mathbf { q } \cdot \mathbf { k } _ { j } ) } ( \mathbf { v } _ { m } + \mathbf { v } _ { m + 1 } ) } _ { \sum _ { j = 1 } ^ { n } \exp ( \mathbf { q } \cdot \mathbf { k } _ { j } ) }
$$

Examining Eq. (8), we observe a key insight: after converting both $\mathbf { k } _ { m } , \mathbf { k } _ { m + 1 }$ to $\mathbf { k } ^ { * }$ , the attention output for two original tokens $m$ and $m + 1$ is mathematically equivalent to the attention output for a single compressed token with key $\mathbf { k } ^ { * }$ and value $\left( \mathbf { v } _ { m } + \mathbf { v } _ { m + 1 } \right)$ .

(Locally Merged Attention) The insight above naturally suggests an alternated attention mechanism for merged tokens, which we denote as Locally Merged Attention (LMA):

$$
\mathrm { L M A } ( \mathbf { q } , \mathbf { K } , \mathbf { V } , \mathbf { C } ) = \sum _ { i = 1 } ^ { | \mathbf { K } | } \frac { \exp ( \mathbf { q } \cdot \mathbf { k } _ { i } ) } { \sum _ { j = 1 } ^ { n } \exp ( \mathbf { q } \cdot \mathbf { k } _ { j } ) \mathbf { c } _ { j } } \mathbf { v } _ { i }
$$

where $\mathbf { c } _ { i }$ indicates the number of original tokens represented by the $i$ -th compressed token. The cardinality vector c is designed to maintain the denominator in Eq. (8), ensuring mathematical equivalence between the original and compressed attention mechanisms. Initially, $\mathbf { c } _ { i } = 1$ for all tokens. After merging positions $m$ and $m + 1$ , we update $\mathbf { C }$ as $[ \mathbf { C } _ { < m } , \mathbf { c } _ { m } + \mathbf { c } _ { m + 1 } , \mathbf { C } _ { > m + 1 } ]$ , ensuring the denominator in our attention calculation remains equivalent to the original uncompressed attention.

(Equivalence) Using LMA, the following equivalence holds:

$$
\operatorname { A t t e n t i o n } ( \mathbf { q } , \mathbf { K } , \mathbf { V } ) = \operatorname { L M A } ( \mathbf { q } , \mathbf { K } ^ { \prime } , \mathbf { V } ^ { \prime } , \mathbf { C } )
$$

where $\mathbf { K } , \mathbf { V }$ are KV caches for $n$ tokens while $\mathbf { K } ^ { \prime } , \mathbf { V } ^ { \prime }$ are for $n - 1$ tokens:

$$
\begin{array} { l } { { \bf { K } } ^ { \prime } = [ { \bf { K } } _ { < m } , { \bf { k } } ^ { * } , { \bf { K } } _ { > m + 1 } ] } \\ { { \bf { V } } ^ { \prime } = [ { \bf { V } } _ { < m } , { \bf { v } } _ { m } + { \bf { v } } _ { m + 1 } , { \bf { V } } _ { > m + 1 } ] } \end{array}
$$

This equivalence reveals an elegant characteristic of attention mechanisms: they permit lossless compression of values through simple vector addition. The only cost is to store $\mathbf { C }$ with $n$ integers. This property is particularly powerful as it enables preservation of attention outputs while reducing sequence length, effectively solving the quadratic complexity challenge of long-sequence processing.

# 3.3 Efficient Implementations for Long-Text Generation

# 3.3.1 Time-Efficiency by Chunk-wise Parallel Compression

We propose a chunk-based parallel compression method for efficient long-text generation. The process predicts the next token using HLA in place of the original attention, without requiring any model fine-tuning. More specifically, when the context length reaches max_length, after every chunk_size new tokens, we compress max_length $^ +$ chunk tokens into max_length tokens in parallel by: 1. Identifying chunk pairs of adjacent tokens with lowest attention scores. 2. Computing optimal compression according to Eq. (5). 3. Merging keys, values and cardinalities.

Since the merge operation is performed only once every chunk_size tokens (e.g., 512 tokens), its computational overhead is minimal relative to the overall inference process. The compression step requires only a single backward pass to compute the Hessian matrices for all candidate compression positions, followed by parallel execution of the optimal compression operations. This design ensures that AsymKV maintains inference efficiency. More experimental results are shown in $\ S 4 . 5$ .

# 3.3.2 Memory-Efficiency by Selective Gradient Computation

Our method requires gradient computation (Eq. (5)) which might raise concerns about increased memory usage. However, AsymKV still maintains memory efficiency compared to other approaches. Unlike typical backpropagation that computes gradients for all parameters, we only compute gradients for key embeddings within the current chunk, not for all model parameters.

To elaborate further from a quantitative perspective, this selective gradient computation yields a gradient tensor of size approximately $c \times d$ , where $c$ denotes the chunk size and $d$ is the dimension per token. In contrast, a standard forward pass (and its associated gradient computation) requires storing the full model parameters (with size $O ( p )$ , where $p$ is the total number of parameters) along with the KV cache states, sized at $2 \times l \times d$ (where $l$ represents the maximum sequence length). Thus, the additional memory overhead from our selective gradients is on the order of $O ( c d )$ , which is significantly smaller than the baseline’s $O ( 2 l d + p )$ when $c \ll l$ (a typical scenario in chunked processing). This avoids unnecessary gradient computations across the entire sequence, ensuring that both memory and computational overhead are greatly reduced. Detailed memory statistics are provided in $\ S 4 . 5$ .
