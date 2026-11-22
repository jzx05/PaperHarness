# 3 Method

## Figure caption (what the figure must convey)

Figure 3: ZEBRA consists of two key components: (1) Subject-Invariant Feature Extraction, which disentangles subject-invariant representations from brain activity using adversarial learning and residual decomposition $(\Section 3.2 )$ ; and (2) Semantic-Specific Feature Extraction, which aligns semantic information in brain features with vision-language embeddings via supervised learning and gradient reversal $( \Section 3.3 )$ . During inference, only the invariant projection path is used, enabling zero-shot generalization to unseen subjects.

## Method section

# 3 Method

As illustrated in Fig. 3, based on a baseline with a ViT-based brain encoding backbone and a unCLIP generative model $\ S 3 . 1 ,$ ZEBRA improves this with two main components: (1) a Subject-Invariant Feature Extraction module that maps brain visual representations to shared latent space by exploring

Figure 3: ZEBRA consists of two key components: (1) Subject-Invariant Feature Extraction, which disentangles subject-invariant representations from brain activity using adversarial learning and residual decomposition $( \ S | 3 . 2 )$ ; and (2) Semantic-Specific Feature Extraction, which aligns semantic information in brain features with vision-language embeddings via supervised learning and gradient reversal $( \ S \bigcirc . 3 )$ . During inference, only the invariant projection path is used, enabling zero-shot generalization to unseen subjects.

subject-invariant features $( \ S _ { \underline { { 3 . 2 } } \underline { { ) } } }$ , and (2) a Semantic-Specific Feature Extraction module that injects semantic features into the shared latent space. $( \ S 3 . 3 )$ .

# 3.1 Baseline Framework

Our baseline framework primarily consists of a ViT-based fMRI encoder (fMRI-PTE $\pmb { \mathbb { B 4 } }$ , pretrained on the UK Biobank dataset $\dot { \left[ \left| 3 6 \right| \right] }$ ) that maps fMRI data from different subjects into a shared latent space, and a diffusion prior network that converts the latent brain embeddings into vision features for image generation using Stable Diffusion. Given an fMRI scan and its corresponding visual stimulus $y$ , we first transform the fMRI data into a unified 2D brain activation map $\bar { \textregistered 4 }$ , resulting in a single-channel image $x \in \mathbb { R } ^ { 2 5 6 \times 2 5 6 }$ . The fMRI encoder then converts this 2D surface map into a latent representation $\pmb { { E } } \in \mathbb { R } ^ { B \times L \times C _ { 1 } }$ , where $B$ is the batch size, $L$ is the number of tokens, and $C _ { 1 }$ is the brain feature dimension. Then the latent representation $\pmb { \cal E }$ is converted to embeddings in CLIP space $\pmb { F } \in \mathbb { R } ^ { B \times L \times C _ { 2 } }$ as guidance for reconstruction. Following MindEye2 [4], we utilize a diffusion prior $\textcircled { 1 3 7 }$ to transform the fMRI-CLIP embedding $\pmb { F }$ into a reconstructed OpenCLIP vision embedding $F _ { y }$ of the corresponding visual stimulus. Similar to DALL·E 2 $\pmb { \Vert 3 7 } \Vert$ , the diffusion prior is trained to minimize the mean squared error (MSE) between predicted and target embeddings:

$$
\begin{array} { r } { \mathcal { L } _ { p r i o r } = \mathbb { E } _ { F _ { y } , F \epsilon \sim \mathcal { N } ( 0 , 1 ) } \left\| \epsilon ( F ) - F _ { y } \right\| ^ { 2 } . } \end{array}
$$

The training of the baseline model involves three losses: (1) a contrastive loss $\mathcal { L } _ { \mathrm { { C L I P } _ { t } } }$ between the predicted CLIP text embedding $F ^ { t }$ and the ground truth $F _ { y } ^ { t }$ ; (2) a contrastive loss $\mathcal { L } _ { \mathrm { { C L I P } _ { v } } }$ between the predicted CLIP vision embedding $\pmb { F } \in \mathbb { R } ^ { B \times N \times C }$ and the ground truth $F _ { y } ^ { v }$ ; and (3) the diffusion prior loss $\mathcal { L } _ { p r i o r }$ . Both $\mathcal { L } _ { \mathrm { { C L I P } _ { t } } }$ and $\mathcal { L } _ { \mathrm { { C L I P _ { y } } } }$ adopt the BiMixCo loss, which aligns video frames and corresponding fMRI signals using a bidirectional contrastive objective and MixCo-based data augmentation, detailed in the Supplementary.

# 3.2 Subject-Invariant Feature Extraction

Residual Decomposition & Adversarial Training. fMRI signals are highly idiosyncratic across individuals, making direct modeling challenging. To enable generalization, it is essential to filter out subject-specific noise and retain only invariant, stimulus-relevant components. The goal of Subject-Invariant Feature Extraction (SIFE) is to disentangle general brain representations into two components: subject-invariant features and subject-specific features. This disentanglement is achieved via residual decomposition, where we employ self-attention blocks $\mathcal { F } _ { i } ( \cdot )$ as the invariant feature extractor to derive subject-invariant features: $E _ { i } = \mathcal { F } _ { i } ( E )$ . The choice of self-attention is not essential to enforcing invariance—which is primarily driven by the gradient reversal layer (GRL) and the associated adversarial losses—but serves to maintain architectural consistency with the brain encoder based on ViT. Subsequently, the subject-specific features are obtained as the residual difference: $\pmb { { \cal E } } _ { s } = \pmb { { \cal E } } - \pmb { { \cal E } } _ { i }$ . This residual decomposition ensures that the extracted $\mathbf { \mathcal { E } } _ { i }$ captures components common across subjects, while $\pmb { { \cal E } } _ { s }$ accounts for individual variability. The decomposition is further regularized by adversarial and supervised objectives to enforce disentanglement constraints and semantic consistency. To ensure that $\mathbf { \mathcal { E } } _ { i }$ is truly invariant to subject identity, we apply an adversarial training strategy $\textcircled { \lvert 3 8 \rvert }$ . Specifically, a subject discriminator $\mathcal { D } _ { d i s }$ is trained to maximize its ability to predict the subject label from $\mathbf { \mathcal { E } } _ { i }$ , while the invariant extractor ${ \mathcal { F } } _ { i }$ aims to produce features that prevent $\mathcal { D } _ { d i s }$ from correctly identifying the subject. This adversarial objective is formulated as the following min-max game:

$$
\operatorname* { m i n } _ { \theta _ { \mathcal { E } } , \theta _ { \mathcal { F } } } \operatorname* { m a x } _ { \theta _ { \mathcal { D } _ { d i s } } } \left\{ \mathcal { L } _ { d i s } ^ { E } : = - \mathbb { E } _ { x , s \sim \mathcal { X } , \mathcal { S } } \left[ s \log \mathcal { D } _ { d i s } ( \mathcal { E } ( \mathcal { F } _ { i } ( E ) ) ] \right\} , \right.
$$

where $s$ denotes the subject label. To guide the learning of subject-specific features $\pmb { { \cal E } } _ { s }$ , we introduce a subject classifier $\mathcal { D } _ { c l s }$ , which is trained to predict the subject identity from $E _ { s }$ . Its parameters $\theta _ { \mathcal { D } _ { c l s } }$ are optimized via the following classification loss:

$$
\operatorname* { m i n } _ { \theta _ { \mathcal { D } _ { c l s } } } \left\{ \mathcal { L } _ { c l s } ^ { E } : = - \mathbb { E } _ { x , s \sim \mathcal { X } , \mathcal { S } } \left[ s \log \mathcal { D } _ { c l s } ( E _ { s } ) \right] \right\} .
$$

The residual decomposition mechanism inherently reduces the subject-specific signal in $\mathbf { \mathcal { E } } _ { i }$ , thereby promoting the inclusion of subject-invariant content. We assume that subject-irrelevant features largely overlap with shared semantic representations. Thus, enforcing $\mathbf { \mathcal { E } } _ { i }$ to be adversarially invariant ensures that it encodes generalizable brain features across individuals.

Representation Preservation Anchor. While adversarial training promotes subject-invariant representation learning, it may inadvertently distort the original high-dimensional brain feature space $\pmb { { \cal E } }$ . To counteract this, we introduce a representation preservation anchor via an auxiliary fMRI reconstruction task. Specifically, we employ a masked decoder $\mathcal { D } _ { r e c } ( \cdot )$ —comprising two deconvolution layers followed by a linear prediction head—to reconstruct the input signal as $\hat { x } = { \mathcal { D } } _ { r e c } ( E )$ . We adopt the mean absolute error (MAE) as the reconstruction loss, defined as:

$$
\begin{array} { r } { \mathcal { L } _ { r e c } = \mathbb { E } _ { ( x , \hat { x } ) \sim \mathcal { X } } \left[ \left| \hat { x } - x \right| \right] . } \end{array}
$$

This reconstruction task serves as an anchor to preserve essential neural information in the latent space, ensuring $\pmb { \cal E }$ retains both biological fidelity and semantic coherence under adversarial training.

# 3.3 Semantic-Specific Feature Extraction

Given the subject-invariant brain representation $\mathbf { \mathcal { E } } _ { i }$ from SIFE, we further inject semantic information from stimuli to enhance semantic-specific alignment. Similar to SIFE, the Semantic-Specific Feature Extraction $( S S F E )$ module consists of two components: Adversarial Training and a Representation Preservation Anchor.

Adversarial Training. We project brain features into the CLIP vision space using vision projectors composed of three linear layers with GELU activation $\textcircled { \ 3 9 }$ , yielding three types of CLIP-aligned embeddings: semantic-specific features $F _ { s } = \mathcal { P } _ { s } ( E _ { i } )$ , semantic-invariant features $F _ { i } = \mathcal { P } _ { i } ( E _ { s } )$ , and general representations $\mathbf { } F = \mathcal { P } ( E )$ . The disentanglement between $\pmb { F _ { s } }$ and $\pmb { F } _ { i }$ is driven by the residual decomposition in the brain feature space. To ensure $\pmb { F _ { s } }$ captures meaningful semantic information, we directly align it with OpenCLIP vision embeddings $F _ { y }$ , using the BiMixCo loss $\mathcal { L } _ { s p e } ^ { F }$ , detailed in the Supplementary.

To reinforce the semantic purity of $\pmb { F _ { s } }$ , we apply adversarial training to $\pmb { F } _ { i }$ , encouraging it to encode minimal semantic content. As a result of the residual structure, this pushes more semantic information into $\pmb { F _ { s } }$ . Specifically, we prepend a gradient reversal layer $[ \textcircled { 4 0 } ]$ before the projection: $F _ { i } = \mathcal { P } _ { i } [ \mathrm { G R L } ( E _ { s } ) ]$ , discouraging $\pmb { { \cal E } } _ { s }$ from aligning with CLIP target features. The corresponding adversarial

Figure 4: Representation Preservation Anchor of SSFE.

loss $\mathcal { L } _ { i n v } ^ { F }$ is also a BiMixCo loss with min-max game similar to Eq. $( 2 )$ and omitted here.

Representation Preservation Anchor. Similar to SIFE, to ensure semantic consistency in the latent space, we introduce a preservation anchor by aligning CLIP embeddings across three perspectives: classification, vision, and text. We employ a linear classifier $\mathcal { C } ( \cdot )$ on the $\pmb { \cal E }$ to predict the image label $\hat { c }$ , with a cross-entropy loss $\mathcal { L } _ { \mathrm { c l s } }$ . For vision and text alignments, we adopt BiMixCo losses $\mathcal { L } _ { \mathrm { C L I P } _ { v } }$ and $\mathcal { L } _ { \mathrm { C L I P } _ { t } }$ to align to CLIP image and text embeddings. The total semantic loss is $\mathcal { L } _ { \mathrm { s e m } } =$ $\mathcal { L } _ { \mathrm { c l s } } + \mathcal { L } _ { \mathrm { C L I P } _ { v } } + \mathcal { L } _ { \mathrm { C L I P } _ { t } }$ . The overall training loss can be described as:

$$
\mathcal { L } = \mathcal { L } _ { r e c } + \mathcal { L } _ { d i s } ^ { E } + \mathcal { L } _ { c l s } ^ { E } + \mathcal { L } _ { i n v } ^ { F } + \mathcal { L } _ { s p e } ^ { F } + \mathcal { L } _ { s e m } + \lambda \mathcal { L } _ { p r i o r } ,
$$

where $\lambda$ is set to 30 following previous methods [4].
