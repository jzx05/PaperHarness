# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: The framework of FedFD. Before knowledge distillation, each client first trains on its local dataset and then uploads its local model to the server. The server aggregates these models to obtain a global model. During the distillation process, clients perform hierarchical feature alignment. This involves firstly aggregating feature representations from client-side models with consistent architectures. Then, for each aggregated feature representation, a projection layer is maintained. This projection layer is obtained by transforming a square matrix to ensure its orthogonality. Finally, feature distillation is achieved by aligning the feature representations of different model architectures using KL divergence separately.

## Method section

# 3 Methodology

In this section, we first formulate the standard FL process with both homogeneous and heterogeneous models. Then, we analyze the failure of logit distillation in Hetero-FL with experiments. Last, we introduce our feature distillation-based method, FedFD. The workflow of FedFD is shown in Algorithm 1 and Figure.2 illustrates the FedFD framework.

# 3.1 Problem Formulation

A typical $\mathrm { F L }$ problem can be formalized by collaboratively training a global model for $K$ total clients in FL. We consider each client $k$ can only access to his local private dataset $D _ { k } = \{ x _ { k } ^ { ( i ) } , y _ { k } ^ { ( i ) } \}$ , where $\boldsymbol { x } _ { k } ^ { ( i ) }$ is the $i$ -th input data sample and $y _ { k } ^ { ( i ) } \in \{ 1 , 2 , \cdots , C \}$ k k is the corresponding label of $\boldsymbol { x } _ { k } ^ { ( i ) }$ with $C$ classes. We denote the number of data samples in dataset . The objective of the FL system is to learn a global model $w$ that minimizes the total empirical loss over the dataset $D$ :

$$
\begin{array} { l } { \displaystyle \operatorname* { m i n } _ { w } \mathcal { L } ( w ) = \sum _ { k = 1 } ^ { K } \frac { | D _ { k } | } { | D | } \mathcal { L } _ { k } ( w ) , } \\ { \displaystyle \mathrm { w h e r e ~ } \mathcal { L } _ { k } ( w ) = \frac { 1 } { | D _ { k } | } \sum _ { i = 1 } ^ { | D _ { k } | } \mathcal { L } _ { C E } ( w ; x _ { i } ^ { k } , y _ { i } ^ { k } ) , } \end{array}
$$

where $\mathcal { L } _ { k } ( w )$ is the local loss in the $k$ -th client and $\mathcal { L } _ { C E }$ is the cross-entropy loss function that measures the difference between the prediction and the ground truth labels. For homogeneous models, the server only needs to average local parameters to obtain the global follow:

$$
w : = \sum _ { k = 1 } ^ { K } \frac { | D _ { k } | } { | D | } \cdot w _ { k } .
$$

While for heterogeneous models, we follow the protocol proposed in [6] and assume that all client models can be divided into $p$ different architecture sets $\{ S _ { 1 } , S _ { 2 } , \ldots , S _ { p } \}$ . Then, we perform the

global aggregation as follows:

$$
w _ { p } ^ { s } = \sum _ { w _ { i } \in S _ { p } } \frac { w _ { i } } { | S _ { p } | } , \ w _ { p - 1 } ^ { s } \setminus w _ { p } ^ { s } = \frac { 1 } { K - | S _ { p } | } \sum _ { w _ { i } \in S _ { p } } w _ { p - 1 } ^ { s } \setminus w _ { p } ^ { s } ,
$$

$$
w = w _ { p } ^ { s } \cup ( w _ { p - 1 } ^ { s } \setminus w _ { p } ^ { s } ) , \dotsc , \cup ( w _ { 1 } ^ { s } \setminus w _ { 2 } ^ { s } ) .
$$

where $w _ { p } ^ { s }$ denotes the aggregated model of the $p$ -th architecture of client-side models. For notational convenience, we have dropped the training iteration index and simplified the weight for each aggregated client-side model in Eq. (3), which is often weighed by the ratio of sample numbers.

# 3.2 Logit Distillation Fails in Hetero-FL

In existing FL methods, the key technique is to transfer knowledge from the teacher model to the student model by utilizing the model’s soft predictions (logits) on the distillation dataset. Here, the teacher model prediction is defined with aggregated logits from multiple clients, which can also be referred to as ensemble distillation in FL. This technique works because in Homo-FL (for homogeneous models), where the client models share the same structure, the logits output by these models do not suffer from model-based biases and can mitigate further data heterogeneity. However, it is inadvisable to directly apply this logit distillation technique to Hetero-FL (for heterogeneous models), and existing related work has not addressed whether the logits from different client model architectures can be directly aggregated as the teacher model prediction. Based on Figure.1, we conduct further experiments. We selected several robust ensemble distillation methods and conducted experiments on CIFAR-10 under both Homo-FL and Hetero-FL settings. The details of these methods are described in Section 4.1, and the learning curves are shown in Figure.3.

Under the Homo-FL setting, all methods converge quickly and stably, demonstrating the effectiveness of logit distillation. However, in the Hetero-FL setting, the FL algorithm experiences training instability, where peaks repeatedly appear in the curve, and the methods ultimately fail to converge to the optimal value. Although logit distillation can accelerate model convergence in the early stages of training, as the local model gradually converges on local data, the distillation process becomes highly unstable. This is contrary to the results observed in Homo-FL. The reason is that logit distillation solely relies

Figure 3: Learning curves of logit distillationbased methods on CIFAR-10 with different clientside model architectures.

on soft predictions without considering differences in model architectures. Therefore, we will next introduce our feature-based distillation method to address this issue.

# 3.3 FedFD: Feature Distillation for Hetero-FL

In this paper, we seek to unlock the potential of feature distillation in Hetero-FL. Despite the generality of feature distillation, it is frequently accompanied by complex design choices and heuristics. These decisions stem from loss functions between intermediate feature representations, leading to extra training costs. To overcome these limitations, we just employ the feature distillation that solely utilizes feature representation before the classifier.

In Hetero-FL, although the teacher model is typically the ensemble output of client-side small models, it is still necessary to attach a projection layer after the global model (student model) to ensure that knowledge can be back-propagated through the projection layer into the model parameters during the distillation process. However, this approach poses two challenges: (1) Due to the diversity of client-side model architectures, if the server maintains a personalized projection layer for each client, it may lead to difficult training because each client contributes only a tiny amount of knowledge. Additionally, in FL scenarios, the number of clients participating in pre-training is usually large, and maintaining an excessive number of projection layers can accumulate and result in significant storage costs for the server. (2) The feature knowledge derived from different client-side models may conflict

# Algorithm 1: FedFD

Input : $T$ : communication round; $K$ : client number; $D _ { k }$ : local dataset for the client $k$ ; $w$ : global model; $w _ { k }$ : local model; $\mathcal { M } _ { k }$ : projection layer; $S _ { k }$ : the $k$ -th model architecture; $\mathbf { W } _ { k }$ : matrix for orthogonality. Output : $w$ , $\{ w _ { 1 } , \ldots , w _ { k } \}$ : global and local models. 1 for $c = 1$ to $T$ do // communication round 2 Server randomly selects a subset of devices $S _ { t }$ ; 3 Server send the global model $w$ to devices. 4 for each selected client $k \in S _ { t }$ in parallel do 5 Train the local model $w _ { k }$ with (1); 6 Send the local model $w _ { k }$ back to the server. 7 end 8 $w $ ServerAggregation $( \{ w _ { k } \} _ { k \in S _ { t } } )$ with (3); 9 Get the aggregated feature representation $e ^ { d }$ with (5); 10 Orthogonalize $\mathbf { W } _ { D }$ to obtain projection layer $\mathcal { M } _ { d }$ with (7); 11 Distill the feature knowledge to the global model with (9). 12 end

within different projection layers, and combining the complex non-linear knowledge together may not optimally train the feature extractor module of the global model.

To address these issues, we propose the feature-based distillation method, FedFD, with two main components: hierarchical feature alignment and parameter orthogonality. To obtain the classification model, in each round, the participating client $k$ firstly locally trains the model $w _ { k }$ with (1) and sends it to the server. After receiving uploaded models, the server aggregates multiple local models to get the global model $w$ with (3). Like [33][49][58], the server treats the knowledge of the client model on the distillation dataset as a teacher model to distill the global model and enhance its performance. Based on previous experiments, we explore using feature representation as the distilled knowledge. Denote that the local model $w _ { k }$ of client $k$ consists of a feature extractor $\mathbf { w } _ { k } ^ { d }$ and a classifier head $\theta _ { k }$ . $d$ is the dimension of the output feature. For each distillation sample $\mathbf { X }$ , its feature representation $e _ { k } ^ { d }$ over the extractor $\mathbf { w } _ { k } ^ { d }$ can be obtained as follows:

$$
e _ { k } ^ { d } = f ( \mathbf { w } _ { k } ^ { d } ; \mathbf { x } ) , \forall k \in [ 1 , K ] .
$$

Then, we divide the features into $m$ groups $\{ S _ { d _ { 1 } } , \ldots , S _ { d _ { m } } \}$ , where each group ${ \cal { S } } _ { d } = \{ { \bf { w } } _ { 1 } ^ { d } , \dots , { \bf { w } } _ { k } ^ { d } \}$ contains all extractors with the same structure outputting the $d$ -dimensional feature. We use $| S _ { d } |$ to represent the number of features in the group $S _ { d }$ . Next, we aggregate all feature representations in the group $S _ { d }$ as:

$$
e ^ { d } = { \frac { 1 } { | S _ { d } | } } \sum _ { i = 1 } ^ { | S _ { d } | } e _ { i } ^ { d } , { \mathrm { ~ w h e r e ~ } } S _ { d } = \{ { \bf w } _ { 1 } ^ { d } , \ldots , { \bf w } _ { | S _ { d } | } ^ { d } \} .
$$

Instead of maintaining the projection layer separately for each client, the server now only needs to train $( m - 1 )$ projection layers $\{ \mathcal { M } _ { 2 } , \ldots , \mathcal { M } _ { m } \}$ . This not only reduces training parameters but also ensures that each projection layer has sufficient knowledge for distillation.

However, this does not resolve the knowledge conflict among different model architectures, as the server still needs to integrate knowledge from various projection layers to optimize the global model parameters w. We indicate the knowledge $\mathbf { S } _ { d }$ after the projection layer $\mathcal { M } _ { d }$ as:

$$
\mathbf { S } _ { d } = \mathcal { M } _ { d } ( \mathbf { w } \mathbf { x } ) = \mathcal { M } _ { d } \mathbf { Z } , \mathrm { w h e r e \ \mathbf { Z } = \mathbf { w } \mathbf { x } . }
$$

While in knowledge distillation, a larger number of distillation samples often leads to better distillation effects, as they can better cover the knowledge within the training data. This results in $\mathbf { Z }$ being a full-rank matrix; consequently, the $\mathbf { S } _ { d }$ will also be a full-rank matrix that can be regarded as a non-linear mapping process, where the global model fails to discern the knowledge, leading to knowledge conflicts.

To address this issue, since we cannot alter the knowledge distribution of $\mathbf { Z }$ , we choose to process the projection layer $\mathcal { M } _ { d }$ so that they can map the knowledge $\mathbf { Z }$ into separate feature spaces. Here, we will investigate orthogonal projection transformations, which can resolve knowledge conflicts and maintain feature shapes due to their rotational invariance. It is noteworthy that, due to the differing feature dimensions between $\mathbf { Z }$ and $\mathbf { S } _ { d }$ , with $\mathbf { Z }$ having a higher dimension than $\mathbf { S } _ { d }$ , $\mathcal { M } _ { d }$ is no longer an orthogonal square matrix but rather a column matrix, specifically a Stiefel matrix manifold with orthogonal column vectors [12]. The favorable topological properties of such a matrix can ensure support for gradient descent updates.

To maintain the orthogonality of the column vectors in $\mathcal { M } _ { d }$ , we have observed many existing methods such as Cayley transformation [3] and Gram-Schmidt method. However, these methods all come with relatively high time performance costs. In this paper, we propose to generate the $\mathcal { M } _ { d }$ with a skew-symmetric matrix $\mathbf { W } _ { d }$ as follows:

$$
\exp ( \mathbf { W } _ { d } ) \cdot \exp ( \mathbf { W } _ { d } ) ^ { T } = \exp ( \mathbf { W } _ { d } + \mathbf { W } _ { d } ^ { T } ) = \exp ( - \mathbf { W } _ { d } ^ { T } + \mathbf { W } _ { d } ^ { T } ) = \mathbf { I } .
$$

$$
\exp ( \mathbf { W } _ { d } ) = \mathbf { I } + \mathbf { W } _ { d } + \frac { \mathbf { W } _ { d } ^ { 2 } } { 2 ! } + \frac { \mathbf { W } _ { d } ^ { 3 } } { 3 ! } + \cdots + \frac { \mathbf { W } _ { d } ^ { n } } { n ! } .
$$

where $\mathbf { W } _ { d } = - \mathbf { W } _ { d } ^ { T }$ . The parameters of $\textrm { W } _ { d }$ are randomly initialized. Although this is an infinite series, a reasonably accurate value can usually be obtained by taking the first few terms at a very low computational cost. Ultimately, $\mathcal { M } _ { d }$ can be obtained by truncating the column vectors of $\exp ( \mathbf { W } _ { d } )$ to match the feature dimension of $\mathbf { S } _ { d }$ . The client updates $\mathbf { W } _ { d }$ through back-propagation with Eq.(9). By employing orthogonal projection, we ensure linear transformations of features, preventing knowledge conflicts and preserving feature shapes, thereby achieving maximized knowledge distillation.

Through orthogonal projection, $\mathcal { M } _ { d } ( \mathbf { w } \mathbf { x } )$ and $e ^ { d }$ share the same dimensionality. Next, we update the parameters $w$ and $\mathcal { M }$ to align the feature representations using Kullback-Leibler divergence:

$$
\operatorname* { m i n } _ { \substack { \mathbf { w } , \{ \mathcal { M } _ { 2 } , \ldots , \mathcal { M } _ { m } \} } } \frac { 1 } { m - 1 } \sum _ { i = 2 } ^ { m } K L ( \mathcal { M } _ { i } ( \mathbf { w x } ) , e ^ { i } ) .
$$

After knowledge distillation, the server will broadcast the global model $w$ to the clients participating in the following communication round.

Modularity. FedFD demonstrates a key characteristic: modularity. Existing FL techniques can be seamlessly integrated with FedFD as a ready-to-use enhancement with the following several benefits:

• Optimization: The proposed framework can accommodate aggregation methods beyond HeteroFL [6] for global model updates, retaining convergence advantages. • Privacy: FedFD maintains the same level of network communication as standard FL algorithms, avoiding privacy issues associated with uploading generative models or extra prototype-like information. • Flexibility: Although we search for the additional distillation datasets here, our framework can be combined with existing data-free distillation techniques, balancing resource constraints and computational overheads in selecting distillation datasets.
