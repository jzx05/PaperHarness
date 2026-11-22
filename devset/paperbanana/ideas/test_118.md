# 4 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of IA-GGAD.

## Method section

# 4 Method

To address the twin challenges of FSS and GSS identified in Section 3, we introduce IA-GGAD, an end-to-end, zero-shot framework that learns to detect anomalies on unseen graphs after training on multiple, diverse source domains. Figure 2 gives an overview of IA-GGAD. IA-GGAD is composed of four tightly coupled modules: (1) Invariant feature pool construction (Section 4.1): align various node representations and extract a shared invariant feature pool composed of domaininvariant prototypes; (2) Graph-invariant representation learning (Section4.2): embeds node representations using the shared invariant feature pool ensuring that normal and abnormal patterns are consistently separated across domains; (3) Structure-insensitive affinity learning (Section 4.3): learns affinity-based node representations to enable structure-insensitive cross-graph affinity scoring; (4) Joint anomaly scoring and prediction (Section 4.4): fuses semantic and structural evidence to produce a final, domain-agnostic anomaly score and predictions.

# 4.1 Invariant Feature Pool Construction

The first step toward cross-domain generalization is to eliminate feature divergence while retaining critical anomaly-related and normal patterns.

Feature alignment. Empirical evidence in Table 5 shows that node attributes differ widely in scale, dimensionality, and semantics across datasets. We therefore project every raw feature matrix $\mathbf { X } \in \mathbb { R } ^ { N \times d _ { i } }$ to a shared latent dimension $d _ { u }$ :

$$
\bar { \mathbf { X } } = \mathtt { p r o j } ( \mathbf { X } ) \in \mathbb { R } ^ { N \times d _ { u } } ,
$$

where proj(·) is a learnable linear layer that can be initialized with classical dimensionality-reduction techniques such as PCA [33]. This simple yet effective step standardizes the input space for the subsequent graph encoder.

Shared graph encoder. Following alignment, we feed $\bar { \bf X }$ into a stack of parameter-shared Graph Convolutional Networks (GCNs) [14] to obtain multihop node embeddings:

$$
\begin{array} { r l } { \mathbf { Z } ^ { [ 1 ] } = \sigma \big ( \mathbf { D } ^ { - \frac { 1 } { 2 } } \mathbf { A } \mathbf { D } ^ { - \frac { 1 } { 2 } } \bar { \mathbf { X } } \mathbf { W } ^ { [ 1 ] } \big ) , \ldots , \mathbf { Z } ^ { [ \ell ] } } & { = \sigma \big ( \mathbf { D } ^ { - \frac { 1 } { 2 } } \mathbf { A } \mathbf { D } ^ { - \frac { 1 } { 2 } } \mathbf { Z } ^ { [ \ell - 1 ] } \mathbf { W } ^ { [ \ell ] } \big ) = \{ z _ { 1 } ^ { [ \ell ] } , \ldots , z _ { N } ^ { [ \ell ] } \} , } \end{array}
$$

Figure 2: Overview of IA-GGAD.

where $\mathbf { A }$ is the adjacency matrix with self-loops, $\mathbf { D }$ its degree matrix, $\mathbf { W } ^ { [ \ell ] }$ are learnable weights, $\sigma ( \cdot )$ is an activation function, and $\mathbf { Z } ^ { [ \ell ] }$ is the transformed representation matrix at the $\ell$ -th layer.

Invariant feature extraction. To make the representations immune to feature-space shift, we adopt a modified Vector-Quantized VAE (VQ-VAE) [34]. Each source graph contributes to a shared invariant features pool $E = \{ e _ { 1 } , \ldots , e _ { M } \} \subset \mathbb { R } ^ { M \times d _ { I } }$ whose entries serve as domain-invariant prototypes. The invariant features pool is initialized from sampled embeddings and refined by the standard assignment–update routine:

$$
e _ { i } ^ { ( l - 1 ) } = \frac { 1 } { | N _ { i } | } \sum _ { j } ^ { N _ { i } } z _ { j } ^ { [ \ell ] ( l ) } , \ N _ { i } = \underset { j \in \{ 1 , \cdots , N \} } { \mathrm { a r g m i n - } } ( | | z _ { j } ^ { [ \ell ] ( l ) } - e _ { i } ^ { ( l - 1 ) } | | _ { 2 } ) , \quad e _ { i } ^ { ( 0 ) } = z _ { i } ^ { [ \ell ] ( 1 ) } ,
$$

where e(li $e _ { i } ^ { ( l - 1 ) }$ denotes the result of the $i \cdot$ -th invariant feature prototype at the $( l - 1 )$ -th iteration. In each iteration, $e _ { i }$ is updated as the mean of its $k$ nearest node embeddings $z _ { i }$ . After convergence, a lightweight decoder reconstructs the aligned features $\bar { \bf x } _ { i }$ from the selected prototype, and the entire module is trained with the composite loss:

$$
\mathcal { L } _ { i n v } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \left( 1 - \frac { \bar { \mathbf { x } } _ { i } \cdot \hat { \mathbf { x } } _ { i } } { \lVert \bar { \mathbf { x } } _ { i } \rVert \cdot \lVert \hat { \mathbf { x } } _ { i } \rVert } \right) ^ { \gamma } + \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \lVert \mathbf { s g } [ z _ { i } ] - e _ { i } \rVert _ { 2 } ^ { 2 } + \frac { \eta } { N } \sum _ { i = 1 } ^ { N } \lVert \mathbf { s g } [ e _ { i } ] - z _ { i } \rVert _ { 2 } ^ { 2 } .
$$

The composite loss comprises three intuitive terms. (i) Reconstruction. The scaled cosine error $\begin{array} { r } { \left( 1 - \frac { \bar { \mathbf x } _ { i } ^ { - } \hat { \mathbf x } _ { i } } { \| \bar { \mathbf x } _ { i } \| \| \hat { \mathbf x } _ { i } \| } \right) ^ { \gamma } ( \gamma \ge 1 ) } \end{array}$ enforces faithful recovery of aligned attributes, encouraging the encoder to retain informative semantics. (ii) $V Q$ update. The vector-quantization loss $\lVert \mathrm { s g } [ z _ { i } ] - e _ { i } \rVert _ { 2 } ^ { 2 }$ pushes each invariant features pool entry $e _ { i }$ toward its assigned encoder output $z _ { i }$ , progressively refining the invariant prototypes. (iii) Commitment. The commitment term $\lVert \mathrm { \bar { s g } } [ e _ { i } ] - z _ { i } \rVert _ { 2 } ^ { 2 }$ penalizes large deviations of the encoder from the selected prototype, stabilizing training. A single hyper-parameter $\eta$ (empirically 0.25) balances invariant features pool adaptation and encoder commitment, while the stop-gradient operator $\mathrm { s g } [ \cdot ]$ prevents back-propagation through the detached branch.

# 4.2 Graph-Invariant Representation Learning

While conventional GNNs consume only the $\ell$ -layer output embeddings, IA-GGAD enriches every node representation with explicit invariant semantics extracted from the invariant features pool $E$ .

This fusion yields embeddings that are simultaneously sensitive to local graph context and robust to cross-domain feature shifts.

+Invariant-feature guided embedding fusion. For each GCN layer $\ell$ , we retrieve the $k$ invariant features pool vectors whose cosine similarity with $z _ { i } ^ { [ \ell ] }$ is highest. Averaging these invariant features and concatenating with $z _ { i } ^ { [ \ell ] }$ igives an invariant-aware embedding:

$$
h _ { i } ^ { [ \ell ] } = \mathrm { c o n c a t } ( z _ { i } ^ { [ \ell ] } , \frac { 1 } { | T _ { i } | } \sum _ { j \in T _ { i } } e _ { j } ) , \quad T _ { i } = \underset { j \in \{ 1 , \ldots , N \} } { \arg \operatorname* { m a x } } ( \frac { z _ { i } ^ { [ \ell ] } \cdot \mathbf { e } _ { j } } { | z _ { i } ^ { [ \ell ] } | \cdot | \mathbf { e } _ { j } | } ) ,
$$

where $h _ { i } ^ { [ \ell ] } \in \mathbb { R } ^ { d _ { e } }$ is the output embedding matrix with invirant code emebding, $T _ { i }$ is a set of $k$ invariant feature emebding that are closest to the current node representation $z _ { i } ^ { [ \ell ] }$ .

Multi-hop residual encoding. To capture how a node’s representation drifts across message-passing layers, we take successive differences with the 1-hop baseline $h _ { i } ^ { [ 1 ] }$ and concatenate them:

$$
r _ { i } = ( h _ { i } ^ { [ 2 ] } - h _ { i } ^ { [ 1 ] } ) \mid \mid ( h _ { i } ^ { [ 3 ] } - h _ { i } ^ { [ 1 ] } ) \mid \mid \cdots \mid \mid ( h _ { i } ^ { [ \ell ] } - h _ { i } ^ { [ 1 ] } ) ,
$$

where $| |$ denotes vector concatenation. The resulting vector $r _ { i }$ encodes multi-scale deviations that are highly informative for anomaly assessment.

Residual similarity loss. Given source-domain labels, we encourage residuals of normal nodes to cluster while pushing those of abnormal nodes away beyond a margin $\epsilon$ :

$$
\mathcal { L } _ { r e s } = \sum _ { t } ^ { N _ { t } ^ { + } } \sum _ { i } ^ { N _ { i } ^ { + } } ( 1 - \frac { r _ { t } ^ { + } \cdot r _ { i } ^ { + } } { | | r _ { t } ^ { + } | | \cdot | | r _ { i } ^ { + } | | } ) + \sum _ { t } ^ { N _ { t } ^ { + } } \sum _ { j } ^ { N _ { j } ^ { - } } \operatorname* { m a x } ( 0 , \frac { r _ { t } ^ { + } \cdot r _ { j } ^ { - } } { | | r _ { t } ^ { + } | | \cdot | | r _ { j } ^ { - } | | } - \epsilon ) ,
$$

where $r _ { t } ^ { + }$ and $r _ { j } ^ { - }$ denote residuals of normal and anomalous nodes, respectively.

Joint optimization. The invariant feature pool, GCN encoder, and residual module are optimized jointly with $\mathcal { L } = \mathcal { L } _ { \mathrm { i n v } } + \mathcal { L } _ { r e s }$ , such that semantic invariance (Section 4.1) and residual discriminability reinforce each other throughout training. As a result, the learned node embeddings exhibit strong generalization ability to unseen graphs, even in the presence of severe feature space shift (FSS).

# 4.3 Structure-Insensitive Affinity Learning

FSS-robust embeddings alone are insufficient when two graphs differ markedly in structure. To explicitly cope with GSS, we introduce a Graph Affinity Encoder (GAE) that learns a homophily-driven local affinity score. Normal nodes are expected to exhibit high affinity with their neighbours, whereas anomalous nodes break this pattern and thus receive low affinity. Optimising this contrast yields a structure-aware signal that complements the invariant semantics learned in Section 4.2.

GNN-based node projection. GAE first maps each node to a latent space that captures neighbourhood context. For computational efficiency and fair comparison with prior work, we employ a single Graph Convolutional Network (GCN) layer [14]:

$$
\bar { \mathbf { H } } = \sigma ( \mathbf { D } ^ { - \frac { 1 } { 2 } } \mathbf { A } \mathbf { D } ^ { - \frac { 1 } { 2 } } \bar { \mathbf { X } } \mathbf { W } ) = \{ \bar { h } _ { 1 } , \cdots , \bar { h } _ { N } \} ,
$$

where $\bar { \bf X }$ is the feature-aligned input from Section 4.1, A the adjacency matrix with self-loops, and $\sigma ( \cdot )$ an activation function.

Local affinity score. Given $\bar { \bf H }$ , we quantify how well node $v _ { i }$ conforms to its immediate neighbourhood $\mathcal { N } ( v _ { i } )$ via the average cosine similarity:

$$
A S ( v _ { i } ) = \frac { 1 } { \vert \mathcal { N } \left( v _ { i } \right) \vert } \sum _ { v _ { j } \in \mathcal { N } ( v _ { i } ) } \frac { \bar { h } _ { i } \cdot \bar { h } _ { j } } { \vert \bar { h } _ { i } \vert \vert \bar { h } _ { j } \vert } .
$$

A high value indicates strong homophily—typical for normal nodes; low values signal structural irregularities, hinting at anomalies.

Unsupervised affinity maximisation. We train GAE in an unsupervised manner by maximising each node’s local affinity:

$$
\mathcal { L } _ { a f f } = \operatorname* { m i n } _ { \Theta } \biggl ( - \sum _ { i = 1 } ^ { N } \mathcal { A } S ( v _ { i } ) \biggr ) .
$$

Optimizing (11) encourages neighbourhood-coherent representations for the vast majority of normal nodes, implicitly relegating anomalous nodes to the low-affinity tail.

# 4.4 Joint Anomaly Scoring and Prediction

Having trained the three upstream modules on the source-domain set $\mathcal { T } _ { \mathrm { t r a i n } }$ , IA-GGAD performs inference on any unseen graph by issuing two complementary anomaly signals that mirror the twin challenges of FSS and GSS.

Residual Score $\mathcal { R } S$ . The residual embeddings $r _ { i }$ defined in Eq. (7) faithfully encode feature-space deviations that may arise from FSS. We measure how isolated a node is within this residual space via the mean-squared distance to $n _ { k }$ random sample residual spaces:

$$
\mathcal { R } S ( v _ { i } ) = \frac { 1 } { n _ { k } } \sum _ { j } ^ { n _ { k } } \| r _ { i } - r _ { j } \| ^ { 2 } ,
$$

where $r _ { j }$ are residuals from the test graph obtained with the frozen encoder.

Local Affinity Score $\boldsymbol { \mathcal { A } } \boldsymbol { \mathcal { S } }$ . Complementing $\mathcal { R } S$ , the affinity score in Eq. (10) probes structural homophily and is thus sensitive to GSS-induced anomalies.

Weighted Fusion. Because the two scores live on different scales, we blend them with a weighting factor $\lambda \in [ 0 , 1 ]$ :

$$
\begin{array} { r } { S ( v _ { i } ) = ( 1 - \lambda ) \mathcal { R } S ( v _ { i } ) \ + \ \lambda \big ( 1 - \lambda S ( v _ { i } ) \big ) . } \end{array}
$$

Intuitively, a node is deemed suspicious if it shows either a large residual dispersion (semantic oddity) or a weak local affinity (structural oddity).

Adaptive thresholding. To convert the anomaly score $\boldsymbol { S } ( v _ { i } )$ into a binary prediction, we adopt the data-driven rule in Eq. (14). The optimal threshold $\tau ^ { * }$ maximises the separation between normal and anomaly sets, after which nodes with $S ( v _ { i } ) \ge \tau ^ { * }$ are labelled as anomalies.

$$
\begin{array}{c} \left\{ \tau ^ { * } = \arg \operatorname* { m a x } _ { \tau \in \{ S ( v ) | v \in \mathcal { N } \} } \left[ \frac { 1 } { | \mathcal { N } ^ { + } | } \sum _ { v _ { i } \in \mathcal { N } ^ { + } } \mathbb { I } \left( \mathcal { S } ( v _ { i } ) \geq \tau \right) - \frac { 1 } { | \mathcal { N } ^ { - } | } \sum _ { v _ { j } \in \mathcal { N } ^ { - } } \mathbb { I } \left( \mathcal { S } ( v _ { j } ) \geq \tau \right) \right] \right. \hfill  \\ { \left. \hat { y } _ { i } = \left\{ \begin{array} { l l } { 1 , } & { \mathrm { ~ i f } \mathcal { S } ( v _ { i } ) \geq \tau ^ { * } } \\ { 0 , } & { \mathrm { ~ i f } \mathcal { S } ( v _ { i } ) < \tau ^ { * } } \end{array} \right. \right.} \end{array} 
$$

Discussion. The weighted fusion couples the strengths of semantic (FSS-oriented) and structural (GSS-oriented) cues, while the adaptive threshold obviates manual calibration on each new graph. Together, these choices complete an end-to-end zero-shot pipeline whose predictions remain reliable across dramatic domain shifts. Detailed algorithmic description and complexity analysis of IAGGAD can be found in Appendix C.
