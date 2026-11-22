# 3 Methodology

## Figure caption (what the figure must convey)

Figure 3: The framework of the proposed FedPAM. The client performs the RSA module and the server performs the AGPL module, models and anchors are transferred between the server and clients.

## Method section

# 3 Methodology

In this section, we elaborate on the proposed FedPAM. Overall, FedPAM is comprised of two modules: RSA and AGPL. Specifically, RSA is used to align the representation spaces across clients through the FGW-OT between local subgraphs and anchor graph. AGPL is employed to adaptively learn the global model parameters in the low-rank tensor space.

# 3.1 Fused Gromov-Wasserstein Optimal Transport for Aligning Representation Spaces

Local Self-Supervised Learning. Self-supervised learning (SSL) is an effective technique for preventing representation collapse and enhancing the discriminative quality of learned representations. In the absence of node labels, local clients adopt a self-supervised strategy for training. For the $k$ -th local subgraph $\mathcal { G } _ { k }$ , it is augmented to $\mathcal { G } _ { k } ^ { a }$ and $\bar { \mathcal { G } } _ { k } ^ { b }$ via two different kinds of augment methods. Then, the local GNN $F _ { \mathbf { W } _ { k } } ^ { k }$ encodes them into the embedding space:

$$
\mathbf { Z } _ { k } ^ { a } = F _ { \mathbf { W } _ { k } } ^ { k } ( \mathcal { G } _ { k } ^ { a } ) , \mathbf { Z } _ { k } ^ { b } = F _ { \mathbf { W } _ { k } } ^ { k } ( \mathcal { G } _ { k } ^ { b } ) .
$$

A SSL loss between $\mathbf { Z } _ { k } ^ { a }$ and $\mathbf { Z } _ { k } ^ { b }$ is used for back propagation and generally written as

$$
\mathcal { L } _ { S S L } = \mathbb { E } _ { \forall i , j \in [ N _ { k } ] } \ell _ { p o s } ( \mathbf { z } _ { i } ^ { a } , \mathbf { z } _ { i } ^ { b } ) - \lambda \ell _ { n e g } ( \mathbf { z } _ { i } ^ { a } , \{ \mathbf { z } _ { j } ^ { b } \} _ { i \neq j } ) ,
$$

where $\ell _ { p o s }$ and $\ell _ { n e g }$ denote the losses for positive and negative pairs, respectively. Overall, the SSL loss $\mathcal { L } _ { S S L }$ can be categorized into two classes: contrastive and non-contrastive. Contrastive methods require the involvement of negative samples during the computation of SSL, while non-contrastive methods do not rely on negative samples. We investigate the impacts of various SSL on the proposed framework in the experimental section.

FGW-OT between Local Graphs and Anchor Graph. Under our assumption, local subgraphs originate from a underlying global graph, implying that node representations across clients following a unified distribution. However, due to the heterogeneous nature of local data, the embeddings learned by local clients tend to exhibit distributional discrepancies. Moreover, since data from other clients is unaccessible, local models lack awareness of the global distribution. To address this issue, we introduce $N _ { P }$ learnable anchors $\mathbf { P } = \{ \mathbf { p } _ { 1 } , . . . , \mathbf { p } _ { N _ { P } } \}$ in the server to span the global space, the relationships between anchors are recorded by the anchor graph $\mathbf { A } _ { P }$ . These anchors also serve as the global projector, enabling the projection of local embedding into the global space. At the beginning of each communication round, the global model and the anchors are distributed to each client for local training. To align local subgraphs with anchor graph, the FGW-OT is introduced, whose definition is written as

Definition 3. Given two metric measure space $\mathcal { G } _ { 1 } = ( \mathcal { V } _ { 1 } , \mathbf { A } _ { 1 } , \mu _ { 1 } )$ and $\mathcal { G } _ { 1 } = ( \mathcal { V } _ { 2 } , \mathbf { A } _ { 2 } , \mu _ { 2 } )$ , $\mathcal { V } _ { 1 }$ and $\nu _ { 2 }$ denote the node sets, where the data sizes are respectively $N _ { 1 }$ and $N _ { 2 }$ , ${ \bf A } _ { 1 }$ and ${ \bf A } _ { 2 }$ denote the relationship matrices, $\mu _ { 1 }$ and $\mu _ { 2 }$ denote the data marginal distributions. Then, the FGW-OT distance between $\mathcal { G } _ { 1 }$ and $\mathcal { G } _ { 2 }$ is defined as

$$
\begin{array} { r l } & { \underset { \pi \in \Pi } { \operatorname* { i n f } } \overset { N _ { 1 } } { \sum _ { i , j } } \overset { N _ { 2 } } { \sum _ { m , n } } ( ( 1 - \alpha ) D ( \mathbf { x } _ { 1 , i } , \mathbf { x } _ { 2 , j } ) ^ { p } + \alpha \vert [ \mathbf { A } _ { 1 } ] _ { i , j } - [ \mathbf { A } _ { 2 } ] _ { m , n } \vert ^ { p } ) \pi _ { i , m } \pi _ { j , n } } \\ & { s . t . \ \Pi = \big \{ \pi \in \mathbb { R } _ { + } ^ { N _ { 1 } \times N _ { 2 } } \vert \pi \mathbf { 1 } _ { N _ { 2 } } = \mu _ { 1 } , \pi ^ { T } \mathbf { 1 } _ { N _ { 1 } } = \mu _ { 2 } \big \} } \end{array}
$$

where $\mathbf { x } _ { 1 , i } ~ \in ~ \mathcal { V } _ { 1 }$ , $\mathbf { x } _ { 2 , j } ~ \in ~ \mathcal { V } _ { 2 }$ , $D ( \cdot )$ measures the distance between two nodes, $\alpha$ is a trade-off parameter between the feature-level distance and the relationship-level distance, $p$ is a constant used to adjust the strength of the distance, $\mathbf { 1 } _ { N _ { 1 } }$ and $\mathbf { 1 } _ { N _ { 2 } }$ denote the two vectors of all-one elements with $N _ { 1 }$ and $N _ { 2 }$ dimensions. $\pi \in \mathbb { R } ^ { N _ { 1 } \times N _ { 2 } }$ is the expected optimal transport plan.

In context of graph learning, FGW-OT can measure the sum of feature and topology distances between two graphs. Since anchors are derived from the global representation space, thus the anchor graph can be optimally transported to each local subgraph $\mathcal { G } _ { k }$ with minimal cost. The optimization objective is formulated as

$$
\begin{array} { l } { \displaystyle \operatorname* { m i n } _ { \tau _ { k } \in \Pi } \sum _ { i , j } ^ { N _ { k } } \sum _ { m , n } ^ { N _ { P } } \left( ( 1 - \alpha ) ( - [ { \mathbf { P } } _ { k } ] _ { m } [ { \mathbf { Z } } _ { k } ^ { T } ] _ { i } ) + \alpha \left| [ { \mathbf { A } } _ { k } ] _ { i , j } - [ { \mathbf { A } } _ { P } ] _ { m , n } \right| \right) [ \pi _ { k } ] _ { i , m } [ \pi _ { k } ] _ { j , n } - \epsilon { \mathrm { H } } ( \pi _ { k } ) , } \\ { \displaystyle . } \\ { \displaystyle . \mathrm { I } . \Pi = \big \{ \pi _ { k } \in \mathbb { R } _ { + } ^ { N _ { k } \times N _ { P } } | \pi _ { k } \mathbf { 1 } _ { N _ { P } } = \mu _ { 1 } , \pi _ { k } ^ { T } \mathbf { 1 } _ { N _ { k } } = \mu _ { 2 } \big \} , } \end{array}
$$

where $\mathrm { H } ( \cdot )$ denotes the entropy of certain variable, $\epsilon$ denotes a trade-off constant. The entropy regularization is introduced to ensure that the optimization problem has a unique solution. The product $\mathbf { P } _ { k } \mathbf { Z } _ { k } ^ { T }$ measures the similarity between the anchors and nodes, then $- \mathbf { P } _ { k } \mathbf { \bar { Z } } _ { k } ^ { T }$ is the distance between the two terms. Problem (10) can be optimized by the proposed method in [37], then an optimal transport matrix $\pi _ { k } \in \mathbb { R } ^ { N _ { k } \times N _ { P } }$ is obtained. $\pi _ { k }$ reflects the unnormalized transfer probability from nodes to anchors, and its normalized form is formulated as

$$
[ \mathbf { T } _ { k } ] _ { i , j } = \frac { [ \pi _ { k } ] _ { i , j } } { \sum _ { j ^ { \prime } } [ \pi _ { k } ] _ { i , j ^ { \prime } } } .
$$

For the anchor-node similarity matrix $\mathbf { P } _ { k } \mathbf { Z } _ { k } ^ { T }$ , its has two-fold meanings. First, it depicts the relationships between anchors and nodes, and its normalized form can also be viewed as their transfer probability. Thus, we have

$$
[ \mathbf { C } _ { k } ] _ { i , j } = \frac { \exp ( [ \mathbf { Z } _ { k } ] _ { i } [ \mathbf { P } _ { k } ^ { T } ] _ { j } / \tau ) } { \sum _ { j ^ { \prime } } \exp ( [ \mathbf { Z } _ { k } ] _ { i } [ \mathbf { P } _ { k } ^ { T } ] _ { j ^ { \prime } } / \tau ) } .
$$

$\mathbf { T } _ { k }$ is closed-form solution obtained through algebraic computation and does not have gradients, whereas $\mathbf { C } _ { k }$ is an inexact solution with gradients. In addition, $\mathbf { C } _ { k }$ is also used to conduct the anchor

graph $\mathbf { A } _ { P } = \mathbf { C } _ { k } ^ { T } \mathbf { C } _ { k }$ . $\mathbf { C } _ { k }$ is expected to drive close to $\mathbf { T } _ { k }$ , then the loss is written as:

$$
\mathcal { L } _ { C E } = - \sum _ { i = 1 } ^ { N _ { k } } \sum _ { j = 1 } ^ { N _ { P } } \left( [ \mathbf { T } _ { k } ] _ { i , j } \log [ \mathbf { C } _ { k } ] _ { i , j } \right) .
$$

Notably, as mentioned above, there are two augmented latent embeddings: $\mathbf { Z } _ { k } ^ { a }$ and $\mathbf { Z } _ { k } ^ { b }$ . We perform the OT mapping on the two views, then $\mathcal { L } _ { C E }$ is reformulated as

$$
\mathcal { L } _ { C E } = \mathcal { L } _ { C E } ^ { a } + \mathcal { L } _ { C E } ^ { b } .
$$

Second, the anchor matrix $\mathbf { P }$ represents the entire representation space and is regarded as a global space projector. From another perspective, (8), it performs the contrastive learning wit $\mathbf { P } \mathbf { Z } ^ { T }$ is understood as a global-aware rel representations and is denoted as tation. In Eq.. In addition, $\mathcal { L } _ { S S L } ^ { l }$ we expect to the global-aware representations to be more discriminative as well. By projecting $\mathbf { Z } _ { k } ^ { a }$ and $\mathbf { Z } _ { k } ^ { b }$ into global space via anchors $\mathbf { P } _ { k }$ , the global-aware representations $\mathbf { H } _ { k } ^ { a } \ = \ \mathbf { Z } _ { k } ^ { a } \mathbf { P } _ { k } ^ { T }$ and $\mathbf { H } _ { k } ^ { b } = \mathbf { \widetilde { Z } } _ { k } ^ { b } \mathbf { P } _ { k } ^ { T }$ are obtained, then the contrastive learning between them is executed through Eq. (8),g the loss is denoted as $\mathcal { L } _ { S S L } ^ { g }$ . Thus, the local SSL loss is reformulated as

$$
\mathcal { L } _ { S S L } = \mathcal { L } _ { S S L } ^ { l } + \mathcal { L } _ { S S L } ^ { g } .
$$

In summary, the training loss in local clients is concluded as

$$
\mathcal { L } = \mathcal { L } _ { S S L } + \lambda \mathcal { L } _ { C E } ,
$$

where $\lambda$ denotes the trade-off parameter. Through the back propagation from loss $\mathcal { L }$ , the local GNNs and anchors are optimized. When the local training completes, the local GNNs and anchors are uploaded to sever for aggregation.

# 3.2 Low-Rank Tensor Optimization for Adaptively Learning Global GNN Parameters

Traditional federated aggregation performs weighted parameter fusion based on number of local samples. However, this approach has two drawbacks. First, the matrix-level fusion cannot capture the high-order correlations between clients. Second, the fixed weights cannot adaptively determine the importance of each client. In light of the shortcomings, we propose to find the optimal global GNN’s parameters in a low-rank tensor space. Concretely, when the server receives local GNNs’ parameters, the $l$ -th layer’s parameters $\{ \mathbf { W } _ { k , l } \} _ { k = 1 } ^ { K }$ are stacked as a third-order tensor $w _ { l }$ . We argue that the low-rank component $\mathcal { L } _ { l }$ in $w _ { l }$ contains the globally shared information, and the noise component $\pmb { \mathcal { E } } _ { l }$ contains the client-specific information. Then, the former needs to be retained, while the latter should be discarded. Further, we aim to adaptively fuse local GNNs’ parameters in the low-rank tensor space for obtaining the optimal global GNN parameters ${ \bf A } _ { l }$ . Considering the above concerns, the following optimization objective is proposed (the subscript $l$ is omitted for a concise expression):

$$
\begin{array} { l } { \underset { c , \varepsilon , \mathbf { A } , \alpha _ { k } } { \operatorname* { m i n } } \left\| \pmb { \mathcal { L } } \right\| _ { \mathfrak {oplus } } + \beta \| \pmb { \mathcal { E } } \| _ { 1 } + \displaystyle \sum _ { k = 1 } ^ { K } \left( \alpha _ { k } \right) ^ { r } \left( \left\| \mathbf { L } _ { k } - \mathbf { A } \right\| _ { F } ^ { 2 } \right) } \\ { \mathrm { s . t . } ~ \mathcal { W } = \pmb { \mathcal { L } } + \pmb { \mathcal { E } } , \displaystyle \sum _ { k = 1 } ^ { K } \alpha _ { k } = 1 , \alpha _ { k } \geq 0 , \forall k \in [ K ] , } \end{array}
$$

where $\beta$ is a trade-off parameter, $\alpha _ { k }$ is the weight for the $k$ -th client, $r$ is a constant to smooth the distribution of weights. The optimization problem (17) can be solved by the alternating direction method of multipliers (ADMM). The augmented Lagrangian function of (17) is conducted as follows:

$$
\begin{array} { l } { { \displaystyle { \mathcal { F } \left( \mathcal { L } ; \mathcal { E } ; \mathcal { G } ; \mathbf { A } ; \{ \alpha _ { k } \} _ { k = 1 } ^ { K } \right) } } } \\ { { \displaystyle = \| \mathcal { G } \| _ { \mathfrak { s } } + \beta \| \mathcal { E } \| _ { 1 } + \sum _ { k = 1 } ^ { K } \left( \alpha _ { k } \right) ^ { r } \| \mathbf { L } _ { k } - \mathbf { A } \| _ { F } ^ { 2 } + \langle \pmb { \mathcal { V } } , \pmb { \mathcal { W } } - \mathcal { L } - \pmb { \mathcal { E } } \rangle + \frac { \mu } { 2 } \| \pmb { \mathcal { W } } - \mathcal { L } - \pmb { \mathcal { E } } \| _ { F } ^ { 2 } } } \\ { { \displaystyle + \langle \pmb { \mathcal { H } } , \pmb { \mathcal { G } } - \mathcal { L } \rangle + \frac { \mu } { 2 } \| \pmb { \mathcal { G } } - \mathcal { L } \| _ { F } ^ { 2 } } , } \end{array}
$$

where $\mathfrak { s }$ is an auxiliary variable, $_ { \mathscr { y } }$ and $\varkappa$ denote the two Lagrange multipliers, $\mu$ is a trade-off parameter. The update rule for each variable is presented as follows.

Update $\mathfrak { s }$ : Fixing ${ \mathcal { L } } , { \mathcal { E } }$ , A, $\{ \alpha _ { k } \} _ { k = 1 } ^ { K }$ , the subproblem with respect to $\mathfrak { s }$ is written as

$$
\begin{array} { c } { \displaystyle \operatorname* { m i n } _ { \pmb { \mathcal { G } } } \| \pmb { \mathcal { G } } \| _ { \circledast } + \langle \pmb { \mathcal { H } } , \pmb { \mathcal { G } } - \pmb { \mathcal { L } } \rangle + \frac { \mu } { 2 } \| \pmb { \mathcal { G } } - \pmb { \mathcal { L } } \| _ { F } ^ { 2 } } \\ { = \displaystyle \operatorname* { m i n } _ { \pmb { \mathcal { G } } } \| \pmb { \mathcal { G } } \| _ { \circledast } + \frac { \mu } { 2 } \left\| \pmb { \mathcal { G } } - \left( \pmb { \mathcal { L } } - \frac { 1 } { \mu } \pmb { \mathcal { H } } \right) \right\| _ { F } ^ { 2 } . } \end{array}
$$

For the solution of low-rank tensor $\mathfrak { s }$ , study [39] provided a tensor tubal-shrinkage method $\mathcal { R }$ , the updated ${ \mathfrak { g } } ^ { * }$ is obtained by

$$
g ^ { * } = \mathcal { R } _ { 1 / \mu } ( \pmb { \mathscr { L } } - \frac { 1 } { \mu } \pmb { \mathscr { H } } ) .
$$

Update $\mathcal { L }$ : When optimizing $\mathcal { L }$ , the update rule for its each slice $\mathbf { L } _ { k }$ is same. Fixing ${ \mathcal { G } } , { \mathcal { E } }$ , A, $\{ \bar { \alpha } _ { k } \} _ { k = 1 } ^ { K }$ , the subproblem for $\mathbf { L } _ { k }$ is formulated as

$$
\begin{array} { l } { \displaystyle \operatorname* { m i n } _ { { \bf L } _ { k } } \left( \alpha _ { k } \right) ^ { r } \left\| { \bf L } _ { k } - { \bf A } \right\| _ { F } ^ { 2 } + \left. { \bf Y } _ { k } , { \bf W } _ { k } - { \bf L } _ { k } - { \bf E } _ { k } \right. + \displaystyle \frac { \mu } { 2 } \left\| { \bf W } _ { k } - { \bf L } _ { k } - { \bf E } _ { k } \right\| _ { F } ^ { 2 } } \\ { \displaystyle \quad \mathrm { ~  ~ \ t ~ \ } + \left. { \bf H } _ { k } , { \bf G } _ { k } - { \bf L } _ { k } \right. + \displaystyle \frac { \mu } { 2 } \left\| { \bf G } _ { k } - { \bf L } _ { k } \right\| _ { F } ^ { 2 } . } \end{array}
$$

Taking the partial derivative with respect to $\mathbf { L } _ { k }$ and setting it to zero, the update rule for $\mathbf { L } _ { k } ^ { \ast }$ is derived:

$$
\mathbf { L } _ { k } ^ { * } = \frac { 2 ( \alpha _ { k } ) ^ { r } \mathbf { A } + \mu \mathbf { Z } _ { k } - \mu \mathbf { E } _ { k } + \mathbf { Y } _ { k } + \mu \mathbf { G } _ { k } + \mathbf { H } _ { k } } { 2 ( \alpha _ { k } ) ^ { r } + 2 \mu }
$$

Update A: Masking variables unrelated to $\mathbf { A }$ , we obtain the following subproblem:

$$
\operatorname* { m i n } _ { \mathbf { A } } \sum _ { k = 1 } ^ { K } ( \alpha _ { k } ) ^ { r } ( | | \mathbf { L } _ { k } - \mathbf { A } | | _ { F } ^ { 2 } ) .
$$

The update rule for $\mathbf { A } ^ { * }$ can be obtained by computing the partial derivative with respect to $\mathbf { A } ^ { * }$ and equating it to zero, then we have

$$
\mathbf { A } ^ { * } = \frac { \sum _ { k = 1 } ^ { K } ( \alpha _ { k } ) ^ { r } \mathbf { L } _ { k } } { \sum _ { k = 1 } ^ { K } ( \alpha _ { k } ) ^ { r } } .
$$

Update $\varepsilon$ : When $\varepsilon$ is updated, the other variables are viewed as constants, the subproblem is formulated as

$$
\begin{array} { l } { \displaystyle \underset { \pmb { \varepsilon } } { \operatorname* { m i n } } \beta | | \pmb { \mathcal { E } } | | _ { 1 } + \langle \pmb { \mathcal { V } } , \pmb { \mathcal { W } } - \pmb { \mathcal { L } } - \pmb { \mathcal { E } } \rangle + \frac { \mu } { 2 } | | \pmb { \mathcal { W } } - \pmb { \mathcal { L } } - \pmb { \mathcal { E } } | | _ { F } ^ { 2 } } \\ { = \displaystyle \underset { \pmb { \varepsilon } } { \operatorname* { m i n } } \beta | | \pmb { \mathcal { E } } | | _ { 1 } + \frac { \mu } { 2 } | | \pmb { \mathcal { E } } - ( \pmb { \mathcal { W } } - \pmb { \mathcal { L } } + \pmb { \mathcal { V } } / \mu ) | | _ { F } ^ { 2 } . } \end{array}
$$

Let $\pmb { \beta } = \pmb { \mathcal { W } } - \pmb { \mathcal { L } } + \pmb { \mathcal { Y } } / \mu$ , the update method with respect to $\varepsilon$ is

$$
\pmb { \mathcal { E } } ^ { \ast } = \operatorname* { m a x } ( \pmb { \mathcal { B } } - \lambda / \mu , 0 ) + \operatorname* { m i n } ( \pmb { \mathcal { B } } + \lambda / \mu , 0 ) .
$$

Update $\alpha _ { k }$ : Neglecting variables unrelated to $\alpha _ { k }$ , the subproblem about $\alpha _ { k }$ is written as

$$
\operatorname* { m i n } _ { \alpha _ { k } } \sum _ { k = 1 } ^ { K } ( \alpha _ { k } ) ^ { r } ( | | \mathbf { L } _ { k } - \mathbf { A } | | _ { F } ^ { 2 } ) , \mathrm { s . t . } \sum _ { k = 1 } ^ { K } \alpha _ { k } = 1 , \alpha _ { k } \geq 0 , \forall k \in [ K ] .
$$

Taking the partial derivative with respect to $\alpha _ { k }$ and setting it to zero, we have

$$
\alpha _ { k } ^ { * } = \frac { ( | | \mathbf { L } _ { k } - \mathbf { A } | | _ { F } ^ { 2 } ) ^ { 1 / ( 1 - r ) } } { \sum _ { k = 1 } ^ { K } ( | | \mathbf { L } _ { k } - \mathbf { A } | | _ { F } ^ { 2 } ) ^ { 1 / ( 1 - r ) } } .
$$

Update $\boldsymbol { \mathbf { \mathit { y } } } , \boldsymbol { \mathbf { \mathit { H } } } , \mu$ :

$$
\begin{array} { r } { \pmb { \mathcal { H } } ^ { * } = \pmb { \mathcal { H } } + \mu ( \pmb { \mathcal { G } } - \pmb { \mathcal { L } } ) ; \pmb { \mathcal { V } } ^ { * } = \pmb { \mathcal { V } } + \mu ( \pmb { \mathcal { W } } - \pmb { \mathcal { L } } - \pmb { \mathcal { E } } ) ; \mu ^ { * } = \operatorname* { m i n } ( \omega * \mu , \mu _ { m a x } ) , } \end{array}
$$

where $\omega$ and $\mu _ { m a x }$ are two predefined parameters. The optimal global GNN parameters are obtained through the iterative optimization based on ADMM described above. Thus, the global GNN parameters and anchors are distributed to clients in the next communication.

Table 1: Performance comparison on Cora, CiteSeer, PubMed, and Ogbn-Arxiv datasets with three different SSL losses, where the optimal results are bolded and the suboptimal results are underlined.   
![](images/7f5adbaf4a9591f9c2f862fe56a30b47f694ee39f4f1f8468b677304b59048aa.jpg)
