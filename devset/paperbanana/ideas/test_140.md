# 3 Methodology - Vireo

## Figure caption (what the figure must convey)

Figure 2: Overview of the proposed Vireo framework for OV-DGSS. (a) Framework Overview. Geometric-Text Query permeate our model: they’re injected in Tunable Vireo to align domain priors, reused in CMPE to guide multi-scale feature fusion, and employed in DOV-VEH as queries for open-vocabulary segmentation, forming a unified end-to-end loop. (b) Tunable Vireo. GeoText Query are used to inject structural-textual priors across multiple layers. Depth-aware fusion and attention optimization are applied between intermediate frozen layers to progressively refine representations. (c) Coarse Mask Prior Embedding (CMPE). Multi-scale features from VFM are combined with GeoText Query to provide dense supervision and gradient signals for downstream modules. (d) Domain-Open-Vocabulary Head (DOV-VEH). Multi-level features are processed by a Pixel Decoder and Transformer Decoder to produce final predictions guided by open-vocabulary text queries.

## Method section

# 3 Methodology - Vireo

We formulate the open-vocabulary DGSS problem as predicting a pixel-wise segmentation mask from an input image and a set of text labels. Given an image $I$ and a set of open-vocabulary class names $C$ , our goal is to produce a mask $M$ where each pixel is classified according to one of the classes in $C$ . As illustrated in Figure 2, our framework Vireo tackles this by leveraging frozen vision and text encoders with additional trainable prompt and depth modules for improved generalization, it consists of three key modules tailored for the OV-DGSS: (1) Tunable Vireo with GeoText Query: Introduces GeoText Query to inject and refine both geometric and textual information across layers of a frozen VFM. (2) Coarse Mask Prior Embedding (CMPE): Generates coarse prior masks to guide segmentation and reinforce gradient flow from the decoder back to the frozen encoder. (3) Domain-Open-Vocabulary Vector Embedding Head (DOV-VEH): Integrates visual, geometric, and semantic features to produce final OV-DGSS predictions.

# 3.1 Overview

The input RGB image $I \in \mathbb { R } ^ { H \times W \times 3 }$ is duplicated and independently fed into two frozen encoders: a VFM encoder $\mathcal { F } ^ { \bar { V } }$ and a DepthAnything encoder $\mathcal { F } ^ { D }$ . These backbones extract a series of multi-scale features $f _ { l } ^ { V }$ and $f _ { l } ^ { \dot { D } }$ respectively, where $l$ denotes the encoder layer index in $[ 1 , L ]$ . In parallel, a set of class labels $\mathcal { C } \doteq \{ c _ { 1 } , \ldots , c _ { K } \}$ is transformed into natural language prompts $T = \{ \mathtt { p r o m p t } _ { 1 } , \mathtt { . . . } , \mathtt { p r o m p t } _ { K } \}$ , which are encoded using a frozen CLIP text encoder $\check { \mathcal { F } ^ { T } }$ to obtain textual embeddings $t _ { k } \in \mathbb { R } ^ { d }$ . These features serve as shared semantic priors across the entire framework and are precomputed once at initialization. In the Tunable Vireo module, each layer receives a tuple $( f _ { l } ^ { V } , f _ { l } ^ { D } , t _ { k } )$ , and applies the GeoText Query $P _ { l }$ to align and refine the visual features. This is achieved by computing cross-modal attention maps $\mathcal { A } _ { l } = \mathrm { A t t n } ( P _ { l } , f _ { l } ^ { V } , f _ { l } ^ { D } , t _ { k } )$ followed by feature fusion and projection. The refined output $\hat { f ^ { V } } _ { l }$ is then forwarded back to update the VFM’s layer-wise activations.

We select the refined visual features $\{ f _ { l _ { i } } ^ { V } \} _ { i = 1 } ^ { 4 }$ from the VFM encoder at layers $l _ { 1 } = 8$ , $l _ { 2 } = 1 2$ , $l _ { 3 } = 1 6$ , and $l _ { 4 } = 2 4$ for downstream decoding. In the Coarse Mask Prior Embedding (CMPE) module, these features are first upsampled to a unified spatial resolution and passed through a channelspatial attention gating function $\mathcal { G } ( \cdot )$ . The gated outputs are then fused to form a global coarse feature $f ^ { M } \in \mathbb { R } ^ { d }$ . The $f ^ { M }$ is projected and matched with the text embeddings $t _ { k } \in \mathbb { R } ^ { d }$ to produce a coarse class probability map $\mathbf { \bar { \mathcal { M } } } \in \mathbb { R } ^ { H \times W \times K }$ , where $\mathcal { M }$ serves both as a weak supervision signal and as a prior to construct the query embeddings $\mathcal { Q }$ . The query prior is added to the GeoText Query and forwarded to the final segmentation head. In the Domain-Open-Vocabulary Vector Embedding Head (DOV-VEH), the multi-scale features $\{ \hat { f } _ { l _ { i } } ^ { V } \} _ { i = 1 } ^ { 4 }$ are passed through a pixel decoder $\mathcal { D } _ { p } ( \cdot )$ to enhance spatial representation, followed by a Transformer decoder $\mathcal { D } _ { T } ( \cdot )$ that leverages positional embedding. The GeoText Query serve as learnable queries and interact with both the decoded features and the text embeddings, producing pixel-level mask embeddings $\mathcal { E } _ { \mathrm { m a s k } } ( x , y ) \in \mathbb { R } ^ { d }$ and classification embeddings $\mathcal { E } _ { \mathrm { c l s } } ( k ) \in \mathbb { R } ^ { d }$ . The final prediction is $\hat { \mathcal { M } } ( x , y , k ) \in \mathbb { R } ^ { H \times W \times K }$ provides the pixel-wise semantic prediction with both fine-grained detail and open-vocabulary generalization capability.

# 3.2 Tunable Vireo with GeoText Query

To improve efficiency, we first precompute and share the textual prompt embeddings using a frozen CLIP text encoder $\dot { \mathcal { F } } ^ { T }$ . Specifically, a set of class labels $\mathcal { C } = \{ c _ { 1 } , \ldots , c _ { K } \}$ is transformed into language prompts $T = \{ \mathrm { p r o m p t } _ { 1 } , \dots , \mathrm { p r o m p t } _ { K } \}$ , which are encoded as $t _ { k } ~ = ~ \mathcal { F } ^ { T } ( \mathrm { p r o m p t } _ { k } )$ , where $t _ { k } \in \mathbb { R } ^ { d }$ . These embeddings are reused across all GeoText Prompt layers, CMPE, and DOV-VEH modules to avoid redundant computation.

During inference, the input image $I \in \mathbb { R } ^ { H \times W \times 3 }$ is simultaneously processed by a frozen visual encoder $\mathcal { F } ^ { V }$ and a frozen depth encoder $\mathcal { F } ^ { D }$ (e.g., DepthAnything). For each selected layer $l \in$ $\{ 1 , \ldots , L \}$ , we obtain the visual feature map $f _ { l } ^ { V } \bar { = } \mathcal { F } _ { l } ^ { V } ( { \bar { I } } )$ and the depth feature map $f _ { l } ^ { D } = { \bf \bar { \mathcal { F } } } _ { l } ^ { D } ( I )$ . Each layer of the Tunable Vireo module receives the tuple $( f _ { l } ^ { V } , f _ { l } ^ { D } , \{ t _ { k } \} )$ along with a layer-specific GeoText Prompt $P _ { l } \in \mathbb { R } ^ { N \times d }$ , where $N$ is the number of learnable queries.

The prompt $P _ { l }$ first interacts with the textual embeddings via a fusion block, then attends to both $f _ { l } ^ { V }$ and $f _ { l } ^ { D }$ through cross-attention mechanisms:

$$
\mathcal { A } _ { l } = \mathrm { C r o s s A t t n } ( P _ { l } , \ f _ { l } ^ { V } , \ f _ { l } ^ { D } , \ \{ t _ { k } \} ) .
$$

The attention outputs are fused via weighted summation, then passed through an MLP projection layer and multiplied element-wise with $P _ { l }$ . A residual connection adds this result to the original feature map $f _ { l } ^ { V }$ , yielding a refined visual representation $\hat { f } _ { l } ^ { V }$ . Finally, another MLP transforms $\hat { f } _ { l } ^ { V }$ into the input for the next VFM layer, and the updated GeoText Prompt $P _ { l + 1 }$ is passed forward.

This progressive refinement continues across all selected layers, enabling the model to inject and align geometric and semantic information at multiple scales, thereby enhancing cross-domain robustness and open-vocabulary generalization.

# 3.3 Coarse Mask Prior Embedding (CMPE)

We select the refined visual features $\{ \hat { f } _ { l _ { i } } ^ { V } \} _ { i = 1 } ^ { 4 }$ from the VFM encoder at layers $l _ { 1 } = 8$ , $l _ { 2 } = 1 2$ , $l _ { 3 } = 1 6$ , and $l _ { 4 } = 2 4$ , respectively. Each feature map is upsampled to a common spatial resolution $( H \times W )$ via bilinear interpolation, and then passed through an Adaptive Attention Gate (AAG) $\mathcal { G } ( \cdot )$ , which enhances informative channels and spatial regions. Specifically, AAG applies two $1 \times 1$ convolutions followed by ReLU and Sigmoid for channel attention, and a $3 \times 3$ convolution followed by Sigmoid for spatial attention.

The attended features are concatenated along the channel axis and fused via a $1 \times 1$ convolution to restore the embedding dimension $d$ , yielding a fused feature representation: $f ^ { M } = \mathrm { F u s e } ( \mathcal { G } ( \hat { f } _ { l _ { i } } ^ { V } ) )$ . We apply a residual addition between $f ^ { M }$ and the final layer output $\hat { f } _ { l _ { 4 } } ^ { V }$ to obtain the updated mask feature: $f ^ { M } = f ^ { M } + \hat { f } _ { l _ { 4 } } ^ { V }$ . This fused feature $f ^ { M } ( x , y ) \in \mathbb { R } ^ { d }$ is projected to the same dimension as the text embeddings $t _ { k } \in \mathbb { R } ^ { d }$ and compared via Einstein summation to generate a coarse semantic probability map $\bar { \mathcal { M } } ( x , y , k ) = \left. f ^ { M } ( \dot { x } , y ) , t _ { k } \right.$ , where $\mathcal { M } \in \mathbb { R } ^ { B \times K \times \breve { H } \times W }$ . This coarse mask is supervised with a segmentation loss to enhance gradient flow through the frozen encoder.

To generate query priors for the downstream segmentation head, we first normalize $\mathcal { M }$ across the spatial domain to derive attention weights:

$$
\alpha _ { k } ( x , y ) = \frac { \exp ( \mathcal { M } ( x , y , k ) ) } { \sum _ { x ^ { \prime } , y ^ { \prime } } \exp ( \mathcal { M } ( x ^ { \prime } , y ^ { \prime } , k ) ) } .
$$

Then, we compute the class-specific aggregated feature by spatially weighting $f ^ { M }$

$$
f _ { k } ^ { \mathrm { c l a s s } } = \sum _ { x , y } \alpha _ { k } ( x , y ) \cdot f ^ { M } ( x , y ) .
$$

Each $f _ { k } ^ { \mathrm { c l a s s } }$ is projected into the embedding space as $e _ { k } ^ { \mathrm { c l a s s } } \in \mathbb { R } ^ { d }$ , and combined with a set of learnable queries vectors $\{ q _ { j } \} _ { j = 1 } ^ { N _ { q } }$ to produce the query priors:

$$
q _ { j } ^ { \mathrm { p r i o r } } = \sum _ { k = 1 } ^ { K } { \mathrm { S o f t m a x } } ( \langle q _ { j } , ~ e _ { k } ^ { \mathrm { c l a s s } } \rangle ) \cdot e _ { k } ^ { \mathrm { c l a s s } } .
$$

The final query priors {qpriorj }Nqj=1 are added to the corresponding GeoText Query and forwarded into the Domain-Open-Vocabulary Vector Embedding Head (DOV-VEH).

# 3.4 Domain-Open-Vocabulary Vector Embedding Head (DOV-VEH)

The DOV-VEH module receives the refined multi-scale features $\{ \hat { f } _ { l _ { i } } ^ { V } \} _ { i = 1 } ^ { 4 }$ from the VFM encoder, where $l _ { 1 } = 8$ , $l _ { 2 } = 1 2$ , $l _ { 3 } = 1 6$ , and $l _ { 4 } = 2 4$ , along with the updated GeoText Query $\{ P _ { l } \}$ . These features are first processed by a pixel decoder $\mathcal { D } _ { p } ( \cdot )$ , which leverages multi-scale cross-attention to extract rich spatial context: $f ^ { \mathrm { p i x } } = { \mathcal { D } } _ { p } \left( { \hat { f } } _ { l _ { i } } ^ { V } \right)$ . The fused feature $f ^ { \mathrm { p i x } } \in \mathbb { R } ^ { H \times W \times d }$ is then compressed via a $1 \times 1$ convolution and enriched with sinusoidal positional encoding to preserve spatial structure.

Table 1: Performance comparison between our Vireo and existing OVSS and DGSS methods under Citys. $ A C D C + B D D . + M a p .$ , and GTA5. Citys. + BDD. $^ +$ Map. generalization settings. Top three results are highlighted as best , second , and third , respectively. $( \% )$   
The enhanced features are fed into a Transformer Decoder $\mathcal { D } _ { T } ( \cdot )$ , where the GeoText Query act as learnable queries. Through stacked layers of self-attention and cross-attention with $f ^ { \mathrm { p i x } }$ , the model captures fine-grained visual-semantic alignment, yielding a set of high-resolution mask features $\mathcal { E } _ { \mathrm { m a s k } } ( x , y ) \in \bar { \mathbb { R } } ^ { d }$ at each spatial position.

Simultaneously, the GeoText Query $\{ P \}$ are passed through a two-layer MLP and then interact with the text embeddings $\{ t _ { k } \}$ (precomputed from the CLIP text encoder) to produce classification-level representations $\mathcal { E } _ { \mathrm { c l s } } ( k ) \in \mathbb { R } ^ { d }$ . The final segmentation prediction $\hat { \mathcal { M } } \in \mathbb { R } ^ { H \times W \times K }$ is generated via an Einstein summation over the two embeddings:

$$
\hat { \mathcal { M } } ( x , y , k ) = \sum _ { d = 1 } ^ { D } \mathcal { E } _ { \mathrm { m a s k } } ( x , y , d ) \cdot \mathcal { E } _ { \mathrm { c l s } } ( k , d ) ,
$$

where $D$ is the feature embedding dimension. This design enables DOV-VEH to generate pixel-level segmentation masks that are both spatially accurate and semantically aligned with open-vocabulary textual queries.
