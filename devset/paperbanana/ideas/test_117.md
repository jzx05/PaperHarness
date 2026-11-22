# 3.1 Framework outline

## Figure caption (what the figure must convey)

Figure 1: Illustration of the HOPER model. Given a multi-view dataset $\{ \mathbf { X } ^ { v } \} _ { v = 1 } ^ { M }$ , we first learn latent representations and build view-specific hypergraphs. These are fed into a shared HGNN to generate embeddings. Then, a dual contrastive learning mechanism enhances consistency and discrimination. Finally, hyper-Laplacian regularization preserves the local geometric structure.

## Method section

# 3.1 Framework outline

Given a multi-viewthe raw input of the ataset -th vie $\{ \mathbf { X } ^ { v } \in \mathbb { R } ^ { N \times D _ { v } } \} _ { v = 1 } ^ { M }$ with iew cl $N$ samples and tering is to par $M$ views, where on the data int $\mathbf { X } ^ { v }$ denotesclusters. $v$ $K$

Figure 1: Illustration of the HOPER model. Given a multi-view dataset $\{ \mathbf { X } ^ { v } \} _ { v = 1 } ^ { M }$ , we first learn latent representations and build view-specific hypergraphs. These are fed into a shared HGNN to generate embeddings. Then, a dual contrastive learning mechanism enhances consistency and discrimination. Finally, hyper-Laplacian regularization preserves the local geometric structure.

The overall framework of the proposed HOPER model is illustrated in Figure 1. Specifically, for each view, we first employ an autoencoder to project the raw features into a latent space and then construct a corresponding hypergraph structure based on the latent representations. The sample features and the corresponding hypergraph structure are then fed into a hypergraph neural network (HGNN) with shared parameters to learn node representations. Subsequently, a hypergraph-enhanced dual contrastive learning strategy is applied to the embeddings to improve both cross-view consistency and sample-level discriminability. Finally, a hyper-Laplacian regularization term is introduced to automatically preserve the local high-order geometric structure of each view in the embedding space.

# 3.2 Hypergraph construction and HGNN-based representation learning

To effectively model high-order correlations among data instances, we first construct view-specific hypergraph structures. Considering that raw multi-view data may contain noise and redundant information, directly constructing hyperedges based on the original features can degrade the quality of the hypergraphs. To address this issue, instead of relying on raw input features, we adopt an autoencoder to project the original data $\mathbf { X } ^ { v }$ into a compact latent space. Specifically, the autoencoder comprises an encoder $\mathbf { Z } ^ { v } = f ( \mathbf { X } ^ { v } ; \theta ^ { v } )$ and a decoder $\hat { \mathbf { X } } ^ { v } = g ( \mathbf { Z } ^ { v } ; \phi ^ { v } )$ , where $\theta ^ { v }$ and $\phi ^ { v }$ are trainable parameters. The model is trained to minimize the reconstruction loss, as defined in Eq. (3).

$$
\mathcal { L } _ { R } = \sum _ { v = 1 } ^ { M } \| \mathbf { X } ^ { v } - \hat { \mathbf { X } } ^ { v } \| _ { 2 } ^ { 2 }
$$

After training, compact latent embeddings $\mathbf { Z } ^ { v }$ are obtained from the encoder module. Subsequently, multi-view hypergraph structures are constructed by applying a $k$ -nearest neighbors strategy to these latent embeddings, where $k$ is a predefined parameter specifying the number of neighbors to select. Specifically, for each view, we compute the pairwise Euclidean distances between all samples to capture local geometric relationships. For each sample, we identify its top- $k$ nearest neighbors and construct a hyperedge connecting the sample with its neighbors. This process generates a collection of hyperedges that encode high-order relationships beyond simple pairwise connections, represented by the incidence matrix $\mathbf { H } ^ { v }$ . Finally, the hypergraph for the $v$ -th view is obtained, denoted as $\dot { \mathcal { G } ^ { v } } = ( \mathcal { V } ^ { v } , \mathcal { E } ^ { v } )$ , with feature matrix $\mathbf { Z } ^ { v }$ , and incidence matrix $\mathbf { H } ^ { v }$ .

To further enhance the discriminative capability of latent representations by leveraging high-order relationships among samples, we incorporate a hypergraph neural network (HGNN) into our framework to learn more expressive node embeddings. Specifically, we adopt a two-layer HGNN module composed of stacked hypergraph convolution layers for node representation learning. Following [23], a hyperedge convolutional layer is formulated as:

$$
\mathbf { P } _ { l } ^ { v } = \sigma ( \mathbf { D } _ { v } ^ { - 1 } \mathbf { H } \mathbf { W } \mathbf { D } _ { e } ^ { - 1 } \mathbf { H } ^ { \top } \mathbf { P } _ { l - 1 } ^ { v } \Theta _ { l } ) ,
$$

where $\sigma$ denotes the nonlinear activation function, $\Theta _ { l }$ denotes the learnable parameter, $\mathbf { P } _ { l } ^ { v }$ is the node representation at $l$ layer, $\mathbf { P } _ { 0 } ^ { v } = \mathbf { Z } ^ { v }$ . Notably, the HGNN network of different views share parameters in order to better align the learned representations across views.

# 3.3 Hypergraph-enhanced dual contrastive learning

Multi-view data provide complementary perspectives of the same underlying object, and typically exhibit semantic consistency across views. This cross-view consistency can be effectively exploited through contrastive learning. However, existing multi-view contrastive learning methods focus on aligning paired samples across views, treating them as positives while largely ignoring intra-view structural characteristics. Specifically, in each view, samples connected by the same hyperedge in the underlying hypergraph often interact through a message passing scheme, which can induce an oversmoothing effect—making originally distinguishable samples overly similar in representation space. While such samples may share local semantic information, they should still remain discriminative to preserve meaningful structural distinctions. The failure to account for this nuance limits the expressiveness of the learned representations, ultimately hindering clustering performance.

To address this limitation, we propose a hypergraph-enhanced dual contrastive learning mechanism, which jointly performs inter-view and intra-view contrastive learning. Specifically, inter-view contrastive learning aligns representations across views by encouraging cross-view consistency, while the intra-view contrastive learning leverages hyperedge structural information to enhance the discriminability among samples within each view.

Inter-view contrastive loss: This loss function is typically designed to compare node representations learned from different views, aiming to maintain consistency across views. Let $\tilde { \mathbf { P } } ^ { v }$ denote the node features, i.e., the output of the projection head for node representations. Specifically, representations of the same instance across different views are treated as positive pairs, while all other instances are regarded as negative pairs. The inter-view contrastive loss $\mathcal { L } _ { i n t e r }$ is defined as:

$$
\mathcal { L } _ { i n t e r } ( \tilde { \mathbf { p } } _ { i } ^ { v } ) = - \log \frac { \exp { ( s ( \tilde { \mathbf { p } } _ { i } ^ { v } , \tilde { \mathbf { p } } _ { i } ^ { m } ) / \tau ) } } { \sum _ { j = 1 } ^ { N } \sum _ { m \neq v } \exp { \left( s ( \tilde { \mathbf { p } } _ { i } ^ { v } , \tilde { \mathbf { p } } _ { j } ^ { m } ) / \tau \right) } } ,
$$

where $\tau$ denotes the temperature parameter, $s ( \cdot )$ denotes the similarity function which is implemented as cosine similarity.

Intra-view contrastive loss: Due to the strong connectivity introduced by hyperedges, the message passing mechanism in HGNN may lead to an over-smoothing issue, where node representations tend to become indistinguishable—especially for nodes connected by the same hyperedge—thus undermining their discriminative power [39]. To mitigate this, we introduce an intra-view contrastive learning strategy that enhances the distinctiveness of individual samples. Specifically, each node is treated as a positive pair with itself, while other nodes within the same hyperedge are considered negative samples. The intra-view contrastive loss $\mathcal { L } _ { i n t r a }$ is formulated as

$$
\mathcal { L } _ { \mathrm { i n t r a } } ( \tilde { \mathbf { p } } _ { i } ^ { v } ) = - \log \frac { \exp { ( s ( \tilde { \mathbf { p } } _ { i } ^ { v } , \tilde { \mathbf { p } } _ { i } ^ { v } ) / \tau ) } } { \sum _ { j \in \mathcal { N } _ { i } ^ { v } } \exp { \left( s ( \tilde { \mathbf { p } } _ { i } ^ { v } , \tilde { \mathbf { p } } _ { j } ^ { v } ) / \tau \right) } } ,
$$

where $\mathcal { N } _ { i } ^ { v }$ denotes the set of neighbors which are in the same hyperedges as node $i$ in $v$ -th view. In our experiments, the temperature parameters in Equation (5) and Equation (6) are shared optimized.

By integrating the aforementioned dual contrastive learning strategy, the model not only enforces global alignment across views but also enhances local discriminability within each view, thereby yielding more robust and semantically meaningful representations.

# 3.4 Hyper-Laplacian regularization

To better preserve the intrinsic local structure of the data, we incorporate a hypergraph Laplacian regularization term into our model. By leveraging the hypergraph Laplacian, this regularizer embeds

Input: Multi-view raw features $\{ \mathbf { X } ^ { v } \} _ { v = 1 } ^ { M }$ , number of clusters $K$   
Output: Cluster assignments via $k$ -means on unified representations   
1: Pretraining:   
2: for each view $v = 1$ to $M$ do   
3: Pretrain the view-specific autoencoder by optimizing Eq.(3)   
4: end for   
5: Feature Encoding:   
6: Obtain node features $\{ \mathbf { Z } ^ { v } \} _ { v = 1 } ^ { M }$ from encoder networks   
7: Hypergraph Construction:   
8: Construct view-specific hypergraphs via $k$ -NN strategy on $\mathbf { Z } ^ { v }$   
9: Joint Optimization:   
10: for $t = 1$ to $T _ { \mathrm { m a x } }$ do   
11: Update the shared hypergraph encoder and projection head by optimizing Eq.(8)   
12: end for   
13: Fusion:   
14: Compute unified representations using Eq.(9)   
15: Clustering:   
16: Apply $k$ -means to obtain final clustering results

the manifold assumption into the learning process—that is, if multiple data points are close in the intrinsic geometry of the data space, their representations in the latent space should also be similar. This mechanism promotes smoothness of the learned representations over the hypergraph, thereby enhancing the model’s ability to capture higher-order structural information and improving its generalization performance on downstream tasks. The mathematical expression is as follows:

$$
\mathcal { L } _ { r e g } = \sum _ { v = 1 } ^ { M } t r ( \tilde { \mathbf { P } } ^ { v } \mathbf { L } _ { h } ^ { v } ( \tilde { \mathbf { P } } ^ { v } ) ^ { \top } ) ,
$$

where ${ \bf L } _ { h } ^ { v }$ is hyper-graph Laplacian matrix of the $v$ -th view. By introducing this hyper-Laplacian regularization, our model gains the ability to exploit richer structural information beyond simple pairwise constraints, leading to improved representation quality and better generalization performance across downstream tasks.

# 3.5 The overall loss function

By integrating the intra-view and inter-view contrastive loss, and the hypergraph Laplacian regularization, the overall loss function of the proposed HOPER model is formulated as follows:

$$
\mathcal { L } = \mathcal { L } _ { i n t e r } + \lambda _ { 1 } \mathcal { L } _ { i n t r a } + \lambda _ { 2 } \mathcal { L } _ { r e g }
$$

Overall, the optimization of our method consists of two stages: initialization and fine-tuning. During the initialization stage, we first pretrain a view-specific autoencoder for each view by minimizing the reconstruction loss, as defined in Eq.(3). Once pretraining is completed, we construct a hypergraph structure for each view based on the learned latent representations. In the fine-tuning stage, the entire network is trained by optimizing the objective function given in Eq.(8). After optimization, the learned node embeddings from all views are concatenated to form the unified representation $\mathbf { P }$ :

$$
\mathbf { P } = [ \mathbf { P } ^ { 1 } , \mathbf { P } ^ { 2 } , . . . , \mathbf { P } ^ { M } ] \in \mathbb { R } ^ { N \times \sum _ { v = 1 } ^ { M } d _ { v } } ,
$$

where $d _ { v }$ denotes the dimension of $\mathbf { P } ^ { v }$ Finally, the unified representation $\mathbf { P }$ is used as input to the $k$ -means algorithm to produce the clustering results. The whole learning process is summarized in Algorithm 1.

# 3.6 Comparison with Previous Studies

Although recent studies have explored Hypergraph Contrastive Learning (HCL) [40–44] and HyperLaplacian Regularization [45–51], our approach differs fundamentally from these existing methods.

First, regarding application scenarios, existing HCL methods [40–42] generally treat multi-view data as augmented variants of a single view, whereas our framework defines multi-view data as heterogeneous feature sets extracted from the same instance, capturing genuinely distinct and complementary perspectives. Second, the learning objectives differ significantly: [40–42] primarily target node classification, while [43] focuses on recommendation tasks. In contrast, our model is specifically designed for unsupervised multi-view clustering, aiming to discover shared semantics and cross-view consistency without label supervision. Although [44] incorporates HCL into multi-view clustering, the two methods diverge fundamentally in terms of model design motivation, the perspective for exploiting multi-view data, and the contrastive learning mechanism. Furthermore, while some studies have incorporated Hyper-Laplacian Regularization into multi-view clustering [45–52], most adopt shallow learning paradigms based on matrix/tensor factorization or graph self-representation, lacking the representational capacity of deep neural models. In contrast, our approach leverages a deep learning framework that integrates Hyper-Laplacian Regularization with hypergraph neural networks, enabling richer feature representations and improved clustering quality.
