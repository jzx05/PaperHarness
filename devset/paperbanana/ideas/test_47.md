# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The architecture of CrossAD, which takes scale number $\scriptstyle { m = 3 }$ as an example.

## Method section

# 3 Method

Given a multivariate time series $\mathcal { X } = ( x _ { 1 } , x _ { 2 } , . . . , x _ { T } ) \in \mathbb { R } ^ { T \times C }$ containing $T$ successive observations, where $C$ is the data dimensions. Time series anomaly detection can be defined as given input time series sequence $\mathcal { X }$ , for another unknown test time series $\chi _ { t e s t }$ of length $T ^ { \prime }$ with the same modality as the training sequence, we aim to output $\hat { \mathcal { V } } _ { t e s t } = ( y _ { 1 } , y _ { 2 } , . . . , y _ { T ^ { \prime } } )$ . Here $y _ { t } \in \{ 0 , 1 \}$ denotes whether the observation $x _ { t }$ at time $t$ in the test time series is an anomaly or not.

# 3.1 Overall architecture

The overall architecture of CrossAD is shown in Figure 2. We first generate multiple series of different scales by Multi-scale Generation. The generated series then undergoes Patch Embedding. Subsequently, these series are fed into the encoder with Scale-Independent Mask, which performs independent encoding on series of each scale. After the output of the encoder goes through an Interpolation, it is then input into the decoder with Cross-scale Mask to generate finer-grained series. During the inference stage, after obtaining the reconstruction scores for each scale, we aggregate the final anomaly score through Anomaly Score Interpolation. Additionally, we introduce the crosswindow modeling. The Period-aware Router selects appropriate Sub-series Queries in Query Library for the current window, and these queries are then fused with the multi-scale information of the current window through cross-attention. The Global Multi-scale Context is dynamically updated based on the sub-series representation and integrates global multi-scale information into the next-scale generation process of the decoder. CrossAD is trained using a channel-independent method that has been widely adopted in the time series domain [37, 26, 27, 29].

Figure 2: The architecture of CrossAD, which takes scale number $\scriptstyle { m = 3 }$ as an example.

# 3.2 Cross-scale reconstruction

As mentioned before, we emphasize the importance of modeling the cross-scale association, and therefore, we innovatively define the cross-scale reconstruction from this perspective. During training, the model captures the cross-scale associations from normal time series by reconstructing finer-grained series from coarser series. When anomalies occur during inference, the cross-scale association is disrupted because of the differing sensitivities of coarse-grained and fine-grained series to local and global variations. This leads to a failure in reconstructing the fine-grained series, which enables us to detect anomalies successfully through reconstruction error.

To ease our description, we denote the original series $\mathbf { X }$ as $\mathbf { X } _ { m }$ , from which we generate $m$ multiscale series $\{ \mathbf { X } _ { 0 } , \bar { \mathbf { X } } _ { 1 } , \cdot \cdot \cdot , \mathbf { X } _ { m - 1 } \}$ . We use $\mathbf { X } _ { i } \in \mathbb { R } ^ { T _ { i } }$ to denote the $i$ -th scale series of $\mathbf { X } _ { m }$ , where $T _ { i } < T _ { i + 1 }$ indicating the temporal granularity becomes finer. We reconstruct each scale’s series to model the associations among different scales, which facilitates the detection of anomalies across different temporal granularities. Specifically, given any series $\mathbf { X } _ { i }$ and its corresponding coarser series $\{ \mathbf { X } _ { 0 } , \bar { \mathbf { X } _ { 1 } } , \cdots , \bar { \mathbf { X } _ { i - 1 } } \}$ , the training process aims to minimize the reconstruction error of $\mathbf { X } _ { i }$ . We calculate the reconstruction error across all scales, and the overall optimization objective of the parameter $\theta$ for the cross-scale reconstruction model $f ( \cdot ; \theta )$ can be formalized as:

$$
\theta ^ { * } = \operatorname { a r g m i n } _ { \theta } \sum _ { i = 1 } ^ { m } \left\| \mathbf { X } _ { i } - { \hat { \mathbf { X } } } _ { i } \right\| _ { 2 } ^ { 2 } , { \hat { \mathbf { X } } } _ { i } = f \left( \left\{ \mathbf { X } _ { 0 } , \cdots , \mathbf { X } _ { i - 1 } \right\} ; \theta \right) .
$$

To implement the cross-scale reconstruction model, we design three stages and elaborate blow: multi-scale generation and embedding, scale-independent encoding, and next-scale generation.

Multi-scale generation and embedding This stage aims to generate multi-scale time series data with different temporal resolutions and obtain their embedded representations. As shown in Figure 2 $\textcircled{1}$ , given the original series $\mathbf { X } _ { m }$ , we first apply average pooling with $m$ different size pooling kernels to downsample $\mathbf { X } _ { m }$ , generating $m$ multi-scale series $\left\{ \mathbf { X } _ { 0 } , \mathbf { X } _ { 1 } , \ldots , \mathbf { X } _ { m - 1 } \right\}$ , where each series $\mathbf { X } _ { i } \in \mathbb { R } ^ { T _ { i } }$ and the length $T _ { i }$ satisfies $T _ { i } < T _ { i + 1 }$ . Subsequently, we individually perform the patch embedding operation on each series $\mathbf { X } _ { i }$ following [29], which divides $\mathbf { X } _ { i }$ into a total of $P _ { i }$ patches and maps them into a representation space of dimensionality $d$ using a Multi-Layer Perceptron (MLP). Positional encodings are also added to preserve temporal information. We denote the embedding of the $i$ -th series as $\mathbf { h } _ { i } ^ { 0 } \in \mathbb { R } ^ { P _ { i } \times d }$ . The embeddings of all $m$ series are then concatenated along the patch dimension to form the input to the encoder, denoted as $\mathbf { H } ^ { 0 } = \{  { \mathbf { h } } _ { 0 } ^ { 0 } , \cdots ,  { \mathbf { h } } _ { m - 1 } ^ { 0 } \} \in \mathbb { R } ^ { P \times d }$ , where $\begin{array} { r } { P = \sum _ { i = 0 } ^ { m - 1 } P _ { i } } \end{array}$ and superscript 0 indicates the number of layers passed through the encoder.

Scale-independent encoding This stage aims to explore the temporal dependencies at each scale. In implementation, we employ a Transformer encoder to model the temporal patterns. We define the mask-attention mechanism as follows:

$$
\mathrm { M a s k A t t n } ( \mathbf { Q } , \mathbf { K } , \mathbf { V } , \mathbf { M } ) = \mathrm { s o f t m a x } \left( \frac { ( \mathbf { Q } \mathbf { W } _ { q } ) ( \mathbf { K } \mathbf { W } _ { k } ) ^ { \top } } { \sqrt { d } } + \mathbf { M } \right) ( \mathbf { V } \mathbf { W } _ { v } ) ,
$$

where $\mathbf { M }$ denotes the mask matrix. To fully capture the temporal dependencies within each individual scale while avoiding interference among different scales, we introduce a scale-independent mask matrix, denoted as $\breve { \mathbf { M } } _ { 1 } \in \mathbb { R } ^ { P \times P }$ (see Figure 2 $\textcircled{2}$ ). In $\mathbf { M } _ { 1 }$ , all off-diagonal elements are set to $- \infty$ , representing masked positions. The diagonal blocks are defined as $\mathbf { B } _ { i } = \mathbf { 0 } _ { P _ { i } \times P _ { i } }$ , which are zero matrices of size $P _ { i } \times P _ { i }$ , indicating the unmasked regions corresponding to each scale. Then, for the representation $\mathbf { H } ^ { l } \in \mathbb { R } ^ { P \times d }$ at the $l$ -th layer, the modeling process of the $l$ -th layer of Encoder can be expressed as:

$$
\begin{array} { r l } & { \hat { \mathbf { H } } ^ { l } = \mathrm { L a y e r N o r m } ( \mathbf { H } ^ { l - 1 } + \mathrm { M a s k A t t } \mathbf { \mathrm { n } } ( \mathbf { H } ^ { l - 1 } , \mathbf { H } ^ { l - 1 } , \mathbf { H } ^ { l - 1 } , \mathbf { M } _ { 1 } ) ) , } \\ & { \mathbf { H } ^ { l } = \mathrm { L a y e r N o r m } ( \hat { \mathbf { H } } ^ { l } + \mathrm { F e e d f o r w a r d } ( \hat { \mathbf { H } } ^ { l } ) ) , } \end{array}
$$

where the scale-independent mask ${ { \bf { M } } _ { 1 } }$ ensures only attention scores within the same scale are retained. We represent the output of the $L$ -layer Encoder as $\mathbf { H } ^ { L } = \{ \mathbf { h } _ { 0 } ^ { L } , \cdot \cdot \cdot , \mathbf { h } _ { m - 1 } ^ { L } \} \in \mathbb { R } ^ { P \times d }$ , where $\mathbf { h } _ { i } ^ { L } \in \mathbb { R } ^ { P _ { i } \times d }$ is the representation of $i$ -th multi-scale series.

Next-scale generation In the decoder stage, we model the cross-scale associations by performing reconstruction on fine-grained series using coarser series information. As shown in Figure $2 \textcircled{3}$ , we first use interpolation to match the representation $\mathbf { h } _ { i } ^ { L } \in \mathbb { R } ^ { P _ { i } \times d }$ of each scale in the encoder output with its next scale representation $\mathbf { h } _ { i + 1 } ^ { L } \in \mathbb { R } ^ { P _ { i + 1 } \times d }$ in the patch dimension. This process can be formalized as follows:

$$
\mathbf { z } _ { i } ^ { 0 } = \operatorname { i n t e r p o l a t i o n } _ { i } ( \mathbf { h } _ { i } ^ { L } ) , \ i = 0 , \cdots , m - 1 ,
$$

where $\mathbf { z } _ { i } ^ { 0 } \in \mathbb { R } ^ { P _ { i + 1 } \times d }$ , superscript 0 indicates the number of layers passed through the decoder, and subscript $i$ indicates the scale number. Subsequently, we decode the multi-scale representation ${ \bf Z } ^ { 0 } = \{ { \bf z } _ { 0 } ^ { 0 } , \dot { \bf \theta } \cdot \dot { \bf \theta } , { \bf z } _ { m - 1 } ^ { 0 } \}$ . Take the reconstruction of the i-th scale series as an example. We take coarser series representations $\{ { \bf z } _ { 0 } ^ { 0 } , \cdot \cdot \cdot , { \bf z } _ { i - 1 } ^ { 0 } \}$ as the reconstruction condition. As shown in Figure $2 \textcircled{4}$ , we achieve this by designing a cross-scale mask $\mathbf { M } _ { 2 }$ , whose diagonal elements $\mathbf { B } _ { i } = \mathbf { 0 } _ { P _ { i + 1 } \times P _ { i + 1 } }$ are zero matrices of size $P _ { i + 1 } \times P _ { i + 1 }$ , and its lower triangular elements are all zero. Cross-scale mask ensures that each scale to be reconstructed can only focus on its coarser series.

Additionally, to overcome the limitations imposed by the local window size, we integrate the global multi-scale context $\mathbf { G } ^ { \prime }$ with the information from the current window. More implementation details about $\mathbf { G } ^ { \prime }$ will be introduced in Section 3.3. The process of decoding can be summarized as:

$$
\begin{array} { r l } & { \tilde { \mathbf { Z } } ^ { l } = \mathrm { L a y e r N o r m } ( \mathbf { Z } ^ { l - 1 } + \mathbf { M a s k A t t n } ( \mathbf { Z } ^ { l - 1 } , \mathbf { Z } ^ { l - 1 } , \mathbf { Z } ^ { l - 1 } , \mathbf { M } _ { 2 } ) ) . } \\ & { \qquad \hat { \mathbf { Z } } ^ { l } = \mathrm { L a y e r N o r m } ( \tilde { \mathbf { Z } } ^ { l } + \mathrm { A t t e n t i o n } ( \tilde { \mathbf { Z } } ^ { l } , \mathbf { G } ^ { \prime } , \mathbf { G } ^ { \prime } ) ) , } \\ & { \qquad \mathbf { Z } ^ { l } = \mathrm { L a y e r N o r m } ( \hat { \mathbf { Z } } ^ { l } + \mathrm { F e e d F o r w a r d } ( \hat { \mathbf { Z } } ^ { l } ) ) . } \end{array}
$$

Finally, the model maps the output of the decoder back to the original input space through a linear layer, generating the reconstruction results $\{ \hat { \mathbf { X } } _ { 1 } , \hat { \mathbf { X } } _ { 2 } , \hdots , \hat { \mathbf { X } } _ { m } \}$ .

# 3.3 Cross-window modeling

Multi-scale modeling within local windows is insufficient due to the limitation of sliding window size, which results in the model’s failure to fully capture the complete context across different windows. We attempt to share information across different windows and propose a query library and a global multi-scale context for long-range multi-scale association modeling. Sub-series queries in the query library are used to flexibly extract the sub-series representations, which are then updated to the global multi-scale context. For a clear description, we add a window identifier $t$ , which will be used in the following sections. For example, we denote $\mathbf { X } _ { m } ^ { t }$ as the series $\mathbf { X } _ { m }$ at the $t$ -th window, and $\mathbf { H } ^ { L , t }$ is its multi-scale representation generated by the encoder.

Sub-series representation The sliding window restricts the model to accessing only the series within the current window, preventing it from accessing external context. However, as shown in Figure 3, the sub-series within a window possess complete context, and sub-series across different windows exhibit a certain degree of contextual similarity, e.g., sub-series of the same color. Based on this observation, we propose to model these sub-series that can more effectively capture the temporal dependencies in time series data. Therefore, we innovatively build a query library, denoted as $\mathbf { Q } = \{ \mathbf { q } _ { 1 } , \dots , \mathbf { q } _ { n } \}$ . It contains $n$ sub-series queries $\mathbf { q } _ { i } \in \mathbb { R } ^ { S \times d }$ , which is randomly initialized and learnable, and $S$ denotes the length of the sub-series query. To establish the correspondence between the time series $\mathbf { X } _ { m } ^ { t }$ and the sub-series queries, we design a period-aware router. The period-aware router first maps the input series $\mathbf { X } _ { m } ^ { t }$ into the frequency domain via the Fourier transform, and retains only the $k$ largest amplitude components to suppress noise. Then, the periodic pattern is reconstructed back in the time domain through the inverse Fourier transform ${ \mathcal { F } } ^ { - 1 }$ [38]. This process can be formulated as:

Figure 3: Sub-series of the same color have similar contexts.

$$
\mathbf { X } _ { \mathrm { p e r i o d } } ^ { t } = \mathcal { F } ^ { - 1 } ( \mathbf { A } _ { \mathrm { t o p } - k } ^ { t } , \Phi ) ,
$$

where $\mathbf { A } _ { \mathrm { t o p - k } } ^ { t }$ is the matrix of the top- $\mathbf { \nabla } \cdot \mathbf { k }$ largest amplitude components from the Fourier spectrum, and $\Phi$ represents the phase spectrum. Subsequently, we input $\mathbf { X } _ { \mathrm { p e r i o d } } ^ { t }$ into an MLP to generate a routing decision vector $\mathbf { u } \in \mathbb { R } ^ { n }$ . The Gumbel-Softmax gating mechanism is then employed to dynamically activate the sub-series queries $\mathbf { q } ^ { t }$ for the current window. Given the independently sampled gumbel noise $g _ { i } \sim \mathrm { G u m b e l } ( 0 , 1 )$ and temperature coefficient $\tau$ , this process can be formulated as:

$$
\mathbf { q } ^ { t } = \sum _ { i = 1 } ^ { n } \frac { \exp \left( ( \mathbf { u } _ { i } + g _ { i } ) / \tau \right) } { \sum _ { j = 1 } ^ { n } \exp \left( ( \mathbf { u } _ { j } + g _ { j } ) / \tau \right) } \mathbf { q } _ { \mathrm { i } } , \mathbf { u } = \mathbf { M L P } ( \mathbf { X } _ { \mathrm { p e r i o d } } ) .
$$

Naturally, since different sub-series need to focus on different scale information over the entire window, we extract multi-scale information from the encoder output representation $\mathbf { H } ^ { L , t }$ to construct a cross-scale sub-series representation $\mathbf { R } ^ { t } \in \mathbb { R } ^ { S \times d }$ that can be shared across windows:

$$
\mathbf { R } ^ { t } = \mathrm { C r o s s \mathbf { - A } t t e n t i o n } ( \mathbf { q } ^ { t } , \mathbf { H } ^ { L , t } , \mathbf { H } ^ { L , t } ) .
$$

Global multi-scale context To utilize these representations across windows, we construct a global multi-scale context $\mathbf { G } = \{ \mathbf { g } _ { 1 } , \cdots , \mathbf { g } _ { K } \}$ , consisting of $K$ randomly initialized prototypes $\mathbf { g } _ { i } \in \mathbb { R } ^ { S \times d }$ . By continuously updating the prototypes in $\mathbf { G }$ with sub-series representations during training, the context is able to capture global multi-scale information across windows. Specifically, we first compute the distances between $\mathbf { R } ^ { t }$ and the $K$ prototypes in $\mathbf { G }$ , getting a distance vector $\mathbf { d } ^ { t } =$ $[ d _ { 1 } ^ { t } , \dot { \cdot } \cdot \cdot , d _ { K } ^ { t } ] \in \mathbb { R } ^ { K }$ . Then, the cross-scale sub-series representation $\mathbf { R } ^ { t }$ is assigned to the nearest prototype, and the corresponding prototype is updated using an exponential moving average (EMA):

$$
d _ { i } ^ { t } = \mathrm { d i s t a n c e } ( \mathbf { R } ^ { t } , \mathbf { g } _ { i } ) , \ i = 1 , \cdots , K
$$

$$
\mathbf { g } _ { i }  \mathrm { E M A } ( \mathbf { g } _ { i } , \mathbf { R } ) , \ i = \mathrm { a r g m i n } [ d _ { 1 } ^ { t } , \cdot \cdot \cdot , d _ { K } ^ { t } ]
$$

where distance $( \cdot )$ is the function for computing the Euclidean distance. The corresponding pseudocode of EMA is summarized in Algorithm 1 in Appendix A. We concatenate the prototype in $\mathbf { G }$ to obtain $\mathbf { G } ^ { \prime } \in \mathbb { R } ^ { ( K * S ) \times d }$ , and then incorporate $\mathbf { G } ^ { \prime }$ into the next-scale generation process to transcend the limitations imposed by window size, as shown in Eq. 6.

# 3.4 Anomaly criterion

We use the reconstruction error as the anomaly score for each scale. To detect anomalies at different granularities, as shown in Figure $2 \textcircled{5}$ , we aggregate the anomaly scores from all different scale series into a final anomaly score through interpolation. The final anomaly score of origin series $\mathbf { X } _ { m }$ can be denoted as:

$$
{ \mathrm { A n o m a l y S c o r e } } ( \mathbf { X } _ { m } ) = { \frac { 1 } { m } } \sum _ { i = 1 } ^ { m } { \mathrm { i n t e r p o l a t e } } \left( ( \mathbf { X } _ { i } - f \left( \left\{ \mathbf { X } _ { 0 } \cdots \mathbf { \mu } , \mathbf { X } _ { i - 1 } \right\} ; \theta \right) ) ^ { 2 } \right)
$$

where $\mathbf { X } _ { i }$ denotes the time series at scales $i$ , and AnomalyScore $( \mathbf { X } _ { m } ) \in \mathbb { R } ^ { T _ { m } }$ . Interpolation is applied to align the anomaly scores of varying lengths from all scales to a unified length $T _ { m }$ . Following existing works [27, 28, 39], after obtaining the anomaly score, we run SPOT [40] to automatically compute the threshold $\delta$ , and a point is marked as an anomaly if its anomaly score is larger than $\delta$ .
