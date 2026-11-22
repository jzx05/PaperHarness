# 4 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of the ViSpec framework. Given an input image and text prompt, ViSpec compresses image tokens using a lightweight vision adaptor to produce a small set of visual tokens. These tokens are prepended to the text input and fed into the draft model’s attention mechanism. A global visual feature vector, extracted from the compressed image tokens, is injected into the draft model’s text generation process. The figure illustrates two decoding steps of the draft model, where $f$ denotes the target model’s last-layer hidden state, $f ^ { \prime }$ the draft model’s last-layer hidden state, $v$ visual embeddings, $e$ text embeddings, $c$ compressed image tokens, and $g$ the global visual feature vector.

## Method section

# 4 Method

# 4.1 Overcoming Redundancy: Image Embedding Compression

In speculative decoding, the draft model is typically a smaller, shallower version of the target model. We demonstrate that a single-layer Transformer-based draft model is fundamentally limited in processing long, redundant sequences, particularly when redundant image patches (e.g., uniform color blocks) dominate the input.

Consider a sequence of $R + 1$ image and text embeddings $e _ { 1 } , \ldots , e _ { R + 1 } \in \mathbb { R } ^ { d }$ , where $R$ embeddings are identical, i.e., $e _ { r _ { 1 } } = . . . = e _ { r _ { R } } = s$ , and a unique token at position $u$ has embedding $e _ { u } = t$ . The Transformer has a single self-attention layer with weight matrices $W _ { q } , W _ { k } , W _ { v } \in \mathbb R ^ { d \times d }$ . Ignoring positional encoding and attention scaling for simplicity, the output at position $i$ is:

$$
y _ { i } = \sum _ { j = 1 } ^ { R + 1 } \alpha _ { i j } v _ { j } , \quad { \mathrm { w h e r e } } \quad \alpha _ { i j } = { \frac { \exp \left( q _ { i } k _ { j } ^ { \top } \right) } { \sum _ { k = 1 } ^ { R + 1 } \exp \left( q _ { i } k _ { k } ^ { \top } \right) } } ,
$$

with $q _ { i } = W _ { q } e _ { i } , k _ { j } = W _ { k } e _ { j }$ , and $v _ { j } = W _ { v } e _ { j }$ . For the $R$ redundant tokens, we have:

$$
q _ { i } k _ { r } ^ { \top } = ( W _ { q } e _ { i } ) ( W _ { k } e _ { r } ) ^ { \top } = W _ { q } e _ { i } s ^ { \top } W _ { k } ^ { \top } ,
$$

which is identical across all redundant tokens. As $R$ increases, the attention weight to the unique token becomes:

$$
\alpha _ { i u } = \frac { \exp { ( B ) } } { R \exp { ( A ) } + \exp { ( B ) } } ,
$$

Figure 2: Overview of the ViSpec framework. Given an input image and text prompt, ViSpec compresses image tokens using a lightweight vision adaptor to produce a small set of visual tokens. These tokens are prepended to the text input and fed into the draft model’s attention mechanism. A global visual feature vector, extracted from the compressed image tokens, is injected into the draft model’s text generation process. The figure illustrates two decoding steps of the draft model, where $f$ denotes the target model’s last-layer hidden state, $f ^ { \prime }$ the draft model’s last-layer hidden state, $v$ visual embeddings, $e$ text embeddings, $c$ compressed image tokens, and $g$ the global visual feature vector.

where $A = W _ { q } e _ { i } s ^ { \top } W _ { k } ^ { \top }$ is the score for redundant tokens, and $B = W _ { q } e _ { i } t ^ { \top } W _ { k } ^ { \top }$ is the score for the unique token. As $R \to \infty$ , the denominator is dominated by $R \exp \left( A \right)$ , causing $\alpha _ { i u } \to 0$ Meanwhile, $\begin{array} { r } { \alpha _ { i r }  \frac { 1 } { R } } \end{array}$ for each redundant token, so the output approximates:

$$
y _ { i } \approx \sum _ { m = 1 } ^ { R } \frac { v _ { r _ { m } } } { R } = W _ { v } s ,
$$

effectively averaging over the redundant tokens and neglecting the unique token. Furthermore, it has been proven theoretically that a $K + 1$ layer network is required to handle a nesting complexity of $K$ [30], indicating that shallow draft models struggle to extract useful information from long, redundant image embeddings, thus constraining their effectiveness in speculative decoding for VLMs.

The limitations of shallow draft models in processing multimodal sequences necessitate a specialized approach for speculative decoding in VLMs. Drawing on insights from [22], which emphasize the critical role of draft token generation speed in achieving end-to-end speedup, we propose a lightweight Q-Former-inspired [16] vision adaptor (see Fig. 3). This module utilizes a lightweight Transformer encoder with a fixed set of learnable query vectors. The visual features extracted from the input image serve as key and value inputs to the Transformer’s attention layers, while the learnable query vectors function as queries. Through this attention mechanism, each query vector selectively attends to relevant portions of the visual features, condensing them into a small set of compact feature vectors. These vectors, significantly fewer than the original embeddings, act as compressed visual embeddings. They are seamlessly integrated into the draft model’s attention mechanism, preserving the positional information of the original image by maintaining relative spatial locations. By splitting the input into a concise image sequence and a compressed-image-plus-text sequence, we improve the draft model’s efficiency in handling long multimodal sequences.

# 4.2 Addressing Lost-in-the-Middle: Global Visual Feature Integration

While image embedding compression can condense visual tokens into a compact sequence amidst a series of text tokens, this approach poses challenges in speculative decoding, which prioritizes long assistant responses. The lost in the middle effect [23], particularly pronounced in shallow models such as our draft model, causes performance degradation when critical visual information is situated in the middle of long contexts, leading to a U-shaped performance curve.

Figure 3: Architecture of the vision adaptor module. A compact Transformer encoder with fixed learnable query vectors $q$ processes input visual embeddings $v$ through an attention layer, yielding a small set of compressed image tokens $c$ and a single global visual feature $g$ .

Figure 4: Comparison of training procedures: (a) EAGLE training, (b) training with greedy target model responses without multi-token prediction, and (c) $\mathrm { V i } .$ - Spec training. Here, $e$ denotes input embeddings, $f$ represents target model hidden states, $\hat { f }$ indicates EAGLE draft model hidden states, $f ^ { \prime }$ denotes ViSpec draft model hidden states, and $p$ signifies token probabilities.

Although compressed visual embeddings provide a compact representation of images for the draft model, they may not fully capture the holistic visual context. As discussed in Sec. 4.1, simply increasing the number of image tokens is suboptimal, as shallow draft models lack the capacity to effectively attend to lengthy, redundant sequences. Moreover, as generated text sequences lengthen, image tokens become increasingly obscured within the text, exacerbating the lost in the middle effect [23] and undermining the draft model’s ability to maintain consistent visual grounding. This often results in reduced coherence between the generated text and the input image. To address these challenges, we propose extracting a global feature vector from the input image and integrating it into each subsequent text token, ensuring persistent access to global visual context throughout the text generation process.

We derive the global feature vector from the final output of the vision adaptor module. This vector is transformed and incorporated into the hidden states of all subsequent text tokens in the draft model. Formally, at each text position $t$ , we compute the augmented hidden state $f _ { t } ^ { \mathrm { a u g } }$ as:

$$
f _ { t } ^ { \mathrm { a u g } } = f _ { t } + W _ { g } g ,
$$

where $f _ { t }$ is the original hidden state, $g$ denotes the global visual feature vector, and $W _ { g }$ is a learned projection matrix. This architectural enhancement equips the draft model with continuous visual context, enhancing its ability to generate accurate speculative tokens that maintain strong alignment with the input image across extended generation sequences.

# 4.3 Dataset Generation and Training

Training an effective draft model for speculative decoding requires a large, diverse dataset of highquality target model outputs. For VLMs, this necessitates multimodal datasets with extended assistant responses, which are scarce in the public domain. To address this, we propose a novel data generation strategy that repurposes existing multimodal datasets, even those lacking long responses. We modify prompts in datasets such as visual question answering or image captioning to elicit longer, more descriptive responses from the target VLM. For instance, in visual question answering, we rephrase simple questions to request detailed explanations or reasoning. Similarly, for image captioning, we prompt the VLM to produce elaborate descriptions. This approach yields a robust synthetic training dataset without requiring manual annotation.

A potential concern is that the draft model might overfit to the target model’s outputs by exploiting its hidden states during training. However, the randomness in the target model’s sampling strategy, driven by a temperature parameter, and the adoption of multi-token prediction, as proposed by DeepSeek [21], mitigate this risk. We illustrate this in Fig. 4. In (a) EAGLE’s text-only training, the target model is likely to generate “may” instead of “can” when the ground truth is “can.” Here, the target model’s hidden state $f _ { \mathrm { H o w } }$ acts as noisy augmentation, enabling the draft model to learn corrective behavior, as $f _ { \mathrm { c a n } }$ is conditioned on both $f _ { \mathrm { H o w } }$ and the embedding $e _ { \mathrm { c a n } }$ . In (b) training with greedy target model responses without multi-token prediction, the draft model’s inputs (e.g., $f _ { \mathrm { H o w } }$ $e _ { \mathrm { m a y . } }$ ) exhibit a one-to-one correspondence, and the supervision $f _ { \mathrm { m a y } }$ is conditioned solely on $f _ { \mathrm { H o w } }$ (ignoring previous inputs, as $f$ already contains most of the information), effectively reducing to a single-step Medusa [2]. In (c) ViSpec’s training procedure, we avoid this issue by using sampling to disrupt one-to-one correspondences between hidden states $f$ and embeddings $e$ . Additionally, we incorporate the draft model’s own hidden states $f ^ { \prime }$ as input, which serve a similar corrective role as in (a) when the target model deviates from the ground truth, allowing the draft model to learn self-correction without manually crafted datasets. We optimize the loss:

$$
\begin{array} { r } { L = \mathrm { C r o s s E n t r o p y } ( p _ { i } , \hat { p } _ { i } ) , } \end{array}
$$

where $p _ { i }$ and $\hat { p } _ { i }$ denote the target model’s and draft model’s probabilities for the $i$ -th token, respectively.
