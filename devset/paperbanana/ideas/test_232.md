# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Overview of the DISCOVR framework. An input video is tokenized into 3D patches for the video branch and per-frame 2D patches for the image branch. Both encoders perform masked self-distillation. Masked video tokens are reconstructed by the video decoder, and dense semantic features are extracted from the image encoder. The $\mathcal { L } _ { \mathrm { S C D } }$ loss then aligns these outputs, distilling fine-grained spatial semantics into the video representation to produce rich spatio-temporal features.

## Method section

# 3 Methodology

The modelling of echocardiography video-based tasks poses unique challenges, as models must simultaneously detect fine-grained anatomical details, such as subtle septal defects, and accurately track how these features evolve throughout the cardiac cycle to reliably identify anomalies. We propose a unified self-supervised framework addressing these aspects without relying on labelled data or external pretrained models. Our method integrates three complementary techniques: (1) video self-distillation to capture global cardiac motion, (2) online spatial guidance to learn finegrained structural information, and (3) semantic cluster distillation (SCD) loss to transfer fine-grained semantic knowledge from the evolving image encoder to the video model.

# 3.1 Video Self-Distillation

To capture how cardiac structures evolve throughout the cardiac cycle, it is essential to learn spatiotemporal representations from echocardiography videos. We propose a video-level self-distillation framework based on a student-teacher architecture with Vision Transformer (ViT)-based encoders (Fig. 2) that models temporal dynamics and improves understanding of global heart motion. Given a video input $v$ , we partition it into non-overlapping 3D space-time patches (tube tokens), and prepend a learnable class (CLS) token, resulting in a sequence $x _ { 0 } , x _ { 1 } , \ldots , x _ { N }$ , where $x _ { 0 }$ is the CLS token.

The teacher encoder $E _ { \theta _ { t } }$ processes the complete, unmasked video to produce a global representation, whereas the student encoder $E _ { \theta _ { s } }$ processes multiple masked variants $v _ { \mathcal { M } 1 } , \ldots , v _ { \mathcal { M } _ { M } }$ , each applying distinct random space-time masks to enforce inference of missing content.

Both encoders output a global video representation via the CLS token:

$$
z _ { t } = E _ { \theta _ { t } } ( v ) [ 0 ] , \quad z _ { s } ^ { ( m ) } = E _ { \theta _ { s } } ( v _ { \mathcal { M } _ { m } } ) [ 0 ] .
$$

The teacher parameters are updated using an exponential moving average (EMA) of the student parameters:

$$
\theta _ { t }  \lambda \theta _ { t } + ( 1 - \lambda ) \theta _ { s } , \quad \lambda \in [ 0 , 1 ) .
$$

These CLS embeddings are subsequently mapped through linear projection heads characterized by learnable weight matrices $W _ { t }$ (teacher) and $W _ { s }$ (student). The resulting embeddings are transformed into probability distributions via temperature-scaled softmax operations:

$$
P _ { t } = \mathrm { s o f t m a x } \left( \frac { W _ { t } z _ { t } } { \tau _ { t } } \right) , \quad P _ { s } ^ { ( m ) } = \mathrm { s o f t m a x } \left( \frac { W _ { s } z _ { s } ^ { ( m ) } } { \tau _ { s } } \right) ,
$$

where $\tau _ { t }$ and $\tau _ { s }$ are temperature parameters for the teacher and student, respectively.

We align these probability distributions using the cross-entropy loss:

$$
\mathcal { L } _ { \mathrm { s s l } } ^ { v i d } = \frac { 1 } { M } \sum _ { m = 1 } ^ { M } H ( P _ { t } , P _ { s } ^ { ( m ) } ) ,
$$

where $H$ denotes cross-entropy. This approach encourages the student to match the teacher’s global representation of cardiac motion, despite observing only incomplete views of the video. Through video-level self-distillation, the student learns to recover the evolving dynamics of anatomical landmarks, capturing coherent motion patterns and structural features relevant to global heart function throughout the cardiac cycle.

# 3.2 Fine-Grained Online Spatial Guidance

Although video self-distillation promotes temporal consistency and global abstraction, it tends to overlook fine-grained spatial features, particularly those critical to clinical interpretation in echocardiography. Echocardiography imaging captures the dynamics and appearance of anatomically complex structures, where capturing subtle spatial details, such as mitral valve leaflet motion, septal wall thickness, or endocardial border definition, is crucial. To address this, we introduce a two-part strategy for enriching spatial detail and semantic structure in video representations:

a). Masked Image Self-Distillation. An online image encoder is trained to learn spatially rich features from partially masked images, enabling the extraction of fine-grained semantic concepts. b). Semantic Cluster Distillation (SCD). A cross-modal clustering objective aligns reconstructed video tokens with spatial image features, encouraging the video model to organize its representation space around semantically meaningful structures.

# 3.2.1 Masked Image Self-Distillation

To learn fine-grained semantic features, we train an image encoder $\scriptstyle { \mathcal { T } } _ { \theta }$ in parallel with the video encoder. Each video $v$ is decomposed into individual frames $\{ x _ { t } \}$ , which are processed independently. For each frame $x$ , the teacher image encoder $\mathcal { T } _ { \theta _ { t } }$ receives the full-resolution image, while the student encoder $\mathcal { T } _ { \theta _ { s } }$ is given $N$ randomly masked variants $\{ x _ { \mathcal { M } _ { i } } \} _ { i = 1 } ^ { N }$ . Each output is projected using distinct learnable heads $W _ { t }$ (teacher) and $W _ { s }$ (student), followed by softmax normalization:

$$
P _ { s } ^ { ( i ) } = \mathrm { s o f t m a x } \left( \frac { W _ { s } \mathcal { Z } _ { \theta _ { s } } ( x _ { \mathcal { M } _ { i } } ) } { \tau _ { s } } \right) , \quad P _ { t } = \mathrm { s o f t m a x } \left( \frac { W _ { t } \mathcal { Z } _ { \theta _ { t } } ( x ) } { \tau _ { t } } \right) ,
$$

where $\tau _ { s }$ and $\tau _ { t }$ are temperature parameters. The loss function encourages the student to match the teacher’s predictions across all masked views:

$$
\mathcal { L } _ { \mathrm { s s l } } ^ { i m g } = \frac { 1 } { N } \sum _ { i = 1 } ^ { N } H ( P _ { t } , P _ { s } ^ { ( i ) } ) ,
$$

with $H ( \cdot , \cdot )$ denoting the cross-entropy. This training objective promotes the emergence of spatially grounded representations that encode fine-grained clinical concepts such as fetal heart valves, ventricular anatomy, and septal delineation that may be underrepresented in purely temporal learning.

# 3.2.2 Semantic Cluster Distillation (SCD)

While Masked Image Self-Distillation enables the image encoder to learn spatially grounded representations that capture fine-grained clinical concepts, it does not transfer this knowledge to the video encoder. As a result, the spatial and temporal representations remain disjoint. To bridge this gap, we introduce Semantic Cluster Distillation $( S C D )$ , a cross-modal objective that distills semantic structure from the image encoder, guiding the video encoder to incorporate fine-grained spatial detail into its token representations.

Given a masked video input, the student video encoder $E _ { \theta _ { s } }$ processes the visible tokens to produce latent representations, which are then passed to a decoder $\psi$ that reconstructs token-level features $\hat { \mathbf { z } } _ { v } \in \mathbb { R } ^ { \pm \times N \times D }$ , where $B$ is the batch size, $N$ is the number of masked tokens, and $D$ is the feature dimension. In parallel, the corresponding video frames are processed by the image encoder $\mathcal { T } _ { \theta _ { t } }$ , producing spatial features $\hat { \mathbf { z } } _ { i } \in \mathbb { R } ^ { \left| B \times N \times \check { D } \right. }$ t. These image features are detached from the gradient flow and serve as semantic targets. Both sets of features are projected onto a shared set of learnable prototypes $P \in \mathbb { R } ^ { K \times D }$ , resulting in similarity scores:

$$
\mathbf { s } _ { v } = \frac { \hat { \mathbf { z } } _ { v } P ^ { \top } } { \tau } , \quad \mathbf { s } _ { i } = \frac { \hat { \mathbf { z } } _ { i } P ^ { \top } } { \tau } ,
$$

where $\tau$ is a temperature scaling parameter and $K$ is the number of prototypes. The resulting scores are transformed into Sinkhorn soft cluster targets using the Sinkhorn-Knopp algorithm:

$$
\mathbf { q } _ { v } = \mathrm { S i n k h o r n } ( \mathbf { \bar { s } } _ { v } ) , \quad \mathbf { q } _ { i } = \mathrm { S i n k h o r n } ( \mathbf { s } _ { i } ) .
$$

The SCD loss symmetrically aligns the two modalities by minimizing the cross-entropy between their soft cluster assignments:

$$
\mathcal { L } _ { \mathrm { S C D } } = \mathrm { C E } ( \mathbf { s } _ { v } , \mathrm { s t o p g r a d } ( \mathbf { q } _ { i } ) ) + \mathrm { C E } ( \mathbf { s } _ { i } , \mathrm { s t o p g r a d } ( \mathbf { q } _ { v } ) ) ,
$$

Table 1: Comparison of video anomaly detection methods on three echocardiography datasets. Our method consistently outperforms SOTA approaches, demonstrating improved effectiveness in identifying cardiac abnormalities across diverse patient populations.   
Figure 3: Zero-Shot classification comparison: (Top) The sweep from four-chamber to three-vessel view reveals smaller left-sided structures (LV and Ao) versus right-sided (RV and PA), consistent with coarctation of the aorta. (Middle) DISCOVR correctly identifies the abnormality, focusing on the ventricles in the four-chamber view and the Ao and PA in the vessel view. (Bottom)A backbone pretrained with MVD, in contrast, misclassifies the video as normal.

where gradients are propagated only through the video model and the prototype matrix $P$ , while the image encoder is updated solely via its own self-distillation loss. This guides the video encoder to anchor its token representations to the spatially grounded clusters discovered by the image encoder, thereby distilling fine-grained anatomical detail into its temporal feature space. Semantic Cluster Distillation thus embeds spatial semantics within temporal features, yielding spatio-temporal representations that capture anatomically relevant detail in echocardiography videos.
