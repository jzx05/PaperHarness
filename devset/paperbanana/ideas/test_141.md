# 3 LION: Unified framework for bidirectional Linear Transformers

## Figure caption (what the figure must convey)

Figure 2: (Left) Standard Transformer block. (Middle) Training mode of LION with full linear attention. (Right) Inference mode of LION in the equivalent bidirectional RNN.

## Method section

# 3 LION: Unified framework for bidirectional Linear Transformers

In this section, we introduce the full linear attention (Eq. (8)), its equivalent bidirectional RNN form (Eq. (19)), and the chunkwise formulation (Eq. (21)). These are presented together to highlight their

equivalence and demonstrate the range of inference strategies supported by our framework. We begin with the scalar decay case due to its simplicity and effectiveness.

# 3.1 LION Full Linear Attention

In bidirectional tasks, the entire sequence is available during both training and inference. For softmax-based attention, this results in the form:

$$
\mathbf { Y } = \operatorname { s o f t m a x } \left( \mathbf { Q K } ^ { \top } \right) \mathbf { V }
$$

similar to Eq. (2) but without causal masking. Inspired by the natural formulation of full softmax attention and casual Linear Attention Eq. (4), we formulate the Full Linear Attention as:

$$
\mathbf { Y } = \mathbf { S C A L E } \left( \mathbf { Q K } ^ { \top } \odot \mathbf { M } \right) \mathbf { V }
$$

The key construction part is to define the bidirectional mask $\mathbf { M }$ in a way that mirrors its properties in the causal setting. To motivate this, we begin with a remark on the structure of $\mathbf { M } ^ { C }$ in causal setting:

Remark. Causal Linear Transformers encode relative positional information through their decay factors, which is reflected in their causal masks $\mathbf { M } ^ { C }$ (Eq. (4)) [44, 6]. Specifically, the causal mask between tokens $i$ and $j$ is given by $\mathbf { M } _ { i j } ^ { C } = \lambda _ { j + 1 } \lambda _ { j + 2 } \cdot \cdot \cdot \lambda _ { i }$ , representing the product of all decays between positions $j$ and $i$ $( i \geq j )$ ).

Inspired by the above remark, we define the mask $\mathbf { M }$ for bidirectional sequence modeling such that $\mathbf { M } _ { i j }$ equals the product of all decay factors between tokens $i$ and $j$ . Formally, the selective $\mathbf { M }$ , learnable fixed decay $\mathbf { M }$ , and all-ones $\mathbf { M }$ masks can be written as:

$$
\mathbf { M } _ { i j } \mathbf { \Lambda } = \left\{ \begin{array} { l l } { \Pi _ { k = j } ^ { i - 1 } \lambda _ { k } , } & { i > j } \\ { 1 } & { i = j } \\ { \Pi _ { k = i + 1 } ^ { j } \lambda _ { k } , } & { i < j . } \end{array} \right. \qquad \mathbf { M } _ { i j } \mathbf { \Lambda } = \lambda ^ { | i - j | } , \quad \mathbf { M } _ { i j } \mathbf { \Lambda } = 1 .
$$

Therefore, in the most general form (selective decay), the output of Full Linear Attention is:

$$
\mathbf { Y } = \mathbf { s } \mathbf { C } \mathbf { A } \mathbf { L } \left( \left( \begin{array} { l l l l } { \mathbf { q } _ { 1 } ^ { \intercal } \mathbf { k } _ { 1 } } & { \mathbf { q } _ { 1 } ^ { \intercal } \mathbf { k } _ { 2 } } & { \cdots } & { \mathbf { q } _ { 1 } ^ { \intercal } \mathbf { k } _ { L } } \\ { \mathbf { q } _ { 2 } ^ { \intercal } \mathbf { k } _ { 1 } } & { \mathbf { q } _ { 2 } ^ { \intercal } \mathbf { k } _ { 2 } } & { \cdots } & { \mathbf { q } _ { 2 } ^ { \intercal } \mathbf { k } _ { L } } \\ { \vdots } & { \vdots } & { \ddots } & { \vdots } \\ { \mathbf { q } _ { L } ^ { \intercal } \mathbf { k } _ { 1 } } & { \mathbf { q } _ { L } ^ { \intercal } \mathbf { k } _ { 2 } } & { \cdots } & { \mathbf { q } _ { L } ^ { \intercal } \mathbf { k } _ { L } } \end{array} \right) \right) \left( \begin{array} { l l l l l } { \mathbf { 1 } } & { \lambda _ { 2 } } & { \lambda _ { 2 } \lambda _ { 3 } } & { \cdots } & { \lambda _ { 2 } \cdots \lambda _ { L } } \\ { \lambda _ { 1 } } & { \mathbf { 1 } } & { \lambda _ { 3 } } & { \cdots } & { \lambda _ { 3 } \cdots \lambda _ { L } } \\ { \lambda _ { 1 } \lambda _ { 2 } } & { \lambda _ { 2 } } & { \mathbf { 1 } } & { \cdots } & { \lambda _ { 4 } \cdots \lambda _ { L } } \\ { \vdots } & { \vdots } & { \vdots } & { \vdots } & { \ddots } \\ { \lambda _ { L - 1 } \cdots \lambda _ { 1 } } & { \lambda _ { L - 1 } \cdots \lambda _ { 2 } } & { \lambda _ { L - 1 } \cdots \lambda _ { 3 } } & { \cdots } & { \mathbf { 1 } } \end{array} \right) \left( \begin{array} { l } { \mathbf { v } _ { 1 } ^ { \intercal } } \\ { \mathbf { v } _ { 2 } ^ { \intercal } } \\ { \mathbf { 3 } _ { 3 } } \\ { \vdots } \\ { \mathbf { v } _ { L } ^ { \intercal } } \end{array} \right) ,
$$

where we use for upper triangular elements, for lower triangular elements, and for the diagonal of the attention matrix and mask. The selective and fixed learnable masks in Eq. (9) have structured forms enabling efficient implementation via matrix multiplications. For the vanilla Linear Transformer [25], due to the absence of decay factor, the mask simplifies to an all-ones matrix and can be omitted.

Selective Mask: To build the selective mask $\mathbf { M }$ , we decompose it into lower and upper triangular components (including the diagonal), denoted by ${ \bf M } ^ { F }$ and $\mathbf { \Delta } _ { \mathbf { M } ^ { B } }$ , respectively. Since both masks are rank-1 semi-separable (see proof in Appendix B.8) [21], they can be constructed efficiently via matrix multiplication. In the bidirectional setting, where all decay factors $\lambda _ { i }$ are known, we stack them into a vector $\boldsymbol { \lambda } \in \mathbb { R } ^ { L }$ , analogous to stacking queries and keys into $\mathbf { Q }$ and $\mathbf { K }$ . The cumulative product $\mathbf { L } ^ { F } = \mathsf { c u m p r o d } ( \lambda )$ , where $\begin{array} { r } { { \bf L } _ { i } ^ { F } = \prod _ { k = 0 } ^ { i } \bar { \lambda } _ { k } } \end{array}$ , is used to construct the lower triangular mask ${ { \bf { M } } ^ { F } }$ . For the upper triangular mask, we flip the decay vector be reversing the order of the sequence, and compute $\bar { \mathbf { L } ^ { B } } = \mathsf { c u m p r o d } ( \mathrm { F L I P } ( \lambda ) )$ . The two masks are then given by:

$$
\mathbf { M } ^ { F } = \operatorname { T r i l } ( \mathbf { L } ^ { F } \frac { 1 } { \mathbf { L } ^ { F ^ { \top } } } ) , \quad \mathbf { M } ^ { B } = \operatorname { T r i u } ( \mathbf { L } ^ { B } \frac { 1 } { \mathbf { L } ^ { B ^ { \top } } } ) ,
$$

where $\operatorname { T r i l } ( \cdot )$ and $\operatorname { T r i u } ( \cdot )$ extract the lower and upper triangular parts, respectively.

For numerical stability, we compute the masks in log-space by defining $\mathbf { a } = \log ( \lambda )$ , where $\mathbf { a } \in \mathbb { R } ^ { L }$ originates from Zero-Order Hold (ZOH) discretization (see Appendix B.11). The cumulative products ${ \bf L } ^ { \breve { F } }$ and ${ \bf L } ^ { B }$ can then be computed as cumulative sums in log-space, followed by exponentiation:

$$
\mathbf { D } ^ { F } = { \mathrm { c u m s u m } } \left( \mathbf { a } \right) , \mathbf { D } ^ { B } = { \mathrm { c u m s u m } } ( \mathbf { F } \mathbf { L } \mathbf { I } \mathbf { P } ( \mathbf { a } ) ) , \quad \mathbf { L } ^ { F } = { \mathrm { e x p } } ( \mathbf { D } ^ { F } ) , \mathbf { L } ^ { B } = { \mathrm { e x p } } ( \mathbf { D } ^ { F } )
$$

he full selective mask (Eq. (9)) is then assembled as $\mathbf { M } \mathbf { \Omega } = \mathbf { M } ^ { F } + \mathbf { M } ^ { B } - \mathbf { I }$ , as shown in Eq. (13).

Learnable Fixed Mask: For learnable fixed decay factor, the mask $\mathbf { M }$ forms a Kac–Murdock–Szegö (KMS) matrix [23], and stable when $0 < \lambda < 1$ . Our codes for generating the masks are provided in Appendix C.17).

All-ones Mask: As for the case of vanilla Linear Transformer, due to the absence of decay $\lambda = 1 ,$ ), the mask is omitted and simplified to $\textbf { M } = 1$ .

# 3.2 LION RNN: Equivalent bi-directional RNN for Full Linear Attention

We first show that the naive summation of two separate linear transformers suffers from double counting and imbalanced attention. Considering two linear transformers, we have:

$$
\mathbf { S } _ { i } ^ { F } = \sum _ { j = 1 } ^ { i } \mathbf { k } _ { j } \mathbf { v } _ { j } ^ { \top } , \quad \mathbf { S } _ { i } ^ { B } = \sum _ { j = i } ^ { L } \mathbf { k } _ { j } \mathbf { v } _ { j } ^ { \top } , \quad \mathbf { y } _ { i } = \mathbf { q } _ { i } ^ { \top } \mathbf { S } _ { i } ^ { F } + \mathbf { q } _ { i } ^ { \top } \mathbf { S } _ { i } ^ { B } = \mathbf { q } _ { i } ^ { \top } ( \mathbf { k } _ { i } \mathbf { v } _ { i } ^ { \top } + \sum _ { j = 1 } ^ { L } \mathbf { k } _ { j } \mathbf { v } _ { j } ^ { \top } ) .
$$

This summation causes imbalanced attention, i.e., $\mathbf { Y } = ( ( \mathbf { I } + \mathbf { 1 } ) \odot \mathbf { Q } \mathbf { K } ^ { \top } ) \mathbf { V }$ , due to double counting of the diagonal and underperforms balanced version as shown in Table 16. To address this, we construct a bidirectional RNN formulation for balanced attention (Eq. (55)), by decomposing the attention matrix $\mathbf { A }$ and mask $\mathbf { M }$ into lower and upper triangular parts:

$$
\left( \begin{array} { l l l l } { \mathbf q _ { 1 } ^ { \top } \mathbf k _ { 1 } } & { \mathbf q _ { 1 } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \mathbf q _ { 1 } ^ { \top } \mathbf k _ { L } } \\ { \mathbf q _ { 2 } ^ { \top } \mathbf k _ { 1 } } & { \mathbf q _ { 2 } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \mathbf q _ { 2 } ^ { \top } \mathbf k _ { L } } \\ { \vdots } & { \vdots } & { \ddots } & { \vdots } \\ { \mathbf q _ { L } ^ { \top } \mathbf k _ { 1 } } & { \mathbf q _ { L } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \mathbf q _ { L } ^ { \top } \mathbf k _ { L } } \\ { \mathbf A = \mathbf Q \mathbf K ^ { \top } } & & & { \mathbf A ^ { F } } \end{array} \right) = \underbrace { \left( \begin{array} { l l l l } { \frac 1 2 \mathbf q _ { 1 } ^ { \top } \mathbf k _ { 1 } } & & & { \mathbf q _ { 1 } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \mathbf q _ { 1 } ^ { \top } \mathbf k _ { L } } \\ { \mathbf q _ { 2 } ^ { \top } \mathbf k _ { 1 } } & { \frac 1 2 \mathbf q _ { 2 } ^ { \top } \mathbf k _ { 2 } } & & & \\ { \vdots } & { \vdots } & { \ddots } & \\ { \mathbf q _ { L } ^ { \top } \mathbf k _ { 1 } } & { \mathbf q _ { L } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \frac 1 2 \mathbf q _ { L } ^ { \top } \mathbf k _ { L } } \end{array} \right) } _ { \mathbf A ^ { F } } + \underbrace { \left( \begin{array} { l l l l } { \frac 1 2 \mathbf q _ { 1 } ^ { \top } \mathbf k _ { 1 } } & { \mathbf q _ { 1 } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \mathbf q _ { 1 } ^ { \top } \mathbf k _ { L } } \\ & { \frac 1 2 \mathbf q _ { 2 } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \mathbf q _ { 2 } ^ { \top } \mathbf k _ { L } } \\ & & { \ddots } & { \vdots } \\ { \mathbf q _ { L } ^ { \top } \mathbf k _ { 1 } } & { \mathbf q _ { L } ^ { \top } \mathbf k _ { 2 } } & { \cdots } & { \mathbf q _ { L } ^ { \top } \mathbf k _ { L } } \end{array} \right) } _ { \mathbf A ^ { B } }
$$

$$
( \begin{array} { c c c c c } { { 1 } } & { { \lambda _ { 2 } } } & { { \lambda _ { 2 } \lambda _ { 3 } } } & { { \cdots } } & { { \lambda _ { 2 } \cdots \lambda _ { L } } } \\ { { \lambda _ { 1 } } } & { { 1 } } & { { \lambda _ { 3 } } } & { { \cdots } } & { { \lambda _ { 3 } \cdots \lambda _ { L } } } \\ { { \lambda _ { 1 } \lambda _ { 2 } } } & { { \lambda _ { 2 } } } & { { 1 } } & { { \cdots } } & { { \lambda _ { 4 } \cdots \lambda _ { L } } } \\ { { \vdots } } & { { \vdots } } & { { \vdots } } & { { \ddots } } & { { \vdots } } \\ { { \lambda _ { L - 1 } \cdots \lambda _ { 1 } } } & { { \lambda _ { L - 1 } \cdots \lambda _ { 2 } } } & { { \lambda _ { L - 1 } \cdots \lambda _ { 3 } } } & { { \cdots } } & { { 1 } } \end{array} ) = \underbrace { ( \begin{array} { c c c c c } { { 1 } } & { { } } & { { } } & { { } } & { { } } \\ { { \lambda _ { 1 } } } & { { } } & { { } } & { { } } & { { } } \\ { { \lambda _ { 1 } \lambda _ { 2 } } } & { { \lambda _ { 2 } } } & { { 1 } } & { { } } & { { } } \\ { { \vdots } } & { { \vdots } } & { { \vdots } } & { { \ddots } } & { { \vdots } } \\ { { \lambda _ { L - 1 } \cdots \lambda _ { 1 } } } & { { \lambda _ { L - 1 } \cdots \lambda _ { 2 } } } & { { \lambda _ { L - 1 } \cdots \lambda _ { 3 } } } & { { \cdots } } & { { 1 } } \end{array} ) } _ { \mathbf { M } ^ { F } } + \underbrace  ( \begin{array} { c c c c } { { 1 } } & { { \lambda _ { 2 } \lambda _ { 3 } } } & { { \cdots } } & { { \lambda _ { 2 } \cdots \lambda _ { L } } } \\ { { } } & { { } } & { { \lambda _ { 3 } } } & { { \cdots } } & { { \lambda _ { 3 } \cdots \lambda _ { L } } } \\ { { } } & { { } } & { { } } & { { } } \\ { { \vdots } } & { { \ddots } } & { { \vdots } } & { { \vdots } } \\   \lambda _ { L - 1 } \cdots \lambda _ { 1 }  \end{array}
$$

As in Eq. (12) and Eq. (13), the attention matrix and mask are split into lower $( \mathbf { A } ^ { F } , \mathbf { M } ^ { F } )$ and upper triangular $( \mathbf { A } ^ { B } , \mathbf { M } ^ { B } )$ matrices. The scaling operator divides each row of the attention matrix to its summed value, and hence equals to a diagonal matrix $\mathbf { C } ^ { - 1 }$ multiplied by the attention:

$$
\mathbf { Y } = \left( { \mathrm { s c a L E } } ( \mathbf { Q } \mathbf { K } ^ { \top } \odot \mathbf { M } ) \right) \mathbf { V } = ( \mathbf { C } ^ { - 1 } ( \mathbf { Q } \mathbf { K } ^ { \top } \odot \mathbf { M } ) ) \mathbf { V } , \ \mathbf { C } _ { i } = \mathbf { q } _ { i } ^ { \top } \sum _ { j = 1 } ^ { L } \mathbf { M } _ { i j } \mathbf { k } _ { j } .
$$

Decomposing ⊤ $\mathbf { C }$ into causal and non-causal parts as $\begin{array} { r } { { \bf C } _ { i } = { \bf q } _ { i } ^ { \top } \sum _ { j = 1 } ^ { i } { \bf M } _ { i j } { \bf k } _ { j } + { \bf q } _ { i } ^ { \top } \sum _ { j = i } ^ { L } { \bf M } _ { i j } { \bf k } _ { j } - } \\ { { \bf w } 0 ~ \mathrm { p a r t s } ~ \mathrm { a s } ; } \end{array}$ i, we can similarly split the scaling matrix into two parts as:

$$
\mathbf { C } _ { i } = \underbrace { \mathbf { q } _ { i } ^ { \intercal } \sum _ { j = 1 } ^ { i } \mathbf { M } _ { i j } \mathbf { k } _ { j } - { \frac { 1 } { 2 } } \mathbf { q } _ { i } ^ { \intercal } \mathbf { k } _ { i } } _ { \mathbf { C } _ { i } ^ { F } } + \underbrace { \mathbf { q } _ { i } ^ { \intercal } \sum _ { j = i } ^ { L } \mathbf { M } _ { i j } \mathbf { k } _ { j } - { \frac { 1 } { 2 } } \mathbf { q } _ { i } ^ { \intercal } \mathbf { k } _ { i } } _ { \mathbf { C } _ { i } ^ { B } }
$$

Since $\mathbf { A } = \mathbf { A } ^ { F } + \mathbf { A } ^ { B }$ and $\mathbf { M } = \mathbf { M } ^ { F } + \mathbf { M } ^ { B } - \mathbf { I }$ , we can rewrite the attention output as:

$$
\mathbf { Y } = \big ( \mathrm { s c a L E } ( \mathbf { Q } \mathbf { K } ^ { \top } \odot \mathbf { M } ) \big ) \mathbf { V } = ( \mathbf { C } ^ { - 1 } ( \mathbf { Q } \mathbf { K } ^ { \top } \odot \mathbf { M } ) ) \mathbf { V }
$$

$$
= ( \mathbf { C } ^ { F } + \mathbf { C } ^ { B } ) ^ { - 1 } \big ( ( \mathbf { A } ^ { F } + \mathbf { A } ^ { B } \mathbf { \Sigma } ) \odot \big ( \mathbf { M } ^ { F } + \mathbf { M } ^ { B } \mathbf { \Sigma } - \mathbf { I } \big ) \big ) \mathbf { V }
$$

$$
= ( \mathbf { C } ^ { F } + \mathbf { C } ^ { B } ) ^ { - 1 } \big ( \mathbf { A } ^ { F } \odot \mathbf { M } ^ { F } + \mathbf { A } ^ { F } \odot \mathbf { M } ^ { B } + \mathbf { A } ^ { B } \odot \mathbf { M } ^ { F } + \mathbf { A } ^ { B } \odot \mathbf { M } ^ { B } - \mathbf { A } ^ { F } \odot \mathbf { I } - \mathbf { A } ^ { B } \odot \mathbf { I } \big ) \mathbf { V }
$$

Since the forward and backward recurrence matrices $( \mathbf { A } ^ { F } , \mathbf { A } ^ { B }$ for attention and $\mathbf { M } ^ { F } , \mathbf { M } ^ { B }$ for mask)

only share the diagonal with each other, and the diagonal of both forward and backward recurrence masks consists entirely of ones, we can simplify the above equation as follows:

$$
\begin{array} { r } { \mathbf { Y } = ( \mathbf { C } ^ { F } + \mathbf { C } ^ { B } ) ^ { - 1 } \big ( \dot { \mathbf { A } } ^ { F } \odot \mathbf { M } ^ { F } + \underbrace { \mathbf { A } ^ { F } \odot \mathbf { M } ^ { \dot { B } } } _ { \mathbf { A } ^ { F } \odot \mathbf { I } } + \underbrace { \mathbf { A } ^ { B } \odot \mathbf { M } ^ { F } } _ { \mathbf { A } ^ { B } \odot \mathbf { I } } + \dot { \mathbf { A } } ^ { B } \odot \mathbf { M } ^ { B } - \mathbf { A } ^ { F } \odot \mathbf { I } - \mathbf { A } ^ { B } \odot \mathbf { I } \big ) \mathbf { V } } \\ { = ( \mathbf { C } ^ { F } + \mathbf { \textbf { C } } ^ { B } ) ^ { - 1 } \underbrace { \big ( \langle \mathbf { A } ^ { F } \odot \mathbf { M } ^ { F } \rangle \mathbf { V } } _ { \mathrm { F o n w a b n } } + \underbrace { \langle \mathbf { A } ^ { B } \odot \mathbf { M } ^ { B } \rangle \mathbf { V } } _ { \mathrm { B a c k w a b n } } \big ) . \qquad ( 1 6 ) } \end{array}
$$

As seen from Eq. (4), the FORWARD part above can be expressed as an RNN. We now demonstrate that the BACKWARD recurrence term can also be represented by the same RNN in reverse. We re-write the Eq. (16) by flipping the vector $\mathbf { V }$ as:

$$
\left( \begin{array} { c c c c c c } { \frac { 1 } { 2 } \frac { \mathbf { q } _ { L } ^ { \top } \mathbf { k } _ { L } } { \mathbf { q } _ { L } ^ { \top } \mathbf { z } _ { L } } } & & & & \\ { \frac { \mathbf { q } _ { L - 1 } \mathbf { k } _ { L } } { \mathbf { q } _ { 2 } ^ { \top } \mathbf { z } _ { L } } } & { \frac { 1 } { 2 } \frac { \mathbf { q } _ { L - 1 } ^ { \top } \mathbf { k } _ { L - 1 } } { \mathbf { q } _ { 2 } ^ { \top } \mathbf { z } _ { L } } } & & \\ { \vdots } & { \vdots } & { \ddots } & & \\ { \vdots } & { \vdots } & { \vdots } & { \ddots } & & \\ { \frac { \mathbf { q } _ { L } ^ { \top } \mathbf { k } _ { L } } { \mathbf { q } _ { 1 } ^ { \top } \mathbf { z } _ { L } } } & { \frac { \mathbf { q } _ { L } ^ { \top } \mathbf { k } _ { L - 1 } } { \mathbf { q } _ { 1 } ^ { \top } \mathbf { z } _ { L } } } & { \cdots } & { \frac { 1 } { 2 } \frac { \mathbf { q } _ { L } ^ { \top } \mathbf { k } _ { 1 } } { \mathbf { q } _ { 1 } ^ { \top } \mathbf { z } _ { L } } } \end{array} \right) \overset { \odot }  \underbrace { ( \begin{array} { c c c c c c c } { \mathbf { 1 } } & & { \mathbf { 1 } } & & & & \\ { \lambda _ { L } } & & { \mathbf { 1 } } & & & \\ { \lambda _ { L } \lambda _ { L - 1 } } & & { \lambda _ { L - 1 } } & & { \mathbf { 1 } } & & \\ & { \vdots } & & { \vdots } & & { \ddots } & \\ { \lambda _ { L } \cdots \lambda _ { 2 } } & { \lambda _ { L } \cdots \lambda _ { 3 } } & { \lambda _ { L } \cdots \lambda _ { 4 } } & { \cdots } & { \mathbf { 1 } } \end{array} ) } _ { F ( \mathbf { M } ^ { B } ) } \left( \begin{array} { c } { \mathbf { v } _ { L } ^ { \top } } \\ { \mathbf { v } _ { L - 1 } ^ { \top } } \\ { \mathbf { v } _ { L - 2 } ^ { \top } } \\ { \vdots } \\ { \mathbf { v } _ { 1 } ^ { \top } } \end{array} \right)
$$

Above is the exact representations for the forward pass, as shown in Eq. (16), but with the tokens in reverse order. The matrices $\mathbf { A } ^ { B }$ and $\mathbf { M } ^ { B }$ are also modified to match the final flipped output using flipped input values $\mathbf { V }$ using functions $F ( \mathbf { X } ) = \mathbf { J } _ { L } \mathbf { X } \mathbf { J } _ { L }$ and $\mathrm { F L I P } ( \mathbf { X } ) = \mathbf { J } _ { L } { \bar { \mathbf { X } } }$ , where $\mathbf { J } _ { L }$ is an $L$ -dimensional exchange matrix, as detailed in Appendix B.4. Thus, the outputs of the forward and backward recurrences can be expressed as follows:

$$
\begin{array} { r } { \mathbf { Y } = ( \mathbf { C } ^ { F } + \mathbf { C } ^ { B } ) ^ { - 1 } ( \mathbf { \Delta Y } ^ { F } \ + \ \mathbf { \Delta Y } ^ { B } \mathbf { \Sigma } ) , \mathrm { w h e r e } \qquad \quad } \\ { \mathbf { Y } ^ { F } = ( \mathbf { A } ^ { F } \odot \mathbf { M } ^ { F } ) \mathbf { V } , \quad \mathbf { Y } ^ { B } = ( \mathbf { A } ^ { B } \odot \mathbf { M } ^ { B } ) \mathbf { V } = \mathrm { F L I P } \Big ( \big ( F ( \mathbf { A } ^ { B } ) \odot F ( \mathbf { M } ^ { B } ) \big ) \mathrm { F L I P } ( \mathbf { V } ) \Big ) . } \end{array}
$$

Theorem 3.1. (LION-RNN) Since Eq. (10) is the parallel form of the recurrence presented in Eq. (6), we can therefore express the equivalent recurrence for full attention $E q .$ . (10) as follows:

$$
\begin{array} { l l l } { { { \bf S } _ { i } ^ { F / B } = \lambda _ { i } { \bf S } _ { i - 1 } ^ { F / B } + { \bf k } _ { i } { \bf v } _ { i } ^ { \top } , \quad } } & { { \mathrm { ( 1 9 a ) } } } & { { \mathrm {  ~ \lambda ~ } { \bf y } _ { i } ^ { F / B } = { \bf q } _ { i } { \bf \bar { \Delta } } ^ { F / B } - \frac { { \bf q } _ { i } { \bf \bar { \Delta } } ^ { \top } { \bf k } _ { i } } { 2 } { \bf v } _ { i } , } } \\ { { { \bf z } _ { i } ^ { F / B } = \lambda _ { i } { \bf z } _ { i - 1 } ^ { F / B } + { \bf k } _ { i } , \quad } } & { { \mathrm { ( 1 9 b ) } } } & { { \mathrm {  ~ \lambda ~ } { \bf O U T P U T : ~ } { \bf y } _ { i } = \frac { { \bf y } _ { i } ^ { F } + { \bf y } _ { i } ^ { B } } { c _ { i } ^ { F } + c _ { i } ^ { B } } } } \\ { { c _ { i } ^ { F / B } = { \bf q } _ { i } { \bf \bar { \Delta } } ^ { \top } { \bf z } _ { i } ^ { F / B } - \frac { { \bf q } _ { i } { \bf \bar { \Delta } } ^ { \top } { \bf k } _ { i } } { 2 } , \quad } } & { { \mathrm { ( 1 9 c ) } } } & { { \mathrm {  ~ \lambda ~ } { \bf O U T P U T : ~ } { \bf y } _ { i } = \frac { { \bf y } _ { i } ^ { F } + c _ { i } ^ { B } } { c _ { i } ^ { F } + c _ { i } ^ { B } } } } \end{array}
$$

The terms $\begin{array} { r } { { \frac { 1 } { 2 } } \mathbf q _ { i } ^ { } \mathbf { \Sigma } _ { \mathbf { k } _ { i } \mathbf { v } _ { i } } ^ { \top } \mathbf { k } _ { i } \mathbf { v } _ { i } } \end{array}$ and $\frac { 1 } { 2 } \mathbf q _ { i } ^ { \top } \mathbf k _ { i }$ are subtracted to avoid double counting.

Several Linear Transformers can be generalized within our framework as shown in Table 1, where many causal recurrent models we adapt to the bidirectional setting. Since evaluating all models at all scales is infeasible, we focus on three representative examples based on the choice of decay $\lambda _ { i }$ :

LION-LIT for $\lambda _ { i } = 1$ which is bi-directional form of Vanilla Linear Transformer [25]. LION-D for $\lambda _ { i } = \lambda$ fixed decay, and bi-directional form of RetNet (with scaling) [44]. LION-S , where $\lambda _ { i } = \sigma ( \mathbf { W } \mathbf { x } _ { i } + b )$ is the bidirectional extension of GRFA [34] (with shifted SiLU activation) and also inspired by the selectivity of Mamba2.

For all three variants: LION-LIT, LION-D, and LION-S, we use shifted and normalized SiLU activation defined as $\begin{array} { r } { \phi ( \mathbf { x } ) = \frac { \mathrm { S I L U } ( \mathbf { x } ) + 0 . 5 } { \| \mathrm { S I L U } ( \mathbf { x } ) + 0 . 5 \| } } \end{array}$ [19]. To ensure stability in the recurrence $( 0 < \lambda _ { i } \le 1 )$ ) [32], we set $\lambda _ { i } = \sigma ( \mathbf { W } _ { a } ^ { \top } \mathbf { x } _ { i } + b )$ for LION-S and $\lambda = \sigma ( a )$ for LION-D, with $\sigma ( \cdot )$ as the sigmoid and $a$ a learnable scalar. An ablation study on different choices is provided at Appendix C.3.

# 3.3 LION-chunk: Chunkwise parallel form of Full Linear Attention

Having established the Full Linear Attention (highest speed) and RNN (highest efficiency) representations, in this section we build the chunkwise parallel form form, which balances memory and speed. In the bidirectional case, chunkwise full attention only contains inter chunk leading to:

Table 1: Mapping Linear Transformers to their bidirectional forms using LION , with both Full Linear Attention and equivalent bidirectional RNN representations. Proofs are provided in Appendix B.6. While RetNet does not originally include scaling, we include it for completeness. LION-S closely follows GRFA, differing only in the non-linearity $\phi ( \cdot )$ . Even non-diagnal models such as DeltaNet can exploit LION framework as detailed in Appendix B.7.   
$$
\mathbf { A } _ { [ i j ] } = \mathbf { Q } _ { [ i ] } \mathbf { K } _ { [ j ] } ^ { \mathsf { T } } \odot \mathbf { M } _ { [ i j ] } , \quad \mathbf { C } _ { [ i j ] } = \mathbf { C } _ { [ i j - 1 ] } + S u m ( \mathbf { A } _ { [ i j ] } ) , \quad \mathbf { S } _ { [ i j ] } = \mathbf { S } _ { [ i j - 1 ] } + \mathbf { A } _ { [ i j ] } \mathbf { V } _ { [ j ] } , \quad \mathbf { Y } _ { [ i ] } = \frac { \mathbf { S } _ { [ i N ] } } { \mathbf { C } _ { [ i N ] } }
$$

where Sum operations applies summation over the row of the input matrix.

The chunk hidden states $\mathbf { C } _ { [ i j ] }$ and ${ \bf S } _ { [ i j ] }$ iterate over $j$ , with the final output for chunk $i$ computed using their last values at $j \stackrel { . } { = } N$ . The chunk mask $\mathbf { M } _ { [ i j ] }$ corresponds to a submatrix of the full attention mask from Eq. (13), defined as:

$$
\begin{array} { r } { \mathbf { M } _ { [ i j ] } = \mathbf { M } _ { i C + 1 : i ( C + 1 ) , j C + 1 : j ( C + 1 ) } \in \mathbb { R } ^ { C \times C } . } \end{array}
$$

Below, we construct both fixed and selective chunked masks $\mathbf { M } _ { [ i j ] }$ . For the fixed mask, we have:

$$
\begin{array} { r } { \mathbf { M } _ { [ i j ] } = \left\{ \begin{array} { l l } { \lambda ^ { | i - j | } ( \frac { 1 } { \mathbf { L } } \mathbf { L } ^ { \top } ) } & { \mathrm { i f } i > j , } \\ { \lambda ^ { | i - j | } ( \mathbf { L } \frac { 1 } { \mathbf { L } ^ { \top } } ) } & { \mathrm { i f } i < j , } \\ { \Gamma } & { \mathrm { i f } i = j , } \end{array} \right. \mathbf { L } _ { i } = \lambda ^ { i } , \quad \Gamma _ { i j } = \lambda ^ { | i - j | } } \end{array}
$$

Table 2: Image classification results. Left) We report Top-1 accuracy and relative training time (↓) on ImageNet. $\natural$ denotes models with mutliple scans. Best and second-best (excluding ViT) are in bold and underline, respectively. Right) Accuracy vs. Training Speed scatter plot in small scale.   
with $\mathbf { L } \in R ^ { C }$ and $\mathbf { T } \in \mathbb { R } ^ { C \times C }$ being the vector and matrix used for creating the mask $\mathbf { M } _ { [ i j ] }$ and they are only depending on the decay parameter $\lambda$ and the chunk size $C$ . For the selective mask we have:

$$
\mathbf { M } _ { [ i j ] } = \left\{ \begin{array} { l l } { \mathbf { L } _ { [ i ] } ^ { F } \frac { 1 } { \mathbf { L } _ { [ i ] } ^ { F } } ^ { \top } } & { \mathrm { i f ~ } i > j , } \\ { \mathbf { L } _ { [ j ] } ^ { B } \frac { 1 } { \mathbf { L } _ { [ i ] } ^ { F } } } & { \mathrm { i f ~ } i < j , } \\ { \mathrm { T r i } \mathbf { \Lambda } \Big ( \mathbf { L } _ { [ i ] } ^ { F } \frac { 1 } { \mathbf { L } _ { [ i ] } ^ { F } } ^ { \top } \Big ) \ + \mathrm { T r i u } \left( \mathbf { L } _ { [ i ] } ^ { B } \frac { 1 } { \mathbf { L } _ { [ i ] } ^ { F } } ^ { \top } \right) - \mathbf { I } } & { \mathbf { i f } i = j , } \end{array} \right. \mathbf { L } _ { [ i ] } ^ { F } = \mathrm { c u m p r o d } ( \boldsymbol { \lambda } ) _ { i C + 1 : ( i + 1 ) C } ,
$$

The chunkwise form in Eq. (21) can be parallelized over index $i$ , reducing sequential operations. As bidirectional tasks require per-token outputs, memory remains subquadratic at $\mathcal { O } ( L C )$ . We use this as the default chunkwise mode for LION. Further visualizations and detailed proofs of LION-chunk are presented at Appendix B.9. LION full framework is shown at Figure 2 and tradeoff between different representation of LION is shown at Figure 1.
