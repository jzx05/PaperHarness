# 3 Methods

## Figure caption (what the figure must convey)

Figure 2: The RBFN pipeline for 3D RNA inverse design. A. The 3D structure of RNA can be split into the splicing of individual nucleotide structures. For each individual nucleotide, using geometric algebra, it can simultaneously be interpreted as group elements (0-vector, 1-vector, 2-vector, 3-vector). The structure of nucleotides is derived from [26]. B. The framework of RBFN. RBFN uses Geometric Algebra GNN as the backbone network, and learns the sequence distribution alignment under the RNA backbone structure through the Bayesian Flow Network. The entire update process uses KL to align the sender distribution and the receiver distribution.

## Method section

# 3 Methods

We propose a geometric algebra-enhanced Bayesian Flow Network for learning the sequence distribution under the condition of the structure, enabling sequence design given the three-dimensional structure of the RNA backbone. The proposed method is an extension of the Bayesian Flow Network. We use a geometric algebra-enhanced graph neural network to enhance the modeling of RNA three-dimensional structures. At the same time, based on the characteristics of the Bayesian Flow Network, we directly learn the sequences distribution correspondence for structures. In addition, based on the characteristics of RNA sequences, we propose a time-step sampling method to better train the Bayesian Flow Network.

# 3.1 Geometric Algebra GNN for RNA Three-Dimensional Structure Modeling

As shown in the top of Figure 2, based on the three-dimensional structure of RNA, we isolate each nucleotide as a structural unit. For nucleotide $i$ , the phosphate atom $( \mathrm { P } _ { i } )$ , $\mathbf { C } \boldsymbol { 4 } ^ { \bullet }$ atom of ribose, glycosidic bond atom (N1 for pyrimidines or N9 for purines), and the $_ 5 '$ adjacent phosphate $( \mathrm { P } _ { i - 1 } )$ form a tetrahedral geometry. Using these four atomic coordinates $\{ \vec { \pmb { x } } _ { i } ^ { ( \mathrm { P } ) } , \vec { \pmb { x } } _ { i } ^ { ( \mathrm { \bar { C } 4 ^ { \prime } } ) } , \vec { \pmb { x } } _ { i } ^ { ( \mathrm { \bar { N } 1 / N 9 } ) } , \vec { \pmb { x } } _ { i - 1 } ^ { ( \mathrm { P } ) } \}$ , we construct a multivector $\mathbf { M } _ { i } \in \mathbb { G } _ { 3 , 0 , 0 }$ , where: (1) the 0-vector encodes $\mathrm { P } _ { i } { \mathrm { - C } } 4 ^ { \cdot }$ distance; (2) 1-vectors represent bond directions (e.g., $\vec { \pmb { x } } _ { i } ^ { \mathrm { ( P ) } } - \vec { \pmb { x } } _ { i } ^ { \mathrm { ( C 4 ^ { \prime } ) } } )$ ; (3) 2-vectors capture oriented planes (e.g., $\mathrm { P } _ { i - 1 } { \bf - P } _ { i } { \bf - C } 4 ^ { , }$ plane); (4) the 3-vector represents the tetrahedron’s oriented volume. Next, we construct a nucleotide graph where node $i$ is positioned at $\vec { \pmb { x } } _ { i } ^ { ( \mathrm { P } ) } \in \mathbb { R } ^ { 3 }$ , and edges connect to the 32 nearest neighbors (selected to cover 1 helical turn in A-form RNA, 11Å radius). We expand on [24, 27] by integrating geometric algebra operations into GNN message passing: scalar features in $_ { s }$ store 0-vector components, while vector neurons process 1/2/3-vector components for SE(3)-equivariant updates. Specifically, the architecture comprises an encoder that processes multivector features through $L$ geometric algebra GNN layers, and a decoder that predicts nucleotide identities from the learned representations. Due to

RNA’s conformational diversity, we implement a multi-state encoder following [24], which processes ensembles of backbone conformations to capture structural variability.

For an RNA structure with $m$ conformations and $n$ nodes, consider this structure as multiple graphs, i.e., $\{ \mathcal { G } ^ { ( 1 ) } , \ldots , \mathcal { G } ^ { ( m ) } \}$ . For each conformation graph ${ \mathcal G } ^ { ( c ) } = ( A ^ { ( c ) } , S ^ { ( c ) } , \vec { X } ^ { ( c ) } )$ where $c \in \{ 1 , \ldots , \bar { m } \}$ , it contains scalar features, namely the index and sequence representation of nucleotides in RNA $S \in \mathbb { R } ^ { n \times m \times f }$ , and vector features $\vec { X } \in \mathbb { R } ^ { n \times m \times f ^ { \prime } \times 3 }$ : (a) the forward and backward unit vectors along the backbone from the $5 '$ end to the $_ { 3 } ,$ end, $( \vec { \pmb { x } } _ { i + 1 } - \vec { \pmb { x } } _ { i }$ and $\vec { \pmb { x } } _ { i } - \vec { \pmb { x } } _ { i - 1 } )$ ; and (b) the unit vectors, distances, angles, and torsions from each $\mathbf { C } \boldsymbol { 4 } ^ { \bullet }$ to the corresponding $\mathrm { \bf P }$ and N1/N9. The edge features $\{ A ^ { ( 1 ) } , \ldots , \bar { A } ^ { ( m ) } \}$ from node $j$ to $i$ are initialized as follows: (a) the unit vector from the source node to the target node, $\vec { \pmb { x } } _ { j } - \vec { \pmb { x } } _ { i }$ ; (b) the distance in three-dimensional space, $\| \vec { \pmb x } _ { j } - \vec { \pmb x } _ { i } \| _ { 2 }$ , encoded by 32 radial basis functions; and (c) the distance along the backbone, $j - i$ , encoded by 32 sine-position encodings, and finally represented as $\vec { V } ^ { ( c ) } \in \mathbb { R } ^ { n \times n \times f ^ { \prime } \times 3 }$ . The geometric algebra feature ${ \mathfrak { q } } ( { \mathbf { v } } )$ is obtained based on the three-dimensional coordinate relationships. For a multivector $\mathbf { v } = s + { \vec { v } } + \mathbf { b } + t \mathbf { I }$ where $s$ is scalar, $\vec { v }$ vector, b bivector, and $t \mathbf { I }$ pseudoscalar components, the quadratic form is $\mathfrak { q } ( \mathbf { v } ) = s ^ { 2 } + \| \vec { v } \| ^ { 2 } - \| \mathbf { b } \| ^ { 2 } - t ^ { 2 }$ in $\mathbb { G } _ { 3 , 0 , 0 }$ . Following [28, 27], an MVP-style message passing layer is defined as:

$$
\begin{array} { c } { { \displaystyle { \bf v } _ { i j } ^ { l } = \phi _ { e } \left( [ { \bf v } _ { i } ^ { l } , { \bf v } _ { j } ^ { l } ] \right) } } \\ { { \displaystyle s _ { i j } ^ { l } = \phi _ { e } \left( [ s _ { i } ^ { l } , s _ { j } ^ { l } ] \right) } } \\ { { \displaystyle ( s _ { i j } ^ { l ^ { \prime } } , { \bf v } _ { i j } ^ { l ^ { \prime } } ) = \left( \mathrm { M V P - G P } _ { e } \circ \mathrm { M V P - L i n } _ { e } \right) \left( s _ { i j } ^ { l } , { \bf v } _ { i j } ^ { l } \right) } } \\ { { \displaystyle ( s _ { i } ^ { l ^ { \prime } } , { \bf v } _ { i } ^ { l ^ { \prime } } ) = \frac { 1 } { \sqrt { | { \cal { M } } _ { i } | } } \sum _ { j \in { \cal N } _ { i } } s _ { i j } ^ { l ^ { \prime } } , \frac { 1 } { \sqrt { | { \cal { M } } _ { i } | } } \sum _ { j \in { \cal N } _ { i } } { \bf v } _ { i j } ^ { l ^ { \prime } } } } \\ { { \displaystyle ( s _ { i } ^ { l + 1 } , { \bf v } _ { i } ^ { l + 1 } ) = \left( \mathrm { M V P - G P } _ { v } \circ \mathrm { M V P - L i n } _ { v } \right) \left( [ s _ { i } ^ { l } , s _ { i } ^ { l ^ { \prime } } ] , [ { \bf v } _ { i } ^ { l } , { \bf v } _ { i } ^ { l ^ { \prime } } ] \right) } } \end{array}
$$

Details can be found at Appendix B.1.

# 3.2 Bayesian Flow Networks for RNA Generation

The overall architecture of RBFN is shown in Figure 2. Before training, we define a uniform prior over the 4 RNA nucleotides: $p _ { 0 } ( \pmb { y } ) = \mathrm { C a t e g o r i c a l } ( \pmb { y } | \pi _ { 0 } )$ with $\pi _ { 0 } \stackrel { \textstyle - } { = } [ 1 / 4 , 1 / 4 , 1 / 4 , 1 / 4 ] ^ { \top }$ . During training, for each RNA backbone graph $\mathcal { G } ^ { ( c ) } = ( A ^ { ( c ) } , S ^ { ( c ) } , \vec { V } ^ { ( c ) } )$ with $n$ nucleotides, the forward process corrupts the ground-truth sequence $\pmb { y } ^ { * } \in \{ 1 , 2 , 3 , 4 \} ^ { n }$ to a noisy version $\mathbf { \mathscr { y } } _ { t }$ at time $t \sim \mathcal { U } [ 0 , 1 ]$ via:

$$
q _ { t } ( \pmb { y } _ { t } | \pmb { y } ^ { * } ) = \prod _ { i = 1 } ^ { n } \left[ ( 1 - \alpha _ { t } ) \delta _ { \pmb { y } _ { t i } , \pmb { y } _ { i } ^ { * } } + \alpha _ { t } \pi _ { 0 , \pmb { y } _ { t i } } \right]
$$

where $\alpha _ { t } = t$ is the noise level, and $\delta$ is the Kronecker delta. The sender distribution is modeled by a geometric algebra GNN that takes as input: (1) the noisy sequence representation $S _ { t } \in \mathbb { R } ^ { n \times 4 }$ (one-hot of ${ \mathbf { } } _ { \mathbf { } } \mathbf { \psi } _ { \mathbf { } } \mathbf { _ { } } \mathbf { \psi } _ { \mathbf { } } \mathbf { _ { } } \mathbf { \psi } _ { \mathbf { } } \mathbf { _ { } } \mathbf { \psi } _ { \mathbf { } } \mathbf { _ { } } \mathbf { \psi } _ { \mathbf { } } \mathbf { _ { } } \mathbf { \psi } _ { \mathbf { } } \mathbf { _ { } } \mathbf { \psi } _ { \mathbf { } \psi } \mathbf { _ { } } \textbf { } \psi _ { } \psi _ { } \left. \textbf { } \psi _ { } \mathbf { } \psi _ { } \textbf { } \right.$ ), and (2) structural features from $\mathcal G ^ { ( c ) }$ . The network outputs logits $z = \mathrm { G N N } _ { \theta } ( S _ { t } , \mathcal { G } ^ { ( c ) } , t )$ , which parameterize the receiver distribution:

$$
p _ { \theta } ( \pmb { y } ^ { * } | \pmb { y } _ { t } , \pmb { \mathcal { G } } ^ { ( c ) } ) = \prod _ { i = 1 } ^ { n } \mathbf { C a t e g o r i c a l } \left( \pmb { y } _ { i } ^ { * } \mid \mathrm { s o f t m a x } ( z _ { i } ) \right)
$$

The training objective minimizes the KL divergence between true and predicted reverse processes:

$$
\mathcal { L } ( \theta ) = \mathbb { E } _ { t , y ^ { * } , y _ { t } } \left[ \sum _ { i = 1 } ^ { n } { \mathrm { K L } } \left( q _ { t } ( \cdot | y _ { i } ^ { * } ) \| \operatorname { s o f t m a x } ( z _ { i } ) \right) \right]
$$

At inference, starting from $y _ { 1 } \sim p _ { 0 }$ , we iteratively sample ${ \mathbf { } } _ { \mathbf { } } \mathbf { \mathbf { } } _ { \mathbf { } } \mathbf { \mathbf { } } _ { \mathbf { } } \mathbf { \mathbf { } } _ { \mathbf { } } \mathbf { \mathbf { } } _ { \mathbf { } } \mathbf { \mathbf { } } _ { \mathbf { } } \mathbf { \mathbf { } } _ { \mathbf { } } \mathbf { \mathbf { } } _ { \mathbf { } } \mathbf { \Xi } _ { \mathbf { } } \mathbf { \Lambda } _ { \mathbf { } } \mathbf { \Lambda } _ { \mathbf { } } \textbf { } _ { \mathbf { } } \textbf { } \textbf { } _ { \mathrm { } }$ from $p _ { \theta } ( \pmb { y } ^ { * } | \pmb { y } _ { t + \Delta t } , \pmb { \mathcal { G } } ^ { ( c ) } )$ to generate the final sequence $\hat { \mathbf { y } } = \pmb { y } _ { 0 }$ . The geometric algebra features (0-3-vectors from tetrahedral geometries) are integrated into the GNN’s vector neuron layers to preserve SE(3)-equivariance during message passing.

The Bayesian update function can be expressed as $\begin{array} { r } { \pmb { S } \left( \Psi _ { i - 1 } , \mathbf { y } , \alpha \right) = \frac { e ^ { \mathbf { y } } \Psi _ { i - 1 } } { \sum _ { k = 1 } ^ { K } e ^ { \mathbf { y } _ { k } \left( \Psi _ { i - 1 } \right) _ { k } } } } \end{array}$

$$
p _ { F } ( \Psi ^ { S _ { t } } \mid \mathbf { h } _ { t } ; t ) = \underset { \mathcal { N } \left( \mathbf { y ^ { S _ { t } } } \mid \beta ( t ) \left( K \mathbf { e _ { h _ { t } } } - \mathbf { 1 } \right) , \beta ( t ) K \mathbf { I } \right) } { \mathbb { E } } \delta ( \Psi ^ { S _ { t } } - \mathrm { s o f t m a x } ( \mathbf { y ^ { S _ { t } } } ) )
$$

With the help of the geometric algebra GNN $\Psi$ , the output distribution can be obtained through the following expressions:

$$
p _ { O } ^ { ( d ) } ( k \mid \Psi ^ { g } ; t ) = \Big ( \mathrm { s o f t m a x } \left( \Phi ^ { ( d ) } ( \Psi ^ { g } , t ) \right) \Big ) _ { k } , p _ { O } ( S _ { t } \mid \Psi ; t ) = \prod _ { d = 1 } ^ { D } p _ { O } ^ { ( d ) } \left( S _ { t } ^ { ( d ) } \mid \Psi ^ { g } ; t \right)
$$

Based on the formula derivation of [25], the unified continuous-time loss is obtained as:

$$
L ^ { \infty } ( S _ { t } | \vec { V } ) = K \beta ( 1 ) \mathop { E } _ { t \sim U ( 0 , 1 ) , p _ { F } ( \Psi | S , t ) } t | | \mathbf { e } _ { S } - \mathbf { e } ( \Psi , t ) | | ^ { 2 } ,
$$

where

$$
\mathbf { e } ( \Psi , t ) \dot { = } \left( \mathbf { e } ^ { ( 1 ) } ( , t ) , \dots , \mathbf { e } ^ { ( D ) } ( \Psi , t ) \right) .
$$

# 3.3 Time Sampling Distribution

Similar to diffusion models and flow matching, the Bayesian Flow Network needs to sample time steps as the basis for Bayesian updates. For continuous time, time can be sampled arbitrarily in the interval (0-1). Previous works [25, 29, 30] directly used a uniform distribution to sample from 0 to 1. In images, enhanced sampling of $t$ closer to $t = 1$ prompts the model to focus its capabilities on synthesizing accurate local details, which are generated at the end of the generation process. More sampling at smaller $t$ values can improve large-scale features. In image generation, sampling is usually increased at the intermediate $t$ [31, 32]. However, for RNA inverse design, since there are only four nucleotides (A, C, G, U), slightly adding sender noise generally has little impact on the sampled sequence. To make the training process pay more attention to the transition from the initial distribution to the true distribution, we designed a new $t$ sampling function that pays more attention to smaller $t$ values, that is, it is more inclined to the sender distribution during the Bayesian update process. The specific formula is as follows:

$$
p ( t ) = 0 . 0 2 \mathcal { U } ( 0 , 1 ) + 0 . 9 8 \mathcal { B } ( 1 . 0 , 1 . 9 ) ,
$$

where $\boldsymbol { B } ( \cdot , \cdot )$ is the beta distribution, to promote the generation of accurate local details. We incorporate uniform sampling to avoid the sampling density being zero when $t \to 1$ . The visualization is shown in Figure 3.
