# 4 Methodology

## Figure caption (what the figure must convey)

Figure 3: Overview of the FlashMMR Framework. In Feature Extraction, video and query features are extracted via frozen encoders. The textual feature, combined with encoded dummy tokens, forms the key, while the video feature serves as the query and the text feature as the value in Feature Fusion Module. This produces fused features $\{ f _ { i } \} _ { i = 1 } ^ { \tilde { L } _ { v } }$ (in purple), where color intensity indicates semantic relevance. During inference, the fused features are directly passed into the Multi-Scale Temporal Prediction Module to generate the final prediction $\{ ( s _ { i } , e _ { i } , \stackrel { . } { c _ { i } } ) \} _ { i = 1 } ^ { 3 }$ . During training, the Post-Verification Module further refines the initial prediction. Specifically, the fused features are aligned with the prediction to obtain a refined confidence score $p _ { i }$ and a self-similarity matrix $S _ { i }$ , both of which are supervised using the ground truth moments.

## Method section

# 4 Methodology

As shown in Figure 3, the proposed FlashMMR model extends traditional SMR pipeline by introducing a novel Post-Verification Module. This module effectively adapts the existing framework for addressing MMR tasks. The FlashMMR consists of three key components: Feature Extraction and Fusion, Multi-Scale Temporal Processing, and the Post-Verification.

# 4.1 Feature Extraction and Multi-Scale Temporal Processing

Different with Single-Moment Retrieval, the goal is to locate a multiple video segment that best matches a textual query. Given a video $\nu$ with clip-level features $\mathbb { V } = \bar { \{ v _ { i } \} } _ { i = 1 } ^ { L _ { v } }$ and a query $\mathcal { Q }$ with word features $\mathbb { Q } = \{ q _ { i } \} _ { i = 1 } ^ { L _ { q } }$ , the model predicts a set of temporal spans $\left( s _ { i } , e _ { i } , c _ { i } \right) _ { i = 1 } ^ { n }$ , where $( s _ { i } , e _ { i } )$ defines the -th predicted moment and $c _ { i }$ is its confidence score.

Feature Extraction. Consistent with previous research [12, 20, 21], we extract video features $\mathbb { V }$ using frozen SlowFast [4] and CLIP [26] encoders, while text features $\mathbb { Q }$ are derived from CLIP.

The input video is segmented into clips at a predefined frame rate $r$ (e.g., 0.5 FPS), and each clip is transformed into a feature representation $\bar { \{ \boldsymbol { v } _ { i } \in \mathbb { R } ^ { d } \} } _ { i = 1 } ^ { L _ { v } }$ , while each query word is encoded as {qi ∈ Rd}Lqi=1. Both modalities are projected into a shared space of dimension $d$ via MLPs. $L _ { v }$ and $L _ { q }$ denote the video clip number and query word count, respectively. The dummy token and dummy encoder used here are identical to those in [2, 21], and act as explicit sinks that absorb semantics irrelevant to the query. Further implementation details are provided in the supplementary material.

Cross-Feature Alignment. To enhance video-text feature alignment, we adopt a Adaptive Cross Attention (ACA) module [21], which integrates learnable dummy token to encode contextual information beyond explicit query representations. After we get the fused feature $\boldsymbol { F } \in \mathbb { R } ^ { L _ { v } \times d }$ from ACA, it is further refined using a Transformer Encoder for long-range dependencies.

Temporal Feature Layering. To capture temporal variations across different moment durations, we employ a multi-scale temporal processing. We construct a temporal feature pyramid by applying a series of 1D convolutions to $F$ :

$$
F _ { p } = { \left\{ \begin{array} { l l } { F , } & { { \mathrm { i f ~ } } p = 1 , } \\ { { \mathrm { C o n v 1 D } } ^ { p - 1 } ( F , { \mathrm { s t r i d e } } = 2 ) , } & { { \mathrm { i f ~ } } p = 2 , 3 , \ldots , P . } \end{array} \right. }
$$

This results in a set of downsampled fused feature maps $\{ F _ { p } | p = 1 , 2 , \ldots , P \}$ , capturing temporal dependencies at different granularities. Moment boundary predictions are computed at each scale using a shared convolutional head: $B _ { p } = \sigma ( { \mathrm { C o n v 1 D } } ( \sigma ( { \mathrm { C o n v 1 D } } ( F _ { p } ) ) ) ^ { \top } ) ^ { \top } \times C _ { p }$ , where $B _ { p } \in$ $\mathbb { R } ^ { \frac { L _ { v } } { 2 ^ { p - 1 } } \times 2 }$ represents boundary predictions, $C _ { p }$ is a learnable scaling parameter, and $\sigma$ is the activation function.

Adaptive Score Refinement. To improve moment retrieval confidence, we refine moment scores using both intra-scale and inter-scale scoring: $c _ { p } = { \mathrm { S c o r e H e a d } } _ { 1 } ( F _ { p } ) , \ p = 1 , 2 , \ldots , P , \ c _ { \mathrm { i n t r a } } =$ Concat $( c _ { 1 } , c _ { 2 } , \ldots , c _ { P } )$ , ${ \boldsymbol { c } } _ { \mathrm { i n t e r } } = { \bf S } { \mathrm { c o r e H e a d } } _ { 2 } ( { \bf C o n c a t } ( F _ { 1 } , F _ { 2 } , \dots , F _ { P } ) )$ . The final confidence score is computed as: $c _ { \mathrm { f i n a l } } = x \cdot c _ { \mathrm { i n t r a } } + ( 1 - x ) \cdot c _ { \mathrm { i n t e r } }$ , where $x$ is a learnable weighting factor.

We first obtain initial moment predictions. To better address the multi-moment setting, we introduce a post-verification module that enforces consistency across semantically related moments. This refinement leads to more diverse predictions and broader coverage in the multi-moment setting.

# 4.2 Post Verification Module

Post Verification Module refines initial predictions and improves alignment with the ground truth. It consists of two key components: Post-Processing with Feature Refinement and Semantic Consistency Control. We describe each component in detail below.

Post-Processing with Feature Refinement. Given the initial boundary predictions $\hat { B } \in \mathbb { R } ^ { 3 \times n }$ , where each predicted moment $\hat { b } _ { i } = ( s _ { i } , e _ { i } , c _ { i } )$ consists of start time $s _ { i }$ , end time $e _ { i }$ , and confidence score $c _ { i }$ , we apply a structured post-processing strategy inspired by prior refinement techniques [2, 21]. This step ensures that the predicted windows adhere to temporal constraints and enhances their interpretability. We employ a post-processing function $\mathcal F ( \cdot )$ parameterized by a set of structured constraints, including minimum and maximum window lengths, temporal clipping, and rounding heuristics:

$$
\tilde { B } = \mathcal { F } ( \hat { B } , \lambda _ { \mathrm { c l i p } } , \lambda _ { \mathrm { r o u n d } } ) ,
$$

where $\lambda _ { \mathrm { c l i p } }$ and $\lambda _ { \mathrm { r o u n d } }$ control boundary clipping and discretization granularity. This operation prevent excessively short or long predictions and align segments with predefined frame sampling rates. Following this step, each predicted interval is used to extract its corresponding multi-modal feature representation from the fused video embeddings $\boldsymbol { F } \in \mathbb { R } ^ { L _ { v } \times d }$ : $\mathbf { I } _ { i } = F [ s _ { i } \times r : e _ { i } \times r , : ]$ , where the feature segments $\mathbf { I } _ { i }$ are sampled based on the refined start and end timestamp.

Post Verification via Semantic Consistency Control. To re-evaluate the quality of predicted moments, we introduce a post-verification network $\mathcal { P } ( \cdot )$ , which models semantic consistency between retrieved intervals and their relevance to the query. This network is implemented as a recurrent module $\mathcal { P } _ { \mathrm { G R U } } ( \cdot )$ [3], capturing contextual dependencies across extracted moment representations: $p _ { i } = \sigma ( \mathcal { P } _ { \mathrm { G R U } } ( \mathbf { \bar { I } } _ { i } ) )$ , where $p _ { i }$ represents the refined confidence score assigned to each predicted moment, and $\sigma ( \cdot )$ is the activation function. The refined score $\mathbf { p } \in \mathbb { R } ^ { n }$ provides an confidence adjustment that used to mitigate errors in the initial moment retrieval process.

Table 2: Cross-Dataset Performance Comparison of SMR and MMR on QVHighlights and $\mathbf { Q V - M } ^ { 2 }$ . Experimental results for each method under three settings: (i) trained and evaluated on QVHighlights, (ii) trained on QVHighlights and evaluated on $\mathrm { Q V } – \mathbf { M } ^ { 2 }$ , and (iii) trained on $\mathrm { Q V } { \bf M } ^ { 2 }$ and evaluated on QVHighlights. The table reports the performance gains on both SMR and MMR tasks introduced by the new QV-M² dataset, and highlights the increased challenge that MMR poses to methods originally designed for SMR.   
We supervise the refined score $\mathbf { p }$ by leveraging the temporal Intersection-over-Union (tIoU) between predicted segments and ground-truth moments. Given the ground truth annotations $B ^ { * } = \{ ( s _ { j } ^ { * } , e _ { j } ^ { * } ) \}$ , we compute the tIoU matrix and select the highest overlap score for each prediction:

$$
\mathbf { I } \mathbf { \hat { o } } \mathbf { U } = \operatorname* { m a x } ( \mathrm { t I o U } ( \tilde { B } , B ^ { * } ) , \dim = - 1 ) .
$$

By incorporating this post-verification module, our method effectively re-evaluates and refines initial moment predictions, leading to to more accurate and coherent grounding in the multi-moment setting.

# 4.3 Training Objectives

Follow the previous work [2], we employ Focal Loss [14], L1 Loss, and Clip-Aware Score Loss to optimize classification labels, temporal boundaries, and clip-level confidence scores, respectively. Additionally, we introduce a post-verification loss to refine moment predictions through a combination of mean squared error (MSE) loss and contrastive representation (Cross-Entropy) loss: $\mathcal { L } _ { \mathrm { P V } } =$ $\lVert \mathbf { p } - \mathbf { I o } \mathbf { \hat { U } } \rVert _ { 2 } ^ { 2 } + \mathcal { L } _ { \mathrm { r e p r } } .$ .

The representation loss ${ \mathcal { L } } _ { \mathrm { r e p r } }$ enforces feature similarity consistency by encouraging temporally close frames to maintain high semantic coherence: $\begin{array} { r } { \mathcal { L } _ { \mathrm { r e p r } } = \dot { \sum } _ { i } \mathbf { C E } ( \mathbf { S } _ { i } , \dot { \mathbf { T } } _ { i } ) } \end{array}$ , where $\mathbf { S } _ { i }$ is a cosine similarity matrix computed over fusion features, and $\mathbf { T } _ { i }$ represents the pairwise segment agreement derived from ground truth moment labels.
