# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: An illustration of the proposed SPAGD framework, which contains three main components: (1) Self-perturbation time-series generation; (2) Anomaly-aware graph construction; and (3) Spatiotemporal modeling for anomaly detection.

## Method section

# 3 Methodology

# 3.1 Problem Formulation

In multivariate time-series anomaly detection, we consider a time series $\mathbf { X } = \left[ \mathbf { x } _ { 1 } , \mathbf { x } _ { 2 } , \ldots , \mathbf { x } _ { T } \right]$ collected across $T$ discrete time steps. Each feature vector $\mathbf { x } _ { t } \in \mathbb { R } ^ { d }$ denotes multidimensional observations at timestamp $t$ , where $d > 1$ denotes the feature dimensions of the multivariate timeseries data. Typically, a time-series dataset $\mathcal { D } = \{ \mathbf { X } _ { 1 } , \mathbf { X } _ { 2 } , \ldots , \mathbf { X } _ { N } \}$ with $N$ samples is constructed by applying a sliding window of length $T$ to sample a long time series collected from different sources, e.g., industrial sensors. The dataset $\mathcal { D }$ serves as the training foundation for building an anomaly detection model that generalizes to an unknown test dataset $\mathcal { D } _ { \mathrm { t e s t } }$ . Our goal is to train an anomaly detection model $\mathcal { F } _ { \Theta } : \mathbf { \bar { \mathbb { R } } } ^ { d \times T }  \{ 0 , 1 \}$ parameterized by $\Theta$ based on $\mathcal { D }$ , where the model is able to predict the anomaly state $\hat { y } \in \{ 0 , 1 \}$ for each test time sequence $\hat { \mathbf { X } } _ { i } \in \mathcal { D } _ { \mathrm { t e s t } }$ . Here, $\hat { y } = 1$ and $\hat { y } = 0$ denote anomalous and normal states, respectively.

Despite the abundance of normal time-series data in the real world, current TSAD methods still face several fundamental challenges, such as the severe data imbalance, static spatio-temporal correlation modeling, and anomaly reconstruction problem (refer to Section 1). To tackle these challenges, we propose SPAGD, an end-to-end TSAD framework composed of: (i) self-perturbation time-series generation to alleviate data imbalance; (ii) graph construction to model dynamical intervariable correlations; and (iii) a spatio-temporal anomaly detection module to mitigate the anomaly reconstruction problem. We will detail each component of SPAGD in the following subsections.

# 3.2 Time-Series Generation via Self-Perturbation

To alleviate the severe data imbalance inherent in multivariate time-series anomaly detection, we propose a self-perturbation mechanism that harnesses the intrinsic imperfections of reconstruction models to generate pseudo-anomalous samples. Our approach is motivated by two key observations. First, during early training stages, the reconstruction model tends to produce systematic errors when replicating the input $\mathbf { X } \in \mathbb { R } ^ { d \times T }$ due to its limited representational capacity. We argue that these reconstruction errors, which manifest as deviations from the normal data, can serve as effective proxies for genuine anomalies. Second, as the reconstruction model is progressively trained, the magnitude of these errors diminishes, exposing the anomaly detection model to a continuum of deviations, i.e., from large, obvious discrepancies to subtle differences. By incorporating these generated auxiliary samples into the training process as supervised signals, the anomaly detection model is able to progressively refine its decision boundary by identifying a broader spectrum of potential anomalous patterns.

Formally, given an input time series $\mathbf { X }$ , we employ a Transformer-based model for reconstruction:

$$
\begin{array} { r } { \tilde { \mathbf { X } } = \mathrm { { T r a n } _ { \mathrm { d } } } \Big ( \mathrm { { T r a n } _ { \mathrm { e } } } ( \mathbf { X } ; \boldsymbol { \Theta } _ { \mathrm { e } } ) ; \boldsymbol { \Theta } _ { \mathrm { d } } \Big ) , } \end{array}
$$

where $\tilde { \mathbf { X } } \in \mathbb { R } ^ { d \times T }$ denotes the reconstructed time series, and $\mathrm { T r a n } _ { \mathrm { e } } ( \cdot )$ and $\mathrm { T r a n _ { d } ( \cdot ) }$ are the encoder and decoder networks parameterized by $\Theta _ { \mathrm { e } }$ and $\Theta _ { \mathrm { d } }$ , respectively. The reconstruction model is trained on the dataset $\mathbf { \bar { \mathcal { D } } } = \{ \dot { \mathbf { X } } _ { i } \} _ { i = 1 } ^ { N }$ by minimizing:

$$
\mathcal { L } _ { \mathrm { s p } } = \sum _ { i = 1 } ^ { N } \left. \mathbf { X } _ { i } - \mathrm { T r a n } _ { \mathrm { d } } \left( \mathrm { T r a n } _ { \mathrm { e } } ( \mathbf { X } _ { i } ; \boldsymbol { \Theta } _ { \mathrm { e } } ) ; \boldsymbol { \Theta } _ { \mathrm { d } } \right) \right. _ { F } ^ { 2 } .
$$

Initially, $\tilde { \mathbf { X } }$ deviates substantially from $\mathbf { X }$ , and these deviations are treated as auxiliary anomalous patterns for training the subsequent anomaly detection model. As training progresses and reconstruction quality improves, $\tilde { \mathbf { X } }$ will gradually converge towards $\mathbf { X }$ , providing the anomaly detection model with increasingly subtle deviation signals. Particularly, this progressive refinement can dynamically update the quality of pseudo-anomalous samples throughout the training process, which ensures that the anomaly detection model does not overfit to specific types of anomalies but instead generalizes to a broader range of potential anomalies.

# 3.3 Anomaly-Aware Graph Construction

Existing graph-based TSAD approaches [Deng and Hooi, 2021; Zheng et al., 2023] encode each variable (e.g., sensor) as a node $( V )$ and pairwise affinities as edges $( E )$ , allowing GNNs to exploit cross-variable dependencies via graph $G = ( V , E )$ , which is unavailable to purely sequence-centric models. However, these methods typically rely on static similarity measures (e.g., cosine similarity) to construct the graph, and keep it fixed throughout training and inference. A static topology can accurately reflect normal correlations, yet it fails to capture dynamic disruptions induced by self-perturbed time-series data. To overcome this limitation, we propose an anomaly-aware graph construction (AAGC) mechanism, which can dynamically adjust the graph structure based on the reconstruction residuals of the self-perturbed time series, thereby ensuring that the influence of potential anomalies on the spatial relationships can be emphasized.

Initial Graph Construction Given a normal time-series $\textbf { X } \in \ \mathbb { R } ^ { d \times T }$ from a dataset $\mathcal { D } =$ $\{ \mathbf { X } _ { 1 } , \mathbf { X } _ { 2 } , \ldots , \mathbf { X } _ { N } \}$ , we first construct an adjacency matrix $\mathbf { A }$ to capture baseline inter-variable correlations. For variables $i$ and $j$ , we compute pairwise cosine similarity as follows:

$$
S _ { i j } = \mathrm { S i g m o i d } \left( \frac { \langle \mathbf { X } _ { i , : } , \mathbf { X } _ { j , : } \rangle } { \| \mathbf { X } _ { i , : } \| \cdot \| \mathbf { X } _ { j , : } \| } \right) ,
$$

where $\mathbf { X } _ { i , : } \in \mathbb { R } ^ { T }$ represents the time-series for variable $i$ , and Sigmoid $( \cdot )$ is the Sigmoid function mapping similarity scores to $[ 0 , 1 ]$ , indicating connection strength. To ensure sparsity and focus on the most informative relationships, we retain only the top- $K$ neighbors for each variable:

$$
\mathbf { A } _ { i j } = { \left\{ \begin{array} { l l } { S _ { i j } , } & { { \mathrm { i f ~ } } j \in { \mathrm { t o p } } { \mathrm { - } } K { \mathrm { ~ n e i g h b o r s ~ o f ~ } } i , } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } . } \end{array} \right. }
$$

This step ensures the graph remains sparse, reducing computational complexity while preserving the most relevant inter-variable correlations. The initial graph A serves as a static representation of interactions between normal multivariate time series.

Dynamic Adjustment with Reconstruction Residuals While static graphs are suitable for capturing inter-variable correlations between normal time-series pairs, they cannot reflect the transient changes (e.g., sensor failures or external disturbances) in dynamic time series. To adapt to dynamic anomalous patterns introduced via generated self-perturbed time series, we construct a dynamically adjusted graph $\tilde { \mathbf { A } }$ to reflect the influence of anomalous candidates on the learned graph structure. To achieve this, we first compute the node-specific reconstruction residual score $r _ { i }$ for each variable:

$$
r _ { i } = \frac { 1 } { T } \sum _ { t = 1 } ^ { T } | \mathbf { X } _ { i , t } - \tilde { \mathbf { X } } _ { i , t } | ,
$$

where $\mathbf { X } _ { i , t }$ and $\tilde { \mathbf { X } } _ { i , t }$ are the input and reconstructed values for time series $i$ at time $t$ , respectively. The reconstruction residual $r _ { i }$ quantifies the anomalous degree of the $i$ -th variable within the selfperturbed samples, with higher values indicating greater deviation from normal behavior. Next, we identify the top- $m \%$ variables ranked by their residual scores $r$ as anomalous candidates. The affinity matrix for the self-perturbed time-series is then dynamically adjusted to emphasize these variables:

$$
\tilde { S } _ { i j } = S _ { i j } + \mathbb { I } ( i \in \mathcal { M } ) \phi ( \boldsymbol { r } _ { i } ) + \mathbb { I } ( j \in \mathcal { M } ) \phi ( \boldsymbol { r } _ { j } ) ,
$$

where $\begin{array} { r } { \phi ( r _ { i } ) = \frac { 1 } { 1 + e ^ { - r _ { i } } } } \end{array}$ normalizes the anomaly score to a bounded interval $[ 0 , 1 ]$ , and $\mathbb { I } ( \cdot )$ is the indicator function. Particularly, for $i = j$ , we add $\phi ( \boldsymbol { r } _ { i } )$ only once. Following a similar procedure in Eq. (4), we can obtain the adjusted adjacency $\tilde { \mathbf { A } } _ { i j }$ . Note that we symmetrize the dynamically enhanced similarity before sparsification to ensure numerical stability and a well-posed enhanced structure. This adjustment adaptively boosts the connection strength between any two nodes where at least one is an anomalous candidate. Essentially, compared to static graph construction, the proposed AAGC strategy leverages the node-specific reconstruction residuals $r _ { i }$ to dynamically emphasize connections involving anomalous candidates $( \mathcal { M } )$ , thereby adapting the graph structure to reflect anomaly-induced changes in inter-variable correlations.

# 3.4 Spatio-Temporal Modeling for TSAD

With the auxiliary time-series dataset $\tilde { \mathcal { D } } = \{ \tilde { \bf X } _ { 1 } , \tilde { \bf X } _ { 2 } , . . . , \tilde { \bf X } _ { N } \}$ generated via self-perturbation (Section 3.2) and learned graph structures A and $\tilde { \mathbf { A } }$ (Section 3.3), we propose a spatio-temporal anomaly detection module designed to effectively capture both instantaneous variable interactions and their temporal dynamics for TSAD. Specifically, the module leverages a unified spatio-temporal representation learning framework and trains a classifier that distinguishes between normal and self-perturbed (auxiliary anomalous) time-series data.

Dual-Graph Spatial Message Propagation To effectively model spatial inter-variable dependencies, we employ a graph attention network (GAT) layer. Let $\mathbf { H } ^ { ( l ) }$ and $\mathring { \tilde { \mathbf { H } } } ^ { ( l ) }$ be the matrices containing node representations for normal and self-perturbed time series at layer $l$ . The GAT updates these representations based on learned attention weights. For each node $i$ , the attention coefficient $\alpha _ { i j } ^ { ( l ) }$ regarding neighbor $j$ is computed by:

$$
{ \alpha _ { i j } ^ { ( l ) } = \frac { \exp ( \mathrm { L e a k y R e L U } ( \vec { a } ^ { ( l ) \top } [ { \bf h } _ { i } ^ { ( l ) } { \bf W } ^ { ( l ) } | | { \bf h } _ { j } ^ { ( l ) } { \bf W } ^ { ( l ) } ] ^ { \top } ) ) } { \sum _ { u \in \mathcal { N } ( i ) \cup \{ i \} } \exp ( \mathrm { L e a k y R e L U } ( \vec { a } ^ { ( l ) \top } [ { \bf h } _ { i } ^ { ( l ) } { \bf W } ^ { ( l ) } | | { \bf h } _ { u } ^ { ( l ) } { \bf W } ^ { ( l ) } ] ^ { \top } ) ) } , }
$$

where $\mathbf { W } ^ { ( l ) }$ and $\vec { a } ^ { ( l ) }$ are shared learnable parameters for layer $l , | |$ denotes concatenation, and $\mathcal { N } ( i )$ is the neighborhood of node $i$ based on graph A. Similarly, $\tilde { \alpha } _ { i j } ^ { ( l ) }$ is computed using $\tilde { \mathbf { h } } _ { i } ^ { ( l ) } , \tilde { \mathbf { h } } _ { j } ^ { ( l ) }$ (rows of $\tilde { \mathbf { H } } ^ { ( l ) }$ ) and the neighborhood $\tilde { \mathcal { N } } ( i )$ derived from $\tilde { \mathbf { A } }$ , using the same parameters $\mathbf { W } ^ { ( l ) }$ and $\vec { a } ^ { ( l ) }$ . The GAT layer then aggregates neighbor information using these attention weights to produce the output matrices $\mathbf { H } ^ { ( l + 1 ) }$ and $\tilde { \mathbf { H } } ^ { ( l + 1 ) }$ for the next layer. This operation, applied node-wise for all nodes $i$ , can be represented as:

$$
\mathbf { H } _ { i , : } ^ { ( l + 1 ) } = \sigma ( \sum _ { \substack { j \in N ( i ) \cup \{ i \} } } \alpha _ { i j } ^ { ( l ) } \mathbf { H } _ { j , : } ^ { ( l ) } \mathbf { W } ^ { ( l ) } ) , \quad \tilde { \mathbf { H } } _ { i , : } ^ { ( l + 1 ) } = \sigma ( \sum _ { \substack { j \in \tilde { N } ( i ) \cup \{ i \} } } \tilde { \alpha } _ { i j } ^ { ( l ) } \tilde { \mathbf { H } } _ { j , : } ^ { ( l ) } \mathbf { W } ^ { ( l ) } ) ,
$$

where $\mathbf { H } _ { i , : } ^ { ( l + 1 ) }$ denotes the $i$ -th row of $\mathbf { H } ^ { ( l + 1 ) }$ , and similarly for $\tilde { \mathbf { H } } _ { i , : } ^ { ( l + 1 ) }$ . $\sigma ( \cdot )$ is the activation function, such as ReLU. Particularly, $\mathbf { H } ^ { ( 0 ) } = \mathbf { X }$ and $\tilde { \mathbf { H } } ^ { ( 0 ) } = \tilde { \mathbf { X } }$ . This mechanism ensures the model learns stable normal spatial relationships via A while adapting to dynamically changing inter-variable correlations through $\tilde { \mathbf { A } }$ .

Chunk-Wise Temporal Dependency Aggregation Following the spatial convolution process, we adopt a chunk-wise temporal graph convolution strategy. For the learned spatial feature $\mathbf { H } ^ { ( L ) }$ derived from the final spatial convolutional layer, we partition the temporal axis $T$ into $C$ chunks, i.e., $\mathbf { H } ^ { ( L ) } = \{ \mathbf { H } _ { 1 } ^ { ( L ) } , \mathbf { H } _ { 2 } ^ { ( L ) } , \bar { \mathbf { \Omega } } . . . \mathbf { H } _ { C } ^ { ( L ) } \}$ . Similarly, we can apply the same operation to partition the spatial representation $\tilde { \mathbf { H } } ^ { ( L ) } = \{ \tilde { \mathbf { H } } _ { 1 } ^ { ( L ) } , \tilde { \mathbf { H } } _ { 2 } ^ { ( L ) } , \dots , \tilde { \mathbf { H } } _ { C } ^ { ( L ) } \}$ for the self-perturbed time series. Subsequently, these spatial features are separately processed via a temporal convolution network $\tau ( \cdot )$ to capture the temporal dependencies:

$$
\mathcal { Z } _ { c } = \mathcal { T } ( \mathbf { H } _ { c } ^ { ( L ) } ; \boldsymbol { \Theta } _ { \mathrm { T e m } } ) , \tilde { \mathcal { Z } } _ { c } = \mathcal { T } ( \tilde { \mathbf { H } } _ { c } ^ { ( L ) } ; \boldsymbol { \Theta } _ { \mathrm { T e m } } ) ,
$$

where $c$ denotes the $c$ -th chunk of spatial features, $\Theta _ { \mathrm { T e m } }$ denotes the parameters of the temporal convolution network. $\mathcal { Z } _ { c }$ and $\mathcal { \tilde { Z } } _ { c }$ are the learned temporal representations for the $c$ -th chunk of normal time series and self-perturbed time series, respectively. We then horizontally concatenate the features learned from each chunk to form comprehensive chunk-wise temporal representations:

$$
\mathcal { Z } _ { T } = [ \mathcal { Z } _ { 1 } , \mathcal { Z } _ { 2 } , \ldots , \mathcal { Z } _ { C } ] , \tilde { \mathcal { Z } } _ { T } = \big [ \tilde { \mathcal { Z } } _ { 1 } , \tilde { \mathcal { Z } } _ { 2 } , \ldots , \tilde { \mathcal { Z } } _ { C } \big ] .
$$

End-to-End Anomaly Detection The final spatio-temporal features ${ \mathcal { Z } } _ { T }$ and $\tilde { \mathcal { Z } } _ { T }$ are then vertically stacked as $\mathcal { Z } _ { \mathrm { s t a c k } } = [ \dot { \mathcal { Z } } _ { T } ; \tilde { \mathcal { Z } } _ { T } ]$ and passed through a predictor $\mathcal { P } ( \cdot )$ , which outputs the final prediction for both normal and self-perturbed time series:

$$
\begin{array} { r } { \hat { \mathbf p } = \mathcal { P } ( \mathcal { Z } _ { \mathrm { s t a c k } } ; \Theta _ { \mathcal { P } } ) , } \end{array}
$$

where $\hat {  { \mathbf { p } } } \in [ 0 , 1 ] ^ { 2 N }$ denotes the predicted anomaly probability for the normal and self-perturbed time series, and $\Theta _ { \mathcal { P } }$ comprises the network parameters of the predictor. Finally, we train the entire model in an end-to-end manner by jointly optimizing the self-perturbation loss $\mathcal { L } _ { \mathrm { s p } }$ (Eq. (2)) and the following anomaly detection loss:

$$
\mathcal { L } _ { \mathrm { a d } } = - \frac { 1 } { 2 N } \sum _ { i = 1 } ^ { 2 N } \Bigl [ y _ { i } \log ( \hat { p } _ { i } ) + ( 1 - y _ { i } ) \log ( 1 - \hat { p } _ { i } ) \Bigr ] .
$$

For training the model, we simply set the label for the normal and self-perturbed time series to 0 and 1, respectively. We summarize the overall objective function of the proposed SPAGD framework as:

$$
\begin{array} { r } { \mathcal { L } = \mathcal { L } _ { \mathrm { s p } } + \beta \mathcal { L } _ { \mathrm { a d } } , } \end{array}
$$

where the hyperparameter $\beta$ controls the trade-off between the reconstruction and anomaly detection losses. Particularly, the self-perturbation module is trained with randomly initialized weights, and we explicitly avoid pre-training because the evolution of the reconstruction model is crucial to our proposed learning paradigm. This end-to-end design framework ensures mutual enhancement across the auxiliary time-series generation and spatio-temporal anomaly detection. In the inference stage, we use the output of the trained anomaly detector as the anomaly scores for evaluation. We also provide a detailed algorithm description in the Appendix C.
