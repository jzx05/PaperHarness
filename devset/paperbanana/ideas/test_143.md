# 4 Method

## Figure caption (what the figure must convey)

Figure 2: Framework of our proposed MAPLE. (a) MAPLE leverages the LLM to identify multi-scale histological entities, and then builds a cross-scale entity graph by modeling the semantic relationships within and across scales. (b) Both entity-level and slide-level prompts are enriched with learnable context vectors to enable effective alignment with corresponding visual features. (c) MAPLE jointly integrates multi-scale visual semantics and performs prediction at both the entity and slide levels.

## Method section

# 4 Method

In this section, we present the details of our proposed method MAPLE, Multi-scale Attribute-enhanced Prompt Learning for few-shot WSI classification. An overview of the framework is illustrated in Fig. 2. Gresolution n, $X _ { i }$ partition it into two setand low resolution i.e., ping pa, where es atand th highdenote $i . e .$ $X _ { i } ^ { h } = \{ x _ { i , j } ^ { h } \} _ { j = 1 } ^ { K _ { i } ^ { h } }$ $X _ { i } ^ { l } = \{ x _ { i , j } ^ { l } \} _ { j = 1 } ^ { K _ { i } ^ { l } }$ $K _ { i } ^ { h }$ $K _ { i } ^ { l }$ the number of patches at different scales. Then, each patch is embedded with a frozen vision encoder $f _ { v }$ $Z _ { i } ^ { h } = \{ z _ { i , j } ^ { h } \} _ { j = 1 } ^ { K _ { i } ^ { h } }$ of the vision-language model (PLIP [14] in our implementation), resulting in the feature sets and n 4.1 $Z _ { i } ^ { l } = \{ z _ { i , j } ^ { l } \} _ { j = 1 } ^ { K _ { i } ^ { l } }$ . We leverage the LLM to construct entity-level and slide-level language-guided instance selection strategy to identify tumorprompts (Sectio ), and employ a related regions that are most relevant for the discrimination of different cancer subtypes (Section 4.2). Next, the selected features are aggregated to construct entity representations and aligned with subtypespecific attributes to enable fine-grained entity-level classification (Section 4.3). Then, we refine entity representations via the cross-scale graph learning module and subsequently aggregate them to obtain slide-level representations that align with corresponding prompts for slide-level prediction (Section 4.4). Finally, MAPLE jointly optimizes entity-level and slide-level alignment, enabling robust and interpretable few-shot classification (Section 4.5).

# 4.1 LLM-powered Prompt Construction

For the cancer diagnosis from WSIs, pathologists usually combine the observations from key tissue entities (e.g., nuclei, cytoplasm, glands) and the overall context of the entire slide to make decisions [1]. Specifically, for the WSIs observed at high resolution, pathologists analyze cellular components such as nuclear pleomorphism and cytoplasmic features for cancer diagnosis. As to the image with low-resolution, they distinguish different cancer subtypes by examining tissue architecture such as gland formation and tumor-stroma interfaces [20, 16]. Inspired by the aforementioned diagnostic way from the pathologists, we construct multi-scale prompts at both the entity and slide levels to capture discriminative visual attributes associated with specific cancer subtype patterns. Accordingly, the prompt construction process is composed of two parts, i.e., Entity-level Prompt Discovery and Slide-level Prompt Summary, as detailed below.

Entity-level Prompt Discovery. Let $\mathcal { C } = \{ c _ { 1 } , c _ { 2 } , \ldots , c _ { C } \}$ denote the set of cancer subtypes. We construct entities from two scales $\mathcal { E } = \mathcal { E } ^ { h } \cup \mathcal { E } ^ { l }$ , where ${ \mathcal { E } } ^ { h }$ and ${ \mathcal { E } } ^ { l }$ represent the entities derived from high-resolution and low-resolution images, respectively. For each entity $e \in \mathcal { E } ^ { s }$ at scale $s \in \{ h , l \}$ , we query the LLM to generate two types of textual prompts:

(1) Generic visual description $p _ { e } ^ { \mathrm { g e n } , s }$ : summarizes the general appearance of entity $e$ at scale $s$ ;   
(2) Subtype-specific attributes $\{ p _ { e , c } ^ { s } \} _ { c \in { \mathcal C } }$ : describes the attribute of entity $e$ in subtype $c$ at scale $s$ .

Slide-level Prompt Summary. In prior works [29, 34], slide-level prompts are often defined using class names (e.g., “a WSI of [CLASS]”) or with global descriptions directly generated from LLMs. However, such templates fail to reflect the fine-grained entity-level information. To address this, we use the LLM to generate the slide-level prompt $p _ { c } ^ { \mathrm { s l i d e } , s }$ for each cancer subtype $c \in { \mathcal { C } }$ at scale $s \in \{ h , l \}$ by the combination of entity names ${ \mathcal { E } } ^ { s }$ , and thus can integrate fine-grained entity information into the slide-level representation. More details on prompt construction using LLMs are provided in Appendix A.

# 4.2 Language-guided Instance Selection

Accurate identification of tumor-related regions within gigapixel WSIs is crucial for cancer subtype classification, as these regions contain the most discriminative diagnostic information [7, 27]. Therefore, we propose a language-guided instance selection strategy that can help identify tumor-associated patches by leveraging the pre-trained vision-language models. Specifically, we first query the LLM with the following instruction: “What are the visually descriptive characteristics of the tumor-related region in a WSI at high/low resolution?” Based on this query, the LLM generates region prompts $p _ { \mathrm { r e g } } = \{ p _ { \mathrm { r e g } } ^ { h } , p _ { \mathrm { r e g } } ^ { l } \}$ for hcoder h and low resolution, respectively. Then, eachto obtain the corresponding text embeddings: mpt and rocessed by. Given the $f _ { t }$ $t _ { \mathrm { r e g } } ^ { h }$ $t _ { \mathrm { r e g } } ^ { l }$ extracted patch features $Z _ { i } ^ { h }$ and $Z _ { i } ^ { l }$ for slide $X _ { i }$ from different resolutions, we compute the cosine similarity scores between the region text embeddings and patch features from different scales as $S _ { i } ^ { h } = \mathrm { s i m } ( t _ { \mathrm { r e g } } ^ { h } , Z _ { i } ^ { h } )$ and $S _ { i } ^ { l } = \mathrm { s i m } ( t _ { \mathrm { r e g } } ^ { l } , Z _ { i } ^ { l } )$ . Based on these similarity scores, we select the top- $k$ instances with the highest similarity scores at each scale to form the tumor-related instance sets:

$$
\tilde { Z } _ { i } ^ { h } = \left\{ z _ { i , j } ^ { h } | \mathrm { \ r a n k } ( S _ { i } ^ { h } [ j ] ) < k ^ { h } \right\} , \quad \tilde { Z } _ { i } ^ { l } = \left\{ z _ { i , j } ^ { l } | \mathrm { \ r a n k } ( S _ { i } ^ { l } [ j ] ) < k ^ { l } \right\} ,
$$

where $k ^ { h }$ and $k ^ { l }$ denote the number of selected instances at high and low resolutions, respectively.

# 4.3 Entity-guided Attribute-enhanced Classification

To incorporate semantic guidance from entity-level prompts, we encode both the generic descriptions and subtype-specific attributes into learnable embeddings. For each entity $e \in \mathcal { E } ^ { s }$ at scale $s \in \{ h , l \}$ , we prepend a shared set of learnable cforming the learnable prompt tokens $\bar { V = } \{ v _ { 1 } , \ldots , v _ { M } \}$ $t _ { e } ^ { \mathrm { g e n } , s } = \{ v _ { 1 } , \ldots , v _ { M } , p _ { e } ^ { \mathrm { g e n } , s } \}$ $t _ { e , c } ^ { s } = \{ v _ { 1 } , \ldots , v _ { M } , p _ { e , c } ^ { s } \}$ These tokens are then encoded by a frozen text encoder $f _ { t }$ to obtain the final prompt embeddings:

$$
d _ { e } ^ { g e n , s } = f _ { t } ( t _ { e } ^ { \mathrm { g e n } , s } ) , \quad d _ { e , c } ^ { s } = f _ { t } ( t _ { e , c } ^ { s } ) .
$$

Furthermore, we introduce an Entity-guided Cross-attention module to derive the visual representation of each entity by aggregating instance features. Given the instance set $\tilde { Z } _ { i } ^ { s } = \{ z _ { i , j } ^ { s } \} _ { j = 1 } ^ { K _ { i } ^ { s } }$ from slide $X _ { i }$ at scale $s \in \{ h , l \}$ and the generic prompt embedding $d _ { e } ^ { g e n , s } \in \mathbb { R } ^ { d }$ for entity $e$ , the entity-specific feature is computed as:

$$
z _ { e , i } ^ { s } = \mathrm { N o r m } \left( \mathrm { s o f t m a x } \left( \frac { \mathbf { W } _ { q } d _ { e } ^ { g e n , s } ( \mathbf { W } _ { k } \tilde { Z } _ { i } ^ { s } ) ^ { \top } } { \sqrt { d _ { k } } } \right) \mathbf { W } _ { v } \tilde { Z } _ { i } ^ { s } \right) + d _ { e } ^ { g e n , s } ,
$$

where ${ \mathbf W } _ { q } , { \mathbf W } _ { k } , { \mathbf W } _ { v } \in \mathbb { R } ^ { d \times d _ { k } }$ are learnable projection matrices, and $\operatorname { N o r m } ( { \mathord { \cdot } } )$ denotes layer normalization. This attention mechanism enables the model to selectively aggregate instances that exhibit strong semantic alignment with entity $e$ , yielding a compact and discriminative representation of its visual characteristics within the slide.

For entity-level classification, we compute the cosine similarity between the visual representation $z _ { e , i } ^ { s }$ of entity $e$ in slide $X _ { i }$ and the corresponding subtype-specific prompt embedding $d _ { e , c } ^ { s }$ for subtype $c$

$$
\ell _ { e , i } ^ { c , s } = \sin ( z _ { e , i } ^ { s } , d _ { e , c } ^ { s } ) .
$$

Next, we will integrate $\ell _ { e , i } ^ { c , s }$ with slide-level predictions to derive the final classification results, as detailed in Section 4.5.

# 4.4 Multi-scale Entity Aggregator for Slide-level Classification

In this section, we propose a multi-scale entity aggregator, where we firstly construct a cross-scale entity graph that connects semantically related entities within and across different entity scales to enrich entity representation, and then aggregate the refined entity features to obtain slide-level representations which are aligned with corresponding prompts for slide-level prediction.

Cross-scale Entity Graph Learning. Let $\mathcal { Z } _ { i } = \{ \boldsymbol { z } _ { e , i } ^ { h } \} _ { e \in \mathcal { E } ^ { h } } \cup \{ \boldsymbol { z } _ { e , i } ^ { l } \} _ { e \in \mathcal { E } ^ { l } }$ denote the set of entity features at different scales for slide $X _ { i }$ . We define a graph $\mathcal { G } _ { i } = ( \mathcal { V } _ { i } , \mathcal { E } _ { i } )$ , where each node $v \in \mathcal { V } _ { i }$ corresponds to an entity feature in $\mathcal { Z } _ { i }$ . To capture semantic relationships between entities across different scales, we compute the cosine similarity between features $z _ { v }$ and $z _ { v ^ { \prime } }$ as $\sin ( z _ { v } , z _ { v ^ { \prime } } ) =$ $\frac { { \boldsymbol { z } } _ { v } ^ { \top } { \boldsymbol { z } } _ { v ^ { \prime } } } { \| { \boldsymbol { z } } _ { v } \| \cdot \| { \boldsymbol { z } } _ { v ^ { \prime } } \| }$ . For each node $v$ , its neighborhood $\mathcal { N } ( v )$ is defined as the set of top- $k$ most similar nodes:

$$
\begin{array} { r } { \mathcal { N } ( v ) = \mathrm { T o p K } _ { v ^ { \prime } } \left( \sin ( z _ { v } , z _ { v ^ { \prime } } ) \right) . } \end{array}
$$

Then, the Graph Attention Network (GAT) [35] is applied to propagate information across nodes based on learned attention weights. For each node $v$ , the updated entity representation is computed as:

$$
\hat { z } _ { v } = \sigma ( \sum _ { v ^ { \prime } \in \mathcal { N } ( v ) } \alpha _ { v , v ^ { \prime } } \mathbf { W } _ { g } z _ { v ^ { \prime } } ) ,
$$

where $\mathbf { W } _ { g } \in \mathbb { R } ^ { d ^ { \prime } \times d }$ is a learnable weight matrix, $\sigma ( \cdot )$ denotes a non-linear activation function (e.g., ReLU), and $\alpha _ { v , v ^ { \prime } }$ is the attention coefficient:

$$
\alpha _ { v , v ^ { \prime } } = \frac { \exp { \left( \mathrm { L e a k y R e L U } ( \mathbf { a } ^ { \top } [ \mathbf { W } _ { g } z _ { v } \parallel \mathbf { W } _ { g } z _ { v ^ { \prime } } ] ) \right) } } { \sum _ { u \in \mathcal { N } ( v ) } \exp { \left( \mathrm { L e a k y R e L U } ( \mathbf { a } ^ { \top } [ \mathbf { W } _ { g } z _ { v } \parallel \mathbf { W } _ { g } z _ { u } ] ) \right) } } ,
$$

with $ { \mathbf { a } } \in  { \mathbb { R } } ^ { 2 d ^ { \prime } }$ being a learnable attention vector, and $\parallel$ denoting vector concatenation operation.

Slide-level Representation. We adopt a gated attention mechanism [23] to derive the slide-level visual representation by aggregating the refined entity features. Let $\hat { \mathbf { H } } _ { i } ^ { s } = \{ \hat { z } _ { e , i } \} _ { e \in \mathcal { E } ^ { s } } \in \mathbb { R } ^ { N _ { s } \times d }$ denote the entity features at scale $s$ , where $N _ { s } = | \mathcal { E } ^ { s } |$ . The slide-level feature for scale $s$ can be obtained via the following weighted sum form:

$$
\begin{array} { r } { \begin{array} { c } { z _ { i } ^ { \mathrm { s l i d e } , s } = \alpha ^ { s } \hat { \mathbf { H } } _ { i } ^ { s } \in \mathbb { R } ^ { 1 \times d } , } \\ { \mathbf { A } ^ { V } = \operatorname { t a n h } ( \hat { \mathbf { H } } _ { i } ^ { s } \mathbf { W } _ { V } ) , \mathbf { A } ^ { U } = \sigma ( \hat { \mathbf { H } } _ { i } ^ { s } \mathbf { W } _ { U } ) , \alpha ^ { s } = \mathrm { s o f t m a x } \left( ( \mathbf { A } ^ { V } \odot \mathbf { A } ^ { U } ) \mathbf { w } \right) ^ { \top } , } \end{array} } \end{array}
$$

where $\mathbf { W } _ { V } , \mathbf { W } _ { U } \in \mathbb { R } ^ { d \times d } , \mathbf { w } \in \mathbb { R } ^ { d }$ are learnable parameters, $\odot$ denotes element-wise multiplication, and $\pmb { \alpha } ^ { s } \in \mathbb { R } ^ { 1 \times N _ { s } }$ represent the normalized attention scores.

Prompt-based Slide-level Alignment. For each subtype $c \in { \mathcal { C } }$ and scale $s \in \{ h , l \}$ , we construct the slide-level textual prompt by concatenating the learnable context vectors $V$ with the scale-specific slide-level token $p _ { c } ^ { \mathrm { s l i d e } , s }$ :

$$
t _ { c } ^ { \mathrm { s l i d e } , s } = \big \{ v _ { 1 } , \ldots , v _ { M } , p _ { c } ^ { \mathrm { s l i d e } , s } \big \} , \quad d _ { c } ^ { s l i d e , s } = f _ { T } ( t _ { c } ^ { \mathrm { s l i d e } , s } ) ,
$$

where $f _ { T } ( \cdot )$ denotes the text encoder. The slide-level classification logits for subtype $c$ at scale $s$ can be computed as:

$$
\ell _ { i , c } ^ { \mathrm { s l i d e } , s } = \sin ( z _ { i } ^ { \mathrm { s l i d e } , s } , d _ { c } ^ { s l i d e , s } ) .
$$

# 4.5 Training Strategy

For each slide $X _ { i }$ , we obtain the slide-level logits $\ell _ { i , c } ^ { \mathrm { s l i d e } , s }$ (shown in Eq. 14) and entity-level logits $\ell _ { e , i } ^ { c , s }$ (shown in Eq. 7). To integrate both slide-level and fine-grained entity-level logits across different scales, the final classification logits can be computed via weighted combination:

$$
\ell _ { i , c } ^ { \mathrm { f i n a l } } = \frac { 1 } { 2 } \sum _ { s \in \{ l , h \} } \left[ \lambda \cdot \ell _ { i , c } ^ { \mathrm { s l i d e } , s } + ( 1 - \lambda ) \cdot \frac { 1 } { | \mathscr { E } _ { i } ^ { s } | } \sum _ { e \in \mathscr { E } _ { i } ^ { s } } \ell _ { e , i } ^ { c , s } \right] ,
$$

where $\lambda$ is the hyperparameter that controls the contributions of the slide- and entity-level predictions. Finally, the objective function for our MAPLE is formulated as follows:

$$
\begin{array} { r } { \mathcal { L } = \mathcal { L } _ { \mathrm { C E } } ( \ell _ { i , c } ^ { \mathrm { f i n a l } } , y _ { i } ) , } \end{array}
$$

where $\mathcal { L } _ { C E }$ is the cross-entropy loss defined in Eq. 3 and $y _ { i } \in \mathcal { C }$ is the ground-truth label for slide $X _ { i }$ .

# B.2 Descriptions of Compared Methods

ABMIL [15]. ABMIL introduces an attention-based multiple instance learning framework that assigns importance weights to individual instances, enabling the model to aggregate instance features into a slide-level representation with improved interpretability.

TransMIL [32]. TransMIL employs a transformer architecture to capture both morphological features and spatial relationships among instances, enabling effective performance across binary and multi-class classification tasks.

GTMIL [42]. GTMIL proposes a graph-based vision transformer that integrates structural WSI representations with transformer-based feature modeling for whole slide image classification.

WiKG [19]. WiKG conceptualizes a WSI as a dynamic knowledge graph, where neighbor instances and edge embeddings are dynamically constructed based on semantic relationships, enabling contextaware graph reasoning.

TOP [29]. TOP introduces a two-level prompt learning strategy that incorporates linguistic prior knowledge to guide both instance- and slide-level feature aggregation within a vision-language modeling framework.

ViLa-MIL [34]. ViLa-MIL designs dual-scale visual prompts using a frozen LLM to enhance vision-language alignment, effectively boosting few-shot performance in pathology tasks.

MSCPT [11]. MSCPT presents a graph-based prompt tuning module to encode contextual dependencies across WSI patches, followed by a cross-guided non-parametric aggregation scheme for WSI-level representation learning.

FOCUS [10]. FOCUS integrates foundation models and language-guided patch selection to prioritize diagnostically relevant regions, enabling focused and efficient analysis in weakly supervised settings.

Table 4: Comparisons of model complexity and efficiency. We report the number of trainable parameters (MB), inference time per slide (ms), and training time per epoch (s) on the TCGA-NSCLC dataset under the 16-shot setting.   
# B.3 Computational Complexity

We analyze the computational efficiency of MAPLE in comparison with existing few-shot methods. As shown in Table 4, we report the number of trainable parameters, inference time per slide, and training time per epoch on the TCGA-NSCLC dataset. Among all methods, ViLa-MIL requires the largest number of trainable parameters (2.32M) due to its dual-scale visual prompt tuning approach, though it achieves the fastest inference and training speeds. In contrast, FOCUS has a relatively small parameter count (1.32M) but incurs the highest computational cost during both inference (132.41 ms/slide) and training (30.11 s/epoch). MSCPT maintains low parameter count and reasonable efficiency but requires an additional preprocessing step to select low-resolution patches, which is not reflected in the runtime measurements. MAPLE strikes a balanced trade-off between model complexity and computational efficiency. While it requires moderately more parameters (1.86M) than TOP, MSCPT, and FOCUS, its inference and training times remain comparable to TOP and significantly lower than FOCUS. Overall, MAPLE achieves strong performance in few-shot scenarios without introducing significant additional trainable parameters or increasing much inference and training time.

# C.4 Comparisons with multi-scale MIL methods

We further compare MAPLE with representative multi-scale MIL baselines, including DTFDMIL [40], Dual-Stream-MIL [18] and Cross-Scale MIL [8]. As shown in Table 7, MAPLE consistently surpasses these approaches under all the settings across different datasets, highlighting the advantage of our multi-scale prompt-guided VLM-based method. These results further confirm that the performance gain of MAPLE arises not merely from multi-scale integration, but from the combination of multi-scale modeling and language-guide prompt supervision via vision-language models.

Table 6: Few-shot WSI classification results using CONCH encoder on TCGA-BRCA, TCGA-RCC, and TCGANSCLC datasets under 4-shot, 8-shot, and 16-shot settings. The best results are in bold, and the second-best results are underlined.   
Table 7: Comparisons of few-shot WSI classification results using multi-scale MIL methods on TCGA-BRCA, TCGA-RCC, and TCGA-NSCLC datasets under 4-shot, 8-shot, and 16-shot settings.   
# D More Ablation Studies

# D.1 Number of Neighbors

To analyze the effect of the number of neighbors $k$ used in the cross-scale entity graph, we set $n _ { k } \in \{ 1 , 3 , 5 , 7 , 9 , 1 1 , 1 3 \}$ . As shown in Fig. 7, the performance improves as $n _ { k }$ increases, and achieves the best result at $n _ { k }$ of 7. It demonstrates the importance of contextual information propagation between semantically related entities. However, further increasing $n _ { k }$ leads to slight degradation, likely due to over-smoothing caused by excessive message propagation across weakly related entities.

# D.2 Number of Entities

We further investigate how the number of selected entities per scale affects the results. As illustrated in Fig. 8, increasing the number of entities from 4 to 8 improves the performance, indicating the importance of providing enough entities to capture different fine-grained subtype-specific patterns. Beyond 8 entities, performance plateaus and even slightly decreases, suggesting that additional entities may lack discriminative phenotypic attributes relevant to cancer subtype classification. These redundant entities do not contribute to improving the model’s performance but increase computational complexity and potentially introduce noise that interferes with the model’s decision-making process.

Figure 7: Impact of the number of neighbor nodes across three datasets under the 16-shot setting.

Figure 8: Impact of the number of entities across three datasets under the 16-shot setting.

# D.3 Number of Tumor-related Patches

To assess the effects of the number of tumor-related patches, we vary $r$ from 0.1 to 0.9. As shown in Fig. 9, performance improves steadily as $r$ increases from 0.1 to 0.7, demonstrating the importance of incorporating sufficient tumor-related patches for accurate diagnosis. Further increasing $r$ yields the slight performance degradation. This decline can be attributed to the inclusion of less informative or non-tumor regions that compromise the quality of the selected patch set, introducing noise that interferes with entity-level feature extraction.

# D.4 Impact of Lambda

To balance contributions from entity-level and slide-level classification, we vary the fusion weight $\lambda$ from 0 to 1 in increments of 0.1 (Fig. 10). Results indicate that $\lambda = 0 . 3$ offers the best trade-off, confirming the importance of leveraging both entity-level and slide-level information for few-shot WSI classification.

Figure 9: Impact of the number of tumor-related patches across three datasets under the 16-shot setting.

Figure 10: Impact of $\lambda$ across three datasets under the 16-shot setting.

Table 8: Results of different large language models on the three datasets under the 16-shot setting.   
# D.5 Impact of Large Language Models

To investigate how the choice of large language model affects performance of MAPLE, we evaluate four LLMs for prompt construction: Claude 3.5 Sonnet, Qwen2.5 [38], Deepseek-V3 [22], and GPT-4 [2]. For each LLM, we use it to generate both entity-level and slide-level prompts following the same query templates. We present the results on the three datasets under 16-shot setting in Tab. 8. As shown in Tab. 8, all four LLMs deliver strong performance across the three datasets, indicating the robustness of our method to LLMs. GPT-4 achieves the best overall results, particularly on TCGA-BRCA and TCGA-RCC datasets, while Deepseek-V3 performs comparably and even slightly outperforms GPT-4 on TCGA-NSCLC in terms of F1 score and accuracy. Qwen2.5 and Claude 3.5 Sonnet also demonstrate competitive performance, with marginally lower metrics compared to GPT-4 and Deepseek-V3. The findings also indicate that LLMs with stronger language modeling capabilities can further enhance performance of MAPLE.

Figure 11: Visualization of entity-relevant patches selected by the entity-guided cross-attention module for invasive ductal carcinoma (IDC) and invasive lobular carcinoma (ILC) on the TCGA-BRCA dataset. Top rows show patches and their corresponding entity attributes (e.g., cell cluster) at low resolution, while bottom rows show patches and their corresponding entity attributes (e.g., cell adhesion) at high resolution.
