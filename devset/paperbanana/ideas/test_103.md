# 5 GradMetaNet

## Figure caption (what the figure must convey)

Figure 5: GradMetaNet pipeline: gradients are decomposed into rank-1 factors and positional encoding is applied. The input is then transformed by a stack of $L _ { \mathbf { { T } } _ { b } }$ equivariant interactions-acrosssets layers. $L _ { \mathrm { P o o l } }$ pools these representations into $\Gamma [ f ]$ , removing the batch dimension. Then a stack of $L _ { \mathbf { T } }$ layers updates this representation, and $L _ { \mathrm { P r o d } }$ maps the result back to $\Theta$ .

## Method section

# GradMetaNet: An Equivariant Architecture for Learning on Gradients

Yoav Gelberg∗ University of Oxford yoav@robots.ox.ac.uk

Yam Eitan∗ Technion yam.eitan@campus.technion.ac.il

Aviv Navon Independent Reseracher

Aviv Shamsian Bar-Ilan University

Theo (Moe) Putterman UC Berkeley

Michael Bronstein University of Oxford, AITHYRA

Haggai Maron Technion/NVIDIA

# Abstract

Gradients of neural networks encode valuable information for optimization, editing, and analysis of models. Therefore, practitioners often treat gradients as inputs to task-specific algorithms, e.g. for pruning or optimization. Recent works explore learning algorithms that operate directly on gradients but use architectures that are not specifically designed for gradient processing, limiting their applicability. In this paper, we present a principled approach for designing architectures that process gradients. Our approach is guided by three principles: (1) equivariant design that preserves neuron permutation symmetries, (2) processing sets of gradients across multiple data points to capture curvature information, and (3) efficient gradient representation through rank-1 decomposition. Based on these principles, we introduce GradMetaNet, a novel architecture for learning on gradients, constructed from simple equivariant blocks. We prove universality results for GradMetaNet, and show that previous approaches cannot approximate natural gradient-based functions that GradMetaNet can. We then demonstrate GradMetaNet’s effectiveness on a diverse set of gradient-based tasks on MLPs and transformers, such as learned optimization, INR editing, and estimating loss landscape curvature.

# 5 GradMetaNet

In this section, we introduce GradMetaNet, an architecture for learning on gradients designed to process sets of decomposed gradients in a $G _ { b }$ -equivariant way. As the symmetry structure of $\mathbf { { { T } } } _ { b }$ is simpler than that of $\Theta _ { b }$ , we can design GradMetaNet using simpler equivariant layers compared to its weight-space counterparts [62, 92, 93]. Specifically, $\pmb { \mathsf { g } } \in \mathbf { \Gamma } \mathbf { \Gamma } \mathbf { \Lambda } ^ { \mathbf { \Lambda } } b$ can be viewed as a set of decomposed gradients $\{ \gamma _ { 1 } , \ldots , \gamma _ { b } \}$ , each of which is a concatenation of sets of neuronlevel features $\gamma _ { i } = ( \gamma _ { i } ^ { ( 0 ) } , \dots , \gamma _ { i } ^ { ( L ) } )$ . To further simplify the symmetry structure, we incorporate a positional encoding map that enables us to treat each $\gamma _ { i }$ as a single bag of neuron-level features. This allows us to implement GradMetaNet using simple, well-established equivariant layers for sets [31, 68, 76, 91]. As illustrated in Figure 5, a GradMetaNet model $\Phi$ is composed of a positional encoding map followed by a stack of equivariant linear layers of several types, interleaved with pointwise non-linearities.

Figure 5: GradMetaNet pipeline: gradients are decomposed into rank-1 factors and positional encoding is applied. The input is then transformed by a stack of $L _ { \mathbf { { T } } _ { b } }$ equivariant interactions-acrosssets layers. $L _ { \mathrm { P o o l } }$ pools these representations into $\Gamma [ f ]$ , removing the batch dimension. Then a stack of $L _ { \mathbf { T } }$ layers updates this representation, and $L _ { \mathrm { P r o d } }$ maps the result back to $\Theta$ .

$$
\Phi = L _ { \mathrm { P r o d } } \circ \sigma \circ L _ { \mathbf { T } } { } ^ { ( k _ { 2 } ) } \circ \dots \circ \sigma \circ L _ { \mathbf { T } } { } ^ { ( 1 ) } \circ L _ { \mathrm { P o o l } } \circ \sigma \circ L _ { \mathbf { T } _ { b } } { } ^ { ( k _ { 1 } ) } \circ \dots \circ \sigma \circ L _ { \mathbf { T } _ { b } } { } ^ { ( 1 ) } \circ \mathrm { P E } .
$$

The following is a description of each layer:

(I) Similarly to Lim et al. [48], Zhou et al. [93], we use a positional encoding map $\mathrm { P E } : \mathbf { \Gamma } _ { b } $ $\Gamma _ { b } [ f ]$ that concatenates a layer identifier each neurons in the intermediate layers and a neuron identifier to each neuron in the first and last layers. We use sinusoidal PE [80].   
(II) $L _ { \Gamma _ { b } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] \to \Gamma _ { b } [ f _ { \mathrm { o u t } } ]$ are then parametrized as the interactions-across-sets layers introduced in Hartford et al. [31] (batch dimension $\times$ neuron dimension).   
(III) The pooling layer $L _ { \mathrm { P o o l } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] \to \Gamma [ f _ { \mathrm { o u t } } ]$ is designed to be $S _ { b }$ -invariant and $G$ -equivariant, and is implemented as $\begin{array} { r } { L _ { \mathrm { P o o l } } ( \pmb { \Theta } ^ { ( l ) } ) _ { j , : } = M _ { 1 } \sum _ { i ^ { \prime } = 1 } ^ { b } \pmb { \ 9 } _ { i ^ { \prime } , j , : } ^ { ( l ) } + M _ { 2 } \sum _ { l ^ { \prime } = 0 } ^ { L } \sum _ { i ^ { \prime } = 1 } ^ { b } \sum _ { j ^ { \prime } = 1 } ^ { d _ { l ^ { \prime } } } \pmb { \ 9 } _ { i ^ { \prime } , j ^ { \prime } , : } ^ { ( l ^ { \prime } ) } } \end{array}$ for learnable $M _ { 1 } , M _ { 2 } \in \mathbb { R } ^ { f _ { \mathrm { o u t } } \times f _ { \mathrm { i n } } }$ .   
(IV) $L _ { \Gamma } : \Gamma [ f _ { \mathrm { i n } } ] \to \Gamma [ f _ { \mathrm { o u t } } ]$ are parameterized as equivariant DeepSets layers [91].   
(V) Finally, similarly to the generalized product layer in Navon et al. [62], $L _ { \mathrm { P r o d } } : \mathbf { \Gamma } \Gamma [ f _ { \mathrm { i n } } ] \to \Theta$ $\begin{array} { r } { \hat { \pmb { W } } _ { i , j } ^ { ( l ) } = \mathrm { \hat { M } L P } _ { 1 } ( [ \pmb { \mathscr { \mathbf { g } } } _ { i , : } ^ { ( l ) } , \pmb { \mathscr { \mathbf { g } } } _ { j , : } ^ { ( l + 1 ) } ] ) , \pmb { b } _ { i } ^ { ( l ) } = \mathrm { M L P } _ { 2 } ( \pmb { \mathscr { \mathbf { g } } } _ { i , : } ^ { ( l ) } ) . } \end{array}$ with the neurons connected to each weight:.

For detailed descriptions and implementation details for all layers, a $G$ -invariant head for invariant tasks, and other design choices, see Appendix D.1.

Extension to transformers. As formally detailed and motivated in Appendix B, decomposed transformer gradients have an additional sequence dimension with a set symmetry structure, and the neuron spaces across the residual stream are tied together. Therefore, when applying GradMetaNet, we treat the sequence dimension as the batch dimension (with optional sequence PE), stack all the neuron features across the residual stream together to a single neuron space, and extend our positional encoding to include the attention head indices. For an extended discussion see Appendix B.2 and B.3.

GradMetaNet++. Similarly to Kasten et al. [39], Lee et al. [46], Romero et al. [70], we can preserve equivariance by replacing summation in steps (II) and (VI) with attention mechanisms. Therefore, we introduce an attention-based variant of GradMetaNet, termed GradMetaNet $^ { + + }$ , where $L _ { \mathbf { { T } } _ { b } }$ and $L _ { \mathbf { T } }$ are implemented using attention across the neuron and batch dimensions. This variant demonstrates significant performance improvements on some tasks, consistent with findings in previous studies. For a detailed description of GradMetaNet++ refer to Appendix D.2.

Figure 6: Test loss curves for MLP image classification tasks and a transformer language model trained on LM1B, using different optimizers and (learning rate tuned) Adam. Curves are smoothed and averaged over 5 random initializations, with shaded regions representing standard deviation.

# B.3 Adapting GradMetaNet to Transformers

To implement a GradMetaNet version that can process transformer gradients, we need to make the following adaptations. First, we treat the sequence dimension as a batch dimension, optionally with additional positional encoding for the token index. Note that this positional encoding is not strictly required since, as can be seen in Equation 24, the full gradient is a sum over the rank-1 components and is therefore an $S _ { T }$ -invariant function of them. We then treat $\Gamma _ { T } ^ { \mathrm { r e s } } , \Gamma _ { T } ^ { \mathrm { a t t n } }$ , and $\Gamma _ { T } ^ { \mathrm { h i d d e n } }$ as we treat neuron spaces with an additional positional encoding for each attention head to convert the $S _ { ( h d _ { k } ) } .$ equivariance of $L _ { \mathbf { T } }$ to $( S _ { d _ { k } } ) ^ { h }$ -equivariance. As mentioned in Appendix B.2, we treat the $L$ copies of $\Gamma _ { T } ^ { \mathrm { r e s } }$ as a single neuron space, since the symmetry structure of the residual stream is tied together.

# C Gradient and Weight Spaces

This section formally defines the vector spaces used to represent (sets of) gradients and weights. For batch size $\cdot$ and feature dimension $\cdot$ , the feature vector spaces $\Gamma [ ]$ and $\bar { \mathbf {Gamma } } \bar { \mathbf { \Gamma } } _ { b } [ f ] , \Theta [ f ]$ , and $\Theta _ { b } [ f ]$ are defined by

$$
\begin{array} { r l } & { \mathbf { \Delta } \mathbf { { r } } [ \mathbf { \Lambda } ] : = \mathbf { { r } } ^ { ( 0 ) } [ \mathbf { \Lambda } ] \oplus \dots \oplus \mathbf { { r } } ^ { ( L ) } [ \mathbf { \Lambda } ] } \\ & { \mathbf { \Delta } \mathbf { { r } } \left[ \mathbf { \Lambda } \right] : = \mathbf { { r } } ^ { ( 0 ) } [ \mathbf { \Lambda } ] \oplus \dots \oplus \mathbf { { r } } ^ { ( L ) } [ \mathbf { \Lambda } ] } \\ & { \mathbf { \Delta } \Theta [ \mathbf { \Lambda } ] : = \mathcal { W } ^ { ( 1 ) } [ \mathbf { \Lambda } ] \oplus \mathcal { U } ^ { ( 1 ) } [ \mathbf { \Lambda } ] \oplus \dots \oplus \mathcal { W } ^ { ( L ) } [ \mathbf { \Lambda } ] \oplus \mathcal { U } ^ { ( L ) } [ \mathbf { \Lambda } ] } \\ & { \Theta \mid \mathbf { \Lambda } ] : = \mathcal { W } ^ { ( 1 ) } [ \mathbf { \Lambda } ] \oplus \mathcal { U } ^ { ( 1 ) } [ \mathbf { \Lambda } ] \oplus \dots \oplus \mathcal { W } ^ { ( L ) } [ \mathbf { \Lambda } ] \oplus \mathcal { U } ^ { ( L ) } [ \mathbf { \Lambda } ] } \end{array}
$$

where,

$$
\begin{array} { r l r } & { } & { \mathbf { T } ^ { ( l ) } [ f ] : = \mathbb { R } ^ { d _ { l } \times f } , \mathbf { T } _ { b } ^ { ( l ) } [ f ] : = \mathbb { R } ^ { b \times d _ { l } \times f } } \\ & { } & { \mathcal { W } ^ { ( l ) } [ f ] : = \mathbb { R } ^ { d _ { l } \times d _ { l - 1 } \times f } , \mathcal { W } _ { b } ^ { ( l ) } [ f ] : = \mathbb { R } ^ { b \times d _ { l } \times d _ { l - 1 } \times f } } \\ & { } & { \mathcal { U } ^ { ( l ) } [ f ] : = \mathbb { R } ^ { d _ { l } \times f } , \mathcal { U } _ { b } ^ { ( l ) } [ f ] : = \mathbb { R } ^ { b \times d _ { l } \times f } } \end{array}
$$

Note that $\Gamma [ 2 ] = \mathbf { { \Gamma } } , \mathbf { { \Gamma } } , \mathbf { { \Gamma } } _ { b } [ 2 ] = \mathbf { { \Gamma } } _ { b } , \boldsymbol { \Theta } [ 1 ] = \boldsymbol { \Theta }$ and $\Theta _ { b } [ 1 ] = \Theta _ { b }$

# D Architecture Details

The following is a detailed description of each of the layers used in GradMetaNet.

# D.1 GradMetaNet

The positional encoding map. Similarly to Lim et al. [48], Zhou et al. [93], we use a positional encoding map $\mathrm { P E } : \Gamma _ { b } \to \Gamma _ { b } [ f ]$ that concatenates a layer identifier to neurons in intermediate layers and a neuron identifier to each neuron in the first and last layers, i.e.

$$
\begin{array} { r l } & { \mathrm { P E } ( \pmb { \mathfrak { g } } ^ { ( 0 ) } ) _ { i , j , : } = \left[ \pmb { \mathfrak { g } } _ { i , j , : } ^ { ( 0 ) } , \boldsymbol { e } _ { \mathrm { i n } } ( j ) \right] , } \\ & { \mathrm { P E } ( \pmb { \mathfrak { g } } ^ { ( l ) } ) _ { i , j , : } = \left[ \pmb { \mathfrak { g } } _ { i , j , : } ^ { ( l ) } , \boldsymbol { e } _ { \mathrm { l a y e r } } ( l ) \right] , \quad \mathrm { f o r } l = 1 , \ldots , L - 1 , } \\ & { \mathrm { P E } ( \pmb { \mathfrak { g } } ^ { ( L ) } ) _ { i , j , : } = \left[ \pmb { \mathfrak { g } } _ { i , j , : } ^ { ( L ) } , \boldsymbol { e } _ { \mathrm { o u t } } ( j ) \right] , } \end{array}
$$

where $[ \cdot , \cdot ]$ denotes concatenation along the feature axis. $e _ { \mathrm { i n } }$ and $e _ { \mathrm { o u t } }$ assign unique identifiers to each neuron in the input and output layers, respectively, and $e _ { \mathrm { l a y e r } }$ assigns unique identifiers to each hidden layer. We implement all encoding maps using sinusoidal positional encoding [80].

Gradient-set-to-gradient-set layers. $L _ { \Gamma _ { b } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] \to \Gamma _ { b } [ f _ { \mathrm { o u t } } ]$ are parametrized similarly to the interactions-across-sets layers introduced in Hartford et al. [31], and are implemented as

$$
L _ { { \bf { T } } _ { b } } \left( { \bf { g } } ^ { ( l ) } \right) _ { i , j ; } = M _ { 1 } { \bf { g } } _ { i , j ; } ^ { ( l ) } + M _ { 2 } \sum _ { i ^ { \prime } = 1 } ^ { b } { \bf { g } } _ { i ^ { \prime } , j ; } ^ { ( l ) } + M _ { 3 } \sum _ { l ^ { \prime } = 0 } ^ { L } \sum _ { j ^ { \prime } = 1 } ^ { d _ { l } } { \bf { g } } _ { i , j ^ { \prime } ; } ^ { ( l ^ { \prime } ) } + M _ { 4 } \sum _ { l ^ { \prime } = 0 } ^ { L } \sum _ { i ^ { \prime } = 1 } ^ { b } \sum _ { j ^ { \prime } = 1 } ^ { d _ { l ^ { \prime } } } { \bf { g } } _ { i ^ { \prime } , j ^ { \prime } ; } ^ { ( l ^ { \prime } ) } ,
$$

for learnable $M _ { 1 } , M _ { 2 } , M _ { 3 } , M _ { 4 } \in \mathbb { R } ^ { f _ { \mathrm { o u t } } \times f _ { \mathrm { i n } } }$ .

Gradient-set-to-gradient pooling layer. $L _ { \mathrm { P o o l } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] \to \Gamma [ f _ { \mathrm { o u t } } ]$ is implemented as

$$
L _ { \mathrm { P o o l } } ( \mathbf { { \pmb g } } ^ { ( l ) } ) _ { j ; \mathit { \Omega } } = M _ { 1 } \sum _ { i ^ { \prime } = 1 } ^ { b } \mathbf { { \pmb g } } _ { i ^ { \prime } , j ; \mathit { \Omega } } ^ { ( l ) } + M _ { 2 } \sum _ { l ^ { \prime } = 0 } ^ { L } \sum _ { i ^ { \prime } = 1 } ^ { b } \sum _ { j ^ { \prime } = 1 } ^ { d _ { l ^ { \prime } } } \mathbf { { \pmb g } } _ { i ^ { \prime } , j ^ { \prime } , \mathit { \Omega } } ^ { ( l ^ { \prime } ) } ,
$$

for learnable $M _ { 1 } , M _ { 2 } \in \mathbb { R } ^ { f _ { o u t } \times f _ { \mathrm { i n } } }$ .

Gradient-to-gradient layers. $L _ { \Gamma } : \Gamma [ f _ { \mathrm { i n } } ] \to \Gamma [ f _ { \mathrm { o u t } } ]$ are parameterized as equivariant DeepSets networks [91], and take the form

$$
L _ { \boldsymbol { \Gamma } } ( \boldsymbol { \mathfrak { g } } ^ { ( l ) } ) _ { i , : } = M _ { 1 } \mathfrak { g } _ { i , : } ^ { ( l ) } + M _ { 2 } \sum _ { l ^ { \prime } = 1 } ^ { L } \sum _ { i ^ { \prime } = 1 } ^ { d _ { l } } \mathfrak { g } _ { i ^ { \prime } , : } ^ { ( l ^ { \prime } ) } ,
$$

for learnable $M _ { 1 } , M _ { 2 } , \in \mathbb { R } ^ { f _ { \mathrm { o u t } } \times f _ { \mathrm { i n } } }$ .

Gradient-to-weight component. Similarly to the generalized product layer in Navon et al. [62], $L _ { \mathrm { P r o d } } : \mathbf { \Gamma } \Gamma [ f _ { \mathrm { i n } } ] \to \mathbf { \bar { \Theta } }$ applies a pointwise MLP to the features associated with the neurons connected to each weight, or in the case of biases, to the feature vectors corresponding to the respective neuron.

$$
\begin{array} { r } { { \cal W } _ { i , j } ^ { ( l ) } = \mathrm { M L P } _ { 1 } ( [ \pmb { \mathfrak { g } } _ { i , : } ^ { ( l ) } , \pmb { \mathfrak { g } } _ { j , : } ^ { ( l + 1 ) } ] ) , \pmb { \mathfrak { b } } _ { i } ^ { ( l ) } = \mathrm { M L P } _ { 2 } ( \pmb { \mathfrak { g } } _ { i , : } ^ { ( l ) } ) . } \end{array}
$$

# D.2 GradMetaNet++

Similarly to GradMetaNet, A GradMetaNe $^ { + + }$ model $\Phi$ comprises updates of different types: a positional encoding layer PE, gradient-set-to-gradient-set updates $U _ { \mathbf { r } _ { b } }$ , and a gradient-set-to-weight component $U _ { \mathrm { P r o d } }$ . A GradMetaNet+ $^ +$ model is parameterized as

$$
\begin{array} { r } { \Phi = { U _ { \mathrm { P r o d } } } \circ { U _ { \Gamma _ { b } } } ^ { ( k ) } \circ \cdots \circ { U _ { { \Gamma _ { b } } } } ^ { ( 1 ) } \circ \mathrm { P E } . } \end{array}
$$

We now describe each of these layers.

The positional encoding map. The positional encoding map used for GradMetaNet $^ { + + }$ is identical to the one used in GradMetaNet and described in Section 5.

Gradient-sets-to-gradient-set updates. $U _ { \Gamma _ { b } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] \to \Gamma _ { b } [ f _ { \mathrm { o u t } } ]$ Are attention variants of the $\boldsymbol { L } _ { \boldsymbol { \Gamma } _ { b } }$ layers described in Section 5. For a given $\pmb { \mathfrak { g } } \in \Gamma _ { b } [ f _ { \mathrm { i n } } ]$ in order to compute $U _ { \mathbf { r } _ { b } } ( \pmb { \mathfrak { g } } )$ we first compute set-wise attention, given by:

$$
\mathrm { A t t e n t i o n } _ { b } ^ { h } ( \pmb { \ 9 } ) _ { i , j ; \cdot } ^ { ( l ) } = \sum _ { j = 1 } ^ { b } \mathrm { s o f t m a x } \left( \frac { \langle M _ { Q } ^ { h } \pmb { \ 9 } _ { k , j ; \cdot } ^ { ( l ) } , M _ { K } ^ { h } \pmb { \ 9 } _ { i , j ; \cdot } ^ { ( l ) } \rangle } { \sqrt { f _ { \mathrm { i n } } } } \right) M _ { V } ^ { h } \pmb { \ 9 } _ { k , j ; \cdot } ^ { ( l ) } .
$$

$$
\mathrm { A t t e n t i o n } _ { b } ( \mathbf { g } ) _ { i , j ; \cdot } ^ { ( l ) } = M _ { O } [ \mathrm { A t t e n t i o n } _ { b } ^ { 1 } ( \mathbf { g } ) _ { i , j ; \cdot } ^ { ( l ) } , \dots , \mathrm { A t t e n t i o n } _ { b } ^ { H } ( \mathbf { g } ) _ { i , j ; \cdot } ^ { ( l ) } ]
$$

Here $\langle \cdot , \cdot \rangle$ denotes inner product and $M _ { K } ^ { h } , M _ { Q } ^ { h } , M _ { V } ^ { h } \ \in \ \mathbb { R } ^ { f _ { \mathrm { i n } } \times f _ { \mathrm { i n } } }$ are learnable matrices used in each attention head and $M _ { O } \in \mathbb { R } ^ { f _ { \mathrm { i n } } H \times f _ { \mathrm { o u t } } }$ is a final aggregation linear layer. We then compute gradient-wise attention, given by:

$$
\mathrm { A t t e n t i o n } _ { g } ^ { h } ( \pmb { \ 9 } ) _ { i , j ; \pmb { \imath } } ^ { ( l ) } = \sum _ { l ^ { \prime } = 0 } ^ { L } \sum _ { k = 1 } ^ { d _ { l ^ { \prime } } } \mathrm { s o f t m a x } \left( \frac { \langle M _ { Q } ^ { h } \pmb { \ 9 } _ { i , k ; \cdot } ^ { ( l ^ { \prime } ) } , M _ { K } ^ { h } \pmb { \ 9 } _ { i , j ; \cdot } ^ { ( l ) } \rangle } { \sqrt { f _ { \mathrm { i n } } } } \right) M _ { V } ^ { h } \pmb { \ 9 } _ { i , k ; \cdot } ^ { ( l ^ { \prime } ) } .
$$

$$
\mathrm { A t t e n t i o n } _ { g } ( \mathbf { \pmb { \mathsf { g } } } ) _ { i , j ; \cdot } ^ { ( l ) } = M _ { O } [ \mathrm { A t t e n t i o n } _ { g } ^ { 1 } ( \mathbf { \pmb { \mathsf { g } } } ) _ { i , j ; \cdot } ^ { ( l ) } , \dots , \mathrm { A t t e n t i o n } _ { g } ^ { H } ( \mathbf { \pmb { \mathsf { g } } } ) _ { i , j ; \cdot } ^ { ( l ) } ]
$$

Here we slightly abuse notation and denote by $M _ { K } ^ { h } . M _ { Q } ^ { h } , M _ { V } ^ { h } \in \mathbb { R } ^ { f _ { \mathrm { i n } } \times f _ { \mathrm { i n } } }$ , $M _ { O } \in \mathbb { R } ^ { f _ { \mathrm { i n } } H \times f _ { \mathrm { o u t } } }$ learnable matrices different from those in equations 36 and 37. finally, the value of $U _ { \mathbf { r } _ { b } } ( \pmb { \mathfrak { g } } )$ is given by

$$
U _ { \mathbf { T } _ { b } } ( \mathbf { \pmb { \mathsf { g } } } ) _ { i , j , : } ^ { ( l ) } = \mathrm { M L P } ( \mathbf { \pmb { \mathsf { g } } } _ { i , j , : } ^ { ( l ) } + \mathrm { A t t e n t i o n } _ { b } ( \mathbf { \pmb { \mathsf { g } } } ) _ { i , j , : } ^ { ( l ) } + \mathrm { A t t e n t i o n } _ { g } ( \mathbf { \pmb { \mathsf { g } } } ) _ { i , j , : } ^ { ( l ) } ) .
$$

Gradient-batch-to-weight update. As GradMetaNet+ $^ +$ prioritizes empirical improvements over computational efficiency, we directly use a gradient-batch-to-weight update, which we found to yield better performance.

The gradient-to-weight mapping, $U _ { \mathrm { P r o d } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] \to \Theta$ , applies a pointwise MLP to the feature vectors associated with the neurons connected to each weight in every element of the batch. In the case of biases, the MLP is applied to the feature vectors corresponding to the respective neuron. Finally, the results are summed across the batch. Formally, this can be expressed by $U _ { \mathrm { P r o d } } ( { \pmb { \mathsf { g } } } ) =$ $( W _ { 1 } , \dot { b } _ { 1 } \dots , W _ { L } , b _ { L } )$ where:

$$
( \pmb { W } _ { l } ) _ { i , j } = \sum _ { k = 1 } ^ { b } \mathrm { M L P } _ { 1 } ( [ \pmb { \mathsf { g } } _ { k , i , : } ^ { ( l ) } , \ \pmb { \mathsf { g } } _ { k , j , : } ^ { ( l + 1 ) } ] ) , ( \pmb { b } _ { l } ) _ { i } = \sum _ { k = 1 } ^ { b } \mathrm { M L P } _ { 2 } ( \pmb { \mathsf { g } } _ { k , i , : } ^ { ( l ) } ) .
$$

# D.3 Invariant GradMetaNet.

In some cases (e.g. evaluating influence functions) we want GradMetaNet to output a single invariant vector $\in \mathbb { R } ^ { f _ { \mathrm { o u t } } }$ rather than a parameter vector $\mathbf { \Sigma } \in \Theta$ . In this case we replace the $L _ { \mathrm { P r o d } }$ component described in Section 5 with a $L _ { \mathrm { { V e c } } }$ layer described below, For an element $\pmb { \mathfrak { g } } \in \mathbf { { T } } [ f _ { \mathrm { i n } } ]$ ,

$$
L _ { \mathrm { V e c } } ( \mathbf { \vec { g } } ) = M \sum _ { l ^ { \prime } = 1 } ^ { L } \sum _ { i ^ { \prime } = 1 } ^ { d _ { l } } \mathbf { g } _ { i ^ { \prime } , : } ^ { ( l ^ { \prime } ) } .
$$

Where $M \in \mathbb { R } ^ { f _ { \mathrm { o u t } } \times f _ { \mathrm { i n } } }$ is a learnable matrix. This results in invariant vector outputs.

# D.4 Computational Complexity.

We analyze the space and runtime complexity of GradMetaNet and GradMetaNet $^ { + + }$ , comparing them to alternative approaches. Throughout this discussion, we denote by $P$ the number of parameters in the underlying MLP $f _ { \theta }$ , whose gradients are being processed, and denote the number of neurons by $N$ . Since the gradient-batch-to-gradient-batch update is the most computationally intensive component in both architectures, we focus our analysis on this operation.

GradMetaNet. The gradient-batch-to-gradient-batch update in GradMetaNet consists of a stack of layers $L _ { \Gamma _ { b } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] { \stackrel { - } { \to } } \Gamma _ { b } [ f _ { \mathrm { o u t } } ]$ , as defined in Section 5. Each of these layers has both space and runtime complexity of $O ( N \cdot b \cdot f _ { \mathrm { i n } } \cdot f _ { \mathrm { o u t } } )$ . Thus, assuming a fixed hidden dimension and number of layers, GradMetaNet has a complexity of $O ( N \cdot b )$ .

Gradient concatenation and averaging in weight space. Both gradient concatenation and averaging methods process sets of gradients by utilizing weight-space architectures, such as those introduced by Lim et al. [48], Navon et al. [61]. These architectures employ layers $L _ { w } : \Theta [ f _ { \mathrm { i n } } ] \to \Theta [ f _ { \mathrm { o u t } } ]$ with time and space complexity $O ( P \cdot f _ { \mathrm { i n } } \cdot f _ { \mathrm { o u t } } )$ .

In the concatenation approach, gradients are concatenated, producing an input element in $\Theta [ b ]$ , resulting in an overall complexity of $O ( P \cdot b )$ for a fixed hidden dimension and number of layers. This approach scales poorly compared to GradMetaNet when $b \cdot P > b \cdot N$ . In contrast, the averaging approach reduces gradients to a single representation in $\Theta [ 1 ]$ , yielding a complexity of $O ( P )$ . However, this method is also suboptimal in the overparameterized regime $( P > b \cdot N )$ . In addition, even in cases where the batch size is sufficiently large such that $P < b \cdot N$ , gradient-averaging methods may still be suboptimal due to their expressivity limitations (see Section 6).

GradMetaNet++. The gradient-batch-to-gradient-batch update in GradMetaNet+ $^ +$ is implemented using a stack of layers $\tilde { U _ { \Gamma _ { b } } } : \Gamma _ { b } [ f _ { \mathrm { i n } } ] \to \Gamma _ { b } [ \bar { f } _ { \mathrm { o u t } } ]$ , as detailed in Appendix D.2. Each layer has a time complexity of $O ( ( N ^ { 2 } \cdot b + b ^ { 2 } \cdot N ) \cdot f _ { \mathrm { i n } } \cdot f _ { \mathrm { o u t } } )$ and can be designed to achieve a space complexity of $O ( N \cdot b \cdot f _ { \mathrm { i n } } \cdot f _ { \mathrm { o u t } } )$ . While these layers have the highest time complexity among the approaches considered so far, their space complexity remains efficient. Moreover, constructing an attention-based variant for weight-space architectures would scale quadratically with $P$ , making it far less practical in terms of scalability.

# E Theory

In this section, we provide proofs and further discussion for the results presented in Section 6. Throughout this section, we use $\nabla _ { i }$ to denote gradients of the networks computed on a single datapoint.

# E.1 Importance of Processing Collections of Gradients

In Section 6, we discuss the expressivity limitations of processing the gradient of the average loss on the batch compared to the collection of gradients at each of the datapoints. In this section, we formalize these limitations. We start with some notation and definitions. As we saw in Appendix A.3, the FIM can be computed using gradients on individual datapoints. Given a set of such gradients $\mathcal { G } = \{ \nabla _ { 1 } , \ldots , \nabla _ { b } \}$ , the FIM computed using the gradients in $\mathcal { G }$ is denoted by $F _ { \mathcal { G } }$ . As we saw in the main text, $\mathcal { G }$ can be thought of as an element of $\Theta _ { b }$ .

Definition E.1. Let $\pmb { \Phi } : \Theta \times \Theta _ { b }  \Theta$ be a function whose inputs are parameters $\pmb \theta$ and a set of gradients $\mathcal { G } = \{ \nabla _ { 1 } , \ldots , \nabla _ { b } \}$ . We say that $\Phi$ non-trivially depends on the FIM if for some function $\Psi : ( \Theta \otimes \Theta ) \times \Theta \times \Theta \to \Theta$ ,

$$
\Phi \left( \pmb { \theta } , \mathcal { G } \right) = \Psi \left( F _ { \mathcal { G } } , \pmb { \theta } , \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \nabla _ { i } \right)
$$

and there exists a pair of inputs $\pmb { \theta }$ , $\mathcal { G } = \{ \nabla _ { 1 } , \ldots , \nabla _ { b } \}$ and $\pmb { \theta } ^ { \prime }$ , $\mathcal { G } ^ { \prime } = \{ \nabla _ { 1 } ^ { \prime } , \ldots , \nabla _ { b } ^ { \prime } \}$ where $\mathcal { G }$ and $\mathcal { G } ^ { \prime }$ are admissible gradient sets 3 and such that $\pmb \theta = \pmb \theta ^ { \prime }$ , $\begin{array} { r } { \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \nabla _ { i } = \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \nabla _ { i } ^ { \prime } } \end{array}$ but

$$
\boldsymbol { \Phi } \left( \boldsymbol { \theta } , \boldsymbol { \mathcal { G } } \right) = \boldsymbol { \Psi } \left( F _ { \mathcal { G } } , \boldsymbol { \theta } , \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \boldsymbol { \nabla } _ { i } \right) \neq \boldsymbol { \Psi } \left( F _ { \mathcal { G } ^ { \prime } } , \boldsymbol { \theta } ^ { \prime } , \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \boldsymbol { \nabla } _ { i } ^ { \prime } \right) = \boldsymbol { \Phi } \left( \boldsymbol { \theta } ^ { \prime } , \boldsymbol { \mathcal { G } } ^ { \prime } \right) .
$$

Many commonly used functions over sets of gradients non-trivially depend on the FIM. Before providing such examples, we first state the following trivial proposition.

Proposition E.2. Let $\pmb { \Phi } : \Theta \times \Theta _ { b }  \Theta$ be a function that non-trivially depends on the FIM. There exist an $\epsilon > 0$ such that for any continuous function $\pmb { \Lambda } : \Theta \times \Theta  \Theta$ it holds that:

$$
\operatorname* { m a x } _ { \pmb { \theta } , \pmb { \mathscr { G } } } \left\| \Phi \left( \pmb { \theta } , \pmb { \mathcal { G } } \right) - \Lambda \left( \pmb { \theta } , \frac { 1 } { b } \sum \nabla _ { i } \right) \right\| > \epsilon .
$$

In other words, functions that non-trivially depend on the FIM cannot be approximated (in the $\ell _ { \infty }$ -sense) by continuous functions that rely only on the average gradient.

Proof. The proof follows trivially from Definition E.1. Let $\pmb \theta$ , $\mathcal { G } = \{ \nabla _ { 1 } , \ldots , \nabla _ { b } \}$ and $\pmb { \theta } ^ { \prime }$ , $\mathcal { G } ^ { \prime } =$ $\big \{ \nabla _ { 1 } ^ { \prime } , \ldots , \nabla _ { b } ^ { \prime } \big \}$ be a pair of inputs such that $\pmb \theta = \pmb \theta ^ { \prime }$ and $\begin{array} { r } { \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \nabla _ { i } = \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \nabla _ { i } ^ { \prime } } \end{array}$ , but

$$
\Phi \left( \theta , \mathcal { G } \right) \neq \Phi \left( \theta ^ { \prime } , \mathcal { G } ^ { \prime } \right)
$$

For any $\pmb { \Lambda } : \Theta \times \Theta  \Theta$ we have

$$
\Lambda \left( \theta , \frac { 1 } { b } \sum \nabla _ { i } \right) = \Lambda \left( \theta ^ { \prime } , \frac { 1 } { b } \sum \nabla _ { i } ^ { \prime } \right) .
$$

Therefore, if we choose $0 < \epsilon < 2 | | \Phi ( \theta , \mathcal { G } ) - \Phi ( \theta ^ { \prime } , \mathcal { G } ^ { \prime } ) | |$ we have

$$
\Phi ( \theta , \mathcal { G } ) - \Lambda \left( \theta , \frac { 1 } { b } \sum \nabla _ { i } \right) \| + \| \Phi ( \theta ^ { \prime } , \mathcal { G } ^ { \prime } ) - \Lambda \left( \theta ^ { \prime } , \frac { 1 } { b } \sum \nabla _ { i } ^ { \prime } \right) \| \ge \| \Phi ( \theta , \mathcal { G } ) - \Phi ( \theta ^ { \prime } , \mathcal { G } ^ { \prime } ) \| > 2 \epsilon .
$$

This implies that either $\begin{array} { r } { \| \Phi ( \theta , \mathcal { G } ) - \Lambda \left( \theta , \frac { 1 } { b } \sum \nabla _ { i } \right) \| > \epsilon } \end{array}$ or $\begin{array} { r l } { \| \Phi ( \pmb { \theta } ^ { \prime } , \mathcal { G } ^ { \prime } ) - \Lambda \left( \pmb { \theta } ^ { \prime } , \frac { 1 } { b } \sum \nabla _ { i } ^ { \prime } \right) \| } & { { } } \end{array}$ and so

$$
\operatorname* { m a x } _ { \pmb { \theta } , \mathcal { G } } \lVert \Phi ( \pmb { \theta } , \mathcal { G } ) - \Lambda \left( \theta , \frac { 1 } { b } \sum \nabla _ { i } \right) \rVert > \epsilon
$$

completing the proof.

We want to show that the computation of the natural gradient and the OBD/OBS pruning saliency scores non-trivially depends on the FIM. To do so, we first formally define these computations as functions over $\Theta _ { b }$ .

Definition E.3 (Natural gradient map). The natural gradient map $\pmb { \Phi } _ { \mathrm { n a t } } : \Theta \times \Theta _ { b }  \Theta$ is defined by

$$
\Phi _ { \mathrm { n a t } } ( \nabla , \mathcal { G } ) = ( F _ { \mathcal { G } } + \epsilon \pmb { I } ) ^ { - 1 } \nabla ,
$$

where $\pmb { I }$ is the identity matrix and $\epsilon > 0$ is a damping factor. These are added since, while positivedefinite, the FIM is not guaranteed to be invertible.

Definition E.4 (OBD/OBS pruning saliency maps). The OBD saliency map $\Phi _ { \mathrm { O B D } } : \Theta \times \Theta _ { b } \to \Theta$ is defined by

$$
\Phi _ { \mathrm { O B D } } ( \pmb { \theta } , \mathcal { G } ) : = \pmb { \theta } ^ { 2 } \odot \mathrm { d i a g } ( \pmb { F } _ { \mathcal { G } } ) .
$$

The OBS saliency map $\Phi _ { \mathrm { O B S } } : \Theta \times \Theta _ { b } \to \Theta$ is defined by

$$
\Phi _ { \mathrm { O B S } } ( \pmb \theta , \mathcal { G } ) : = \pmb \theta ^ { 2 } \oslash \mathrm { d i a g } ( ( \pmb F _ { \mathcal { G } } + \epsilon \pmb I ) ^ { - 1 } ) .
$$

We now show that both the natural gradient map and the OBD/OBS pruning saliency maps nontrivially depend on the FIM.

Proposition E.5. The maps $\Phi _ { \mathrm { n a t } }$ , $\Phi _ { \mathrm { O B D } }$ , and $\Phi _ { \mathrm { O B S } }$ non-trivially depend on the FIM.

Proof. To start, we assume that $f _ { \theta }$ is a single-layer MLP, i.e., a linear map from the input space $\mathbb { R } ^ { n }$ to the output space $\mathbb { R }$ . The proof can be extended to deeper MLPs by composing the linear map with an MLP that implements the identity function. Given a batch of datapoints $\mathcal { D } = \{ ( \pmb { x } _ { 1 } , \pmb { y } _ { 1 } ) , \dots , ( \pmb { x } _ { N } , \pmb { y } _ { N } ) \} \subset \mathbb { R } ^ { n } \times \mathbb { R }$ , the gradients of the output are

$$
\nabla _ { i } = \nabla _ { \pmb \theta } \pmb f _ { \pmb \theta } ( \pmb x _ { i } ) = \pmb x _ { i } .
$$

Thus, as discussed in Appendix A.3, the FIM on $\mathcal { G } = \{ \nabla _ { 1 } , \ldots , \nabla _ { n } \}$ can be computed as

$$
\pmb { F } _ { \mathcal { G } } = \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \pmb { x } _ { i } \pmb { x } _ { i } ^ { \top } .
$$

We begin by showing that $\Phi _ { \mathrm { n a t } }$ non-trivially depends on the FIM. This is equivalent to showing that there exist two choices $B = \{ ( { \pmb x } _ { 1 } , { \pmb y } _ { 1 } ) , . . . , ( { \pmb x } _ { b } , { \pmb y } _ { b } ) \}$ , $\boldsymbol { B } ^ { \prime } = \{ ( \boldsymbol { x } _ { 1 } ^ { \prime } , \pmb { y } _ { 1 } ^ { \prime } ) , . . . , ( \pmb { x } _ { b } ^ { \prime } , \pmb { y } _ { b } ^ { \prime } ) \}$ with corresponding gradients $\mathcal { G } = \{ \nabla _ { 1 } , \ldots , \nabla _ { b } \}$ , $\mathcal { G } ^ { \prime } = \{ \nabla _ { 1 } ^ { \prime } , \ldots , \nabla _ { b } ^ { \prime } \}$ such that $\begin{array} { r } { \frac { 1 } { b } \sum _ { i = 1 } ^ { b } \nabla _ { i } = \frac { 1 } { b } \nabla _ { i } ^ { \prime } } \end{array}$ but, for some gradient $\nabla$ ,

$$
( \pmb { F } _ { \mathcal { G } } + \epsilon \pmb { I } ) ^ { - 1 } \nabla \neq ( \pmb { F } _ { \mathcal { G } } + \epsilon \pmb { I } ) ^ { - 1 } \nabla .
$$

We now construct such $\boldsymbol { B }$ and $B ^ { \prime }$ , but emphasize that this is only one of many possible ways to construct such an example. First, take $\bar { \mathcal { D } _ { n } } = \{ ( \pmb { x } _ { 1 } , \pmb { y } _ { 1 } ) , \dotsc , ( \dot { \pmb { x } _ { n } } , \pmb { y } _ { n } ) \}$ such that $\{ { \pmb x } _ { i } \} _ { i = 1 } ^ { n }$ is an orthonormal basis, meaning $\pmb { x } _ { i } ^ { \top } \pmb { x } _ { j } = \delta _ { i , j }$ . This means that FIM is the identity

$$
F _ { \mathcal { G } } = \frac { 1 } { n } \sum _ { i = 1 } ^ { n } x _ { i } \pmb { x } _ { i } ^ { \top } = I .
$$

Thus,

$$
( \pmb { F } _ { \mathcal { G } } + \epsilon \pmb { I } ) ^ { - 1 } = \mathrm { d i a g } ( ( 1 + \epsilon ) ^ { - 1 } , \dots , ( 1 + \epsilon ) ^ { - 1 } ) .
$$

Now, define $\mathcal { D } _ { n } ^ { \prime } = \{ ( \boldsymbol { x } _ { 1 } ^ { \prime } , \boldsymbol { y } _ { 1 } ^ { \prime } ) , \ldots , ( \boldsymbol { x } _ { n } ^ { \prime } , \boldsymbol { y } _ { n } ^ { \prime } ) \} _ { i = 1 } ^ { b }$ such that $\pmb { x } _ { 1 } ^ { \prime } = 2 \pmb { x } _ { 1 } , . . . , \pmb { x } _ { n } ^ { \prime } = 2 \pmb { x } _ { n }$ . The FIM in this case is

$$
F _ { \mathcal { G } ^ { \prime } } = 4 I
$$

and

$$
( F _ { \mathscr G ^ { \prime } } + \epsilon I ) ^ { - 1 } = \mathrm { d i a g } ( ( 4 + \epsilon ) ^ { - 1 } , \ldots , ( 4 + \epsilon ) ^ { - 1 } ) .
$$

Therefore, for any non-zero gradient $\nabla$ we have

$\Phi _ { \mathrm { n a t } } ( \nabla , \mathcal { G } ) = ( F _ { \mathcal { G } } + \epsilon ) ^ { - 1 } \nabla = ( 1 + \epsilon ) ^ { - 1 } \nabla \neq ( 4 + \epsilon ) ^ { - 1 } \nabla = ( F _ { \mathcal { G } ^ { \prime } } + \epsilon ) ^ { - 1 } \nabla = \Phi _ { \mathrm { n a t } } ( \nabla , \mathcal { G } ^ { \prime } )$ (60) This proves $\Phi _ { \mathrm { n a t } }$ non-trivially depends on the FIM. To see that $\Phi _ { \mathrm { O B D } }$ and $\Phi _ { \mathrm { O B S } }$ non-trivially depends on the FIM, take $\mathcal { D } _ { n }$ and $\mathcal { D } _ { n }$ as before, and choose any non-zero $\pmb \theta$ .

The next proposition now follows from Propositions E.2 and E.5.

Proposition E.6. $\Phi _ { \mathrm { n a t } }$ , $\Phi _ { \mathrm { O B D } }$ , and $\Phi _ { \mathrm { O B S } }$ cannot be approximated (in the $\ell _ { \infty }$ sense) by continuous functions that rely only on the average gradient.
