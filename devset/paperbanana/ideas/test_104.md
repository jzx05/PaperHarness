# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The Training Schema of the Proposed MAPLE. We first prepare the candidate set for each anchor sample through a series of dataset processing operations. In the training stage, we leverage an off-the-shelf MLLM as a reward model to dynamically calculate the alignment scores and subsequently construct the preference data. We extract the embeddings from the policy model (MLLM-based retriever) and align them with the preference data through the RPA loss. This schema primarily illustrates the pairwise training paradigm.

## Method section

# 3 Method

We propose MAPLE (Modality-Aligned Preference Learning for Embeddings), a novel framework that guides cross-modal representations with MLLM priors via preference alignment. As illustrated in Figure 2, MAPLE consists of two key components: (1) Preference Data Construction: An offline stage retrieves hard negative samples, followed by an online process where an off-the-shelf MLLM dynamically computes text-image alignment scores during training to establish preference data; and (2) Preference Alignment: Derived from the DPO loss, we introduce a novel Relative Preference Alignment (RPA) loss that explicitly enhances the model’s nuanced discriminative capability by contrasting preferred and dispreferred data samples.

MLLM-based Retriever Architecture. We initialize our model from a pretrained MLLM backbone to inherit its multi-modal alignment capability. Refer to the work [21], to convert the autoregressive MLLM into a discriminative retrieval paradigm, we make two small modifications: replacing the causal attention mask with bidirectional attention and adding mean-pooling over final hidden states to aggregate sufficient features for retrieval.

# 3.1 Preference Data Construction

The preference data construction involves two stages: an offline preparation stage and an online scoring and structuring stage.

Offline Stage: Candidate Generation. The pipeline begins with an offline stage to prepare candidate sets. We first extract DINOv2 [22] embeddings from the image dataset and apply Semantic Deduplication (SemDeup) [23]—a clustering-based method—to filter near-duplicate samples. For each deduplicated image $x _ { i } ^ { \mathrm { { i m g } } }$ in a batch, we retrieve its top- $K$ nearest neighbors $\{ \hat { x } _ { j } ^ { \mathrm { i m g } } \} _ { j = 1 } ^ { K }$ from the gallery based on cosine similarity, forming an image candidate set $\mathcal { C } _ { i } ^ { \mathrm { { i m g } } } = \{ x _ { i } ^ { \mathrm { { i m g } } } \} \cup \{ \hat { x } _ { j } ^ { \mathrm { { i m g } } } \} _ { j = 1 } ^ { K }$ g }Kj =1 . To enrich caption diversity and create challenging negatives, we leverage the multi-image reasoning capability of an off-the-shelf MLLM. We prompt the MLLM with the image set $\mathcal { C } _ { i } ^ { \mathrm { i m g } }$ to generate discriminative captions that excorresponding text candidate set $\mathsf { \bar { C } } _ { i } ^ { \mathrm { t x t } } = \mathsf { \bar { \{ } }  x _ { i } ^ { \mathrm { t x t } } \} \cup \{ \hat { x } _ { j } ^ { \mathrm { t x t } } \} _ { j = 1 } ^ { K }$ mage differences. This process yields a. Candidate generation details are provided

Online Stage: Scoring and Structuring Preferences. During the online training phase, we use the off-the-shelf MLLM to dynamically compute fine-grained alignment scores between anchors and candidates. For each anchor image $x _ { i } ^ { \mathrm { { i m g } } }$ , we compute alignment scores with all text candidates: $\alpha _ { i } ^ { \mathrm { { i m g 2 t x t } } } = \{ \mathrm { { a l i g n } } ( x _ { i } ^ { \mathrm { { i m g } } } , x ) \ | \ x \in \mathcal { C } _ { i } ^ { \mathrm { { t x t } } } \}$ . Symmetrically, for each anchor text $\boldsymbol { x } _ { i } ^ { \mathrm { t x t } }$ , we compute scores with all image candidates: $\pmb { \alpha } _ { i } ^ { \mathrm { t x t 2 i m g } } = \{ \mathrm { a l i g n } ( x _ { i } ^ { \mathrm { t x t } } , x ) \ | \ x \in \mathcal { C } _ { i } ^ { \mathrm { i m g } } \}$ . Each score vector $\alpha _ { i }$ (either $\alpha _ { i } ^ { \mathrm { i m g 2 t x t } }$ or αtxt2imgi ) represents the MLLM’s preference for candidates in Ci relative to the anchor xi. We sort the candidates in descending order based on these scores, obtaining ranked indices $\{ r _ { k } \} _ { k = 0 } ^ { K }$ such that the corresponding scores satisfy $\alpha _ { i , r _ { 0 } } \geq \alpha _ { i , r _ { 1 } } \geq \cdot \cdot \cdot \geq \alpha _ { i , r _ { K } }$ . Based on this ranking, we structure the preference data in two ways for the subsequent alignment loss:

• Pairwise Preferences: We construct a set of preference pairs $\mathcal { P } _ { i } = \{ ( x _ { i , r _ { a } } , x _ { i , r _ { b } } ) \mid 0 \leq a <$ $b \leq K \}$ , where $x _ { i , r _ { a } }$ is the $r _ { a }$ -th ranked candidate and $x _ { i , r _ { b } }$ is the $r _ { b }$ -th ranked candidate from the corresponding set $\mathcal { C } _ { i }$ . Each pair $( x _ { i , r _ { a } } , x _ { i , r _ { b } } )$ indicates that $x _ { i , r _ { a } }$ is preferred over $x _ { i , r _ { b } }$ according to the MLLM’s alignment score with the anchor $x _ { i }$ .

• Listwise Preferences: Instead of breaking the ranking into independent pairs, we leverage the structure of the entire ranked list $( x _ { i , r _ { 0 } } , x _ { i , r _ { 1 } } , \ldots , x _ { i , r _ { K } } )$ . This approach considers preferences within all possible suffixes of the list. Specifically, for each starting rank $k$ (from 0 to $K - 1 )$ , the item $x _ { i , r _ { k } }$ is treated as the preferred item relative to the set of all subsequent items $\{ x _ { i , r _ { j } } \} _ { j = k + 1 } ^ { K }$ in the suffix $( x _ { i , r _ { k } } , \ldots , x _ { i , r _ { K } } )$ . This captures the relative ordering across the whole list more directly than pairwise comparisons.

Through these offline and online stages, for a batch of $N$ anchor image-text pairs $\{ ( x _ { i } ^ { \mathrm { i m g } } , x _ { i } ^ { \mathrm { t x t } } ) \} _ { i = 1 } ^ { N }$ we construct the corresponding sets of pairwise preferences and listwise preferences.

# 3.2 Preference Alignment

In contrast to the contrastive loss’s coarse-grained alignment approach, our goal is to establish nuanced discriminative boundaries leveraging fine-grained preference data. Drawing inspiration from Direct Preference Optimization (DPO) [11], which effectively fine-tunes LLMs to align with human preferences, we similarly aim to fine-tune our MLLM-based retrieval model to align with the sophisticated preference signals from off-the-shelf MLLMs.

DPO Loss. Traditional DPO Loss relies on pairwise comparisons between preferred $( y _ { w } )$ and dispreferred $( y _ { l } )$ outputs for a given input $x$ to align policy models $\left( \pi _ { \boldsymbol { \theta } } \right)$ with human preferences, often using a reference model $( \pi _ { w } )$ . The DPO training objective is constructed as a maximum likelihood loss:

$$
\mathcal { L } _ { \mathrm { D P O } } \left( \pi _ { \theta } ; \pi _ { w } \right) = - \mathbb { E } _ { \left( x , y _ { w } , y _ { l } \right) \sim \mathcal { D } } \left[ \log \sigma \left( \beta \log \frac { \pi _ { \theta } \left( y _ { w } \mid x \right) } { \pi _ { w } \left( y _ { w } \mid x \right) } - \beta \log \frac { \pi _ { \theta } \left( y _ { l } \mid x \right) } { \pi _ { w } \left( y _ { l } \mid x \right) } \right) \right]
$$

Here, $\sigma$ denotes the sigmoid function, and $\beta$ is a hyperparameter scaling the log-probability difference. However, directly applying DPO to retrieval presents challenges: (1) The diverse captions generated in the offline stage (Section 3.1) create a combinatorial explosion of potential image-caption pairs, making it impractical to explicitly enumerate all preference pairs; (2) The standard DPO framework requires maintaining policy, reference, and potentially reward models, imposing substantial memory and computational burdens.

Eliminating the Need for the Reference Model. The memory-inefficiency issue can be alleviated by adopting a uniform prior $U$ for the reference model $\pi _ { w }$ , similar to CPO [24]. In this case, the reference model terms $\bar { \pi } _ { w } \left( y _ { w } \mid x \right)$ and $\pi _ { w } \left( y _ { l } \mid x \right)$ cancel out in the log-ratio difference (up to a constant), eliminating the need for costly computations and storage associated with $\pi _ { w }$ . The simplified objective becomes:

$$
\mathcal { L } _ { \mathrm { D P O - s i m p l i f i e d } } \left( \pi _ { \theta } \right) = - \mathbb { E } _ { \left( x , y _ { w } , y _ { l } \right) \sim \mathcal { D } } \left[ \log \sigma \left( \beta \log \pi _ { \theta } \left( y _ { w } \mid x \right) - \beta \log \pi _ { \theta } \left( y _ { l } \mid x \right) \right) \right]
$$

Relative Preference Alignment (RPA) Loss. We adapt the simplified DPO objective for embedding models by replacing the log probabilities $\log \pi _ { \theta } ( y \mid x )$ with scaled similarity scores $\beta ( z ^ { \mathrm { a n c h o r } } { \cdot } z ^ { \mathrm { c a n d i d a t e } } )$ between anchor and candidate embeddings produced by our MLLM-based retrieval model. This approach, which we term Relative Preference Alignment (RPA), incorporates the MLLM-derived preference structures (pairwise or listwise). We explore two primary strategies for implementing RPA: pairwise and listwise optimization.

The Pairwise RPA loss optimizes preferences using the pairwise data $\mathcal { P } _ { i }$ . For a given text anchor $x _ { i } ^ { \mathrm { t x t } }$ and a preference pair $( x _ { i , r _ { k } } ^ { \mathrm { i m g } } , x _ { i , r _ { l } } ^ { \mathrm { i m g } } ) \in \mathcal { P } _ { i } ^ { \mathrm { t x t 2 i m g } }$ (where $k < l _ { , }$ ), it aims to ensure the similarity score of the preferred image is higher than the dispreferred one. Let stxt2imgik = β (ztxti · zimgi,rk ) denote the scaled similarity score. The pairwise RPA loss for text-to-image alignment (txt2img) is weighted by the difference between the MLLM’s alignment scores for the pair, giving more importance to pairs with larger preference margins:

$$
\mathcal { L } _ { \mathtt { R P A - P a i r w i s e } } ^ { \mathtt { t r t 2 i m g } } = - \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \sum _ { 0 \le k < l \le K } \big ( \alpha _ { i , r _ { k } } ^ { \mathtt { t r } ( 2 \mathrm { i m g } } - \alpha _ { i , r _ { l } } ^ { \mathtt { t r } ( 2 \mathrm { i m g } } ) \log \sigma \big ( s _ { i k } ^ { \mathtt { t r } 2 \mathrm { i m g } } - s _ { i l } ^ { \mathtt { t r } 2 \mathrm { i m g } } \big ) \big ) 
$$

Symmetrically, we define the image-to-text loss $\mathcal { L } _ { \mathrm { R P A - P a i r w i s e } } ^ { \mathrm { i m g 2 t x t } }$ using scores simgik $s _ { i k } ^ { \mathrm { i m g 2 t x t } } = \beta ( z _ { i } ^ { \mathrm { i m g } } \cdot z _ { i , r _ { k } } ^ { \mathrm { t x t } } )$ and pairs from $\mathcal { P } _ { i } ^ { \mathrm { i m g 2 t x t } }$ . The total pairwise RPA loss is:

$$
{ \mathcal { L } } _ { \mathrm { R P A - P a i r w i s e } } = { \frac { 1 } { 2 } } ( { \mathcal { L } } _ { \mathrm { R P A - P a i r w i s e } } ^ { \mathrm { t x t 2 i m g } } + { \mathcal { L } } _ { \mathrm { R P A - P a i r w i s e } } ^ { \mathrm { i m g 2 t x t } } )
$$

Alternatively, the Listwise RPA approach directly optimizes the model’s ability to align with the MLLM’s ranking using the listwise preference data. Inspired by PRO [25], this loss encourages the model to assign the highest similarity score to the top-ranked item within each suffix of the MLLM’s ranked list. For a text anchor $\boldsymbol { x } _ { i } ^ { \mathrm { t x t } }$ and its ranked image candidates $( x _ { i , r _ { 0 } } ^ { \mathrm { i m g } } , \ldots , x _ { i , r _ { K } } ^ { \mathrm { i m g } } )$ , the loss iterates through each possible top element $x _ { i , r _ { k } } ^ { \mathrm { i m g } }$ (for $k$ from 0 to $K - 1 ,$ ) and maximizes the log-probability of this element being ranked highest among the suffix $\{ x _ { i , r _ { j } } ^ { \mathrm { i m g } } \} _ { j = k } ^ { K }$ , using a softmax over the model’s similarity scores stxt2imgij . To incorporate the fine-grained preference strength from the MLLM, each term in the sum (corresponding to a specific suffix starting at $k$ ) is weighted by the average preference margin assigned by the MLLM to $x _ { i , r _ { k } } ^ { \mathrm { i m g } }$ over the subsequent items in that suffix:

$$
\mathcal { L } _ { \mathrm { R P A - L i s t w i s e } } ^ { \mathrm { t x t 2 i m g } } = - \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \sum _ { k = 0 } ^ { K - 1 } w _ { i k } ^ { \mathrm { t x t 2 i m g } } \log \frac { \exp ( s _ { i k } ^ { \mathrm { t x t 2 i m g } } ) } { \sum _ { j = k } ^ { K } \exp ( s _ { i j } ^ { \mathrm { t x t 2 i m g } } ) }
$$

where the weight $\begin{array} { r } { w _ { i k } ^ { \mathrm { t x t 2 i m g } } = \frac { 1 } { K - k } \sum _ { l = k + 1 } ^ { K } ( \alpha _ { i , r _ { k } } ^ { \mathrm { t x t 2 i m g } } - \alpha _ { i , r _ { l } } ^ { \mathrm { t x t 2 i m g } } ) } \end{array}$ αtxt2imgi,r ) is the average MLLM alignment score difference between candidate $k$ and all less preferred candidates (ranks $k + 1$ to $K$ ) in the list (defined as 0 if $k = K$ ). This weighting gives more importance to correctly ranking the top element in suffixes where the MLLM preference isis defined symmetrically using and clear. Thand weights sponding imagderived from t loss, . The t $\mathcal { L } _ { \mathrm { R P A - L i s t w i s e } } ^ { \mathrm { i m g 2 t x t } }$ $s _ { i k } ^ { \mathrm { i m g 2 t x t } }$ $w _ { i k } ^ { \mathrm { i m g 2 t x t } }$ αimg2txt otal listwise RPA loss is:

$$
{ \mathcal { L } } _ { \mathrm { R P A - L i s t w i s e } } = { \frac { 1 } { 2 } } ( { \mathcal { L } } _ { \mathrm { R P A - L i s t w i s e } } ^ { \mathrm { t x t 2 i m g } } + { \mathcal { L } } _ { \mathrm { R P A - L i s t w i s e } } ^ { \mathrm { i m g 2 t x t } } )
$$

Regularized Relative Preference Alignment. To prevent excessive alignment to the MLLM preferences, which might lead to feature collapse, we introduce a regularization term ${ \mathcal { L } } _ { \mathrm { c o n t r a s t } }$ . This is typically a standard contrastive loss computed on the original anchor pairs $( x _ { i } ^ { \mathrm { i m g } } , x _ { i } ^ { \mathrm { t x t } } )$ within the batch. The final training objective combines the chosen RPA loss (either pairwise or listwise) with this regularization:

$$
\mathcal { L } = \lambda \mathcal { L } _ { \mathrm { R P A } } + ( 1 - \lambda ) \mathcal { L } _ { \mathrm { c o n t r a s t } }
$$

where $\mathcal { L } _ { \mathrm { { R P A } } }$ represents the chosen RPA loss component (either $\mathcal { L } _ { \mathrm { { R P A - L i s t w i s e } } }$ or $\mathcal { L } _ { \mathrm { R P A - P a i r w i s e } } )$ , and $\lambda$ serves as a balancing hyperparameter controlling the strength of the preference alignment relative to the regularization term.
