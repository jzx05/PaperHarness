# 3 Methods

## Figure caption (what the figure must convey)

Figure 3: The overall framework of RadZero. (a) Finding-sentence extraction using an LLM. (b) Computation of the similarity logit, $l _ { i j } ^ { n }$ , between image $I _ { i }$ and finding-sentence $S _ { j _ { - } } ^ { n }$ . W-sum and cos-sim denote weighted sum and cosine similarity, respectively. (c) Computation of MP-NCE loss $( \mathcal { L } _ { I } )$ and InfoNCE loss $( \mathcal { L } _ { T } )$ from the similarity logit matrix. (d) Zero-shot inference pipeline.

## Method section

# 3 Methods

# 3.1 Finding-sentence extraction

Radiology reports contain diverse types of information, including clinical history, observations, comparative analysis with prior studies, and diagnostic impressions. Encoding the entire report into a single text embedding often fails to capture this complexity. CARZero [19] addressed this by using an LLM to extract relevant sentences and introducing a prompt alignment strategy based on the template “There is [disease]” for consistency between training and inference. Similarly, we use an LLM to extract such sentences, which we refer to as finding-sentences. These are generated using a prompt that follows a predefined structure, such as “There is [finding] of [location],” and are segmented into minimal semantic units containing the finding name, presence (or uncertainty), and location. The full prompt is provided in Appendix E.2. Each image is paired with multiple finding-sentences during training, as illustrated in Figure 3 (a). For zero-shot inference, we apply prompt alignment by prepending “There is” to text descriptions of findings and anatomical regions.

# 3.2 Vision-language alignment with similarity based cross-attention

# 3.2.1 Model architecture

To leverage the advantages of vision encoder pre-training, we adopt the approach of LiT [39] by freezing a pre-trained vision encoder in contrastive learning. In Vision Transformers [9] such as DINOv2 [27], interpolating the positional embeddings allows for increased input image resolution [31]. Building on this property, we train our model with high-resolution images. To embed the output of the vision encoder, we add $K$ trainable Transformer layers, as proposed by Jose et al. [18]. For the text encoder, we use a pre-trained Sentence-BERT [30], which is fine-tuned during training, to extract embeddings for each finding-sentence. The model architecture is illustrated in Figure 3 (b).

Figure 3: The overall framework of RadZero. (a) Finding-sentence extraction using an LLM. (b) Computation of the similarity logit, $l _ { i j } ^ { n }$ , between image $I _ { i }$ and finding-sentence $S _ { j _ { - } } ^ { n }$ . W-sum and cos-sim denote weighted sum and cosine similarity, respectively. (c) Computation of MP-NCE loss $( \mathcal { L } _ { I } )$ and InfoNCE loss $( \mathcal { L } _ { T } )$ from the similarity logit matrix. (d) Zero-shot inference pipeline.

# 3.2.2 Vision-language cross-attention based on similarity

We propose VL-CABS (Vision-Language Cross-Attention Based on Similarity), a cosine similaritybased cross-attention mechanism for computing similarity logits. By directly employing cosine similarity between the text and visual patch embeddings, we obtain VL similarity scores that are well-defined in range and centered at zero. This consistent scaling allows for fair comparisons across different image–text pairs and significantly enhances explainability through the visualization of VL similarity maps. It also enables single thresholding, offering new possibilities for open-vocabulary semantic segmentation.

The proposed method operates on a mini-batch of size $B$ , pairing each image $\mathbf \Lambda _ { i } ^ { f } ( i = 1 , \dots , B )$ with $N _ { i }$ associated finding-sentences $\{ S _ { i } ^ { n } \} _ { n = 1 } ^ { N _ { i } }$ . Each image is processed by a vision encoder $f _ { v }$ followed by trainable layers $f _ { a }$ , yielding a sequence of embeddings $[ v _ { i 0 } , v _ { \underline { { { i } } } 1 } , \dots , v _ { i L } ] = f _ { a } ( f _ { v } ( I _ { i } ) )$ , where $\boldsymbol { \mathsf { \boldsymbol { v } } } _ { i 0 } \in \mathbb { R } ^ { D }$ corresponds to the [CLS] token and $\{ v _ { i k } \} _ { k = 1 } ^ { \bar { L } } \subset \mathbb { R } ^ { D }$ are patch embeddings, with $D$ denoting the embedding dimension and $L$ the total number of patches. Each finding-sentence $S _ { j } ^ { n }$ is encoded into a sentence-level embedding $t _ { j } ^ { n } = f _ { t } ( S _ { j } ^ { n } ) \in \mathbb { R } ^ { D }$ using a text encoder $f _ { t }$ .

To compute VL similarity, we $\ell 2$ -normalize all embeddings as $\bar { v } _ { i k } = v _ { i k } / \lVert v _ { i k } \rVert _ { 2 }$ and $\bar { t } _ { j } ^ { n } = t _ { j } ^ { n } / \| t _ { j } ^ { n } \| _ { 2 }$ , and calculate the scaled cosine similarity between each patch and sentence as $s _ { i j k } ^ { n } = < \bar { v } _ { i k } , \bar { t } _ { j } ^ { n } >$ $\begin{array} { r l } { \mathbf { \nabla } \cdot \exp ( \tau ) } & { { } ( k = 0 , \dots , L ) } \end{array}$ , where ftmax o $\tau$ is a learnable ter the patch index nto. A $k$ $\begin{array} { r } { \mathrm { ~ : ~ } a _ { i j k } ^ { n } = \exp ( s _ { i j k } ^ { n } ) / { \sum _ { m = 0 } ^ { L } } \exp ( s _ { i j m } ^ { n } ) } \end{array}$ sentence-spec ijk ijk attended vision embedding is computed as the weighted sum $\begin{array} { r } { v _ { i j } ^ { n } = \sum _ { k = 0 } ^ { L } a _ { i j k } ^ { n } v _ { i k } } \end{array}$ which is then $\ell 2$ -normalized as $\bar { v } _ { i j } ^ { n } = v _ { i j } ^ { n } / \lVert v _ { i j } ^ { n } \rVert _ { 2 }$ . The global similarity logit between image $I _ { i }$ and sentence $S _ { j } ^ { n }$ is given by $l _ { i j } ^ { n } = < \bar { v } _ { i j } ^ { n } , \bar { t } _ { j } ^ { n } > \cdot \exp ( \tau )$ . The corresponding patch-level similarity map is $M _ { i j } ^ { n } = [ s _ { i j 1 } ^ { n } , \ldots , s _ { i j L } ^ { n } ]$ .

# 3.3 Multi-positive contrastive learning

Although CARZero [19] also uses prompt templates for training, it suffers from instability due to randomly selecting one sentence for each image at every training step. To utilize all $N$ findingsentences matched to each image at every step, we adopt multi-positive NCE (MP-NCE) loss [20] which treats positive pairs independently in order to amplify the loss contributions from each positive pair. A visualization of our contrastive loss is shown in Figure 3 (c). Let $\begin{array} { r } { N _ { T } = \sum _ { i = 1 } ^ { B } N _ { i } } \end{array}$ be the total number of finding-sentences in a mini-batch. For the -th image, the number of positive and negative finding-sentences are $N _ { i }$ and $N _ { T } - N _ { i }$ , respectively. The MP-NCE loss can be computed as follows:

$$
\mathcal { L } _ { I } = - \frac { 1 } { N _ { T } } \sum _ { i = 1 } ^ { B } \sum _ { n = 1 } ^ { N _ { i } } \log \frac { \exp ( l _ { i i } ^ { n } ) } { \exp ( l _ { i i } ^ { n } ) + \sum _ { j \neq i } ^ { B } \sum _ { m = 1 } ^ { N _ { j } } \exp ( l _ { i j } ^ { m } ) }
$$

For each finding-sentence $S _ { i } ^ { n }$ , there is one positive image $I _ { i }$ and $B - 1$ negative images. The corresponding InfoNCE loss [26] is computed as follows:

$$
\mathcal { L } _ { T } = - \frac { 1 } { N _ { T } } \sum _ { i = 1 } ^ { B } \sum _ { n = 1 } ^ { N _ { i } } \log \frac { \exp ( l _ { i i } ^ { n } ) } { \exp ( l _ { i i } ^ { n } ) + \sum _ { j \ne i } ^ { B } \exp ( l _ { j , i } ^ { n } ) }
$$

The final objective function is the sum of $\mathcal { L } _ { I }$ and $\mathcal { L } _ { T } \colon \mathcal { L } = \mathcal { L } _ { I } + \mathcal { L } _ { T }$ .

# 3.4 Zero-shot inference

The similarity logit between an image $I _ { i }$ and a sentence $S _ { j } ^ { n }$ , denoted by $l _ { i j } ^ { n }$ , is converted into a similarity probability $\hat { l } _ { i j } ^ { n } = \sigma ( l _ { i j } ^ { n } )$ via a sigmoid function, and used for zero-shot classification.

For grounding and segmentation, we reshape the patch-level similarity map √ √ $M _ { i j } ^ { n } = [ s _ { i j 1 } ^ { n } , \ldots , s _ { i j L } ^ { n } ]$ into a $\sqrt { L } \times \sqrt { L }$ square map, and resize it to the original image resolution via bilinear interpolation. To account for preprocessing such as padding and resizing, this interpolation is applied accordingly. A final element-wise sigmoid activation is applied to obtain the pixel-level similarity map $\hat { M } _ { i j } ^ { n } =$ $\sigma ( \mathrm { b i l i n e a r } ( M _ { i j } ^ { n } ) )$ , which we refer to as the $V L$ similarity map and use for zero-shot grounding and segmentation. The VL similarity map is derived from the cosine similarity between vision patches and text embeddings, and since we do not modify the embedding space beyond applying $\ell 2$ -normalization and adjusting the temperature, it can be directly interpreted as the similarity between each image pixel and the text. The zero-shot inference process is illustrated in Figure 3 (d).
