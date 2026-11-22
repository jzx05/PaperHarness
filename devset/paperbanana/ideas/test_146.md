# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Overview of the proposed MLLM-For3D framework. We adapt multimodal large language models (MLLMs) for 3D reasoning segmentation by generating multi-view pseudo-labels and filtering irrelevant views via token attention. During the training phase, we enforce cross-view consistency via a spatial consistency strategy and align a unified embedding q with 3D per-point feature $\mathbf { f } _ { p } ^ { 3 \tilde { \mathrm { D } } }$ via a multimodal semantic loss, enabling consistent object identity binding across views.

## Method section

# 3 Methodology

We propose MLLM-For3D, a label-free framework that adapts a 2D MLLM for 3D reasoningbased segmentation. As illustrated in Figure 2, a frozen MLLM and a 2D segmentation model are jointly used to generate multi-view pseudo-labels (2D binary masks $M _ { i }$ and associated [SEG] token embedding $\mathbf { e } _ { i }$ ) from randomly selected posed views. However, not all views capture the queried object (discussed in Section 1). To address this, we introduce an attention-based view filtering mechanism to select reliable views. Finally, a 3D segmentation network is trained under pseudo-label supervision, incorporating both semantic alignment and spatial consistency across views. All 2D models remain frozen, and only the 3D network parameters are optimized.

# 3.1 Multi-View Pseudo-Label Generation

MLLM $^ +$ SAM for Per-View Segmentation. For each 3D scene, we assume a set of posed RGB images covering the scene, along with a textual query implicitly describing the target object. Previous multi-view 3D understanding approaches [57, 17, 18] demonstrate that view selection and aggregation are crucial for robust 3D perception. Therefore, we randomly select $k$ camera views and feed each image-text pair into a frozen MLLM to produce a special [SEG] token embedding $\mathbf { e } _ { i }$ (for the $i \cdot$ -th view), which semantically represents the queried segment in that view. The [SEG] embedding is then passed to the integrated SAM decoder within LISA to generate a binary mask $M _ { i }$ and a confidence score $\alpha _ { i }$ (predicted IoU). Repeating this process yields a collection of candidate 2D masks $M _ { i }$ , each hypothesizing the object’s location based on 2D MLLM reasoning.

View Filtering via Token Attention. Since not all selected views contain the object, some $M _ { i }$ may be empty or incorrect. To mitigate this, we first discard masks with very low confidence or area and then compute an attention weight $\omega _ { i }$ to quantify each view’s reliability. Each remaining embedding $\mathbf { e } _ { i }$ contributes to a unified query embedding $\mathbf { q }$ via attention-weighted fusion. The attention weight $\omega _ { i }$ reflects both mask confidence and semantic alignment: Formally, we define an attention score using the similarity of the dot product between $\mathbf { e } _ { i }$ and $\mathbf { q }$ in a shared latent space. Let $s _ { i } = \mathbf { e } _ { i } \cdot \mathbf { q }$ denote the semantic alignment of the prediction of view $i$ with the unified embedding. We then set $\omega _ { i } \propto \alpha _ { i } \cdot \operatorname* { m a x } ( 0 , s _ { i } )$ and normalize $\omega _ { i }$ in all views so that $\textstyle \sum _ { i } \omega _ { i } = 1$ . Views with higher semantic consistency and clearer object visibility receive larger weights, while noisy or occluded views are effectively suppressed. This token attention mechanism thus reweights each view’s contribution during 3D fusion, ensuring that only semantically coherent masks dominate the final pseudo-label set.

During fusion, each unprojected 3D mask is scaled by its corresponding token attention weight. The final prediction is the weighted average of these masks, where weights reflect the semantic confidence of each view.

While additional input views can provide more context, we observe that naïvely increasing view count beyond 4 degrades performance due to occlusions, inconsistent reasoning, and hallucinated [SEG] tokens from partially visible objects. Our token attention mechanism mitigates this by weighting each view based on semantic alignment, effectively filtering informative views.

# 3.2 Training with Pseudo-Labels

With reliable multi-view pseudo-labels, we train a 3D segmentation model that learns to localize the target object in the point cloud while enforcing cross-view semantic alignment and spatial consistency. The model encodes per-point feature $\mathbf { f } _ { p } ^ { 3 \mathrm { D } }$ , and only the 3D network and projection layers are trainable. All 2D components $( \mathbf { M L L M } + \mathbf { S A M } )$ are frozen and serve solely as feature extractors. We reuse the SAM decoder within LISA to extract 2D binary masks while separately using LISA’s reasoning head to obtain [SEG] tokens. This modular design decouples semantic reasoning and geometric supervision, making the framework compatible with other MLLMs or mask generators.

Multi-modal Semantic Alignment. Inspired by previous works [6, 5], we develop a token-for-Query mechanism to align multimodal semantics. We first establish point–pixel correspondences such that for a 3D point $p$ and view $i$ , if point $p$ projects to pixel $( u , v )$ in the image and that pixel lies inside the mask $( M _ { i } ( u , v ) = 1 )$ , then view $i$ votes that point $p$ is part of the target segment. Conversely, if $p$ is visible in view $i$ but falls outside the mask, that view votes that $p$ is not part of the segment. After processing all views, each point $p$ accumulates multiple predictions from different views. We then aggregate these multi-view predictions using the attention weights. Importantly, along with these binary mobserved point corresponding ks, we also associate each point with multi-mo, we retrieve the vector of features of the image xel, and we carry the unified embedding q as a s features: for every view from the SAM encoderntic token. $i$ thatn the $p$ $\mathbf { f } _ { p , i } ^ { 2 \mathrm { D } }$

To align each 3D point with the unified embedding q, we first map it using a learned linear projection due to differences in the dimensions of the modality. Let t denote the transformed unified query embeddings. Next, we compute semantic logits for each paired point taking the dot product between the transformed embedding and the 3D point features $s _ { p } = \mathbf { f } _ { p } ^ { \mathrm { 3 D } ^ { \top } } \cdot \mathbf { t }$ and the sample of corresponding predicted logits from the image-based segmentation predictions $\hat { m } _ { p , i } = \hat { \mathbf { M } } _ { i , u , v }$ . Finally, we formulate the semantic alignment loss $( \mathcal { L } _ { \mathrm { M M S } } )$ using binary cross-entropy (BCE) to minimize discrepancies between 3D logits and the sampled 2D predicted logits:

$$
\mathcal { L } _ { \mathrm { M M S } } = \mathrm { B C E } ( s _ { p } , \hat { m } _ { p , i } ) = - \frac { 1 } { | \mathcal { T } | } \sum _ { p , i \in \mathcal { T } } \left[ \hat { m } _ { p , i } \log ( \sigma ( s _ { p } ) ) + ( 1 - \hat { m } _ { p , i } ) \log ( 1 - \sigma ( s _ { p } ) ) \right] ,
$$

where $\sigma ( \cdot )$ denotes the sigmoid activation function, and $\tau$ represents the set of all paired points. This token-for-query-based alignment ensures that the same object (as described by the implicit text) yields a consistent latent representation across different views. Intuitively, minimizing ${ \mathcal { L } } _ { \mathrm { M M S } }$ encourages the 3D model to produce consistent latent representations for the target object described implicitly by the textual query, thereby anchoring the 3D semantic features closely to the unified semantic embedding across all relevant views.

Spatial Consistency Loss. While ${ \mathcal { L } } _ { \mathrm { M M S } }$ binds the network to the unified semantic token, we also enforce spatial consistency between 3D and 2D modalities. For each pseudo-labeled point $p$ , recall that we have one or more associated image feature vectors $\mathbf { f } _ { p , i } ^ { 2 \mathrm { { D } } }$ from the views detected $p$ . These features capture the appearance of the object from those viewpoints. We impose the 3D point feature $\mathbf { f } _ { p } ^ { 3 \mathrm { D } }$ to be close to the image features of the same point, which encourages the 3D model to agree with the 2D observations and maintain cross-view coherence. Concretely, we define a spatial consistency loss using cosine similarity. For each pair $( p , i )$ (point $p$ visible in view $i$ with feature $\mathbf { f } _ { p , i } ^ { 2 \mathrm { D } } )$ , we maximize the cosine similarity $\cos ( \mathbf { f } _ { p } ^ { 3 \mathrm { D } } , \mathbf { f } _ { p , i } ^ { 2 \mathrm { D } } )$ . Equivalently, we minimize:

$$
\mathcal { L } _ { \mathrm { s p a t i a l } } = \frac { 1 } { | \mathcal { T } | } \sum _ { ( p , i ) \in \mathcal { T } } \left( 1 - \frac { \mathbf { f } _ { p } ^ { 3 \mathrm { D } } \cdot \mathbf { f } _ { p , i } ^ { 2 D } } { \| \mathbf { f } _ { p } ^ { 3 \mathrm { D } } \| \| \mathbf { f } _ { p , i } ^ { 2 D } \| } \right) ,
$$

where $\mathcal { L } _ { \mathrm { s p a t i a l } }$ $\tau$ drives is the set of all point–view pairs for which point $\mathbf { f } _ { p } ^ { 3 \mathrm { D } }$ and $\mathbf { f } _ { p , i } ^ { \mathrm { 2 D } }$ in the same direction. We com $p$ was labeled as target in view ine these objectives into the overall training $i$ . Minimizing

loss for the 3D network:

$$
\mathcal { L } _ { \mathrm { t o t a l } } = \mathcal { L } _ { \mathrm { M M S } } + \lambda \mathcal { L } _ { \mathrm { s p a t i a l } } ,
$$

with a balancing coefficient $\lambda$ .

# 3.3 Inference on 3D Scenes

At inference, the model takes as input a set of multi-view images of an unseen 3D scene and an implicit user instruction with the point cloud. Following the same pseudo-label generation pipeline, we compute a unified embedding q from the [SEG] tokens. The 3D model produces per-point features $\mathbf { f } _ { p } ^ { 3 \mathrm { D } }$ , and cosine similarity between $\mathbf { f } _ { p } ^ { 3 \mathrm { D } }$ and t determines each point’s probability of belonging to the queried object. Points exceeding a threshold are classified as part of the target, yielding the final 3D segmentation mask.
