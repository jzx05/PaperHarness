# 2 Method

## Figure caption (what the figure must convey)

Figure 2: Architecture of the proposed framework. This figure is structured into two rows. The first row presents the input images and the spatiotemporal consensus pipeline. The second row, arranged from left to right, encompasses the backbone network, detection module, re-id module, task cooperation module, and scene prior contrastive learning module.

## Method section

# 2 Method

# 2.1 Framework Overview

Our UDA person search model is an end-to-end architecture based on SeqNet [12]. Differently, we replaced the backbone network and person feature embedder with ConvNeXt-B [16] and our designed attention embedder, respectively. Following the approach of DAPS [11], we introduce gradient reversal layers (GRLs) and domain discriminators (DDs) for three level features. We adhere to the principle of “sample quality first” and use our STC pipeline to obtain reliable pseudo-labels. The SPCL and task cooperation (TC) modules are employed to steer our model to learn discriminative features.

Prior to the training of each epoch, the STC pipeline preprocesses the unlabeled target domain. As in the first row of Fig. 2, the temporal consensus updates the memory bank with model-inferred BBox scores, BBoxes, and embeddings. The spatial consensus then screens out pseudo-BBoxes from the memory bank. Subsequently, their embeddings are calculated by Re-Ranking [30] to form a cross-distance matrix. This matrix undergoes bipartite matching via the IBEM method, and the result is used for matrix sparsity regularization. The regularized matrix generates spatial consensus clusters, which combine with those from the previous epoch to form spatiotemporal ones. The center of each cluster serves as a proxy sent to the SPCL.

During the training phase, the model is fed source and target domain mini-batches in an alternating sequence, with parameters being updated every two mini-batches. As shown in the second row of Fig. 2, the first four ConvNeXt-B [16] stages are responsible for extracting scene features. The feature map is then fed into the Faster-RCNN-based [20] detection module for BBox generation, where RoI-Align pools the instance feature map for each BBox and the Attention Embedder encodes it into an embedding. Finally, the embedding is sent to the TC and SPCL modules for loss calculation.

# 2.2 Spatiotemporal Consensus for Detection

Temporal Consensus for Detection. For the estimated BBoxes $\mathcal { H }$ inferred by the model and the anchor BBoxes $\mathcal { G }$ stored in the memory bank, we use the intersection-over-union (IoU) scores as the basis for the matching between them. The unmatched BBoxes and their accompanying BBox scores and instance embeddings in the memory bank will be removed, and the remaining contents will be updated with momentum $\eta$ . The matching and updating operations are expressed as follows:

Figure 3: An example of IBEM. On the left and right are the cost matrix and the optimal solution of a minimum bipartite matching task, respectively. The first BEM extracts the primary pair, and the secondary BEM resolves the residuals.

$$
\widetilde { \mathcal { G } } = \left\{ \eta g + ( 1 - \eta ) h \left| \frac { \mathcal { g } \in \mathcal { G } , h \in \mathcal { H } , \rho ( g , h ) > \theta , } { \underset { a \in \mathcal { G } } { \operatorname { a r g m a x } } \rho \left( h , a \right) = g , \underset { b \in \mathcal { H } } { \operatorname { a r g m a x } } \rho \left( g , b \right) = h } \right. \right\} ,
$$

where $\widetilde { \mathcal G }$ is a set of updated anchor BBoxes, $\rho$ is a box IoU function and $\theta$ is a threshold for the IoU score. In this equation, the anchor BBox $g$ and the estimated BBox $h$ are mutually IoU-optimal, and the score also meets the threshold. Matching the anchor with the maximum IoU for each estimate is to avoid updating multiple anchors for one estimate. Based on the assumption that the pseudo-labels are true, we consider each anchor to be true. Therefore, selecting the estimate with the maximum IoU is equivalent to maximizing the likelihood probability of generating that anchor.

In addition, the estimated BBoxes in $\mathcal { H }$ that are independent of all anchor BBoxes are used to generate new anchors. Whose definition is as follows:

$$
\widehat { \mathcal { H } } = \left\{ h \in \mathcal { H } \bigg | \operatorname* { m a x } _ { g \in \mathcal { G } } \rho \left( g , h \right) \leq \theta \right\} .
$$

The boxes in $\widehat { \mathcal { H } }$ with a high IoU score between them will be merged to ensure the independence among the new anchors. First, a variant of non-maximum suppression (NMS) operation with threshold $\theta$ is applied to divide $\widehat { \mathcal { H } }$ into multiple subsets, as follows:

$$
\widehat { \mathcal { H } } \xrightarrow { \mathrm { S p l i t } \mathrm { b y } \mathrm { N M S } _ { \theta } } \left\{ \widehat { \mathcal { H } } _ { 1 } , \widehat { \mathcal { H } } _ { 2 } , \cdot \cdot \cdot \right\} .
$$

Specifically, a box retained by the NMS and the boxes it suppresses are grouped together. Finally, the mean values of each subset from the new anchors $\widehat { \mathcal G }$ . Notably, the score and embedding corresponding to each BBox will undergo the same operations during this process. Each update of the memory bank is a deep integration of historical and current knowledge. Therefore, the result $\mathcal { G }  \widetilde { \mathcal { G } } \cup \widehat { \mathcal { G } }$ is a temporal consensus.

Spatial Consensus for Detection. The comprehensive analysis of Eqs. (1) to (3) reveals that the maximum value of the IoU scores among the anchor BBoxes in the memory bank is approximately $\theta$ . This indicates that there may be multiple BBoxes stacked on one person instance, as shown in the right of Fig. 1b. Therefore, we apply a NMS with threshold $\varphi$ to screen out reliable BBoxes from the memory bank, thereby establishing spatial consensus on each image.

# 2.3 Measurement with Scene Prior

Following previous works, we adopt Re-Ranking [30] method to compute pairwise distances between instance embeddings. To optimize computational performance, we have developed a GPU-accelerated implementation using PyTorch. However, different from previous works, we find that scenes prior can sparsely regularize the distance matrix, thus avoiding the error as shown in Fig. 1d. Specifically, our approach constructs inter-scene cost matrices from the instance distances, performing minimum bipartite matching to set unmapped pair distances to infinity, thereby enforcing intra-scene identity uniqueness. However, the $O \left( n ^ { 3 } \right)$ omplexity of exact solvers like Hungarian algorithm [10] becomes prohibitive at scale $\approx$ 2hours/10k images).

Iterative Bilateral Extremum Matching. To relieve this dilemma, we propose an IBEM method to calculate the approximate solution. Specifically, as shown in algorithm 1, the IBEM iteratively identifies entries that are extrema (e.g., minima or maxima) in both their row and column, then removes the matched entries’ rows and columns for further iterations until the conditions are met.

# Algorithm 1 Iterative Bilateral Extremum Matching

Require: Cost matrix $\mathcal { C } = \{ c _ { 1 , 1 } , \cdot \cdot \cdot \}$ and its row and column indices $I _ { 1 }$ and $J _ { 1 }$ .

$$
\begin{array} { r l } & { M _ { t } \gets \biggl \{ ( i , j ) \biggl | c _ { i , j } = \underset { k \in { I _ { t } } } { \operatorname* { m i n } } c _ { k , j } , c _ { i , j } = \underset { k \in { J _ { t } } } { \operatorname* { m i n } } c _ { i , k } \biggr \} } \\ & { I _ { t + 1 } \gets \{ i \in I _ { t } | i \neq p , ( p , q ) \in \mathcal { M } _ { t } \} } \\ & { J _ { t + 1 } \gets \{ j \in J _ { t } | j \neq q , ( p , q ) \in \mathcal { M } _ { t } \} } \end{array}
$$

end while

Although some rows and columns may remain unmatched during each iteration of bilateral extremum matching (BEM), we rigorously prove by contradiction that a scenario with complete unmatching of all rows and columns is theoretically impossible. Consequently, full instance matching is guaranteed via the iterative process. To balance computational efficiency and convergence speed, we introduce two hyperparameters, an unmatched proportion threshold $\vartheta$ and a maximum number of iterations $\delta$ as limitations. Fig. 3 shows an example of this method. Notably, by leveraging GPU acceleration, IBEM completes cross-image matching across thousands of instances within seconds.

# 2.4 Spatiotemporal Consensus for Re-ID

Spatial Consensus for Re-ID. Conceptually, a discriminative cluster requires sufficient separation from other instances. However, the uneven density of the latent space renders a fixed-distance threshold inadequate for the specificity evaluation. To address this challenge, we propose a spatial clustering consensus strategy, which identifies reliable clusters through dual-granularity pattern analysis. Specifically, we implement a dual-density DBSCAN strategy: A conservative density with radius $\epsilon$ and min sample size $\kappa$ captures coarse-grained clusters, while an aggressive density with radius $\alpha \cdot \epsilon$ and min sample size $\alpha \cdot \kappa$ detects fine-grained clusters. Then, through the cluster consensus method, our strategy synthesizes spatial consensus clusters, as shown on the first row of Fig. 2. This cross-validation mechanism effectively distinguishes reliable clusters, ensuring robustness against the latent space with uneven density.

Temporal Consensus for Re-ID. As the instances iteratively update their latent representations, the temporally stable clusters maintain structural cohesion despite positional shifts. Therefore, to screen out the clusters with temporal robustness, we propose a temporal clustering consensus strategy, which integrates the spatial consensus results across previous and current epochs. This cross-epoch fusion process identifies the persistent clusters by the cluster consensus method, thereby forming temporal consensus results. Specifically, as shown on the first row of Fig. 2, the temporal consensus window is constrained to two adjacent epochs, enforcing gradual cluster evolution while preserving temporal consensus across training iterations.

Cluster Consensus. For a certain element $\xi$ in a set $\Xi = \{ \xi _ { 1 } , \xi _ { 2 } , \cdot \cdot \cdot , \xi _ { n } \}$ containing $n$ instances, there are two different strategies, $\Phi$ and $\Psi$ , to obtain its cluster labels $\Phi \left( \xi , \Xi \right)$ and $\Psi \left( \xi , \Xi \right)$ respectively. So, in strategy $\Phi$ , the cluster which $\xi$ belongs to is as follows:

$$
\mathrm { F } \left( \xi , \Xi , \Phi \right) = \left\{ x \in \Xi | \Phi \left( x , \Xi \right) = \Phi \left( \xi , \Xi \right) \right\} .
$$

Based on $\mathrm { F }$ , an intersection-over-union score of the clusters where $\xi$ is located in $\Phi$ and $\Psi$ can be calculated as follows:

$$
\mathrm { ~ f ~ } ( \xi , \Xi , \Phi , \Psi ) = \frac { \left| \mathrm { F } \left( \xi , \Xi , \Phi \right) \cap \mathrm { F } \left( \xi , \Xi , \Psi \right) \right| } { \left| \mathrm { F } \left( \xi , \Xi , \Phi \right) \cup \mathrm { F } \left( \xi , \Xi , \Psi \right) \right| } ,
$$

where $\mathrm { ~ F ~ } ( \xi , \Xi , \Phi )$ and $\mathrm { ~ F ~ } ( \xi , \Xi , \Psi )$ represent the clusters where $\xi$ is placed in $\Phi$ and $\Phi$ , respectively. Then, the maximum IoU score among all instances in $\mathrm { ~ F } \left( \xi , \Xi , \Phi \right)$ is as follows:

$$
\operatorname { g } \left( \xi , \Xi , \Phi , \Psi \right) = \operatorname* { m a x } _ { x \in \operatorname { F } ( \xi , \Xi , \Phi ) } \operatorname { f } { \left( x , \Xi , \Phi , \Psi \right) } .
$$

Finally, a cluster consensus label for $\xi$ is obtained through the following conditional mapping:

$$
\begin{array} { r } { \mathrm { h } \left( \xi , \Xi , \Phi , \Psi \right) = \left\{ \begin{array} { l l } { \Phi \left( \xi , \Xi \right) , } & { \mathrm { f } \left( \xi , \Xi , \Phi , \Psi \right) = \mathrm { g } \left( \xi , \Xi , \Phi , \Psi \right) > 0 . 5 } \\ { - 1 , } & { \mathrm { e l s e } } \end{array} \right. , } \end{array}
$$

where $\mathrm { ~ f ~ } ( \xi , \Xi , \Phi , \Psi ) \ = \ \mathrm { ~ g ~ } ( \xi , \Xi , \Phi , \Psi )$ means that $\xi$ lies in the intersection of $\mathrm { ~ F ~ } ( \xi , \Xi , \Phi )$ and $\operatorname { F } \left( \xi , \Xi , \dot { \Psi } \right)$ , which has the maximum IoU score within $\mathrm { ~ F ~ } ( \xi , \Xi , \Phi )$ . Moreover, we enforce a 0.5 IoU threshold to validate high confidence in $\Phi$ and $\Psi$ consensus. Besides, an instance with cluster label of $- 1$ denotes an outlier.

# 2.5 Scene Prior Contrastive Learning

Existing works have achieved satisfactory results through contrastive learning using person feature proxies. However, they failed to realize and utilize scene prior to guide the model learning. Therefore, we design a triplet loss function to encourage the model to learn this prior knowledge. Specifically, we introduce a person proxy table (PT) $V = \{ v _ { 1 } , v _ { 2 } , \cdot \cdot \cdot \}$ for the target domain. Before each training epoch, the PT will be re-formed by taking the mean value of embeddings in each cluster. And, during the training, it is updated online with a momentum $\lambda$ . Given a set $\mathcal { T }$ of the instance feature embeddings in a scene image, the margin $m$ of an embedding $x$ in $\mathcal { T }$ is calculated as follows:

$$
m = \left. v _ { \mathrm { L } \left( x \right) } , x \right. - \operatorname* { m a x } _ { a \in A } \left. a , x \right. , \ A = \left\{ a \in \mathbb { Z } | \mathrm { L } \left( a \right) \neq \mathrm { L } \left( x \right) \right\} ,
$$

where $\langle \cdot , \cdot \rangle$ denotes the inner product between two embeddings and $\operatorname { L } \left( \cdot \right)$ represents taking the label corresponding to the embedding. $v _ { \mathrm { L } ( x ) }$ is the proxy in $V$ corresponding to the $x$ and $\mathcal { A }$ is all the embeddings in $\mathcal { T }$ that have different labels from $x$ . Besides, we use a hyper-parameter $M$ to evaluate the margin. And the triplet loss objective is to increase the margin $m$ to $M$ :

$$
\mathcal { L } _ { T r i p l e t } = \operatorname* { m a x } \left( M - m , 0 \right) .
$$

In addition, we also employ a cross-entropy loss in this module. It calculates the probability that the label of $x$ is $\operatorname { L } \left( x \right)$ , and uses cross-entropy to supervised the probability.

$$
\mathcal { L } _ { C E } = - \log p , \ p = \frac { \varepsilon \left( v _ { \mathrm { L } ( x ) } , x \right) } { \underset { a \in V } { \sum } \varepsilon \left( a , x \right) + \underset { b \in U } { \sum } \varepsilon \left( b , x \right) + \underset { c \in Q } { \sum } \varepsilon \left( c , x \right) } , \ \varepsilon \left( a , b \right) = \exp \left( { \langle a , b \rangle } / { \tau } \right) ,
$$

where $\tau = 1 / 3 0$ is hyper-parameter which adjusts the softness of the probability distribution. $U$ and $Q$ are respectively the lookup table (LUT) and circular queue (CQ) proposed by OIM, which are updated by the embeddings generated from the source domain. Finally, the scene prior contrastive learning loss is obtained by adding two terms together:

$$
\mathcal { L } _ { S P C L } = \mathcal { L } _ { T r i p l e t } + \mathcal { L } _ { C E } .
$$

# 2.6 Task Cooperation

BNR [9] loss utilizes the foreground and background labels from the detection head to supervise the embeddings generated by the re-id head. It can encourage the backbone to enhance the foreground features and suppress the background features, thereby improving the model’s detection and reid performance simultaneously. We improved the equation for calculating the probability that an embedding $x$ belongs to the foreground as follows:

$$
p = \sigma [ \mathrm { B N } ( | | x | | _ { 2 } ^ { 2 } / 2 ) ] ,
$$

where $\sigma \left( \cdot \right)$ is a sigmoid function, $\mathrm { B N } \left( { \cdot } \right)$ is an batch normalization [8] layer, and $\| \xi \| _ { 2 }$ is the $\mathrm { L _ { 2 } }$ -norm value of the feature embedding $x$ . We employ the square $\mathrm { L _ { 2 } }$ -norm as the regularization term to impose independent constraints on each dimension of $x$ and prevent outliers in some dimensions from influencing others through cross-term interactions. And dividing by 2 is to simplify the derivative operation. Finally, Focal Loss [14] is calculated for $p$ , which focus training on the hard negatives:

$$
\mathcal { L } _ { T C } = - \left( 1 - p _ { t } \right) ^ { 2 } \log { ( p _ { t } ) } , p _ { t } = \left\{ \begin{array} { l l } { p , } & { y = 1 } \\ { 1 - p , } & { y = 0 } \end{array} \right. ,
$$

where $y$ is a label (either 0 or 1) indicating whether its corresponding embedding is marked as a background or person.

Figure 4: Details of the proposed attention embedder. “Pos. Encod.”, “Concat.” and “Batch Norm.” respectively represent “Positional Encodings”, “Concatenate” and “Batch Normalization”.

# 2.7 Attention Embedder

Inspired by the attention pool module in CLIP [19], we propose a novel attention embedder as shown in Fig. 4. Distinct from the attention pool module, our design introduces two critical enhancements to the multi-head attention output: Batch Normalization [8] (BN) and Dropout [21]. BN standardizes the distribution of each embedding dimension by centering it near zero with unit variance, mitigating its congregation in positive or negative ranges. This normalization encourages a discriminative embedding and enhance its expressivity in the latent space. Subsequently, Dropout injects stochasticity during training, preventing over-reliance on specific embedding dimensions. Through the synergism of these components, a discriminative and robust embedding is obtained.
