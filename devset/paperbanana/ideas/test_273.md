# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of the proposed UPCL framework. It consists of two core components: Unbiased Prototypes-guided Modality Enhancement (UPME) and Cluster Prototype Consistency Regularization (CPCR). We dynamically update the multi-modal prototype memory for each ID during every training iteration. UPME aggregates modality-unbiased prototypes via Equation (9), leveraging their identity-consistent information to strengthen both cross-modal and multi-modal representation learning. CPCR further utilizes category-consistent prototypes clustered from modality prototypes, exploiting their category-consistent semantics to regularize the model and achieve more discriminative category-wise decision boundaries.

## Method section

# 3 Method

In this section, we present the Unbiased Prototype Consistency Learning framework (UPCL) which consists of two main modules. The Unbiased Prototypes-guided Modality Enhancement (UPME) module leverages modality-unbiased prototypes to simultaneously enhance both cross-modal shared features and multi-modal fused features, thereby improving the model’s performance across different retrieval modes. The Cluster Prototype Consistency Regularization (CPCR) module utilizes modalityunbiased prototypes via clustering to derive category-consistent prototypes, which are then utilized to regulate the model’s discriminative semantic learning process for different categories. The overview of UPCL is illustrated in Figure 2 and the details are discussed in the following subsections.

# 3.1 Overall Architecture

Our method utilizes the pretrained CLIP [32] model as the visual encoder which is shared with RGB, NI and TI modalities. Specifically, for the $i$ -th multi-modal instance $V _ { i } = \{ V _ { i } ^ { r g b } , V _ { i } ^ { n i } , V _ { i } ^ { t i } \}$ , the images of three modalities are cropped into equal-sized patches and then mapped to embedding vectors with fixed dimensions. Next, we feed these embedding vectors into the visual encoder to obtain their corresponding class token $f _ { i } ^ { m } \in \mathbb { R } ^ { D }$ and patch tokens $p _ { i } ^ { m } \in \mathbb { R } ^ { N _ { p } \times D }$ , where $m \in \{ r g b , n i , t i \}$ $N _ { p }$ denotes the number of patch tokens and $D$ is the embedding dimension.

Consistent with existing multi-modal methods [72, 49, 50, 46], we employ the label smoothing cross-entropy loss $\mathcal { L } _ { c e }$ [39] and triplet loss $\mathcal { L } _ { t r i }$ [10] to supervise the learning of visual encoder:

$$
\begin{array} { r } { \mathcal { L } _ { g } = \mathcal { L } _ { c e } + \mathcal { L } _ { t r i } . } \end{array}
$$

To further encourage cross-modal feature alignment, we introduce an additional cross-modal alignment loss function:

$$
\mathcal { L } ^ { ( m  n ) } ( i ) = - \log \frac { \exp (  f _ { i } ^ { m } , f _ { i } ^ { n }  / \tau ) } { \sum _ { j = 1 } ^ { B } \exp (  f _ { i } ^ { m } , f _ { j } ^ { n }  / \tau ) } ,
$$

$$
\mathcal { L } ^ { ( n  m ) } ( i ) = - \log \frac { \exp (  f _ { i } ^ { n } , f _ { i } ^ { m }  / \tau ) } { \sum _ { j = 1 } ^ { B } \exp (  f _ { i } ^ { n } , f _ { j } ^ { m }  / \tau ) } ,
$$

where $\langle \cdot , \cdot \rangle$ represents the cosine similarity function. $f _ { i } ^ { m }$ and $f _ { i } ^ { n }$ denote the features of $i$ -th instance with different modalities $m , n \in \{ r g b , n i , \hat { t } i \}$ . $B$ is the batch size, and $\tau$ is the temperature parameter. Then the cross-modal loss function between modalities $m$ and $n$ can be formulated as:

$$
\mathcal { L } _ { m  n } = \frac { 1 } { 2 B } \sum _ { i = 1 } ^ { B } [ \mathcal { L } ^ { ( m  n ) } ( i ) + \mathcal { L } ^ { ( n  m ) } ( i ) ] .
$$

Building upon this, we derive the cross-modal loss function $\mathcal { L } _ { c r o s s }$ :

$$
\mathcal { L } _ { c r o s s } = \mathcal { L } _ { r g b  n i } + \mathcal { L } _ { r g b  t i } + \mathcal { L } _ { n i  t i } .
$$

Finally, we obtain the base objective $\mathcal { L } _ { b }$ of the framework :

$$
\begin{array} { r } { \mathcal { L } _ { b } = \mathcal { L } _ { g } + \mathcal { L } _ { c r o s s } . } \end{array}
$$

# 3.2 Unbiased Prototypes-guided Modality Enhancement

To enable the model to achieve high performance in both cross-modal and multi-modal retrieval, it is essential to design optimization strategies that maintain directional consistency between these two paradigms. Inspired by the successful application of prototypes in other domains, we leverage the identity-consistent information encapsulated in prototypes to guide the feature learning.

Figure 3: Comparison of different prototypes. (a) Global prototypes; (b) Modality-specific prototypes; (C) Modality-unbiased Prototypes (Ours). It is obviously observed that our proposed ModalityUnbiased Prototypes exhibit superior ID-consistent semantic representation in the feature space.

We compare two commonly used prototypes (global prototypes and modality-specific prototypes) in multi-modal learning alongside our newly proposed unbiased prototype in Figure 3.

Global Prototypes. The features of all samples across three modalities under the same ID are fused to obtain the global prototype:

$$
\mathcal { P } _ { c } ^ { g l o b a l } = \frac { 1 } { \| I ( c ) \| } \sum _ { i \in I ( c ) } L _ { f u s e d } ( f _ { i } ^ { r g b } , f _ { i } ^ { n i } , f _ { i } ^ { t i } ) ,
$$

where $I ( c )$ denotes the indices of all instances with identity $c$ . $L _ { f u s e d }$ is an MLP designed to fuse the features from the three modalities, producing a global feature in $\mathbb { R } ^ { D }$ .

Modality-Specific Prototypes. We compute modality-specific prototypes for identity $c$ :

$$
\mathcal { P } _ { c } ^ { m } = \frac { 1 } { \Vert I ( c ) \Vert } \sum _ { i \in I ( c ) } f _ { i } ^ { m } , m \in \{ r g b , n i , t i \} .
$$

Then this yields a set of prototypes $\mathcal { P } _ { c } = \{ \mathcal { P } _ { c } ^ { r g b } , \mathcal { P } _ { c } ^ { n i } , \mathcal { P } _ { c } ^ { t i } \}$ for three modalities .

Modality-Unbiased Prototypes. Global prototypes tend to incorporate semantic features biased toward the dominant modality, thereby deviating from identity-consistent semantics. Conversely, modality-specific prototypes primarily focus on intra-modal identity information, which inherently carries modality-specific bias relative to identity consistency. Therefore, in order to optimize the features towards identity-consistent semantics, we comprehensively derive a modality-unbiased prototype from $\mathcal { P } _ { c } = \{ \bar { \mathcal { P } } _ { c } ^ { r g b } , \mathcal { P } _ { c } ^ { n i } , \mathcal { P } _ { c } ^ { t i } \}$ :

$$
\mathcal { U } _ { c } = ( \mathcal { P } _ { c } ^ { r g b } + \mathcal { P } _ { c } ^ { n i } + \mathcal { P } _ { c } ^ { t i } ) / 3 .
$$

As illustrated in Figure 3, compared with global prototypes and modality-specific prototypes, the modality-unbiased prototypes mitigate both inter-modal and intra-modal distribution discrepancies, thereby thereby capturing more robust identity representations.

Under the guidance of modality-unbiased prototypes, we enhance features of modality $m$ by:

$$
\mathcal { L } _ { U P M E } ^ { m } = - \frac { 1 } { B } \sum _ { i = 1 } ^ { B } \log \frac { \exp \left( \left. f _ { i } ^ { m } , \mathcal { U } _ { c _ { i } } \right. / \tau \right) } { \sum _ { j = 1 } ^ { B } \exp \left( \left. f _ { i } ^ { m } , \mathcal { U } _ { c _ { j } } \right. / \tau \right) } ,
$$

where $c _ { i }$ represents the identity of the $i$ -th sample. Finally, we formulate the Unbiased Prototypesguided Modality Enhancement loss through summation:

$$
\mathcal { L } _ { U P M E } = \mathcal { L } _ { U P M E } ^ { r g b } + \mathcal { L } _ { U P M E } ^ { n i } + \mathcal { L } _ { U P M E } ^ { t i } .
$$

By enhancing semantic consistency across multi-modal features, the discriminative capability for identities in any modality is improved, thereby boosting the cross-modal retrieval performance. Simultaneously, the approach reduces inter-modal divergence and improves fusion efficiency, yielding more robust multi-modal representations.

# 3.3 Cluster Prototype Consistency Regularization

Current ReID methods typically train dedicated models for specific object categories (e.g., persons or vehicles). However, since discriminative semantic features vary significantly across different object categories, models trained on specific category lack generalization capability. To develop a unified model capable of retrieving diverse object categories, we need to enable the model to accurately capture category-consistent semantic information. As detailed in Section 3.2, the modality-unbiased prototypes inherently encapsulate identity-consistent semantic information that is strongly correlated with sample categories. This intrinsic correlation motivates us to explore a novel approach for extracting category-consistent semantics directly from these prototypes.

Assuming that there are $N _ { p }$ and $N _ { v }$ identities belonging to persons and vehicles, respectively, we utilize ${ { \mathcal U } ^ { p } } = \left\{ { { \mathcal U } _ { c } } \right\} _ { c = 1 } ^ { { N _ { p } } }$ and $\dot { \mathcal { U } } ^ { v } = \left\{ \mathcal { U } _ { c } \right\} _ { c = N _ { p } + 1 } ^ { N _ { p } + N _ { v } }$ to denote the sets of modality-unbiased prototypes. To obtain category-consistent information, we aim to fully integrate prototypes from all identities within a specific category. While the identities of any two prototypes in $\mathcal { U } ^ { p }$ or $\boldsymbol { \mathcal { U } } ^ { h }$ are distinct, they may share highly similar semantic characteristics (e.g. males wearing short sleeves). Such semantic similarity naturally forms clusters among these identities, where the dominant clusters contribute more representative information within $\mathcal { U } ^ { p }$ or $\mathcal { U } ^ { v }$ .

To better capture discriminative semantic features of specific categories, we propose to utilize cluster-level statistics instead of identity-level information. The acquisition of reliable cluster-level statistics fundamentally depends on achieving proper clustering of $\mathcal { U } ^ { p }$ and $\mathcal { U } ^ { v }$ . Unlike conventional clustering algorithms K-means [1] and HAC [51], FINCH [33] operates in a completely parameterfree manner, automatically determining the optimal number of clusters based on the inherent similarity relationships among all prototypes. Therefore, we employ FINCH to cluster $\mathcal { P } ^ { u , p }$ and $\mathcal { P } ^ { u , v }$ , obtaining the sets of multiple clustered prototypes ${ \mathcal { C } } ^ { p }$ and $\mathcal { C } ^ { v }$ :

$$
\mathcal { U } ^ { p } = \left\{ \mathcal { U } _ { c } \right\} _ { c = 1 } ^ { N _ { p } } \xrightarrow { C l u s t e r } \mathcal { C } ^ { p } = \{ \mathcal { C } _ { l } ^ { p } \} _ { l = 1 } ^ { L _ { p } } ,
$$

$$
\begin{array} { r } { \mathcal { U } ^ { v } = \{ \mathcal { U } _ { c } \} _ { c = N _ { p } + 1 } ^ { N _ { v } } \xrightarrow { C l u s t e r } \mathcal { C } ^ { v } = \{ \mathcal { C } _ { l } ^ { v } \} _ { l = 1 } ^ { L _ { v } } , } \end{array}
$$

where $L _ { p }$ and $L _ { v }$ denote the number of elements in ${ \mathcal { C } } ^ { p }$ and $\mathcal { C } ^ { v }$ . The $l$ -th cluster prototypes for person and vehicle are denoted as $\mathcal { C } _ { l } ^ { u }$ and $\mathcal { C } _ { l } ^ { u }$ , which are calculated by averaging all modality-unbiased prototypes in $l$ -th cluster. Then we obtain the category-consistent prototype through:

$$
\begin{array} { l } { { \mathcal { C } a t e ^ { p } = \displaystyle \frac { 1 } { L _ { p } } \sum _ { l = 1 } ^ { L _ { p } } { \mathcal { C } _ { l } ^ { p } } , } } \\ { { { } } } \\ { { { \mathcal { C } a t e ^ { v } = \displaystyle \frac { 1 } { L _ { v } } \sum _ { l = 1 } ^ { L _ { v } } { \mathcal { C } _ { l } ^ { v } } . } } } \end{array}
$$

Then, we introduce the CPCR loss function with $\mathcal { C } a t e ^ { p }$ and $\mathcal { C } a t e ^ { v }$ for specific category:

$$
\begin{array} { r l r } & { } & { \mathcal { L } _ { C P C R } ^ { p } = \displaystyle \frac { 1 } { \| I ^ { p } \| } \sum _ { m } \sum _ { i \in I ^ { p } } ^ { B ^ { p } } \log \frac { \exp { \left( \left. f _ { i } ^ { m } , \mathcal { C } a t e ^ { p } \right. / \tau \right) } } { \exp { \left( \left. f _ { i } ^ { m } , \mathcal { C } a t e ^ { p } \right. / \tau \right) } + \exp { \left( \left. f _ { i } ^ { m } , \mathcal { C } a t e ^ { v } \right. / \tau \right) } } , } \\ & { } & { \mathcal { L } _ { C P C R } ^ { v } = \frac { 1 } { \| I ^ { v } \| } \sum _ { m } \sum _ { i \in I ^ { v } } ^ { B ^ { v } } \log \frac { \exp { \left( \left. f _ { i } ^ { m } , \mathcal { C } a t e ^ { v } \right. / \tau \right) } } { \exp { \left( \left. f _ { i } ^ { m } , \mathcal { C } a t e ^ { p } \right. / \tau \right) } + \exp { \left( \left. f _ { i } ^ { m } , \mathcal { C } a t e ^ { v } \right. / \tau \right) } } , } \end{array}
$$

where $I ^ { p }$ and $I ^ { v }$ denote the index sets of all person-class and vehicle-class instances within a batch, respectively. It is natural to derive the total CPCR loss:

$$
\mathcal { L } _ { C P C R } = \mathcal { L } _ { C P C R } ^ { p } + \mathcal { L } _ { C P C R } ^ { v } .
$$

Under the regularization of category-consistent prototypes, the model effectively learns discriminative semantic features that represent object categories, thereby achieving robust performance across diverse retrieval tasks involving different object categories.

Finally, we integrate all components to formulate a comprehensive optimization objective:

$$
\mathcal { L } _ { t o t a l } = \mathcal { L } _ { b } + \alpha \mathcal { L } _ { U P M E } + \beta \mathcal { L } _ { C P C R } ,
$$

where $\alpha$ and $\beta$ are the the hyper-parameters to balance the contributions of each loss function.

# 4.2 Comparison with State-of-the-art Methods

We present a comprehensive comparison of UPCL with state-of-the-art methods as outlined in Table 1. To thoroughly evaluate the model’s holistic performance on six cross-modal and one multimodal testing scenarios, we employ the harmonic mean of task-specific metrics as the aggregated performance measure, given that the harmonic mean places greater emphasis on smaller values compared to the arithmetic mean.

As demonstrated in Table 1, on the person-category dataset (RGBNT201) , UPCL significantly outperforms all competing methods across all six cross-modal scenarios, which strongly validates its cross-modal matching capability. For multi-modal retrieval results, compared with PromptMA which contains module specifically designed for multi-modal fusion matching, our approach trails by merely 0.8 percentage points in mAP. Regarding the arithmetic mean of all seven metrics, UPCL achieves substantial superiority over other methods, surpassing the second-best approach by 5.43 and 9.02 percentage points on these two metrics, respectively. For the vehicle-category dataset (RGBNT100) , our UPCL demonstrates consistent superiority across every scenario. Across both category-specific datasets (person and vehicle) under all seven evaluation protocols, our method achieves remarkable performance, which conclusively demonstrates its effectiveness for the $\mathbf { M } ^ { 3 } \mathbf { T }$ ReID task.

# 4.3 Ablation Studies

To thoroughly validate the effectiveness of our proposed UPME and CPCR modules, we conducted extensive ablation experiments on both RGBNT201 and RGBNT100 datasets. The experimental protocol involves incrementally integrating our proposed modules into the baseline model without introducing any extra modifications, enabling direct performance comparison through controlled ablation studies. As illustrated in Table 2, all reported metrics are presented as the harmonic mean of performance across seven evaluation scenarios.

Effect of UPME. By leveraging the identity-consistent information captured in modality-unbiased prototypes, the UPME module enhances feature representations across different modalities, thereby boosting cross-modal and multi-modal representation capabilities. The experimental results demonstrate that our UPME module achieves mAP improvements of $3 . 2 0 \%$ and $2 . 1 9 \%$ on RGBNT201 and RGBNT100 respectively, compared to the baseline. When aggregated across both datasets, the module delivers average gains of $2 . 4 1 \%$ mAP and $3 . 3 7 \%$ rank-1 accuracy.

Effect of CPCR. The CPCR module clusters modality-unbiased prototypes from UPME to derive category-consistent prototypes, then exploits their category-discriminative semantics to guide model optimization. After incorporating CPCR, the model achieves a $4 . 1 0 \%$ mAP and $5 . { \bar { 9 } } 9 \%$ rank-1 improvement on RGBNT201, while attaining $0 . 7 3 \%$ mAP and $2 . 9 1 \%$ rank-1 gains on RGBNT100.

Table 2: Ablation study of each component on RGBNT201 and RGBNT100.   
Figure 4: The t-SNE visualization of several randomly selected identities. Color indicate identities.

Visualization. To intuitively demonstrate the effectiveness of UPME and CPCR, we visualize the t-SNE[44] feature distribution of several identities in Figure 4. Specifically, the three subplots on the left visualize the embedding space of multi-modal fused features. Under the effects of UPME and CPCR, the fused features of the same ID progressively converge, while the discriminability between different identities becomes increasingly pronounced. The cross-modal features of identical IDs in the right figure exhibit consistent variation trends. Therefore, the t-SNE visualization clearly indicates that integrating UPME and CPCR enhances the intra-identity consistency and inter-identity discriminability of both fused and cross-modal features.

Effects of Diverse Categories . As discussed earlier, different categories of retrieval targets contain distinct discriminative semantics, making it challenging for a model to maintain high performance across retrieval tasks involving diverse categories. To validate this claim, Table 3 presents a comparison between category-specific model and a unified model. The category-specific model is trained on a single-category dataset, either RGBNT201 or RGBNT100, while the unified model is trained on a multi-category dataset formed by combining RGBNT201 and RGBNT100. It can be

Table 3: Comparison between specifc and unified model. Each model is trained on a combined dataset consisting of RGBNT201 and RGBNT100, and evaluated separately. $\mathrm { m A P ( \% ) }$ is reported.   
clearly observed that, for the same method, the unified model exhibits a significant performance drop compared to its corresponding category-specific model. This suggests that mixing multiple categories in training introduces substantial interference, hindering the model’s ability to simultaneously learn discriminative semantics for all categories. These findings strongly support our hypothesis that multi-category training can negatively impact model optimization.
