# 4 Methodology

## Figure caption (what the figure must convey)

Figure 3: The framework of SAVG-DETR consists of (a) aerial video-text feature extractor, (b) multi-modality multi-scale spatio-temporal encoder, and (c) hierarchical progressive decoder.

## Method section

# 4 Methodology

The framework of our SAVG-DETR is shown in Figure 3. Problem definition is shown in Sec.4.1. We first extract multi-scale video and language features from pre-trained backbones (Sec. 4.2). Different from the original DETR [44], our encoder (Sec. 4.3) decouples the multi-modality multi-scale spatiotemporal modeling into intra-scale multi-modality interaction and cross-scale visual-only fusion. Learnable video tokens and frame tokens during multi-modality interaction are used to generate initial object queries and position embeddings for the decoder. Subsequently, our decoder (Sec. 4.4) utilizes fused multi-scale features to modulate language features and progressively decode multi-level language-video features from high to low level. In the decoder, we use object queries to generate position offsets to constantly update the object spatial tube. Finally, we introduce a scaling factor to generate larger auxiliary bounding boxes and improve spatial grounding loss function (Sec. C.3 of the supplementary material).

# 4.1 Problem Definition

The spatial aerial video grounding task aims to localize the referred object sequence in an aerial video by integrating vision-language information. In contrast to spatial grounding, which focuses on localizing objects in a single frame image, this task extends the temporal dimension on this concept. This means understanding where the objects are in each frame and how they move over time from the aerial view. Given an aerial video $V \in \mathbb { R } ^ { T \times C \times H \times W }$ with $T$ consecutive frames, $C$ channels, and $H \times W$ spatial resolution, respectively, and a natural language description $S$ depicting one object existing in $V$ . The SAVG problem can be defined as localizing a spatial tube $\boldsymbol { B } ^ { \setminus } = \{ \boldsymbol { \bar { b _ { t } } } \} _ { t = 1 } ^ { T }$ of the specific object referred to by the description $S$ , where $\boldsymbol { b } _ { t } = \left( x _ { t } , y _ { t } , w _ { t } , h _ { t } \right)$ represents a bounding box in the $t$ -th frame. $( x _ { t } , y _ { t } )$ are the coordinates of the center and $( w _ { t } , h _ { t } )$ are the width and height of the bounding box.

# 4.2 Aerial Video-Text Feature Extractor

Following the existing literature [17], we use ResNet as the visual backbone to extract the aerial visual features for each frame. The visual encoder is initialized with weights from MDETR [48] pre-trained on Flickr30k [49], MS COCO [50], and Visual Genome [51]. We use multi-scale visual feature maps $\{ S _ { 3 } , S _ { 4 } , S _ { 5 } \}$ extracted from the last three stages of the backbone as the input of the multi-modality multi-scale spatio-temporal encoder. Formally, we flatten multi-scale visual feature maps $S _ { i }$ from $\mathbb { R } ^ { c _ { i } \times h _ { i } \times w _ { i } }$ to $\mathbb { R } ^ { c _ { i } \times h _ { i } w _ { i } }$ . Three $1 \times 1$ convolutional layers are used to project them into the same channel dimension $C = 2 5 6$ , thus we get multi-scale visual features $\hat { \pmb { F } _ { i } } \in \mathbb { R } ^ { C \times N _ { v i } } ( N _ { v i } = h _ { i } \boldsymbol { w } _ { i } )$ We take as input a set of multi-scale aerial video features ${ \pmb F } _ { v i } \in \mathbb { R } ^ { T \times C \times N _ { v i } } ( i = 3 , 4 , 5 )$ from the visual encoder for all $T$ frames of the input aerial video.

For the language encoder, we leverage the pre-trained RoBERTa [52] to convert the natural language description into an output with $N _ { l }$ tokens and $C _ { l }$ channel dimension. One linear layer is used to project it into the channel dimension $C$ , thus we can get language features $\pmb { F } _ { l } \in \mathbb { R } ^ { C \times \mathbf { \check { N } } _ { l } }$ .

# 4.3 Multi-Modality Multi-Scale Spatio-Temporal Encoder

Inspired by [53, 54], we introduce multi-scale visual features into the traditional encoder. However, computing the self-attention between multi-scale visual features and language features for each frame is computationally expensive and unaffordable. To overcome this problem, we decouple the encoder into intra-scale multi-modality interaction and cross-scale visual-only fusion. In order to intuitively understand, we show the detailed design idea in Sec. C.1 of the supplementary material.

Figure 3: The framework of SAVG-DETR consists of (a) aerial video-text feature extractor, (b) multi-modality multi-scale spatio-temporal encoder, and (c) hierarchical progressive decoder.

Intra-scale Multi-modality Interaction Branch. This branch aims to model multi-modality interactions between the language features $\mathbf { \nabla } _ { F _ { l } }$ and high-level aerial video features ${ \begin{array} { r l } { \mathbf { \boldsymbol { F } } _ { v 5 } } & { { } = } \end{array} }$ $\left\{ \boldsymbol { F } _ { v 5 t } \in \mathbb { R } ^ { C \times N _ { v 5 } } \right\} _ { t = 1 } ^ { T }$ 5 	Tt=1. Specifically, the branch consists of a N layer encoder. Each layer starts with a spatial interaction layer followed by a temporal interaction layer, as shown in Figure 3 (b.1). We introduce a learnable embedding $\pmb { F } _ { t } ^ { f } \in \mathbb { R } ^ { C \times 1 }$ (namely frame token) in $t$ -th frame to capture the spatial context of the referred object through intra-modality and inter-modality interactions. Frame tokens $\boldsymbol { F } ^ { f } = \{ \boldsymbol { F } _ { t } ^ { f } \} _ { t = 1 } ^ { T }$ fuse information across spatial dimensions of visual and textual modalities. The spatial interaction layer conducts local spatial modeling for each frame but lacks global temporal modeling. The temporal interaction layer applies the self-attention across temporal dimensions between frames tokens. Similarly, we introduce a learnable embedding $\pmb { F } ^ { v } \in \mathbb { R } ^ { 1 \times C }$ (namely video token) to capture the global aerial video-text context.

Cross-scale Visual-only Fusion Branch. The objective of this branch is to fully extract both high-level semantic information and detailed object information from multi-scale visual features for efficient localization of the grounded object. First, it transfers the rich contextual semantics embedded in high-level visual features after multimodal interaction to enhance low-level features. Moreover, it injects the object localization details contained in low-level features into high-level features via fusion. To address the challenges of extensive small objects and avoid a large computational cost generated by this branch, we derive solutions from the popular real-time detection transformer [21, 22, 55, 23]. This branch mainly includes the two-scale fusion module, multi-scale feature fusion with frequency enhancement (MSFF-FE) module, frequency-focused down-sampling (FD), semantic alignment and calibration (SAC) module, illustrated in Figure 3 (b.2).

# 4.4 Hierarchical Progressive Decoder

We propose the hierarchical progressive decoder that utilizes multi-level language and visual features to guide object queries to decode more relevant spatial information. We show more technical detail in Sec. C.2 of the supplementary material.

Multi-level Language Modulation Module. This module is designed to enhance the visually contextualized language features by incorporating different levels of visual features. Given language features F Nl = nF Nlt ∈ RC×Nl oT and multi-level visual features $\pmb { F } _ { v i } ^ { F } = \left\{ \pmb { F } _ { v i t } ^ { F } \in \mathbb { R } ^ { C \times N _ { v i } } \right\} _ { t = 1 } ^ { T } ,$

Figure 4: The structure of the multi-level language modulation module, the query and position generator, and the multi-level progressive spatial decoder.

we employ cross-attention to achieve cross-modality fusion:

$$
\mathrm { A t t n } _ { t } ^ { i } = \left( \frac { p r o j _ { q } ( { \boldsymbol { F } } _ { l t } ^ { N } ) p r o j _ { k } ( { \boldsymbol { F } } _ { v i t } ^ { F } ) ^ { T } } { \sqrt { d } } \right) ,
$$

$$
\boldsymbol { F } _ { l t } ^ { i } = \boldsymbol { W } _ { l } \left[ \mathrm { S o f t M a x } ( \mathrm { A t t n } _ { t } ^ { i } ) \cdot p r o j _ { v } ( \boldsymbol { F } _ { v i t } ^ { F } ) \right] + \boldsymbol { b } _ { l } ,
$$

where $p r o j _ { q , k , v }$ are the query, key, and value projections, $W _ { l }$ and $b _ { l }$ are the learnable parameters, and $\boldsymbol { F } _ { l t } ^ { i } \in \mathbb { R } ^ { C \times N _ { l } }$ denotes the updated $i$ -th level language features in the $t$ -th frame. The resulting multi-level language features at different levels are:

$$
\begin{array} { r } { \pmb { L } _ { l o w - l e v e l } , \pmb { L } _ { m i d - l e v e l } , \pmb { L } _ { h i g h - l e v e l } = \left\{ \pmb { F } _ { l t } ^ { 3 } \right\} _ { t = 1 } ^ { T } , \left\{ \pmb { F } _ { l t } ^ { 4 } \right\} _ { t = 1 } ^ { T } , \left\{ \pmb { F } _ { l t } ^ { 5 } \right\} _ { t = 1 } ^ { T } . } \end{array}
$$

Query and Position Generator. Existing advanced encoder-decoder based grounding methods either use learnable embeddings [17, 1, 19] or use language features [2, 20] as decoder queries. Despite achieving advanced results in natural scenes, these methods in complex aerial scenes exacerbate the problem of inconsistent localization results across frames. To alleviate this problem, we leverage video tokens $\pmb { F } ^ { v }$ and frame tokens $F ^ { f }$ in the intra-scale multi-modality interaction branch to generate queries and predict the initial bounding box tube as reference anchors. The structure is shown in Figure 4. Firsis temporally replicated we project the video tokens times for each frame resultin $\pmb { F } ^ { v }$ as the initial qun object queries $Q _ { t } ^ { 0 } \in \mathbb { R } ^ { C }$ The . Un $\pmb { Q } _ { t } ^ { 0 }$ $T$ ${ { Q } ^ { 0 } } = { \left\{ Q _ { t } ^ { 0 } \right\} } _ { t = 1 } ^ { T }$ the previous approach, our queries are mapped from video tokens. All frames are associated and contain the same vision-language contextualized semantics. Such a mechanism helps to make spatial positions of the decoding more temporally consistent.

Then, we encode video tokegenerate the initial referenc dulate the r per frame ens Spe $F ^ { f }$ by scaling and shially, video tokens g to are ${ \cal B } ^ { 0 } = \left\{ b _ { t } ^ { 0 } \right\} _ { t = 1 } ^ { T }$ $\pmb { F } ^ { v }$ $\gamma \in \mathbb { R } ^ { C }$ $\beta \in \mathbb { R } ^ { C }$

$$
\gamma = \operatorname { t a n h } \left( W _ { \gamma } { \boldsymbol { F } } ^ { v } + { \boldsymbol { b } } _ { \gamma } \right) , \beta = \operatorname { t a n h } \left( W _ { \beta } { \boldsymbol { F } } ^ { v } + { \boldsymbol { b } } _ { \beta } \right) ,
$$

where $W _ { \gamma } , b _ { \gamma } , W _ { \beta }$ , and $b _ { \beta }$ are the learnable parameters. Afterwards, frame tokens are then refined with the two modulation factors. Finally, generate the initial reference anchor box $b _ { t } ^ { 0 } \in \mathbb { R } ^ { 4 }$ :

$$
\boldsymbol { b } _ { t } ^ { 0 } = \mathrm { S i g m o i d } \left[ W _ { p } \left( \boldsymbol { F } _ { t } ^ { f } \odot \boldsymbol { \gamma } + \beta \right) + b _ { p } \right] ,
$$

where $\odot$ represents hadamard product, and $\boldsymbol { W } _ { p } \in \mathbb { R } ^ { C \times 4 }$ and $b _ { p } \in \mathbb { R } ^ { 4 }$ are learnable parameters.

Multi-level Progressive Spatial Decoder. Existing DETR decoders project object queries to bounding box coordinates via a prediction head. It is difficult to accurately and consistently ground the referred object across frames in aerial video with small objects and complex motion. To improve the grounding consistency, we propose the multi-level progressive spatial decoder (MPSD). Previous object detectors [56, 57] amplify the importance of low-level features to enhance small object detection. Therefore, MPSD decodes from high level to low level, and gradually increases the number of decoding layers for lower-level features. As shown in Figure 4, our MPSD has $M$ layers and is cascaded by 1 High-level, 2 Mid-level, and 3 Low-level Decoders. First, reference anchor boxes are attached to object queries through positional embedding, guiding queries to capture the spatial information of the referred object:

$$
P _ { t } ^ { m } = \mathrm { M L P } ( \mathrm { S i n E m b e d } ( b _ { t } ^ { m - 1 } ) ) ,
$$

where SinEmbed means the sinusoidal position encoding to $\pmb { b } _ { t } ^ { m - 1 } = ( x _ { t } ^ { m - 1 } , y _ { t } ^ { m - 1 } , w _ { t } ^ { m - 1 } , h _ { t } ^ { m - 1 } )$ In addition to positional embedding $\mathbf { \nabla } { P } _ { t } ^ { m }$ , sinusoidal temporal positional encoding is added to the positional part of object queries of the $m$ -th layer. Then, object queries $Q ^ { m }$ perform long temporal dependency modeling along the temporal dimension and progressively decode the object position from high-level to low-level under the guidance of multi-level language and visual features:

$$
\begin{array} { r l } & { \boldsymbol { Q _ { t } ^ { m ^ { \prime } } } = \mathrm { L N } \left( \boldsymbol { Q _ { t } ^ { m - 1 } } + \mathrm { M H S A } _ { t e m p o r a l } ^ { m } ( \boldsymbol { Q _ { t } ^ { m - 1 } } ) \right) , } \\ & { \boldsymbol { Q _ { t } ^ { m ^ { \prime \prime } } } = \mathrm { L N } \left( \boldsymbol { Q _ { t } ^ { m ^ { \prime } } } + \mathrm { M H C A } _ { l a n g u a g e } ^ { m } ( \boldsymbol { Q _ { t } ^ { m ^ { \prime } } } , \boldsymbol { L } , \boldsymbol { L } ) \right) , } \\ & { \boldsymbol { Q _ { t } ^ { m ^ { \prime \prime \prime } } } = \mathrm { L N } \left( \boldsymbol { Q _ { t } ^ { m ^ { \prime \prime } } } + \mathrm { M H C A } _ { v i s u a l } ^ { m } ( \boldsymbol { Q _ { t } ^ { m ^ { \prime \prime } } } , \boldsymbol { V } , \boldsymbol { V } ) \right) , } \\ & { \boldsymbol { Q _ { t } ^ { m } } = \mathrm { L N } \left( \boldsymbol { Q _ { t } ^ { m ^ { \prime \prime \prime } } } + \mathrm { F F N ^ { m } } ( \boldsymbol { Q _ { t } ^ { m ^ { \prime \prime \prime } } } ) \right) , } \end{array}
$$

where $\mathrm { L N } ( \cdot )$ denotes layer normalization. The multi-level language and visual feature inputs at different layers are:

$$
( L , V ) = \left\{ \begin{array} { l l } { ( L _ { h i g h - l e v e l } , V _ { h i g h - l e v e l } ) } & { \mathrm { ~ i f ~ } m = 1 } \\ { ( L _ { m i d - l e v e l } , V _ { m i d - l e v e l } ) } & { \mathrm { ~ i f ~ } m = 2 ~ o r ~ 3 } \\ { ( L _ { l o w - l e v e l } , V _ { l o w - l e v e l } ) } & { \mathrm { ~ i f ~ } m = 4 , \mathrm { ~ 5 ~ } o r ~ 6 . } \end{array} \right.
$$

Finally, we fed ${ Q } _ { t } ^ { m }$ into the offsets generator consisting of 3 fully connected layers with the ReLU activation function. The offsets generator directly regresses 4-dim bounding box offset coordinates $( \Delta x _ { t } ^ { m } , \Delta y _ { t } ^ { m } , \Delta w _ { t } ^ { m } , \Delta h _ { t } ^ { m } )$ . The final reference anchor box $\pmb { b } _ { t } ^ { m }$ is updated by:

$$
\boldsymbol { b } _ { t } ^ { m } = ( \boldsymbol { x } _ { t } + \Delta x _ { t } ^ { m } , y _ { t } + \Delta y _ { t } ^ { m } , w _ { t } + \Delta w _ { t } ^ { m } , h _ { t } + \Delta h _ { t } ^ { m } ) .
$$

Our improved spatial grounding loss function is in Sec. C.3 of the supplementary material.

# C More Details of the Methodology

As shown in Figure 3, our proposed SAVG-DETR consists of an aerial video-text feature extractor, a multimodality multi-scale spatio-temporal encoder, and a hierarchical progressive decoder. In this section, we present a more concrete exposition for our multi-modality multi-scale spatio-temporal encoder (Sec. C.1), hierarchical progressive decoder (Sec. C.2), and improved spatial grounding loss function (Sec. C.3).

# C.1 Multi-Modality Multi-Scale Spatio-Temporal Encoder

Figure 12: The different types of multi-modal multi-scale encoder variants and the evolution process. The number of blue arrows indicates the number of visual scales.

The introduction of multi-scale features in UAV object detection can accelerate convergence and improve performance [53, 54]. Inspired by this, we introduce multi-scale visual features into the traditional multimodality spatio-temporal encoder. However, computing the self-attention between multi-scale visual features and language features for each frame is computationally expensive and unaffordable. To overcome this problem, we rethink the structure of the spatio-temporal encoder. In order to intuitively understand the design idea, we show the different types of encoder variants and the evolution process in Figure 12. The details are as follows:

• The initial variant A directly connects multi-modal and multi-scale features without any encoding or fusion, which will not be effectively used for decoding.   
• Variant B inserts a single-scale multi-modal encoder to first conduct intra-scale multimodal encoding, followed by feature concatenation for output.   
• Variant C directly feeds concatenated multi-modal multi-scale features into a transformer encoder, performing cross-scale cross-modal interaction.   
• Variant D decouples multi-scale multi-modal interaction into two cascaded processes of intra-scale multi-modal encoding and CNN-based cross-scale multi-modal fusion.

Figure 13: Intra-scale multi-modality interaction branch is a stack of $N$ layers. Each layer consists of spatial interaction layer and temporal interaction layer. The spatial interaction layer fuses information across spatial dimensions and vision-language modalities locally in each frame. The temporal interaction layer fuses information across temporal dimensions in the global video-language context.

• Variant E proposes a more refined and enhanced framework that cascades intra-scale multi-modal interaction and cross-scale visual fusion based on D. Our framework only performs intra-scale multimodal interaction on $S _ { 5 }$ and visual-only multi-scale fusion, which further reduces the computational cost of variant D. This is because high-level features contain richer semantic concepts about the object and can capture the referred object entity in conjunction with the language modality. However, multi-modal interaction of low-level features lacking semantic information may introduce confusion or redundancy with high-level multi-modal interactions.

Based on the above analysis, we propose the Intra-Scale Multi-Modality Interaction Branch and the Cross-Scale Visual-only Fusion Branch.

# C.1.1 Intra-scale Multi-modality Interaction Branch

This branch aims to model multi-modality interactions between the language features $\pmb { F } _ { l }$ and high-level aerial video features F v5 = F v5t ∈ RC×Nv5 	T Specifically, the branch consists of a $N$ layer encoder based on self-attention. Each layer starts with a spatial interaction layer followed by a temporal interaction layer, as shown in Figure 13. The spatial interaction layer can conduct local spatial attention on each frame. We introduce a learnable embedding $\pmb { F } _ { t } ^ { f } \in \mathbb { R } ^ { C \times 1 }$ (namely frame token) in $t$ -th frame to capture the spatial context of the referred object through intra-modality and inter-modality interactions. Then, we formulate the joint input tokens $\pmb { x } _ { t } ^ { s }$ of the spatial interaction layer on the $t$ -th frame as:

$$
\pmb { x } _ { t } ^ { s } = \underbrace { [ \pmb { F } _ { v 5 _ { t } } ^ { 1 } , \pmb { F } _ { v 5 _ { t } } ^ { 2 } , \ldots . \pmb { F } _ { v 5 _ { t } } ^ { N _ { v 5 } } } _ { v i d e o t o k e n s \ \pmb { F } _ { v 5 _ { t } } } , \underbrace { \pmb { F } _ { l } ^ { 1 } , \pmb { F } _ { l } ^ { 2 } , \ldots . \pmb { F } _ { l } ^ { N _ { l } } } _ { l a n g u a g e \ t o k e n s \ \pmb { F } _ { l } } , \pmb { F } _ { t } ^ { f } ] .
$$

After obtaining the input $\pmb { x } _ { t } ^ { s } \in \mathbb { R } ^ { C \times ( N _ { v 5 } + N _ { l } + 1 ) }$ as described above, we apply the self-attention across spatial dimensions to embed $\pmb { x } _ { t } ^ { s }$ . To retain the positional and modality information, we add learnable position encodings to the input $\pmb { x } _ { t } ^ { s }$ of each layer. Thanks to the attention mechanism, frame tokens $\boldsymbol { F } ^ { f } = \{ \boldsymbol { F } _ { t } ^ { f } \} _ { t = 1 } ^ { T }$ fuse information across spatial dimensions of visual and textual modalities. The spatial interaction layer conducts local spatial modeling for each frame but lacks global temporal modeling which is important for the prediction consistency among aerial video frames. To address this issue, we propose the temporal interaction layer which applies the self-attention across temporal dimensions between learnable frames tokens. Similarly, we introduce a learnable embedding $F ^ { v } \in \mathbb { R } ^ { 1 \times C }$ (namely video token) to capture the global aerial video-text context. We formulate the joint input tokens $\boldsymbol { x } ^ { t e }$ of the temporal interaction layer as:

$$
\boldsymbol { x } ^ { t e m } = \underbrace { [ \boldsymbol { F } _ { 1 } ^ { f } , \boldsymbol { F } _ { 2 } ^ { f } , \ldots , \boldsymbol { F } _ { T } ^ { f } } _ { f r a m e \ t o k e n s \ F ^ { f } } , \boldsymbol { F } ^ { v } ] ,
$$

where $\pmb { x } ^ { t e m } \in \mathbb { R } ^ { C \times ( T + 1 ) }$ . To retain the temporal information, we add a sinusoidal temporal position encoding to the positional part of the input $\boldsymbol { x } ^ { t e m }$ . After the intra-scale multi-modality interaction branch, we split the aerial video features $\pmb { F } _ { v 5 } ^ { N } \in \mathbb { R } ^ { T \times C \times N _ { v 5 } }$ and language features $\pmb { F } _ { l } ^ { N } \in \mathbb { R } ^ { T \times C \times N _ { l } }$ from the output $\pmb { x } ^ { s } \in$ $\mathbb { R } ^ { T \times C \times ( N _ { v 5 } + N _ { l } + 1 ) }$ at layer $N$ and split the output $\boldsymbol { x } ^ { t e m }$ at layer $N$ to frame tokens $\pmb { F } ^ { f } \in \mathbb { R } ^ { T \times C }$ and video tokens $F ^ { v } \in \mathbb { R } ^ { 1 \times C }$ . Then we input the high-level video features into the cross-scale visual-only fusion branch, the language features into the hierarchical progressive decoder, and the frame tokens and video tokens into the query and position generator.

# C.1.2 Cross-scale Visual-only Fusion Branch

The structure of this branch is illustrated in Figure 14. The flattened multi-scale features $\{ F _ { v 3 } , F _ { v 4 } , F _ { v 5 } ^ { N } \}$ are restored to the same shape as the feature maps $\{ S _ { 3 } , S _ { 4 } , S _ { 5 } \}$ as input. The fusion block including two $1 \times 1$ convolutions and 3 RepBlocks [60] can fuse two adjacent scale features into a new feature. First, to enhance the detection performance of small and occluded objects, we introduce the MSFF-FE module on the large-scale low-level feature $\pmb { F } _ { v 3 }$ . This module employs a cross-stage partial strategy to fuse spatial and frequency domain information from multiple scales, thereby maximally preserving the details of small objects. Second, to prevent the loss of critical spatial details during vanilla downsampling, we introduce a frequency-focused down-sampling strategy that preserves dual-domain information. Finally, to ensure that the semantic information of high-level features can be fully transferred to low-level features, we introduce the SAC module. By aligning and fusing scale $S _ { 5 }$ with $S _ { 3 }$ , we enhance the semantic representation capability of low-level visual features. The detailed calculation process of the MSFF-FE module, FD strategy, and SAC module can be found in the literature [23]. After the cross-scale visual-only fusion procedure, we flatten the fused multi-scale features and harvest multi-level visual features $\pmb { F } _ { v i } ^ { F } \in \mathbb { R } ^ { T \times C \times N _ { v i } } ( i = 3 , 4 , 5 )$ . Then we input the multi-level visual features to our hierarchical progressive decoder for grounding object:

$$
V _ { l o w - l e v e l } , V _ { m i d - l e v e l } , V _ { h i g h - l e v e l } = F _ { v 3 } ^ { F } , F _ { v 4 } ^ { F } , F _ { v 5 } ^ { F } .
$$

Figure 14: The structure of cross-scale visual-only fusion branch. MSFF-FE denotes the multi-scale feature fusion with frequency enhancement module. FD denotes frequency-focused down-sampling. SAC represents semantic alignment and calibration module.

# C.2 Hierarchical Progressive Decoder

Our proposed hierarchical progressive decoder consists of three submodules: the multi-level language modulation module, the query and position generator, and the multi-level progressive spatial decoder. The modulation module integrates multi-scale visual information into language features. The generator yields context-rich object queries and initial reference anchor boxes. Previous object detectors [56, 57] amplify the importance of low-level features to enhance small object detection capabilities. Therefore, the multi-level progressive spatial decoder decodes from high level to low level, and gradually increases the number of decoding layers for lower-level features. Unlike existing methods, our method does not directly regress the bounding box by cascading a prediction head after the decoder. To improve the prediction consistency, reference anchors as positional embedding constrict the grounding region at each decoder layer. The queries are used to predict offsets and to update the reference anchors at each layer. This framework progressively refines reference anchors of the referred object, eventually grounding the spatial tube.

# C.2.1 Multi-level Language Modulation Module

As shown in Figure 4, the multi-level language modulation module is a cross-attention mechanism with the SoftMax activation function. The resulting multi-level language features at different levels are:

$$
{ \bf L } _ { l o w - l e v e l } , { \bf L } _ { m i d - l e v e l } , { \bf L } _ { h i g h - l e v e l } = { \bf F } _ { l } ^ { 3 } , { \bf F } _ { l } ^ { 4 } , { \bf F } _ { l } ^ { 5 } ,
$$

where $\mathbf { \mathcal { F } } _ { l } ^ { i } = \left\{ \mathbf { \mathcal { F } } _ { l t } ^ { i } \right\} _ { t = 1 } ^ { T } \left( i = 3 , 4 , 5 \right)$ . The subsequent spatial decoder can utilize multi-level language features as guidance to make queries decode the more relevant object regions in different levels of visual features.

# C.2.2 Query and Position Generator

The structure is shown in Figure 4. Firstly, we project the video tokens $\pmb { F } ^ { v }$ as the initial queries:

$$
Q _ { t } ^ { 0 } = W _ { q } { \cal F } ^ { v } + b _ { q } ,
$$

where frame $Q _ { t } ^ { 0 } \in \mathbb { R } ^ { C }$ and n ob $W _ { q }$ and quer $b _ { q }$ ameters. The . The positio $\pmb { Q } _ { t } ^ { 0 }$ is temporally replicated part of the initial queries $T$ mes for eachis computed ${ Q } ^ { 0 } = \left\{ { Q } _ { t } ^ { 0 } \right\} _ { t = 1 } ^ { \bar { T } }$ $Q ^ { 0 }$ using the initial reference anchor boxes $\pmb { B } ^ { 0 }$ . For the subsequent decoder layers, these queries and anchor boxes are updated iteratively.

# C.2.3 Multi-level Progressive Spatial Decoder

As shown in Figure 4, each layer consists of six submodules: positional embedding, temporal self-attention, language cross-attention, visual cross-attention, feed-forward network (FFN), and offsets generator.

First, the corresponding positional embedding process of the $m$ -th layer is as follows:

$$
P _ { t } ^ { m } = \mathrm { M L P } ( \mathrm { S i n E m b e d } ( b _ { t } ^ { m - 1 } ) ) .
$$

The multi-layer perception (MLP) consists of 2 fully connected layers. In addition to positional embedding $\mathbf { \nabla } _ { \pmb { t } } m$ sinusoidal temporal positional encoding is added to the positional part of the object queries.

Then, the temporal self-attention applies a multi-head self-attention (MHSA) to the object queries along the temporal dimension. The long temporal dependence is modeled by temporal self-attention across frames. Next, based on multi-head cross-attention (MHCA), MPSD utilizes multi-level language and visual features as guidance to progressively decode the object position from high-level to low-level. The lower-level feature contains more spatial details, which is beneficial to spatial grounding. We update the object queries $Q ^ { m }$ in each spatial decoder layer.

# C.3 Training Objectives

The ground-truth spatial tube contains the bounding box sequence $B = \{ b _ { t } \} _ { t = 1 } ^ { T }$ . The final predicted box sequence is obtained by $\hat { \pmb { B } } = \{ \pmb { b } _ { t } ^ { M } \} _ { t = 1 } ^ { T }$ . The existing literature [17, 19, 20] utilizes the weighted sum of standard $L _ { 1 }$ loss $\mathcal { L } _ { L _ { 1 } }$ and the Generalized Intersection over Union (GIoU) loss $\mathcal { L } _ { G I o U }$ as the spatial grounding loss. However, $\mathcal { L } _ { G I o U }$ is less effective for small objects in bounding box regression, especially when the IoU value is low. Inspired by existing work [61], we adopt larger auxiliary bounding boxes to calculate losses, as illustrated in Figure 15. We introduce a scaling-up ratio $r$ to control the width and height of auxiliary ground-truth boxes $B ^ { ' }$ and auxiliary predicted boxes $\hat { B } ^ { ' }$ . Formally, the auxiliary IoU is calculated as:

$$
\mathrm { A u x \mathrm { - } I o U = \frac { O v e r l a p } { U n i o n } = \frac { | \hat { \boldsymbol B } ^ { ' } \cap { \boldsymbol B } ^ { ' } | } { | \hat { \boldsymbol B } ^ { ' } \cup { \boldsymbol B } ^ { ' } | } . }
$$

Then, we define the auxiliary GIoU loss as:

$$
\mathcal { L } _ { A u x G I o U } = \mathcal { L } _ { G I o U } + \mathrm { I o U - A u x \mathrm { - I o U } } .
$$

Finally, the spatial aerial video grounding loss is defined as:

$$
\mathcal { L } = \lambda _ { L _ { 1 } } \mathcal { L } _ { L _ { 1 } } ( \hat { B } , B ) + \lambda _ { A u x G I o U } \mathcal { L } _ { A u x G I o U } ( \hat { B } , B ) .
$$

Figure 15: The illustration of larger auxiliary bounding boxes.
