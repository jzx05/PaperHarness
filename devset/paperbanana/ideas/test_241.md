# 4 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of Proposed Routing Strategy: Soft Task-Aware Routing (STAR) of Experts. Given two augmented views $T ( x ; a )$ and $T ( x ; a ^ { \prime } )$ , the encoder $f$ extracts features, which are then projected by the single shared projection (with three experts) or the MMoE projection module into invariant $( z ^ { \mathrm { i n v } } )$ and equivariant $( z ^ { \mathrm { { e q } } } )$ embeddings. For equivariant learning, the projected augmentation parameter $\psi ( a )$ and the equivariant embedding $z ^ { \mathrm { e q } }$ are fed into a predictor $\phi _ { T }$ to predict the target embedding $z ^ { \mathrm { e q } }$ . In practice, we implement $\psi$ as a single-layer MLP, and $\phi _ { T }$ as a 3-layer MLP.

## Method section

# 4 Method

In this section, we present Soft Task-Aware Routing (STAR) for learning invariant and equivariant representations. Motivated by redundant feature learning that arises when using separate projection heads for the invariant and equivariant objectives, STAR disentangles shared and task-specific information and adaptively weights their contributions based on the task and input image. For clarity, we refer to each projection head as an expert throughout the paper.

# 4.1 Soft Task-Aware Routing

Setup. Given a batch of input images $\{ x _ { i } \} _ { i = 1 } ^ { B }$ , we generate two augmented views per image by applying transformations $T ( \cdot ; a _ { i } )$ and $T ( \cdot ; a _ { i } ^ { \prime } )$ , where $a _ { i } , a _ { i } ^ { \prime }$ are augmentation parameters sampled from a distribution over $\mathcal { A }$ . Specifically, for the $i$ -th image $x _ { i }$ , we obtain two augmented views:

$$
v _ { i } = T ( x _ { i } ; a _ { i } ) , \quad v _ { i + B } = T ( x _ { i } ; a _ { i } ^ { \prime } ) .
$$

Thus, the resulting batch consists of $2 B$ augmented views, where the first $B$ correspond to $\{ v _ { i } \} _ { i = 1 } ^ { B }$ and the remaining $B$ to $\{ v _ { i + B } \} _ { i = 1 } ^ { B }$ . Each augmented view $v _ { i }$ is processed by the encoder $f$ to extract a latent representation. The features are then passed into our proposed task-aware projection modules, as illustrated in Figure 2, to produce the invariant embedding $z _ { i } ^ { \mathrm { i n v } }$ and the equivariant embedding zeqi .

Single Shared Projection. As discussed in Section 1, using two separate experts for invariant and equivariant learning can lead to redundant feature learning on experts. To alleviate this issue, it is crucial to model the shared information between the two tasks. A straightforward yet effective approach is to introduce a single expert shared across invariant and equivariant learning tasks, thereby allowing the model to capture information essential to both. To formalize this, we define three experts taking the representation as input: an invariant expert $E ^ { \mathrm { i n v } }$ , an equivariant expert $E ^ { \mathrm { e q } }$ , and a shared expert $E ^ { s }$ . The embeddings are then computed as follows:

$$
\begin{array} { r } { z _ { i } ^ { \mathrm { i n v } } = E ^ { \mathrm { i n v } } \big ( f ( v _ { i } ) \big ) + E ^ { \mathrm { s h } } ( f ( v _ { i } ) \big ) , \quad z _ { i } ^ { \mathrm { e q } } = E ^ { \mathrm { e q } } \big ( f ( v _ { i } ) \big ) + E ^ { \mathrm { s h } } ( f ( v _ { i } ) \big ) . } \end{array}
$$

An overview of this computation is illustrated in the left panel of Figure 2. This additive formulation naturally encourages the shared expert to capture information relevant to both tasks, since its output contributes directly to both invariant and equivariant objectives. However, the shared expert’s output is always weighted equally regardless of tasks and input images, making the model unable to account for the varying importance of shared information across them. While effective in reducing redundancy, this approach is inflexible and cannot adjust how shared and task-specific information are weighted.

MMoE Projection. To extend the single shared projection to a more flexible and adaptive design, we introduce the MMoE projection module, which adaptively selects relevant experts from a shared set based on the task and input. This mechanism is illustrated in the center panel of Figure 2. Specifically, the MMoE module contains the shared set of experts $\{ E _ { k } \} _ { k = 1 } ^ { N }$ and two task-specific routers $R ^ { \mathrm { i n v } }$ and $R ^ { \mathrm { e q } }$ . The routers compute assignment weights as:

$$
\begin{array} { r } { s _ { i , k } ^ { \mathrm { i n v } } = \operatorname { s o f t m a x } _ { k } ( R ^ { \mathrm { i n v } } ( f ( v _ { i } ) ) ) , \quad s _ { i , k } ^ { \mathrm { e q } } = \operatorname { s o f t m a x } _ { k } ( R ^ { \mathrm { e q } } ( f ( v _ { i } ) ) ) , } \end{array}
$$

where s i,k and seqi,k denote the assignment weights of the $k$ -th expert for the $i$ -th view in the batch, used in the invariant and equivariant projections, respectively. Here, the $k$ -th component of the softmax activation applied to a vector $\bar { w } \doteq [ w _ { 1 } , w _ { 2 } , . . . , \bar { w } _ { N } ] \in \mathbf { \textbar { R } } ^ { N }$ is defined as:

$$
\operatorname { s o f t m a x } _ { k } ( w ) = { \frac { \exp ( w _ { k } ) } { \sum _ { j = 1 } ^ { N } \exp ( w _ { j } ) } } .
$$

In our case, $w$ is the router output, and $g _ { k }$ denotes the score assigned to the $k$ -th expert. Unlike hard assignment strategies, our method employs soft routing, where each expert contributes proportionally to its routing score. Accordingly, the invariant and equivariant embeddings are computed as weighted sums:

$$
z _ { i } ^ { \mathrm { i n v } } = \sum _ { k = 1 } ^ { N } s _ { i , k } ^ { \mathrm { i n v } } E _ { k } ( f ( v _ { i } ) ) , \quad z _ { i } ^ { \mathrm { e q } } = \sum _ { k = 1 } ^ { N } s _ { i , k } ^ { \mathrm { e q } } E _ { k } ( f ( v _ { i } ) ) .
$$

The equivariant embedding of the original input $x _ { i }$ , denoted as $z _ { i } ^ { 0 }$ , is obtained in the same manner:

$$
z _ { i } ^ { 0 } = \sum _ { k = 1 } ^ { N } s _ { i , k } ^ { \mathrm { e q } } E _ { k } ( f ( x _ { i } ) ) .
$$

This design enables the model to adaptively route experts depending on the learning objective (i.e., invariant or equivariant) and the input image, resulting in a natural division into shared and taskspecific roles. Notably, the single shared projection introduced earlier can be regarded as a degenerate case of MMoE projection, where all experts are equally weighted rather than adaptively determined.

# 4.2 Equivariant Learning

To explicitly model the shift induced by augmentations in the equivariant embedding space, we compute the predicted equivariant embedding by adding a shift that reflects the effect of the applied augmentation to the original equivariant embedding $z _ { i } ^ { 0 }$ . This shift in the equivariant embedding space is predicted by an equivariant predictor $\phi _ { T }$ that takes as input both $z _ { i } ^ { 0 }$ and a projected augmentation parameter, obtained via a projection function $\psi$ :

$$
\hat { z } _ { i } ^ { \mathrm { e q } } = z _ { i } ^ { 0 } + \phi _ { T } ( z _ { i } ^ { 0 } , \psi ( a _ { i } ) ) .
$$

The residual connection in Eq. (13) ensures that the semantic content of the original equivariant embedding is preserved while effectively modeling the shift in the embedding space caused by transformations.

Following the standard formulation of invariant learning, we define the equivariant loss in a similar manner using the InfoNCE loss [47]. For each predicted embedding $\hat { z } _ { i } ^ { \mathrm { e q } }$ , the corresponding target embedding $z _ { i } ^ { \mathrm { e q } }$ serves as a positive sample, while the remaining equivariant embeddings in the batch serve as negatives. The overall equivariant loss is defined as:

$$
\mathcal { L } ^ { \mathrm { e q } } = - \frac { 1 } { 2 B } \sum _ { i = 1 } ^ { 2 B } \log \frac { \exp \left( { \sin ( z _ { i } ^ { \mathrm { e q } } , \hat { z } _ { i } ^ { \mathrm { e q } } ) / \tau } \right) } { \sum _ { j = 1 , j \neq i } ^ { 2 B } \exp \left( { \sin ( z _ { i } ^ { \mathrm { e q } } , z _ { j } ^ { \mathrm { e q } } ) / \tau } \right) } .
$$

where $\sin ( \cdot , \cdot )$ denotes cosine similarity and $\tau$ is a temperature parameter. We use the invariant– equivariant loss described in Eq. (6) for our method employing SimCLR [3] for invariant loss unless otherwise specified. We set $\tau = 0 . 2$ and $\lambda = 1$ for all experiments.

Table 1: Out-of-Domain Classification. Linear evaluation accuracy $( \% )$ of ResNet-50 pretrained on ImageNet100 for 500 epochs and ResNet-18 pretrained on STL10 for 200 epochs, respectively. Bold entries indicate the best performance among methods, while underlined entries denote the second best. Standard deviations are reported in Table B.2.   
Table 2: In-Domain Classification. Linear evaluation accuracy $( \% )$ of ResNet-50 and ResNet-18 pretrained on ImageNet100 and STL10, respectively.   
Table 3: Object Detection. Evaluation of learned representations on the object detection task using Faster R-CNN with a frozen ResNet50-C4 backbone on $\mathrm { \ V O C { 0 7 + 1 2 } }$ . Reported metrics include AP, AP50, and AP75.   
# A.5 Ablation Study on Baseline Invariant Learning Methods

Although the main results are presented based on SimCLR, as shown in Table A.4, our method generalizes well when combined with other invariant learning objectives, consistently outperforming all methods across various baseline invariant learning methods, including MoCo, SimSiam, and BYOL. Notably, EquiMod performs worse than AugSelf in non-contrastive frameworks such as SimSiam and BYOL, whereas our method maintains strong performance across both contrastive and non-contrastive frameworks.

Table A.4: Ablation Study on Baseline Invariant Learning Methods. Linear evaluation accuracy $( \% )$ of ResNet-18 pretrained on STL10 with various methods across SSL frameworks.   
# A.6 Hyperparameter Optimization

We study how variation of hyperparameters can influence our model. For that purpose, we train ResNet-18 on STL10 with 16 experts and ResNet-50 on ImageNet100 for each factor modification, and present results for both in-domain and out-domain scenarios. We mainly inspect the influence of $\lambda$ , the balancing coefficient of the equivariant loss (see Eq. (6)), and $\tau$ , the temperature parameter used in the equivariant learning objective (see Eq. (14)). All hyperparameters are tuned based on out-of-domain performance to ensure generalization. As shown in Table A.5, both parameters have a notable impact on performance.

Table A.5: Hyperparameter Tuning for $\lambda$ and $\tau$ . $\lambda$ is the loss balancing coefficient, and $\tau$ is the temperature parameter used in the equivariant learning objective. We report performance on in-domain and out-domain settings under varying values of each.   
(a) $\lambda$ : Loss balancing coefficient   
(b) $\tau$ : Equivariant temperature parameter

We observe that $\lambda$ controls the relative strength of the equivariant learning signal. Increasing $\lambda$ improves performance up to a certain point, with the best results observed at $\lambda = 1$ , beyond which performance drops due to the overemphasis on equivariance. This highlights the importance of balancing equivariant and invariant objectives to prevent one from dominating the learning process. For $\tau$ , which modulates the sharpness of the similarity distribution in the equivariant contrastive loss, we find that $\tau = 0 . 2$ achieves optimal results. Smaller values such as 0.05 may cause representational collapse due to overly confident similarity distributions, whereas larger values such as 1 reduce the discriminative power of the model. These trends are consistent across both in-domain and out-domain evaluations, emphasizing the necessity of careful calibration of hyperparameters for generalizable representation learning. Moreover, the similar tendencies for both $\lambda$ and $\tau$ are observed across STL10 and ImageNet100 pretraining settings, and we find that EquiMod exhibits the same optimal hyperparameter configuration, indicating that these settings generalize well across related architectures.

A.7 Qualitative Analysis of Learned Representations   
Figure A.4: $k$ -NN Retrieval on Flowers Test Set. Results of $k$ -NN retrieval using backbone features learned by Equivariant SSL methods.

Figure A.4 presents qualitative results of $k$ -NN retrieval on the Flowers test set using backbone features from equivariant SSL methods. All models are based on ResNet-18 pretrained on STL10. We observe that most methods exhibit strong sensitivity to color information, often retrieving visually similar but semantically incorrect samples. For example, methods such as AugSelf and EquiMod frequently return instances from different classes that share similar color distributions with the query. STL also tends to favor samples with matching low-level visual cues, rather than consistently retrieving semantically correct instances. This indicates that their learned representations may not fully capture semantic object-level features.

In contrast, our method consistently retrieves samples from the same class as the query while still preserving sensitivity to fine-grained visual details such as color and texture. This suggests that our proposed method enables the model to encode features that are consistent with the class more effectively. Quantitatively, this advantage is reflected in a performance improvement of approximately 5 percentage points compared to the method that performs best on the Flowers dataset.

# A.8 Retrieval Visualization of Individual Experts

Figure A.5 provides full $k$ -NN retrieval results using the output embeddings of all individual experts. While Figure 4b in the main paper focuses on three specific experts, namely the shared expert (Expert 1), the invariant expert (Expert 3), and the equivariant expert (Expert 7), this extended visualization enables a more comprehensive examination of the specialization exhibited by all experts.

We observe diverse retrieval patterns across experts. Expert 1 consistently retrieves semantically similar instances, indicating a focus on object-level meaning. Experts 2 through 6 often retrieve samples that differ in color from the query, suggesting that these experts have learned to ignore color and instead emphasize more abstract features. In contrast, Expert 7 and Expert 8 tend to retrieve samples with similar color characteristics, indicating that these experts have learned to capture information related to the augmentations.

This qualitative evidence supports the notion that the MMoE architecture induces meaningful division of roles among experts, with some specializing in robust semantic consistency and others in transformation sensitivity. Such functional diversity contributes to the model’s capacity to generalize across tasks and domains.

Figure A.5: $k$ -NN Retrieval on STL10 Test Set. $k$ -NN retrieval results using the output embeddings of all individual experts.

# A.9 Expert Specialization in ImageNet100 Pretraining

Figure A.6: Routing Weight Distribution Across Experts. Routing weights averaged over test data in ImageNet100, with experts reordered based on their roles.

We investigate expert specialization in ImageNet100 pretraining following the same procedure as in Figure 4. Figure A.6 illustrates that Expert 1 receives relatively balanced routing weights from both invariant and equivariant branches, whereas Experts 2–6 are predominantly used for invariant learning and Experts 7–8 for equivariant learning. This observation indicates that the experts are well specialized for their respective learning objectives. Furthermore, Figure A.7 presents $k$ -NN retrieval results on a subset of the ImageNet100 test set, where we randomly select 10 classes for visualization. Consistent with Figure A.5, each expert retrieves samples aligned with its designated role, confirming that our method effectively promotes expert specialization in the ImageNet100 pretraining setting as well.

Figure A.7: $k$ -NN Retrieval on ImageNet100 Test Set. $k$ -NN retrieval results using the output embeddings of all individual experts.
