# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The overall framework of ScatterAD employs temporal graphs to model the scattering patterns of nodes in multivariate time series. It encodes temporal nodes as graph vertices to capture structural scattering, constrains time consistency to avoid excessive scattering, and aligns temporal topological features through contrastive fusion, ultimately achieving effective detection through scattering representation learning.

## Method section

# 3 Method

# 3.1 Overview

Figure 2: The overall framework of ScatterAD employs temporal graphs to model the scattering patterns of nodes in multivariate time series. It encodes temporal nodes as graph vertices to capture structural scattering, constrains time consistency to avoid excessive scattering, and aligns temporal topological features through contrastive fusion, ultimately achieving effective detection through scattering representation learning.

As illustrated in Figure 2, ScatterAD employs an online encoder $f _ { \theta } ( \cdot )$ and a target encoder $f _ { \phi } ( \cdot )$ to process the temporal graph $G$ , where $\theta$ and $\phi$ denote the parameters of the respective encoders. (1) A topological space is initially defined via $L _ { 2 }$ -normalizing node features onto the unit hypersphere, with a global scatter center $c$ randomly initialized inside the unit ball (see Section 3.3 for details). Following the positive-only sampling strategy used in DCdetector [Yang et al., 2023], all training samples are treated as positive samples. Within this embedding space, the target encoder $f _ { \phi } ( \cdot )$ learns to model the compactness of normal samples, thereby capturing scattering representations and amplifying the scattering of anomalous samples during inference. (2) The online encoder $f _ { \theta } ( \cdot )$ yields $h _ { \mathrm { o n l i n e } }$ and enforces temporal smoothness via a temporal constraint on adjacent temporal nodes, preventing excessive scattering in the target encoder $\bar { f } _ { \phi } ( \cdot )$ . Only the online encoder is updated via backpropagation; the target encoder parameters $\phi$ are updated using the exponential moving average (EMA) of the online encoder parameters $\theta$ after each training step (see Section 3.2 for details). (3) The online and target encoders constitute a contrastive fusion framework to maximize the similarity between them, thereby fostering collaboration between the online and target encoders. (4) Regarding the anomaly judgment criterion, anomalies are evaluated based on scattering deviation and time consistency deviation (see Section 3.3 for details).

The definition of multivariate time series anomaly detection is as follows: Let $\chi ~ = ~ \{ x _ { t } \} _ { t = 1 } ^ { T }$ $\boldsymbol { \mathcal { X } } \in \mathbb { R } ^ { T \times N }$ $\boldsymbol { x } _ { t } = [ x _ { t } ^ { 1 } , x _ { t } ^ { 2 } , \ldots , x _ { t } ^ { N } ] ^ { \top } \in \mathbb { R } ^ { N }$ be a multivariate time series with represent the N-dimensional observation vector at time t, and the dimensions and a sliding window length of T, sequence length is T. The goal of anomaly detection is to predict the anomaly label for each timestamp t, where $\mathcal { V } _ { t } = 1$ indicates that time t is in an abnormal state, and $\boldsymbol { \ y } _ { t } = 0$ indicates a normal state.

# 3.2 Temporal Graph Construction and Node Feature Extraction

Our framework employs a dual-encoder architecture to learn temporally and topologically aggregated representations of normal patterns at temporal nodes. Unlike prior graph-based time series models, where each node corresponds to a sensor or univariate stream, we consider each time step as a distinct node. Specifically, each graph node represents a multidimensional time slice $\mathbf { x } _ { \mathrm { t } } \in \mathbb { R } ^ { \mathrm { N } }$ , and the edge set is defined as $\mathcal { E } = \left( v _ { t - k } , v _ { t } \right) \mid k \in [ 1 , \tau ] , t \in [ \tau + 1 , T ]$ , capturing the behavioral patterns across time through directed connections. Here, $\tau$ is the look-back window size. In our experiments, we set $\tau = 2$ . To extract temporal dynamics from the input sequence, we apply a multi-scale causal convolutional encoder. Let $h ^ { ( 0 ) } = \mathcal { X }$ denote the input time series:

$$
h ^ { ( l ) } = \mathrm { P R e L U } \left( \mathcal { B N } \left( \sum _ { i = 0 } ^ { k - 1 } \mathcal { W } _ { c } ^ { ( i ) } \cdot h _ { t - i } ^ { ( l - 1 ) } \right) \right) , \quad \mathrm { f o r } t = k , \ldots , \mathcal { T } ,
$$

where $\mathcal { W } c ^ { ( i ) }$ denotes the $i$ -th convolution kernel in a $k$ -length causal convolution, $B \mathcal { N } ( \cdot )$ signifies batch normalization [Ioffe and Szegedy, 2015]. To further integrate topological dependencies across temporal nodes, we employ a multi-head GAT layer to compute attention coefficients across nodes:

$$
\alpha _ { i j } ^ { h } = \frac { \exp { \left( \mathrm { L e a k y R e L U } ( a _ { h } ^ { \top } [ \mathcal { W } _ { h } h _ { i } \| \mathcal { W } _ { h } h _ { j } ] ) \right) } } { \sum _ { k \in \mathcal { N } _ { i } } \exp { \left( \mathrm { L e a k y R e L U } ( a _ { h } ^ { \top } [ \mathcal { W } _ { h } h _ { i } \| \mathcal { W } _ { h } h _ { k } ] ) \right) } } ,
$$

$\alpha _ { i j } ^ { h }$ denotes the normalized attention coefficients of the h-th head. $h _ { i } , h _ { j } \in h ^ { ( l ) }$ represent the input feature vectors of nodes i and j. $\mathcal { W } _ { h }$ is the head-specific parameter matrix and the $a _ { h } ^ { \top }$ is the attention coefficient vector.

$$
h _ { i } ^ { \prime } = \mathrm { E L U } \left( \bigoplus _ { h = 1 } ^ { \mathcal { H } } \left( \sum _ { j \in \mathcal { N } _ { i } } \mathrm { s o f t m a x } \left( a _ { i j } ^ { ( h ) } \right) \mathcal { W } _ { h } h _ { j } \right) \right) .
$$

Subsequently, the node features are aggregated with topological features and temporal features, yielding $z _ { i } = h _ { i } ^ { \prime } + h ^ { ( l ) }$ . $z _ { i } \in \mathbb { R } ^ { T \times d _ { o u t } }$ denotes the stacked temporal and topological representations.

# 3.3 Optimization Target

Time Consistent Learning The loss of time consistency is introduced to node features $z _ { o n l i n e , t } \in$ $z _ { i }$ to reinforce the temporal dependency of adjacent nodes and prevent them from excessive dispersion in the feature subspace, thereby preserving the key temporal features of the nodes. The formulation is as follows:

$$
\mathcal { L } _ { t i m e } = \frac { 1 } { \mathcal { T } - 1 } \sum _ { t = 1 } ^ { \mathcal { T } - 1 } \left. z _ { o n l i n e , t + 1 } - z _ { o n l i n e , t } \right. _ { 2 } ^ { 2 } ,
$$

here, each row $z _ { o n l i n e , t } \in \mathbb { R } ^ { d _ { o u t } }$ corresponds to the node representation at time step $t$ and $\mathcal { L } _ { t i m e }$ penalizes abrupt representation shifts between consecutive encoding states.

Temporal Topological Scattering Representation Learning We propose a graph scattering mechanism to explicitly guide the target encoder in learning decentralized representations of nodes. For node representation, we initially define a regular subspace $\mathbb { S } ^ { k }$ and a scattering center $c$ . For the subspace $\mathbb { S } ^ { k }$ , a transformation function $T r a n s ( \cdot )$ is employed to transform the representation from the original space $\mathbb { R } ^ { d }$ to $\mathbb { S } ^ { k }$ . Specifically, we apply $L _ { 2 }$ -normalizing to each row vector $z _ { i }$ within the matrix ztarget,t:

$$
\widetilde { z } _ { t a r g e t , t } = T r a n s _ { \mathbb { R } ^ { d }  \mathbb { S } ^ { k } } ( z _ { t a r g e t , t } ) = \frac { z _ { t a r g e t , t } } { \| z _ { t a r g e t , t } \| _ { 2 } } , \quad \mathbb { S } ^ { k } = \{ \widetilde { z } _ { t a r g e t , t } : \| \widetilde { z } _ { t a r g e t , t } \| _ { 2 } = 1 \} ,
$$

where $\widetilde { z } _ { t a r g e t , t } \in \mathbb { S } ^ { k }$ is the target representation on the unit sphere (normalized), as defined in the eformula, the representations of all nodes are distributed in the hypersphere $\mathbb { S } ^ { k }$ . This mapping prevents arbitrary scattering of representations in the space, thereby mitigating instability and optimization difficulties during training. Afterwards, we initialize a global scattering center, c, which serves as a fixed anchor point within the latent space. This center is randomly sampled to reside strictly inside the unit hypersphere. The initialization is a two-step process: first, an intermediate vector $\mathbf { c } ^ { \prime }$ is sampled from a standard multivariate normal distribution. Second, this vector is L2-normalized to project it onto the unit hypersphere and then scaled by a random scalar $\epsilon \in ( 0 , 1 )$ . This procedure can be formally expressed as: $\begin{array} { r } { \mathbf { c } ^ { \prime } \sim \mathcal { N } ( 0 , I ) , \quad \mathbf { c } = \frac { \mathbf { c } ^ { \prime } } { \| \mathbf { c } ^ { \prime } \| _ { 2 } } \cdot \boldsymbol { \epsilon } . } \end{array}$ where $\epsilon \sim \mathcal { U } ( 0 , 1 )$ . With this fixed scattering center $\mathbf { c }$ , we then introduce the representation scattering loss, $L _ { \mathrm { s c a t t e r } }$ , designed to pull the representations of normal samples towards it:

$$
\mathcal { L } _ { s c a t t e r } = - \frac { 1 } { T } \sum _ { t = 1 } ^ { \mathcal { T } } \frac { \widetilde { z } _ { t a r g e t , t } ^ { \top } \cdot c } { \| \widetilde { z } _ { t a r g e t , t } \| _ { 2 } \| c \| _ { 2 } } .
$$

By maximizing this loss function, the learned target features remain close to the semantic center while preserving directional diversity, which is crucial for amplifying the scattering behavior of anomalous nodes during inference.

Contrastive Fuse Learning To ensure that the nodes maintain consistent directions in both the embedding space and the projected hypersphere space, while preserving local structures and global geometric properties. We maximize the similarity between positive sample pairs from both encoders, thereby ensuring that the embedding space preserves local structural relationships while the scattering space maintains global node relationships. The formulation is as follows:

$$
\mathcal { L } _ { c o n t r a s t } = - \frac { 1 } { | \mathcal { E } | } \sum _ { ( s , d ) \in \mathcal { E } } \log \sigma \left( c o s \left( z _ { o n l i n e , t } ^ { ( s ) } \cdot z _ { t a r g e t , t } ^ { ( d ) } \right) \right) .
$$

Here, $\mathcal { E }$ denotes the set of edges of graph and n and terminus of the corresponding edge, constitutidenote the feature vectors generated by the encoder $\sigma$ is the sigmoid activation function, positive sample pand the encoder $( s , d )$ $z _ { o n l i n e , t } ^ { ( s ) }$ representing and $z _ { t a r g e t , t } ^ { ( d ) }$ $f _ { \theta } ( \cdot )$ $f _ { \phi } ( \cdot )$

Exponential Moving Average Mechanism During the training process, the parameters $\theta$ of the online encoder are updated via gradient descent, and the parameters $\phi$ are updated through the Exponential Moving Average mechanism [Cai et al., 2021] by the online encoder. Compared with direct alignment constraints and centralized representations, the prediction target serves as a buffer mechanism, enabling the target encoder to adaptively learn local time constraint information and global topological scattering representation. The exponential moving average mechanism is applied at the end of each training epoch. The formula is as follows:

$$
\theta  m \theta + ( 1 - m ) \xi .
$$

Among them, $0 < m < 1$ ), this process facilitates the integration of graph time structure consistency into the node scattering representation process, effectively alleviating the confrontation brought about by direct optimization of alignment constraints and decentralized representations. Representation scattering is used to enhance the global distinguishability of information, and time consistency loss ensures the consistency of local information. The interaction of these two mechanisms enables the target encoder to learn global topological scattering features more stably while preserving local temporal information.

Loss Function The overall training objective of ScatterAD integrates three loss components:

$$
\mathcal { L } _ { t o t a l } = \mathcal { L } _ { s c a t t e r } + \mathcal { L } _ { t i m e } + \mathcal { L } _ { c o n t r a s t } ,
$$

$\mathcal { L } _ { s c a t t e r }$ captures the scattering representation by modeling the compactness of normal samples within the topological space, thereby implicitly amplifying the contrast with anomalous patterns and enhancing feature discriminability. $\mathcal { L } _ { t i m e }$ enforces time consistency by penalizing abrupt changes between adjacent time steps, mitigating over-scattering. $\mathcal { L } _ { c o n t r a s t }$ aligns temporal and topological representations through a cross-view contrastive loss based on cosine similarity, fostering their complementarity. This joint optimization encourages the model to learn discriminative, temporally consistent, and cross-view complementary representations for robust anomaly detection.

# 3.4 Anomaly Criterion

To jointly evaluate anomalies from both the topological scattering and time consistency perspectives, we define a unified anomaly scoring function that captures two complementary forms of deviation.

For the anomaly score of the input sequence $\mathcal { X }$ , it is initially transformed into a node representation $z _ { i } = f _ { \theta } \left( \mathcal { X } \right)$ , $\bar { z _ { i } } \in \mathbb { R } ^ { N \times d _ { o u t } }$ . The scattering deviation score $\mathcal { D } ( \mathcal { X } )$ , which quantifies how far the target node representation deviates from the learned center in the normalized representation space, and the time inconsistency score $\mathcal { L } ( \mathcal { X } )$ , which penalizes abrupt representation shifts between consecutive time steps. The ultimate anomaly score is formulated as follows:

$$
\operatorname { A n o m a l y S c o r e } ( \mathcal { X } ) = \underbrace { \mathcal { D } ( \mathcal { X } ) : \frac { 1 } { \operatorname* { m i n } _ { k } \mathcal { D } \left( z _ { i } , c \right) } } _ { S c a t t e r i n g \quad d e v i a t i o n } + \underbrace { \mathcal { L } ( \mathcal { X } ) : \frac { 1 } { d } \sum _ { i = 1 } ^ { d } \left( z _ { i } ^ { ( t ) } - z _ { i } ^ { ( t - 1 ) } \right) ^ { 2 } } _ { T i m e \quad i n c o n s i s t e n c y } .
$$

This is a point-level anomaly detection approach, where anomalous points are expected to receive higher anomaly scores. Following prior work [Xu et al., 2021, Yang et al., 2023], we introduce a threshold $\delta$ to convert scores into binary labels: a point is labeled as anomalous $( y = 1 )$ ) if its score exceeds $\delta$ , and normal $( y = 0$ ) otherwise.
