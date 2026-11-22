# 4 Methodology

## Figure caption (what the figure must convey)

Figure 2: Overview of the proposed RHO framework. The input graph consists of labeled normal nodes and unlabeled normal/abnormal nodes, where nodes $v _ { i } , v _ { j } \in \mathcal { V } _ { l }$ represent normal nodes with high and low homophily, respectively. (a) AdaFreq learns adaptive filters on both cross-channel and channel-wise representations with learnable parameters to different feature channels. (b) GNA aligns the heterogeneous normal patterns learned from the adaptive filters in the two views. (c) The normal nodes with diverse homophily are enforced to project closer to the center of a hypersphere via a widely-used one-class loss, while anomaly nodes being distant from the center.

## Method section

# 4 Methodology

# 4.1 Overview of the Proposed Approach RHO

As shown in Fig. 2, RHO consists of three main components: (1) Adaptive frequency response (AdaFreq) filters for heterogeneous normal pattern learning, which is simultaneously applies to both cross-channel and channel-wise view; (2) Graph normality alignment (GNA) for aligning the learned normality from two views using a contrastive learning objective; and (3) the model is lastly optimized with a widely-used one-class objective, along with a contrastive loss in GNA, to learn robust homophily patterns on GAD datasets with diverse levels of homophily. We also summarize the workflow of RHO and provide a detailed algorithmic description in App. E.

# 4.2 AdaFreq: Adaptive Frequency-response Filters

The conventional graph filter used in existing GAD methods is typically fixed, which fails to capture the diverse homophily relations of normal nodes. To this end, we are dedicated to learning adaptive frequency response filters that dynamically adjusts the response strength of different frequency components, effectively preserving the consistent frequency components of labeled normal nodes with diverse homophily. A straightforward strategy to control the varying effects of different frequency components is to allocate a learnable parameter for each frequency component. However, this solution requires explicit eigen-decomposition which is too expensive. To avoid eigen-decomposition of the graph Laplacian, we propose a simple yet effective filter by introducing a trainable parameter $k$ to adjust the frequency response, as follows:

$$
g ( \lambda ) = 1 - k \lambda ,
$$

where the learnable parameter $k$ governs the degree and type of frequency response imposed by the filter at each layer of GNNs. We show theoretically below that this design allows our filter $g ( \dot { \lambda } )$ to adaptively capture the consistent frequency patterns of normal nodes, regardless of having low- or high-homophily in the normal nodes.

Theorem 1 Let $\left\{ \lambda _ { m } \right\}$ and $\left\{ { \bf u } _ { m } \right\}$ be the graph frequencies and frequency components respectively, $\beta _ { m }$ is the projection coefficient of signal $\mathbf { x }$ onto the $m$ -th eigenvector $\mathbf { u } _ { m }$ , then we have $g \left( \lambda _ { m } \right) =$ Pi∈Vl um(i)βm P um(i)2 for the filter g (λ), indicating that frequencies where normal nodes show coherent spectral behavior (i.e., $u _ { m } ( i )$ values agree in sign/magnitude) are amplified, while inconsistent frequency components are suppressed.

The proof can be found in App. A. According to Theorem 1, the designed adaptive filter $g \left( \lambda \right)$ can preserve the frequency components with consistent spectral behavior of labeled normal nodes by training the parameter $k$ . When $k > 0$ , $g ( \lambda )$ decreases with respect to $\lambda$ , meaning that frequency components associated with larger eigenvalues (i.e., high-frequency components) are suppressed, while low-frequency components are preserved. Conversely, when $k < 0$ , $g ( \lambda )$ emphasizes highfrequency components. The magnitude of $k$ controls the strength of frequency responses. When $k = 0$ , the filter $g ( \lambda ) = 1$ acts as an all-pass filter preserving the raw graph signal. When $K$ layers are stacked, $\begin{array} { r } { g ( \lambda ) = \prod _ { i = 1 } ^ { K } ( 1 - k _ { i } \lambda ) } \end{array}$ , a set of trainable parameters $\{ k _ { 1 } , k _ { 2 } , \cdots , k _ { K } \}$ can produce more complex frequency responses. Therefore, $g ( \lambda )$ can dynamically learn the parameter $k$ to capturing the consistent frequency components of normal nodes with diverse homophily, enabling robust homophily representation learning for GAD.

Motivated by the intuition that heterogeneous homophily information is embedded in different feature channels, we leverage this adaptive frequency response function to learn heterogeneous patterns of the normal nodes in the cross-channel and channelwise views as follows.

Homophily Learning across the Channels. According to Eq. (1) and (2), AdaFreq can be utilized to learn a single learnable parameter $k ~ \in ~ \mathbb { R }$ shared across all node attributes in the crosschannel view. The learned cross-channel representations, denoted by $\mathbf { H } _ { c c r } ^ { ( t ) }$ for the $t$ -th layer, can be defined as:

$$
\mathbf { H } _ { c c r } ^ { ( t ) } = \sigma ( ( \mathbf { I } - k \hat { \mathbf { L } } ) \mathbf { H } _ { c c r } ^ { ( t - 1 ) } \mathbf { W } _ { c c r } ^ { ( t ) } ) ,
$$

Figure 3: Anomaly score distributions and $\mathbf { t } { - } S \mathbf { N } \mathbf { E }$ visualizations of node embeddings generated by the crosschannel view ((a) and (d)), the channel-wise view ((b) and (e)), and the full RHO model ((c) and (f)) on Ama

where $\sigma ( \cdot )$ zon [1 is a non-linear activation func

tion, $\mathbf { H } _ { c c r } ^ { ( 0 ) } = f _ { \theta } ( \mathbf { X } )$ with $f _ { \theta }$ be a two-layer MLP, and $\mathbf { W } _ { c c r } ^ { ( t ) }$ is the learnable weight matrix.

To focus our filter on normal patterns, we map the representations of the normal nodes, $\mathbf { H } _ { c c r } ^ { ( T ) }$ , close to a one-class hypersphere center $c _ { c c r }$ in the embedding space. To achieve this, the training objective minimizes the average squared distance between the embeddings and the center:

$$
\mathcal { L } _ { c c r } = \frac { 1 } { | \mathcal { V } _ { l } | } \sum _ { i \in \mathcal { V } _ { l } } \Big \| \mathbf { h } _ { c c r } ^ { ( T ) } ( i ) - \pmb { c } _ { c c r } \Big \| ^ { 2 } + \sum _ { t = 1 } ^ { T } | | W _ { c c r } ^ { ( t ) } | | _ { F } ^ { 2 } ,
$$

where $\mathbf { h } _ { c c r } ^ { ( T ) } ( i )$ denotes the representation of $i$ -th node, i.e., $i$ -th row of $\mathbf { H } _ { c c r } ^ { ( T ) }$ , and $\begin{array} { r l } { c _ { c c r } } & { { } = } \end{array}$ $\frac { 1 } { N } \sum _ { v _ { i } \in \mathcal { V } } \mathbf { h } _ { c c r } ^ { ( T ) } ( i )$ . Optimizing $\mathcal { L } _ { c c r }$ enables the filter to learn the heterogeneous normal patterns from the cross-channel perspective, encouraging normal nodes of different homophily to cluster around the center $c _ { c c r }$ , while anomalous nodes are distant from the center, as illustrated in Fig. 3a and the t-SNE visualization in Fig. 3d. However, relying solely on $\mathcal { L } _ { c c r }$ may result in some anomalous nodes being located near the center, likely because they are camouflaged anomalies exhibiting distribution patterns similar to those of normal nodes in the cross-channel view.

Homophily Learning in Individual Channels. To capture normal patterns complementary to those in $\mathbf { H } _ { c c r } ^ { ( t ) }$ , we utilize AdaFreq in individual feature channels that can contain complementary homophily to the cross-channel view. To this end, we learn $d$ adaptive filters with each equipped with a learnable frequency response parameter, ${ \bf K } = [ k _ { 1 } , k _ { 2 } , . . k _ { d } ] \in \bar { \mathbb { R } } ^ { 1 \times d }$ , where $d$ is the number of channels in the feature layer of the MLP network in $f _ { \theta }$ , to learn the channel-wise representations $\mathbf { H } _ { c w r } ^ { ( t ) }$ :

$$
\mathbf H _ { c w r } ^ { ( t ) } = \left[ \left( \mathbf I - k _ { 1 } \hat { \mathbf L } \right) \mathbf h _ { 1 } ^ { ( t - 1 ) } , \left( \mathbf I - k _ { 2 } \hat { \mathbf L } \right) \mathbf h _ { 2 } ^ { ( t - 1 ) } , \ldots , \left( \mathbf I - k _ { d } \hat { \mathbf L } \right) \mathbf h _ { d } ^ { ( t - 1 ) } \right] \mathbf W _ { c w r } ^ { ( t ) } ,
$$

where [h(t−1)1 , $[ \mathbf { h } _ { 1 } ^ { ( t - 1 ) } , \mathbf { h } _ { 2 } ^ { ( t - 1 ) } , \cdot \cdot \cdot , \mathbf { h } _ { d } ^ { ( t - 1 ) } ] = \mathbf { H } _ { c w r } ^ { ( t - 1 ) } \in \mathbb { R } ^ { N \times d }$ , and $\mathbf { H } _ { c w r } ^ { ( 0 ) } = f _ { \theta } ( \mathbf { X } )$ .

These $d$ learnable frequency parameters allow the model to capture various homophily variations in our homophily pattern learning in individual channels. Alternatively, the filtering process can be compactly expressed using the Hadamard product as:

$$
\mathbf { H } _ { c w r } ^ { ( t ) } = \sigma ( ( \mathbf { I } - \hat { \mathbf { L } } ) ( \mathbf { H } _ { c w r } ^ { ( t - 1 ) } \odot \mathbf { K } ) \mathbf { W } _ { c w r } ^ { ( t ) } ) .
$$

The same one-class objective is applied to the channel-wise view, with its loss $\mathcal { L } _ { c w r }$ defined as

$$
\mathcal { L } _ { c w r } = \frac { 1 } { | \mathcal { V } _ { l } | } \sum _ { i \in \mathcal { V } _ { l } } \Big \| \mathbf { h } _ { c w r } ^ { ( T ) } ( i ) - \pmb { c } _ { c w r } \Big \| ^ { 2 } + \sum _ { t = 1 } ^ { T } | | W _ { c w r } ^ { ( t ) } | | _ { F } ^ { 2 } ,
$$

where $\mathbf { h } _ { c w r } ^ { ( T ) } ( i )$ is the $i$ -th row of ${ \bf { H } } _ { c w r } ^ { ( T ) }$ , $T$ is the number of layers, and $\pmb { c } _ { c w r } = \textstyle \frac { 1 } { N } \sum _ { v _ { i } \in \mathcal { V } } \mathbf { h } _ { c w r } ^ { ( T ) } ( i )$ . By optimizing $\mathcal { L } _ { c w r }$ , the model captures normal representation patterns that differ from those in the cross-channel view, as exemplified in Fig. 3b and Fig. 3e. However, placing too much emphasis on channel-wise features may cause certain normal nodes to drift away from the center, leading to some false positive detections.

Inspired by the complementary homophily information, AdaFreq learns the adaptive filters in both the cross-channel and channel-wise views to model the heterogeneous normal patterns. As shown in Fig. 3c and Fig. 3f, when we jointly leverage the two complementary views, normal nodes are more effectively clustered, and misclassified anomalies in Fig. 3d are successfully detected. Note that there are two centers since we apply AdaFreq to both views, and the GNA module we introduce in the next section is designed to align the heterogeneous normality represented by the two centers.

# 4.3 GNA: Graph Normality Alignment

There can be heterogeneous homophily representations learned in the two views above. We thus introduce GNA to mitigate this issue in AdaFreq. Specifically, for each node, we consider the representations generated by the adaptive filters as a positive pair, while representations from other nodes within the same batch are treated as negative pairs. GNA then promotes the normality alignment by maximizing the similarity of positive pairs and minimizing the similarity of negative pairs. Let $\mathbf { z } _ { c c r } ( i ) , \mathbf { z } _ { c w r } ( i ) \in \mathbb { R } ^ { d }$ be the representations of node $v _ { i }$ under the two views, which can be obtained using $\mathbf { z } _ { c c r } ( i ) = \varphi _ { c c r } ( \mathbf { h } _ { c c r } ( i ) )$ and $\mathbf { z } _ { c w r } ( i ) = \varphi _ { c w r } ( \mathbf { h } _ { c w r } ( i ) )$ , where $\varphi _ { c c r } ( \cdot )$ and $\varphi _ { c w r } ( \cdot )$ are two MLP functions, then given the positive pair $( \mathbf { z } _ { c c r } ( i ) , \mathbf { z } _ { c w r } ( i ) )$ , the alignment is formulated as

$$
\begin{array} { r } { \mathcal { L } \big ( \mathbf { z } _ { c c r } ( i ) , \mathbf { z } _ { c w r } ( i ) \big ) = - \log \frac { e ^ { \big ( \sin ( \mathbf { z } _ { c c r } ( i ) , \mathbf { z } _ { c w r } ( i ) ) / \tau \big ) } } { \sum _ { i \ne j } e ^ { \big ( \sin ( \mathbf { z } _ { c c r } ( i ) , \mathbf { z } _ { c w r } ( j ) ) / \tau \big ) } + \sum _ { i \ne j } e ^ { \big ( \sin ( \mathbf { z } _ { c c r } ( i ) , \mathbf { z } _ { c c r } ( j ) ) / \tau \big ) } } , } \end{array}
$$

where $\mathrm { s i m } ( \cdot , \cdot )$ denotes cosine similarity, and $\tau$ is a temperature hyperparameter.

To better learn similarity of two views, we further designed an auxiliary loss module $\mathcal { L } ( \mathbf { z } _ { c w r } ( i ) , \mathbf { z } _ { c c r } ( i ) )$ treating channel-wise view as anchor, contrasting to the $\mathcal { L } ( \dot { \mathbf { z } } _ { c w r } ( i ) , \mathbf { z } _ { c c r } ( i ) )$ that treats the cross-channel view as the anchor. Therefore, the overall objective of $\mathcal { L } _ { G N A }$ is defined as

$$
\mathcal { L } _ { G N A } = \frac { 1 } { 2 N } \sum _ { i = 1 } ^ { N } ( \mathcal { L } ( \mathbf { z } _ { c c r } ( i ) , \mathbf { z } _ { c w r } ( i ) ) + \mathcal { L } ( \mathbf { z } _ { c w r } ( i ) , \mathbf { z } _ { c c r } ( i ) ) ) .
$$

By minimizing $\mathcal { L } _ { G N A }$ , the model is encouraged to capture consistent normality patterns across the cross-channel and channel-wise views, achieving robustness homophily representation learning, with better ability to detect the abnormal nodes, e.g., the hard anomalies in Fig. 3c and 3f.

# 4.4 Training and Inference

Training. During training, RHO is guided by the one-class loss to learn heterogeneous normal patterns through the filters in AdaFreq and the alignment in GNA. To be specific, the total loss function $\mathcal { L } _ { t o t a l }$ is formulated as a combination of the one-class classification loss, applied to the two views in AdaFreq, and the alignment loss $\mathcal { L } _ { G N A }$ in GNA.

$$
\mathcal { L } _ { t o t a l } = \frac { 1 } { 2 } ( \mathcal { L } _ { c c r } + \mathcal { L } _ { c w r } ) + \alpha \mathcal { L } _ { G N A } ,
$$

where $\alpha \in [ 0 , 1 ]$ is a hyper-parameter to adjust the influence of $\mathcal { L } _ { G N A }$ in the overall optimization.

Inference. During inference, the anomaly score of a node $v _ { i } \in \mathcal { V } _ { u }$ is defined as the squared Euclidean distance between the learned representations of a given node and the one-class center. In RHO, we compute the average distances of each node to both the cross-channel and channel-wise centers. The anomaly score $S _ { i }$ for node $v _ { i }$ is thus defined as

$$
S _ { i } = \frac { 1 } { 2 } ( \left| \left| \mathbf { h } _ { c c r } ^ { ( T ) } ( i ) - c _ { c c r } \right| \right| ^ { 2 } + \left| \left| \mathbf { h } _ { c w r } ^ { ( T ) } ( i ) - c _ { c w r } \right| \right| ^ { 2 } ) .
$$

The abnormal nodes are located farther from the centers compared to the normal nodes and are therefore expected to have higher anomaly scores than the normal nodes.

# 4.5 Complexity Analysis

The computational complexity of RHO consists of three parts: (1) The two-layer MLP used for initial feature transformation has a complexity of $\mathcal { O } ( N d ( M + d ) )$ , where $N$ denotes the number of nodes, $M$ is the input feature dimension, and $d$ represents the hidden dimension. (2) RHO employs two independent views, including the cross-channel and channel-wise views. Each view incurs a computational cost of $\mathcal { O } ( | \mathcal { E } | d + \bar { N } d ^ { 2 } )$ , where $| { \mathcal { E } } |$ is the number of edges. The overall complexity of this component remains $\mathcal { O } ( 2 * ( | \mathcal { E } | d + N d ^ { 2 } ) )$ in practice. (3) In GNA, the projection head has a complexity of $\Theta ( N d ^ { 2 } )$ , and the alignment loss computation has a complexity of $\Theta ( N b d )$ , where $b$ denotes the batch size. Therefore, the overall time complexity is $\mathcal { O } ( N M \bar { d } + 2 | \mathcal { E } | d + 4 N d ^ { 2 } + N b d ) )$ . Empirical results for running time can be found in App. D.4.
