# 3 Proposed Method

## Figure caption (what the figure must convey)

Figure 2: Illustrating the pipeline of CSPCL plugged into one Deformable DETR [16] variant DINO [9]. (a) The overall architecture of DINO. (b) The process of updating content queries in each layer of the decoder. (c) The CSPCL mechanism uses contrastive loss to leverage classifier weights as class prototypes, thereby supplementing and refining the semantic information responsible for classification in the content queries of the decoder at layer $l$ .

## Method section

# 3 Proposed Method

# 3.1 Explore the significance of feature alignment between objects and content queries

In this part, we examine the role of content queries in the decoder of Deformable DETR-based models and elucidate the importance of aligning object features with content queries. As shown in Figure 2(a), using DINO as a representative model of the Deformable DETR series, given an input image, the backbone of the model first extracts multi-scale features, which are then integrated through multiple layers of encoder layers to obtain global information, commonly referred to as the encoder memory $\mathbf { M } \in \mathbb { R } ^ { N \times C }$ [7], which is passed to the decoder. In the decoder, as depicted in Figure 2(b), the decoder first uses the $\mathbf { M }$ to predict a set of candidate results, including classification results $\mathbf { C } \in \mathrm { \partial \mathbb { R } } ^ { N \times K }$ and localization results $\mathbf { R } \in \mathbb { R } ^ { N \times 4 }$ , where $K$ is the number of categories in the dataset. Then, through the query selection mechanism, the top $N _ { p r e d }$ most reliable predictions $\mathbf { R } ^ { 0 } \in \mathbb { R } ^ { N _ { p r e d } \times 4 }$ are filtered based on their classification confidence.

Overall, the decoder refines and updates the randomly initialized content queries $\mathbf { Q } _ { c } ^ { 0 }$ through $L$ layers of decoder layers, using the encoder memory $\mathbf { M }$ and spatial prior information $\mathbf { R } ^ { 0 }$ . This iterative process yields more accurate classification and localization results. The decoder layer at the $l$ -th layer $\mathcal { D } ^ { l }$ , along with the corresponding prediction head, can be expressed by the following formulas:

$$
\{ \mathbf { Q } _ { c } ^ { l + 1 } , \mathbf { R } ^ { l + 1 } , \mathbf { C } ^ { l + 1 } \} = \mathcal { D } ^ { l } ( \mathbf { Q } _ { c } ^ { l } , \mathbf { R } ^ { l } , \mathbf { M } ; \theta ^ { l } ) , \quad \mathbf { R } ^ { l + 1 } = \sigma ( \sigma ^ { - 1 } ( \mathbf { R } ^ { l } ) + \Delta \mathbf { R } ^ { l + 1 } ) ,
$$

$$
\{ \Delta \mathbf { R } ^ { l + 1 } , \mathbf { C } ^ { l + 1 } \} = \mathcal { H } _ { R , C } ^ { l } ( \mathbf { Q } _ { c } ^ { l + 1 } ; \boldsymbol { \theta } _ { \mathcal { H } } ^ { l } ) ,
$$

where $l \in \{ x \mid x \in \mathbb { Z } , 0 \leq x < L \}$ is the decoder block index, and $L$ , topically set to 6, denotes the total number of decoder blocks. The $\theta$ , $\sigma ( \cdot )$ , $\sigma ^ { - 1 } ( \cdot )$ , and $\mathcal { H } _ { R , C }$ denote learnable parameters, sigmoid, inverse sigmoid [16], and prediction heads of regression and classification [7], respectively. Eq. (2) shows that content queries almost directly determine the prediction results at each layer of the decoder. To analyze the update process of content queries more deeply, we further decompose the decoder in Eq. (1) into self-attention mechanisms and deformable attention mechanisms for separate explanations.

The self-attention $\mathcal { D } _ { s } ^ { l }$ first performs element-wise addition to fuse the spatial information $\mathbf { Q } _ { p } ^ { l }$ , which is obtained by positional embedding of reference boxes $\mathbf { R } ^ { l }$ [9], with the content query $\mathbf { Q } _ { c } ^ { l }$ , resulting in the query of self-attention $\mathbf { Q } _ { s } ^ { l }$ and the key of self-attention ${ \bf K } _ { s } ^ { l }$ . This establishes a global mapping, and by extracting and aggregating features in $\mathbf { V } _ { s } ^ { l }$ that have strong correlations with the spatial information, the output $\mathbf { Q } _ { s , c } ^ { l }$ is obtained. The $l$ -th self-attention layer can be denoted as follows:

$$
\begin{array} { r } { \mathbf { Q } _ { s , c } ^ { l } = \mathcal { D } _ { s } ^ { l } ( \mathbf { Q } _ { s } ^ { l } , \mathbf { K } _ { s } ^ { l } , \mathbf { V } _ { s } ^ { l } ; \boldsymbol { \theta } _ { s } ^ { l } ) , \quad \mathbf { Q } _ { s } ^ { l } = \mathbf { K } _ { s } ^ { l } = \mathbf { Q } _ { c } ^ { l } + \mathbf { Q } _ { p } ^ { l } , \quad \mathbf { V } _ { s } ^ { l } = \mathbf { Q } _ { c } ^ { l } , } \end{array}
$$

where $\mathbf { K }$ and $\mathbf { V }$ are the key and value [43], respectively.

Deformable attention $\mathcal { D } _ { d } ^ { l }$ uses reference boxes $\mathbf { R } ^ { l }$ to assist the deformable queries $\mathbf { Q } _ { d } ^ { l }$ , elementwise addition result of self-attention output $\mathbf { Q } _ { s , c } ^ { l }$ and spatial embeddings $\mathbf { Q } _ { p } ^ { l }$ , and extract feature information from the encoder memory $\mathbf { M }$ to update the content queries $\mathbf { Q } _ { c } ^ { l + 1 }$ . The $l$ -th deformable attention layer can be denoted as follows:

$$
\mathbf { Q } _ { c } ^ { l + 1 } = \mathbf { Q } _ { d , c } ^ { l + 1 } = \mathcal { D } _ { d } ^ { l } ( \mathbf { Q } _ { d } ^ { l } , \mathbf { R } ^ { l } , \mathbf { M } ; \boldsymbol { \theta } _ { d } ^ { l } ) , \quad \mathbf { Q } _ { d } ^ { l } = \mathbf { Q } _ { s , c } ^ { l } + \mathbf { Q } _ { p } ^ { l } .
$$

From the above process, it can be seen that content queries $\mathbf { Q } _ { c } ^ { l }$ are continuously integrated with positional information from $\mathbf { Q } _ { p } ^ { l }$ through self-attention and deformable attention mechanisms. As the number of iterations in the decoder layer increases, the inherent category semantics in the original content query are gradually updated and replaced by the $\mathbf { Q } _ { p } ^ { l }$ that contains location information such as contours, edges, and shapes. This results in the loss of the content query’s role in providing classification-related semantic information, such as color and texture. Therefore, if we can supplement and correct the category semantics in the content queries, we can enhance the model’s sensitivity to the corresponding foreground object features.

# 3.2 Category semantic prior contrastive learning (CSPCL)

We propose the CSPCL mechanism, as illustrated in Figure $2 ( \mathrm { c } )$ , which supplements and corrects the category semantic information of content queries by aligning them with the class prototypes perceived by the classifier weights. In the preprocessing stage, we group the content queries $\mathbf { Q } _ { c } ^ { l } \dot { } \in \bar { \mathbb { R } ^ { N _ { p r e d } \times M } }$ from the $l$ -th layer based on the number of categories $K$ , resulting in $K$ groups of category-specific content queries $\mathbf { Q } _ { c , k } ^ { l } \in \mathbb { R } ^ { n \times M }$ , where $k \in \{ x \mid x \in \mathbb { Z } , 0 < x \leq K \}$ , and $n$ is the quotient of the number of content queries $N _ { p r e d }$ divided by the number of categories $K$ . Next, the classifier weights $\mathbf { W } \in \mathbb { R } ^ { K \times M }$ are dimensionally expanded and adjusted to align with the dimensions of $\mathbf { Q } _ { c } ^ { l }$ , resulting in prototypes $\mathbf { P } \in \mathbb { R } ^ { N _ { p r e d } \times M }$ . In this way, the prototype, $\mathbf { P } _ { k } \in \mathbb { R } ^ { n \times M }$ , which is responsible for category $k$ , shares the same dimensions as $\mathbf { Q } _ { c , k } ^ { l }$ . The prototypes $\mathbf { P } _ { k }$ and the content queries $\mathbf { Q } _ { c , k } ^ { l }$ consist of $n$ sample pairs for each category $k$ . For this multi-class multi-sample alignment task, we specifically designed the CSP loss consisting of the Intra-Class Truncated Attraction (ITA) loss and the Inter-Class Adaptive Repulsion (IAR) loss. The IAR loss employs category prototypes to repel inter-class content queries, while the ITA loss attracts content queries towards the corresponding intra-class prototypes, thereby enhancing inter-class discriminability—especially among similar categories—while preserving essential intra-class diversity. The formula for CSP loss is as follows:

$$
\begin{array} { r } { \mathcal { L } _ { C S P } ( \mathbf { P } , \mathbf { Q } , K ) = \alpha \mathcal { L } _ { I T A } ( \mathbf { P } , \mathbf { Q } , K ) + \beta \mathcal { L } _ { I A R } ( \mathbf { P } , \mathbf { Q } , K ) , } \end{array}
$$

wherein $\alpha$ and $\beta$ are hyperparameters used to balance two losses.

ITA loss. To attract category-specific content queries to the feature manifold of intra-class prohibited items, a simple and effective method is to compute the cross-entropy loss using the cosine similarity between category prototypes and intra-class content queries. However, even prohibited items of the same category still exhibit feature variations under different backgrounds and poses, meaning that intra-class content queries need to maintain a certain degree of variability to align with these differences, thereby improving the detection accuracy. Therefore, we specifically designed a gradient truncation mechanism to ensure that content queries retain enough variance. The overall formula for the ITA loss is as follows:

$$
\therefore \chi _ { T X } ( \mathbf { P } , \mathbf { Q } , K ) = { \frac { - 1 } { K n ( n - 1 ) } } \sum _ { k = 1 } ^ { K } \sum _ { i = 1 } ^ { n } \sum _ { j = 1 } ^ { n } \log ( { \mathcal { T } } { \big ( } { \mathrm { s i m } } ( \mathbf { p } _ { i } ^ { k } , \mathbf { q } _ { j } ^ { k } ) , \gamma { \big ) } { \Big ) } , { \mathcal { T } } ( x , \gamma ) = { \{ \begin{array} { l l } { 1 - \gamma , } & { 1 - \gamma < x \leq 1 } \\ { x , } & { 0 < x < 1 - \gamma } \\ { 0 , } & { - 1 \leq x < 0 } \end{array}  }
$$

where $\sin ( \mathbf { p } _ { i } ^ { k } , \mathbf { q } _ { j } ^ { k } )$ is the cosine similarity between the $i$ -th prototype of the $k$ -th class and $j$ -th content query of the $k$ -th class. $\mathcal { T } ( x , \gamma )$ is the gradient truncation function. As shown in Figure 3, when the input value $x$ , i.e. $\sin ( \mathbf { p } _ { i } ^ { k } , \mathbf { q } _ { j } ^ { k } )$ , exceeds the threshold $1 - \gamma$ , the returned ITA loss value is constant $1 - \gamma$ , and its derivative becomes 0. At this point, the prototype stops attracting the intra-class content queries, allowing the content queries to retain the necessary variability and margin among queries. Therefore, by adjusting the value of $\gamma$ , we can control the variance (diversity) of similarities of intra-class content queries.

Figure 3: (a) and (b) are the curves of the ITA loss and its derivative, respectively. (c) and (d) are the 3D surface plots of our IAR loss with different $\tau$ . The samples A and B have the same $\mathrm { s i m } ( \mathbf { p } _ { i } ^ { k _ { 1 } } , \mathbf { q } _ { j } ^ { k _ { 2 } } )$ but $\sin ( \mathbf { p } _ { i } ^ { k _ { 1 } } , \mathbf { p } _ { j _ { . } } ^ { k _ { 2 } } )$ of A is smaller that of B. When $\tau = 0 . 1$ , the IAR loss values of A and B are almost the same, but when $\tau = 1$ , The loss value of A is much smaller than that of B.

IAR loss. Although the ITA attracts content queries toward the intra-class prototypes, some stubborn samples still drift away from the sample center, and may even appear in the feature manifold of other categories. A simple solution is to use the prototype to repel inter-class content queries indiscriminately. However, the differences between the prototypes of different categories vary naturally. As shown in Figure 1, the feature manifolds of knife and saw have less margin than those of knife and firework, which means the former is naturally more coupled than the latter, requiring stronger repulsion by the prototype to create enough margin for clarifying the semantic information of content queries for better detection performance [44; 45; 10; 11]. Therefore, we propose the IAR loss as follows:

$$
\mathcal { C } _ { I A R } ( \mathbf { P } , \mathbf { Q } , K ) = \frac { - 1 } { K ( K - 1 ) n ^ { 2 } } \sum _ { k _ { 1 } = 1 } ^ { K } \sum _ { k _ { 2 } = 1 } ^ { K } \sum _ { i = 1 } ^ { n } \sum _ { j = 1 } ^ { n } \mathbb { 1 } \left[ k _ { 1 } \neq k _ { 2 } \right] \mathcal { R } ( k _ { 1 } , k _ { 2 } ) \mathrm { l o g } ( 1 - \sin ( \mathbf { p } _ { i } ^ { k _ { 1 } } , \mathbf { q } _ { j } ^ { k _ { 2 } } ) ) ,
$$

$$
\begin{array} { r } { \mathcal { R } ( k _ { 1 } , k _ { 2 } ) = e ^ { 1 - \tau \cdot \big ( 1 - \sin ( \mathbf { p } _ { i } ^ { k _ { 1 } } , \mathbf { p } _ { j } ^ { k _ { 2 } } ) \big ) } , } \end{array}
$$

where $\mathbb { 1 } [ k _ { 1 } \neq k _ { 2 } ] \in \{ 0 , 1 \}$ is an indicator function. It equals 1 if $\boldsymbol { k } _ { 1 } ~ \neq ~ \boldsymbol { k } _ { 2 }$ , and 0 in the other case. Additionally, $\mathcal { R } ( k _ { 1 } , k _ { 2 } )$ is the repulsion factor, used to adjust the strength of the repulsive effect exerted by the category prototype on content queries from different categories. The higher the similarity between the prototype of the $k _ { 1 }$ -th category $\mathbf { p } _ { i } ^ { k _ { 1 } }$ and the prototype of the $k _ { 2 }$ -th category $\mathbf { p } _ { j } ^ { k _ { 2 } }$ , the stronger the repulsion exerted by the prototype $\mathbf { p } _ { i } ^ { k _ { 1 } }$ on the content query $\mathbf { q } _ { j } ^ { k _ { 2 } }$ . $\tau$ is the temperature coefficient, which controls the sensitivity of the IAR loss to inter-class prototype similarity. As shown in Figure 3, the larger the $\tau$ , the more sensitive the IAR loss becomes to differences between prototypes. This means that the prototype only repels content queries belonging to similar categories while minimizing the influence on content queries from unrelated categories, which helps align the features between prototypes and queries. When $\tau = 0$ , $\mathcal { R } ( k _ { 1 } , k _ { 2 } )$ becomes a constant, and the prototypes indiscriminately repel content queries from all categories. Therefore, inter-class content queries can learn discriminative identifying features for similar categories, through our IAR loss with a satisfied $\tau$ .

# 3.3 Plug CSPCL into target decoder layers

The CSPCL mechanism can be inserted into the decoder of Deformable DETR-like models in a plug-and-play manner without increasing model complexity, as described in Algorithm 1. Given the number of classes $K$ in the dataset, the content queries $\mathbf { Q } _ { c }$ , localization results set $R$ and classification results set $C$ of all decoder layers set $L$ , the class prototypes $\mathbf { P }$ , and the set of target layers $\hat { L }$ where our CSPCL mechanism will be inserted. For each decoder layer $l$ , the model’s classification and localization detection results are matched with the ground truth through the Hungarian matching mechanism [7] to establish a one-to-one correspondence. Then, we compute the built-in loss $\mathcal { L } _ { B A S E }$ of the model for the current layer $l$ based on the matched prediction result and ground truth pairs.

Additionally, we determine whether the current layer belongs to the target layers set $\hat { L }$ . If it does, we use the content queries from the current layer $\dot { \mathbf { Q } } _ { c } ^ { l }$ , prototypes $\mathbf { P }$ , and the number of categories $K$ to compute the CSP loss according to Eq. (5). This loss is then added to the model’s inherent loss to update the current layer’s loss value $\mathcal { L } ^ { l }$ . Finally, we use the sum of the losses from each layer, denoted as $\mathcal { L }$ , to update both the model parameters and the content queries of all layers.

# 3.4 Effect of the CSPCL mechanism

To analyze the effectiveness of the CSPCL mechanism for content queries, we visualize their tSNE [46] dimensionality reduction distribution results with classifier weights. As shown in Figure 4(a) and Figure 4(c), content queries of all categories of the original DINO are scattered and evenly distributed in the feature space, while also exhibiting significant differences from the category prototypes perceived by the classifier. This suggests that during the model training process, the content queries in the decoder fail to capture the semantic information responsible for classification, which is consistent with the conclusion drawn in Section 3.1. In contrast, Figure 4(b) and Figure 4(d) demonstrate that, under the CSPCL mechanism, intra-class content queries cluster together while maintaining necessary distances, whereas inter-class content queries repel each other. Additionally, the con

# Algorithm 1 Plug CSPCL into the Decoder.

# Require:

Constant $K$ ; Set L, Lˆ , Qc, P, R, C, G;

# Ensure:

Initialize the total loss $\mathcal { L }$ to 0;   
for $\forall$ decoder layer index $l \in L$ do $\{ \mathbf { R } _ { i } ^ { l } , \mathbf { C } _ { i } ^ { l } ; \mathbf { G } _ { i } \} \stackrel { - } {  } \mathcal { H } ^ { l } ( \mathbf { R } ^ { l } , \mathbf { C } ^ { l } ; \mathbf { G } )$ ; $\mathcal { L } ^ { l }  \mathcal { L } _ { B A S E } ( \{ \mathbf { R } _ { i } ^ { l } , \mathbf { C } _ { i } ^ { l } ; \mathbf { G } _ { i } \} )$ ; if $l \in \hat { L }$ then $\mathcal { L } ^ { l } \gets \mathcal { L } ^ { l } + \mathcal { L } _ { C S P } ( \mathbf { P } , \mathbf { Q } _ { c } ^ { l } , K ) ;$ end if $\mathcal { L }  \mathcal { L } + \mathcal { L } ^ { l }$ ;   
end for   
update model parameters and $\mathbf { Q } _ { c }$ to minimize   
$\mathcal { L }$ ;   
return $\mathbf { Q } _ { c }$ ;

tent queries of the same category show a clear correlation with the category prototypes perceived by the model, i.e., the classifier weights. This indicates that our method successfully aligns the content queries with the inherent feature distribution of contraband, thereby addressing the deficiency in Deformable DETR-like models.

Figure 4: The t-SNE visualization results of the content queries (dots) and classifier weights (stars) from the first decoder layer. (a) and (b) show the visualization of content queries for DINO and DINO with the CSPCL mechanism, respectively. (c) and (d) show the visualization results of the classifier weights and content queries simultaneously reduced for the two models, DINO and DINO with the CSPCL mechanism, respectively.

To analyze the effectiveness of the CSPCL mechanism for detection results, we visualize the IoU scores and classification scores of prediction results of DINO on the PIXray dataset, as shown in Figure 5a. We draw the scatter plot of prediction results whose classification scores and IoU scores are higher than 0.3, along with the Kernel Density Estimation (KDE) curves. Blue and orange represent the results of DINO and DINO with the CSPCL mechanism, respectively. The orange points are more concentrated and distributed further to the right compared to the blue points, indicating that under the CSPCL mechanism, the content queries capture more classification semantic prior information without losing localization features, improving the accuracy of classification results. This demonstrates that our CSPCL mechanism can help the model more effectively perceive and extract foreground information of specific classes from the overlapping features in $\mathbf { X }$ -ray images.

Figure 5: (a) The scatter plot and Kernel Density Estimation (KDE) joint distribution plot of prediction results of the final decoder layer. Blue and Orange represent the results of DINO and DINO with the CSPCL mechanism, respectively. (b) Visualization of deformable attention sampling points, reference points, and prediction results for corresponding group content queries in the last decoder layer. (i)–(iii) represent different groups. Each sampling point is shown as a filled circle, with color indicating its attention weight, and the reference point is marked by a green cross.
