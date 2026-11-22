# 3 Method

## Figure caption (what the figure must convey)

Figure 1: Overview of our proposed method, which consists of two key components: Context-Guided Clustering (CGC) and Visual Token Decontamination (VTD). CGC organizes image tokens into clusters according to their co-occurrence patterns. VTD identifies potentially hallucinative tokens based on visual context and suppresses their influence during autoregressive generation. During inference, only VTD is applied while CGC is performed only once for every model offline.

## Method section

# 3 Method

We propose a two-step approach to mitigate hallucinations in LVLMs with discrete image tokenizers. First, Context-Guided Clustering (CGC) captures visual priors by constructing a co-occurrence graph of image tokens and clustering them via graph-based embeddings (Sec. 3.1). We show that hallucinations often correlate closely with the visually absent image tokens in the first few dominant clusters. (Sec. 3.2). To address this, Visual Token Decontamination (VTD) reduces their influence by modifying latent representations during autoregressive decoding (Sec. 3.3). See Figure 1 for an overview.

Paradigm of LVLMs with Discrete Image Tokenizer. We begin by defining the paradigm of LVLMs with discrete image tokenizers as follows. An input image is first encoded into a sequence of discrete image tokens $v = \{ v _ { i } \} \subseteq V$ using an image tokenizer, typically based on a Vector QuantizedVariational AutoEncoder (VQ-VAE) [23] or VQGAN [24], where the embedding of each image token corresponds to an entry in a learned codebook of size $| V |$ . Similarly, the text input is tokenized into a sequence of text tokens $t = \{ t _ { i } \} \subseteq T$ , where $| T |$ represents the size of the text vocabulary. For visual understanding task, the final input to the model is usually given by the concatenated image and text token sequences $x = \{ v , t \}$ . During inference, this token sequence is processed by a stack of $L$ transformer layers [25]. Given $x _ { i }$ , the $i$ -th input token, we denote its output representation from the $l$ -th transformer layer as $g ^ { ( l ) } ( x _ { i } ) \in \mathbb { R } ^ { d }$ , where $d$ is LVLM’s hidden dimensionality. The probability distribution over the next token $y$ is computed as $P ( y | x ) = \mathrm { s o f t m a x } { \left( g ^ { L } { \left( x _ { - 1 } \right) } ^ { \top } \mathbf { W } \mathrm { o u t } \right) }$ , where $x _ { - 1 }$ is the last token in the input and Wout $\in \mathbb { R } ^ { d \times ( | V | + | \dot { T } | ) }$ is the output projection matrix.

# 3.1 Model Visual Priors via Context-Guided Clustering

Capturing Visual Priors via Clustering. In an LVLM with a discrete image tokenizer, each image token is mapped to an entry ID from a learned codebook of finite size. To maintain high compression efficiency [24], the codebook is typically limited in size (e.g., 8,192 entries in Chameleon [7]). As a result, each image token is reused to represent a wide range of visual concepts. Moreover, certain groups of image tokens frequently appear together across different images or image regions to represent common objects or scenes, depending on the visual content. These recurring patterns of co-occurrence among tokens form what we refer to as visual priors, which quantify underlining distribution bias from the image data that is used for training.

To capture visual priors, we cluster image tokens based on their co-occurrence patterns. We perform clustering based on codebook embeddings rather than directly on image token embeddings, motivated by three key observations. First, as discussed earlier, each image token in an LVLM is directly mapped from a unique codebook entry ID. This means that clustering through codebook entries (each entry in a codebook is an embedding) is equivalent to clustering image tokens. For simplicity, we henceforth refer to the co-occurrence and clustering of image tokens, with the understanding that these operations are potentially performed via their corresponding codebook entries. Second, visual priors emerge when certain groups of image tokens frequently co-occur across different images or visual regions to represent common objects or scenes. Clustering codebook entries that tend to co-occur in such contexts allows us to expose these priors. This enables us to use the image tokens present in a given input to identify other tokens—absent from the image but belonging to the same clusters—that frequently co-occur with the observed ones and may influence the model’s behavior due to learned visual priors.

Figure 2: Illustration of the CGC pipeline. Codebook entries are first used to help construct a cooccurrence graph over image tokens, followed by a learning process to obtain graph-based embeddings, which are then used to cluster image tokens.

Third, codebook entries typically have much lower dimensionality than the image token embeddings used within an LVLM, making clustering over them more efficient and lightweight than clustering directly via image token embeddings. A straightforward approach might involve applying standard clustering algorithms such as K-means [17] directly to the raw codebook embeddings. However, such methods primarily rely on vector similarity in the embedding space and do not account for how tokens are actually used together in visual inputs. As a result, they often fail to reveal meaningful visual priors and can produce misleading clusters that obscure important co-occurrence structures. This limitation calls for a dedicated method specifically designed to cluster tokens based on their contextual co-occurrence, in order to accurately capture visual priors.

Context-Guided Clustering. To accurately capture visual priors, we propose CGC, illustrated in Figure 2. We begin by collecting images from COCO 2017 Panoptic validation set [26], a segmentation dataset suitable for identifying object-level regions.3 Using the model’s discrete image tokenizer, we extract tokenized image representations for each image. Based on these representations, CGC constructs an undirected graph $G = ( \mathcal { N } , \mathcal { E } )$ , where each node $n \in \mathcal N$ corresponds to an image token, and each edge $e \in { \mathcal { E } }$ connects a pair of tokens that frequently co-occur across the dataset. CGC first computes the co-occurrence strength between each pair of image tokens based on two complementary contexts: (1) spatial proximity, where tokens that appear within the same local region of the quantized image representation (e.g., within a $3 \times 3$ grid cell in our implementation) lead to greater strength, and (2) semantic coherence, where tokens located within the same object segmentation mask are given greater strength. These two signals together capture both fine-grained spatial context and broader semantic relationships. To retain only the most informative connections, CGC constructs the graph $\mathcal { G }$ by linking the top $10 \%$ of token pairs based on co-occurrence strength, with edge weights $s _ { i j }$ given by their normalized values.

After constructing $\mathcal { G }$ , we employ a GNN to learn node representations. We initialize node representations by projecting codebook embeddings $\mathbf { Z } \in \mathbb { R } ^ { | V | \times d _ { \mathrm { c o d e b o o k } } }$ to a latent dimension: $\mathbf { H } ^ { ( 0 ) } = \mathbf { \bar { Z } } \mathbf { W } _ { \mathrm { p r o j } }$ , where $\mathbf { W } _ { \mathrm { p r o j } } \in \mathbb { R } ^ { d _ { \mathrm { c o d e b o o k } } \times d _ { \mathrm { G N N } } }$ . Inspired by Brody et al. [27], we define the computation of the $l ^ { \prime }$ -th GNN layer as an attentional aggregation function

$$
\begin{array} { r } { \mathbf { h } _ { i } ^ { ( l ^ { \prime } ) } = \sigma \left( \sum _ { j \in \mathrm { N e i } ( n _ { i } ) \cup \{ n _ { i } \} } \alpha _ { i j } ^ { ( l ^ { \prime } ) } \mathbf { W } ^ { ( l ^ { \prime } ) } \mathbf { h } _ { j } ^ { ( l ^ { \prime } - 1 ) } \right) . } \end{array}
$$

${ \bf { h } } _ { i } ^ { ( l ^ { \prime } ) }$ and $\mathbf { h } _ { j } ^ { ( l ^ { \prime } - 1 ) }$ denote the node representation of node $n _ { i }$ and $n _ { j }$ from the $l ^ { \prime }$ -th and $( l ^ { \prime } - 1 )$ -th layer, respectively. $\mathrm { N e i } ( n _ { i } )$ is the neighborhood of node $n _ { i }$ . $\mathbf { W } ^ { ( l ^ { \prime } ) } \in \mathbb { R } ^ { d _ { \mathrm { G N N } } \times d _ { \mathrm { G N N } } }$ is a weight matrix and $\sigma ( \cdot )$ is an activation function. The attentional coefficient $\alpha _ { i j } ^ { ( l ^ { \prime } ) }$ between $n _ { i }$ and $n _ { j }$ is computed by incorporating their edge weight $s _ { i j }$ . Due to space constraints, we provide the detailed computation in Appendix C.2. After $L ^ { \prime }$ layers of GNN aggregation, we train node representations on a contrastive learning objective inspired by InfoNCE [28]

$$
\mathcal { L } _ { \mathrm { c o n t r a s t } } = - \log \frac { \sum _ { e _ { i j } \in \mathcal { E } } s _ { i j } \exp ( \sin ( \mathbf { h } _ { i } ^ { ( L ^ { \prime } ) } , \mathbf { h } _ { j } ^ { ( L ^ { \prime } ) } ) / \tau ) } { \sum _ { e _ { m u } \mid n _ { m } , n _ { u } \in \mathcal { N } } \exp ( \sin ( \mathbf { h } _ { m } ^ { ( L ^ { \prime } ) } , \mathbf { h } _ { u } ^ { ( L ^ { \prime } ) } ) / \tau ) } .
$$

$\mathrm { s i m } ( \cdot )$ denotes cosine similarity and $\tau$ is a temperature parameter. For each batch of nodes, connected pairs are treated as positives and all others as negatives. The contrastive objective encourages positive pairs to be pulled closer, i.e., more tightly clustered, while pushing apart negative pairs. By weighting positive pairs according to their co-occurrence strength, the model learns to reflect visual priors in clustering, drawing together tokens that frequently co-occur in similar visual contexts. To improve clustering quality, we add a positive pair similarity loss that enforces a minimum similarity between connected nodes, scaled proportionally to their edge weight $s _ { i j }$ . Our core intuition is that while ${ \mathcal { L } } _ { \mathrm { c o n t r a s t } }$ uses co-occurrence weights for relative optimization, $\mathcal { L } _ { \mathrm { p p s } }$ enforces absolute similarity thresholds that ensure adequate separation between positive and negative pairs regardless of batch composition. We provide additional analysis in Appendix C.3 regarding the importance of this extra loss term.

$$
\mathcal { L } _ { \mathrm { p p s } } = \frac { \sum _ { e _ { i j } \in \mathcal { E } } s _ { i j } \cdot \operatorname* { m a x } ( 0 , \beta \cdot s _ { i j } - \sin ( \mathbf { h } _ { i } ^ { ( L ^ { \prime } ) } , \mathbf { h } _ { j } ^ { ( L ^ { \prime } ) } ) ) } { \sum _ { e _ { i j } \in \mathcal { E } } \mathbb { 1 } [ \beta \cdot s _ { i j } > \sin ( \mathbf { h } _ { i } ^ { ( L ^ { \prime } ) } , \mathbf { h } _ { j } ^ { ( L ^ { \prime } ) } ) ] } .
$$

$\beta$ is a scaling factor, and the complete training objective thus becomes $\mathcal { L } = \mathcal { L } _ { \mathrm { c o n t r a s t } } + \mathcal { L } _ { \mathrm { p p s } }$ . With trained node representations, we then apply K-means to the nodes in $\mathcal { G }$ to achieve codebook token clustering. We present further details of CGC in Appendix C.

# 3.2 Visual Priors Induce Hallucinations

We assume that the visual priors captured in Sec. 3.1 may induce hallucination. To validate this, we conduct the following analyses. We first sample 1,000 images from the AMBER benchmark [29] and tokenize them using the discrete image tokenizer from Janus-Pro-7B (Results on other models are presented in Appendix C.4). For each tokenized image, we record the set of image tokens present and determine their corresponding clusters using CGC. For each image, we assign its image tokens to their respective clusters and count the frequency of each cluster. The clusters with the highest token counts are defined as the dominant clusters, representing the most prevalent visual elements in the image. From the most dominant cluster, we divide the tokens into two groups: $C _ { 1 }$ , consisting of tokens that appear in the image (present tokens), and $C _ { 2 }$ , consisting of those that do not (absent tokens). The remaining tokens in the image that do not belong to the most dominant cluster form a third group, denoted as $C _ { 3 }$ . We use Janus-Pro-7B to generate a detailed description for each image and identify hallucinated objects using the ground-truth annotations provided by AMBER.

To quantify the association between a token group and an object, we count how often tokens from that group appear within the object’s segmentation masks. The segmentation masks are obtained from the COCO 2017 Panoptic dataset, which we also use for CGC. To evaluate how strongly each group is linked to hallucinated content, we introduce a metric: HitRate $\begin{array} { r } { @ \mathbf { K } = \sum _ { \mathrm { o b j ^ { \prime } } } \mathbb { 1 } ( \mathrm { o b j } ^ { \prime } \doteq } \end{array}$ top- $. \mathrm { K } ( C ) ) / | \{ { \mathrm { o b j } } ^ { \prime } \} |$ . obj′ denotes a hallucinated object, $| \{ { \tt o b j ^ { \prime } } \} |$ is the number of all hallucinated objects, and top- $\mathbf { \nabla } \mathbf { K } ( C )$ is the set of top-K objects most frequently associated with the token group $C$ . $\mathbb { 1 } ( \cdot )$ denotes the indicator function. This metric reflects the proportion of hallucinated objects that fall within the most strongly associated object categories for a given token group.

Figure 3: Left: Hallucination HitRate for K from 1-10. Middle: Comparison between $C _ { 2 }$ tokens identified by our CGC method versus naive $\mathbf { K }$ -means. Right: HitRate $\textcircled { a } 5$ of $C _ { 2 }$ tokens from the ten most dominant clusters.

We plot HitRate $@ \mathbf { K }$ for ${ \bf K } = 1$ to 10 for the three token groups $C _ { 1 }$ , $C _ { 2 }$ , and $C _ { 3 }$ in Figure 3 (left). Among them, $C _ { 2 }$ —tokens that do not appear in the image but belong to the most dominant cluster—consistently achieves significantly higher HitRate values $( 5 - 1 0 \%$ higher) than both $C _ { 1 }$ (present tokens from the dominant cluster) and $C _ { 3 }$ (tokens from other clusters). This indicates that absent tokens from dominant visual clusters are more strongly associated with hallucinated objects. To further assess the effectiveness of CGC, we compare the HitRate $@ \mathrm { K }$ for $C _ { 2 }$ against a baseline using solely K-means for clustering. As shown in Figure 3 (middle), CGC consistently outperforms K-means, indicating its superiority in capturing the link between visual priors and hallucination. While these results highlight the impact of the most dominant cluster, it remains unclear whether less dominant clusters also contribute significantly to hallucination. To explore this, we plot the HitRate $\textcircled { \alpha } 5$ for the top 10 dominant clusters in Figure 3 (right). We observe a sharp decline in HitRate as cluster dominance decreases, suggesting that hallucinations are primarily associated with the most dominant clusters. In summary, our analysis shows that hallucinations are closely linked to visual priors that can evoke absent tokens from dominant clusters and CGC provides an effective means of uncovering these associations. We provide the same analysis on other LVLMs in Appendix C.4 to further confirm our conclusion.

# 3.3 Mitgate Hallucination via Visual Token Decontamination

Motivated by our findings, we propose VTD, a hallucination mitigation method designed to address hallucinations induced by visual priors in LVLMs with discrete image tokenizers. Given a tokenized input image, VTD first identifies the dominant clusters and then locates tokens from these clusters that are absent from the image. For each such token $v _ { \mathrm { a b s } }$ , VTD performs a targeted modification of the intermediate layer output during autoregressive generation. Inspired by PROJECTAWAY [6], VTD achieves decontamination by subtracting a projection of the embedding $g ^ { ( l ) } ( v _ { \mathrm { a b s } } )$ from the hidden representations of all image tokens present in the input:

$$
g ^ { ( l ) } ( v _ { i } ) : = g ^ { ( l ) } ( v _ { i } ) - \gamma \cdot \frac { g ^ { ( l ) } ( v _ { i } ) \cdot g ^ { ( l ) } ( v _ { \mathrm { a b s } } ) } { | | g ^ { ( l ) } ( v _ { \mathrm { a b s } } ) | | _ { 2 } ^ { 2 } } \cdot g ^ { ( l ) } ( v _ { \mathrm { a b s } } ) .
$$

where $v _ { i }$ denotes an image token. The layer index $l$ and the magnitude coefficient $\gamma$ serve as hyperparameters controlling the editing position and intensity of decontamination. For each LVLM, we employ different editing layer and magnitude coefficient. We also select different numbers of dominant clusters for hallucination mitigation. See Appendix B.1 for detailed discussion on selecting suitable values for these hyperparameters.

# B.2 Combination with Existing Methods

While some methods can be orthogonally combined with our approach, others require special considerations to ensure effective integration.

OPERA: Since OPERA focuses on biases in language modeling by applying penalty and retrospection strategies, it operates on a fundamentally different aspect of the hallucination problem than our method. When combined, VTD first addresses the visual priors by suppressing visually absent tokens from dominant clusters, while OPERA subsequently handles potential language modeling biases. This orthogonal combination yields substantial improvements beyond what either method can achieve alone.

Contrastive Decoding Methods (VCD and SID): For these approaches, we apply VTD only on the normal logits branch because otherwise the effect of promoting hallucinative logits through either noise or specific attentional mechanism might be compromised. Contrastive decoding relies on comparing original and perturbed inputs, and applying VTD to both branches could dilute the contrastive signal. Our experiments show that this selective application helps maintain the intended contrastive mechanism while still addressing visual prior-driven hallucinations.

PROJECTAWAY: This method uses a two-pass inference approach—the first pass calculates internal confidence to identify hallucinative text tokens, while the second pass incorporates this information to suppress hallucinations. We apply VTD in both passes to maintain consistency in the model’s internal representations. This ensures that the internal confidence measurements remain valid and that the subsequent projection operates on properly decontaminated representations.

# C More details in Context-Guided-Clustering

# C.1 Algorithm

We present the detailed algorithm 1 to construct the co-occurrence graph described in Sec. 3.1. Note that the notation used in this algorithm is solely for illustrating the graph construction process and may conflict with the formal notation in the main body of the paper. It is intended for clarity and should not be interpreted as consistent with the main text.

# Algorithm 1 Context-Guided Co-occurrence Graph Construction

# C.2 GNN Training

# C.2.1 Attentional Coefficient

The attentional coefficient α(l′)ij in Eq. 1 is computed by incorporating the edge weight sij , i.e., normalized co-occurrence strength, between $n _ { i }$ and $n _ { j }$ through:

$$
\alpha _ { i j } ^ { ( l ^ { \prime } ) } = \frac { \exp { \left( { \mathbf { a } ^ { ( l ^ { \prime } ) } } ^ { \top } \sigma \left( \mathbf { W } _ { 1 } ^ { ( l ^ { \prime } ) } \mathbf { h } _ { i } ^ { ( l ^ { \prime } - 1 ) } + \mathbf { W } _ { 2 } ^ { ( l ^ { \prime } ) } \mathbf { h } _ { j } ^ { ( l ^ { \prime } - 1 ) } + \mathbf { W } _ { 3 } ^ { ( l ^ { \prime } ) } s _ { i j } \right) \right)}  }  { \sum _ { m \in \mathrm { N e i } ( n _ { i } ) \cup \{ n _ { i } \} } \exp { \left( { \mathbf { a } ^ { ( l ^ { \prime } ) } } ^ { \top } \sigma \left( \mathbf { W } _ { 1 } ^ { ( l ^ { \prime } ) } \mathbf { h } _ { i } ^ { ( l ^ { \prime } - 1 ) } + \mathbf { W } _ { 2 } ^ { ( l ^ { \prime } ) } \mathbf { h } _ { m } ^ { ( l ^ { \prime } - 1 ) } + \mathbf { W } _ { 3 } ^ { ( l ^ { \prime } ) } s _ { i m } \right) \right) } } .
$$

$\mathbf { W } _ { 1 } ^ { ( l ^ { \prime } ) } , \mathbf { W } _ { 2 } ^ { ( l ^ { \prime } ) }$ and $\mathbf { W } _ { 3 } ^ { ( l ^ { \prime } ) }$ are three weight matrices with size $\mathbb { R } ^ { d _ { \mathrm { G N N } } \times d _ { \mathrm { G N N } } }$ . $\mathbf { a } ^ { ( l ^ { \prime } ) } \in \mathbb { R } ^ { d _ { \mathrm { G N N } } }$ is a vector parameter.

# C.2.2 Configurations for GNN Training

Neighborhood Sampling For each node in a batch, we sample neighbors across 2 layers with sampling sizes [48, 16], meaning we sample up to 48 neighbors in the first layer and 16 neighbors in the second layer. This approach allows us to capture both immediate and extended neighborhood information while maintaining computational efficiency.

Learning Rate and Optimization We employ the AdamW optimizer with an initial learning rate of $4 \cdot 1 0 ^ { - 3 }$ and a cosine annealing scheduler with warmup. The warmup period consists of $10 \%$ of the total training steps, during which the learning rate increases linearly from 0 to the maximum value. This helps stabilize early training stages, especially for large codebooks.

Regularization Techniques To prevent overfitting and ensure stable training, we implement multiple regularization strategies: (1) dropout with rate 0.1 on node features, (2) edge dropout with rate 0.1 applied randomly during training, (3) gradient clipping with maximum norm 0.5, and (4) weight decay of 0.01 for L2 regularization.

Dynamic Temperature Adjustment We implement dynamic temperature adjustment based on similarity statistics. The temperature starts at 0.02 and is adjusted during training:

$$
\tau _ { t + 1 } = \left\{ \begin{array} { l l } { \operatorname* { m a x } ( 0 . 0 5 , \tau _ { t } \times 0 . 9 5 ) } & { \mathrm { i f ~ } \Delta _ { \mathrm { s i m } } < 0 . 3 } \\ { \operatorname* { m i n } ( 0 . 1 5 , \tau _ { t } \times 1 . 1 ) } & { \mathrm { i f ~ } \Delta _ { \mathrm { s i m } } > 0 . 5 } \\ { \tau _ { t } } & { \mathrm { o t h e r w i s e } } \end{array} \right. ,
$$

where $\Delta _ { \mathrm { s i m } } = \bar { s } _ { \mathrm { p o s } } - \bar { s } _ { \mathrm { n e g } }$ is the difference between average positive and negative similarities.

Table 9 summarizes all training configurations, and Table 10 shows the model-specific architectural dimensions.

Table 9: Training hyperparameters for CGC GNN.   
Table 10: Model-specific dimensional configurations.   
The choice of dimensions reflects the different tokenization strategies used by each model. Chameleon uses a larger initial dimension due to its VQGAN-based tokenization, while Janus and Emu3 employ more compact representations. The hidden dimension is chosen to balance expressivity with computational efficiency, while the output dimension is tailored to each model’s downstream task requirements.

# C.2.3 Computational Efficiency

Table 11 summarizes the computational consumption for GNN training.

Table 11: Computational efficiency metrics   
# C.3 Importance of the absolut similarity constraint

Our core intuition is that while ${ \mathcal { L } } _ { \mathrm { c o n t r a s t } }$ uses co-occurrence weights for relative optimization, $\mathcal { L } _ { \mathrm { p p s } }$ enforces absolute similarity thresholds that ensure adequate separation between positive and negative pairs regardless of batch composition. Concretely, the gradient of ${ \mathcal { L } } _ { \mathrm { c o n t r a s t } }$ w.r.t. $\mathrm { s i m } ( h _ { i } , h _ { j } )$ is positively correlated to $s _ { i j }$ while negatively correlated to the number of negative sample pairs. So the pressure to improve the similarity between node i and node $\mathrm { j }$ towards a high $s _ { i j }$ could be diminished by a large number of negative pairs within the batch. $\mathcal { L } _ { \mathrm { p p s } }$ addresses this by setting explicit minimum similarity targets $( \beta \cdot s _ { i j } )$ that must be satisfied independently of other pairs in the batch. Table 12 details the effect of $\mathcal { L } _ { \mathrm { p p s } }$ on GNN representation learning using Janus-Pro-7B on the COCO 2017 validation set.

Table 12: Results of positive sample similarity and negative sample similarity. We use the averaged consine similarity scores among each partition.   
Without $\mathcal { L } _ { \mathrm { p p s } }$ , the model achieves only 0.56 average positive similarity with a similarity gap of 0.21 between positive and negative pairs. With ${ \mathcal { L } } _ { \mathrm { { p p s } } }$ , positive similarity increases substantially to 0.79, while the similarity gap expands to 0.33 by $5 \%$ . This demonstrates that $\mathcal { L } _ { \mathrm { p p s } }$ successfully enforces the absolute similarity constraints, ensuring that co-occurrence relationships are preserved with sufficient fidelity for downstream clustering and hallucination mitigation. Furthermore, the ablation study in Table 4 consistently shows performance degradation when $\mathcal { L } _ { \mathrm { p p s } }$ is removed, confirming that $\mathcal { L } _ { \mathrm { p p s } }$ is crucial for our method.

# C.4 HitRate@K: Further Analysis on Hallucination Detection

Here we present additional analysis on HitRate $@ \mathrm { K }$ with different image token groups. Figure 6 shows the results on Chameleon-7B, and Figure 7 shows the results on Emu3-13B. We find that the observations from Sec. 3.2 still hold for the other two models. This confirms that hallucinations are closely linked to visual priors that can evoke absent tokens from dominant clusters, and CGC provides an effective means of uncovering these associations.

Figure 6: Left: Hallucination HitRate for K from 1-10. Middle: Comparison between $C _ { 2 }$ tokens identified by our CGC method versus naive K-means. Right: HitRate $\textcircled { a } 5$ of $C _ { 2 }$ tokens from the ten most dominant clusters. The analysis is based on Chameleon-7B.

Figure 7: Left: Hallucination HitRate for K from 1-10. Middle: Comparison between $C _ { 2 }$ tokens identified by our CGC method versus naive K-means. Right: HitRate $\textcircled { a } 5$ of $C _ { 2 }$ tokens from the ten most dominant clusters. The analysis is based on Emu3-13B.

# D.1 Combination with Existing Methods: Further Results

Table 13 and Table 14 provide combined methods’ results on Object HalBench with Janus-Pro-7B and Emu3-13B. We have the same observations as we have discussed about Table 2.

Table 13: Janus-Pro-7B results when combining $\mathrm { C G C + V T D }$ with baselines.   
Table 14: Emu3-13B results when combining $\mathrm { C G C + V T D }$ with baselines.   
# D.4 Discussion on the Failure of Contrastive Decoding-Based Methods for LVLMs with Discrete Image Tokenizers

To examine the limitations of contrastive decoding (CD) methods on LVLMs with discrete image tokenizers, we analyze the behavior of VCD [1] applied to both discrete-token models and LLaVAv1.6 [39], which uses continuous visual representations. Experiments on the AMBER generative task reveal a clear pattern: As shown in Figure 9, VCD significantly increases response length in discretetoken models—by as much as $223 \%$ for Janus-Pro—suggesting instability or overgeneration in this setting. While longer outputs may improve coverage by mentioning more ground truth objects, they also increase the likelihood of hallucinations. This trade-off is evident in our main results (Table 1), where CD-based methods applied to discrete tokenizer-based LVLMs consistently underperform on the CHAIR metric—indicating more hallucinations—despite gains in coverage. We further illustrate this issue through case studies in Figure 8. For instance, SID [2] and VCD often extend responses unnecessarily, even when the initial answer is sufficient. In the first example, SID redundantly restates the scene (“The image displays. . . ”) after the model has already completed a coherent description.

# D.5 Evaluation on POPE

POPE (Polling-based Object Probing Evaluation) [19] is a benchmark designed to systematically evaluate object hallucination in LVLMs by formulating the task as a binary classification problem with yes/no questions about objects in images. We perform POPE evaluation on both MSCOCO [26] and GQA [40] datasets under three test settings: Random, Popular, and Adversarial. The evaluation metrics are accuracy and F1 score, which have been presented in Appendix A.1.1.

The results in Table 17 demonstrate that our proposed $\mathrm { C G C + V T D }$ method achieves the best performance on 31 out of 36 metrics across different models and datasets and OPERA emerges as the second-best method in most scenarios Notably, the strong performance of $\mathrm { C G C + V T D }$ on the GQA dataset demonstrates excellent generalization capabilities, considering that CGC was trained exclusively on the COCO images (including MSCOCO). This cross-dataset transferability suggests that our method captures fundamental aspects of visual priors rather than merely exploiting dataset-specific patterns.

Table 17: Evaluation results on POPE. Best/second best results are marked bold/underlined.   
![](images/bb547808fe153e40befdf89b87e473d126ebe6a53b0bc1ee4d515733c794a71c.jpg)
