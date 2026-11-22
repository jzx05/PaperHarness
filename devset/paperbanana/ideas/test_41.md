# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: A framework of CoRep.

## Method section

# 3 Methodology

In this section, we elaborate on our Coloring learning for heterophilic graph Representation (CoRep). The core design of CoRep is illustrated in Figure 2, which comprises three key components: edge evaluation, edge-aware coloring matching learning, and multi-hop neighborhood contrastive learning. In edge evaluation module, we introduce a learnable edge evaluator that evaluates the properties of node pairs to dynamically guide the coloring learning (Section 3.3). In edge-aware coloring matching learning module, we learn a coloring classifier to generate coloring labels that explicitly encourage similarity between homophilic nodes and dissimilarity between heterophilic nodes (Section 3.4). In edge-aware coloring matching learning module, we construct the positive sample set using multi-hop same-color neighbors to capture global structural consistency (Section 3.5).

# 3.1 Notations and Problem

Let $\mathcal { G } = ( \nu , \mathcal { E } )$ denote an undirected graph, where $\mathcal { V } = \{ v _ { 1 } , \ldots , v _ { n } \}$ represents the set of $n$ nodes and $\mathcal { E } \subseteq \mathcal { V } \times \mathcal { V }$ represents the set of edges. The adjacency matrix and the node feature matrix are denoted as $\mathsf { A } \in \{ \bar { 0 } , 1 \} ^ { n \times n }$ and ${ \sf X } \in \mathbb { R } ^ { n \times d }$ , respectively, where $\mathsf { A } _ { i j } = 1$ if $( v _ { i } , v _ { j } ) \in \mathcal { E } , \times _ { i } \in \mathbb { R } ^ { d }$ is the raw feature of node $v _ { i } ~ \in \mathcal V$ , and $d$ is the input feature dimension. The normalized graph Laplacian matrix is defined as $\mathsf { L } = \mathsf { I } _ { n } - \mathsf { D } ^ { - 1 / 2 } \mathsf { A } \mathsf { D } ^ { - 1 / 2 }$ , where $\mathsf { D } \in \mathbb { R } ^ { n \times n }$ is a diagonal degree matrix with $\begin{array} { r } { \mathsf { D } _ { i , i } = \sum _ { j } \mathsf { A } _ { i , j } } \end{array}$ and $\mathsf { I } _ { n }$ denotes the identity matrix. Let $[ [ n ] ] = \{ 1 , \dots , n \} \subset \mathbb { N }$ . For node $v _ { i }$ , $\mathcal { N } ( v _ { i } ) = \{ v _ { j } \in \mathcal { V } | ( v _ { i } , v _ { j } ) \in \mathcal { E } \}$ is its neighbors, and $\mathcal { D } ( v _ { i } ) : = | \mathcal { N } ( v _ { i } ) |$ is its degree. We define $| \cdot |$ as the number of elements, $\big [ \cdot \big | \big | \cdot \big ]$ represents the concatenation operation. In this work, we focus on solving the node-level self-supervised graph representation learning problem. Given $\mathcal { G } = ( \nu , \mathcal { E } )$ , we aim to learn an encoder $f _ { \theta } : \mathcal { G }  \mathbb { R } ^ { n \times d ^ { \dagger } }$ $( d ^ { \dagger } \ll d )$ in an unsupervised manner to map the nodes in $\mathcal { G }$ into the $d ^ { \dagger }$ -dimensional representations, where $\theta$ denotes the parameter of the encoder. These representations preserve graph structures, which can be utilized for downstream tasks, like node classification.

Figure 2: A framework of CoRep.

# 3.2 Coloring Matching Learning

In general, obtaining distinguishable node representations in heterophilic graphs without externally supervised signals is a challenging problem. The primary reason lies in the intricate and interwoven connections within heterophilic graphs. Previous GCL methods [27, 48, 44, 7, 6] typically rely on either random or carefully designed augmentation strategies, which tend to cause a complete alteration of neighborhood semantics. For instance, as illustrated in Figure 1, disconnecting links between fraudsters can obscure fraudulent group behaviors. A natural idea is to leverage the inherent properties of heterophilic graphs for representation learning. Fortunately, graph coloring, which assigns different colors (i.e., coloring labels) to adjacent nodes, offers an effective way for our purpose. Inspired by this, we propose a coloring matching learning scheme as a preliminary exploration of coloring learning for heterophilic graph representation. We first encode the structural information of the graph, and then leverage coloring matching to prompt the model to learn distinct coloring labels for adjacent nodes of different types, thereby better adapting to the heterophily structure.

Structural Encoding. We first employ an adaptive GNN [4] as the graph encoder $f _ { \theta } : \mathcal { G }  \mathbb { R } ^ { n \times d ^ { \dagger } }$ to extract node representations. $f _ { \theta }$ utilizes an attention mechanism to adaptively capture both low- and high-frequency signals in $\mathcal { G }$ , enabling the effective aggregation from different neighbors. Considering the importance of positional information in recognizing heterophily, we introduce the positional encoding [14] into the attention mechanism to enhance global structural awareness. Each node $v _ { i }$ receives a $d ^ { \sharp }$ -dimensional position encoding ${ \mathsf p } _ { i }$ through $d ^ { \sharp }$ steps random walk-based diffusion:

$$
\mathsf { p } _ { i } = \left[ \mathsf { T } _ { i , i } , \mathsf { T } _ { i , i } ^ { 2 } , \ldots , \mathsf { T } _ { i , i } ^ { d ^ { \sharp } } \right] \in \mathbb { R } ^ { d ^ { \sharp } }
$$

where ${ \mathsf { T } } = { \mathsf { A } } { \mathsf { D } } ^ { - 1 }$ represents the diffusion transition matrix. See Appendix F.4 for additional details regarding positional encoding. The attention mechanism is defined as:

$$
\check { \mathbf { a } } _ { i , j } ^ { ( l ) } = \operatorname { t a n h } \left( \vec { \mathbf { g } } ^ { ( l ) \top } \left[ \psi _ { 1 } \left( \tilde { \mathsf { h } } _ { i } ^ { ( l ) } \right) \parallel \psi _ { 1 } \left( \tilde { \mathsf { h } } _ { j } ^ { ( l ) } \right) \right] \right)
$$

where $\tilde { \mathsf { h } } _ { i } ^ { ( l ) } = \mathsf { h } _ { i } ^ { ( l ) } + \mathsf { p } _ { i }$ , $\mathsf { h } _ { i } ^ { ( l ) } \in \mathbb { R } ^ { d ^ { \dagger } }$ is the representation of $v _ { i }$ at the $l$ -th iteration, $\psi _ { 1 } : \mathbb { R } ^ { d ^ { \dagger } + d ^ { \sharp } }  \mathbb { R } ^ { d ^ { \dagger } }$ is a nonlinear mapping layer, $\vec { \bf g } ^ { ( l ) }$ denotes a weight vector, and $\operatorname { t a n h } ( { \cdot } )$ is an activation function. The node representation $\mathsf { h } _ { i } ^ { ( l + 1 ) }$ of $v _ { i }$ at the $( l + 1 )$ -th iteration is updated in a message-passing manner as:

$$
\mathsf { h } _ { i } ^ { ( l + 1 ) } = \xi \mathsf { h } _ { i } ^ { ( 0 ) } + \sum _ { v _ { j } \in \mathcal { N } ( v _ { i } ) } \frac { \mathsf { \check { a } } _ { i , j } ^ { ( l ) } } { \sqrt { \mathcal { D } ( v _ { i } ) \mathcal { D } ( v _ { j } ) } } \mathsf { h } _ { j } ^ { ( l ) }
$$

where h(0)i = ψ2(xi) denotes a transformed node feature by applying a nonlinear mapping layer $\psi _ { 2 } : \mathbb { R } ^ { d }  \mathbb { R } ^ { d ^ { \dagger } }$ , $\mathcal { N } ( v _ { i } )$ is the neighbors of node $v _ { i }$ , $\mathcal { D } ( v _ { i } )$ is the degree of $v _ { i }$ , and $\xi$ is a scaling hyperparameter. The output of the last layer $\mathsf { h } _ { i } ^ { ( L ) }$ is denoted as $\vec { \mathsf { h } } _ { i }$ , where $L$ is the number of layers.

Coloring Matching. After obtaining the node representations, our objective is to ensure they are well-suited to the heterophily property. Excitingly, we observe that the objective of the graph coloring problem is highly aligned with our learning goal, providing a novel insight for addressing structural heterophily. Graph coloring aims to assign different colors to adjacent nodes while minimizing the number of colors. Let $\chi _ { \mathcal { G } } \in \mathbb { N }$ denote the number of available colors, the coloring function $\zeta _ { c o l } : \mathcal { V } \to [ [ \chi _ { \mathcal { G } } ] ]$ assigns a color to node $v _ { i }$ , where $[ [ \chi _ { \mathcal { G } } ] ] = \{ 1 , \dots , \chi _ { \mathcal { G } } \}$ . To evaluate the validity of a J Kcoloring scheme, the conflict function $\varsigma ^ { \mathcal { G } } : \mathcal { V } \times \mathcal { V } \stackrel { } {  } \bar { \{ 0 , 1 \} }$ is defined as follows:

$$
\begin{array} { r } { \varsigma ^ { \mathcal { G } } ( v _ { i } , v _ { j } ) = \left\{ { 1 , \begin{array} { l l } { \mathrm { i f } \zeta _ { c o l } ( v _ { i } ) = \zeta _ { c o l } ( v _ { j } ) \mathrm { a n d } ( v _ { i } , v _ { j } ) \in \mathcal { E } } \\ { 0 , } & { \mathrm { o t h e r w i s e } } \end{array} } \right. } \end{array}
$$

The objective of graph coloring is to learn a coloring function $\zeta _ { c o l }$ that minimizes the total conflicts $\mathbb { E } [ \varsigma ^ { \mathcal { G } } ( \bar { v _ { i } } , v _ { j } ) ]$ while reducing the number of used colors $\chi _ { \mathcal { G } }$ . However, this solution fails to address two fundamental issues: 1) The inherent diversity of relational patterns. Heterophilic graphs commonly encompass both heterophilic and homophilic connections, yet this solution cannot distinguish these connection patterns and semantic relationships effectively. 2) The intractability of direct optimization. The graph coloring task is inherently a computationally complex combinatorial optimization task, making its direct application to heterophilic graph representation learning difficult to solve in practice.

# 3.3 Edge Evaluation

To address the challenge posed by diverse relational patterns, this section introduces an edge evaluation module. Its core idea lies in the accurate identification of homophilic and heterophilic edges, thereby providing dynamic guidance for the coloring learning process. To achieve this, we introduce a learnable edge evaluator $f _ { \varepsilon } : \mathcal { G }  \mathbb { R } ^ { n \times n }$ that integrates feature and structural information to estimate the homophily probability of node pairs [27], where $\varepsilon$ denotes the parameter of the evaluator. Specifically, in heterophilic graphs, relying solely on raw features is insufficient to distinguish node relationships, while positional encodings provide complementary global structural information that enhances node distinguishability. Thus, they are fed into two nonlinear feature mapping layers $\phi _ { 1 } : \mathbb { R } ^ { d + d ^ { \sharp } }  \mathbb { R } ^ { d ^ { \circ } }$ and $\phi _ { 2 } : \mathbb { R } ^ { 2 d ^ { \circ } }  \mathbb { R }$ to estimate the homophily probability $\omega _ { i , j }$ for $( v _ { i } , v _ { j } )$ :

$$
\begin{array} { r l } & { \mathsf { x } _ { i } ^ { \prime } = \phi _ { 1 } ( [ \mathsf { x } _ { i } \parallel \mathsf { p } _ { i } ] ) , \mathsf { x } _ { j } ^ { \prime } = \phi _ { 1 } ( [ \mathsf { x } _ { j } \parallel \mathsf { p } _ { j } ] ) , } \\ & { \omega _ { i , j } = \left( \phi _ { 2 } ( [ \mathsf { x } _ { i } ^ { \prime } \parallel \mathsf { x } _ { j } ^ { \prime } ] ) + \phi _ { 2 } ( [ \mathsf { x } _ { j } ^ { \prime } \parallel \mathsf { x } _ { i } ^ { \prime } ] ) \right) / 2 } \end{array}
$$

where $\times _ { i } ^ { \prime } \in \mathbb { R } ^ { d ^ { \circ } }$ denotes a transformed feature, where $d ^ { \circ }$ is mapping dimension. To more accurately represent edge properties, we aim to sample from $\omega _ { i , j }$ to obtain a discriminative result. However, this process introduces a non-differentiability issue. To address this, we adopt the Gumbel-Max reparameterization trick [28, 19] to provide a smooth approximation of the sampling process:

$$
\hat { \omega } _ { i , j } = \mathrm { S i g m o i d } \left( ( \omega _ { i , j } + \log \varpi - \log ( 1 - \varpi ) ) / \tau _ { m } \right)
$$

where $\hat { \omega } _ { i , j }$ is the homophily score on $( v _ { i } , v _ { j } )$ . A higher value implies a higher homophily between $v _ { i }$ and $v _ { j }$ , while a lower value indicates higher heterophily. $\varpi \sim \mathrm { U n i f o r m } ( 0 , 1 )$ denotes the sampled Gumbel random variate, Sigmoid $( \cdot )$ is the activation function, and $\tau _ { m }$ denotes the temperature hyperparameter. As $\tau _ { m }$ approaches 0, samples from the Gumbel-Max distribution become binary.

# 3.4 Edge-aware Coloring Matching Learning

The previous section establishes the foundation for our method, CoRep, by identifying the types of node pairs in the graph. In the following, we will assign similar coloring labels to homophilic node pairs to encourage their representations to be close, while assigning different coloring labels to heterophilic node pairs to push them apart. However, as the second challenge discussed in Section 3.2, the combinatorial optimization problem in coloring matching is difficult to solve directly. Motivated by [37], we transform the optimization problem into a penalty-based loss function, and propose a coloring matching loss and a coloring redundancy constraint to guide the model in generating reasonable coloring labels, thus adapting to the complex structure of heterophilic graphs. Furthermore, based on the generated coloring labels, a triplet relation ranking loss is proposed to calibrate the edge evaluator, enabling it to more accurately capture the relational properties of node pairs.

Coloring Matching Loss. We first propose to employ a coloring classifier $f _ { \varphi } : \mathbb { R } ^ { d ^ { \dagger } }  \mathbb { R } ^ { \chi _ { \mathcal { G } } }$ that maps each node to a latent label space, yielding soft coloring labels $\pi _ { i } = f _ { \varphi } ( { \vec { \mathsf { h } } } _ { i } )$ , where $\varphi$ denotes the parameter of the classifier. To quantify conflicts within the graph, we redefine the conflict function $\zeta ^ { \mathcal { G } }$ as a similarity metric function $\Delta : \mathbb { R } ^ { \chi _ { \mathcal { G } } } \times \mathbb { R } ^ { \chi _ { \mathcal { G } } } \to [ 0 , 1 ]$ , which measures the similarity of pairs of nodes in the label space. Based on the homophily score $\hat { \omega } _ { i , j }$ , we encourage adjacent homophilic nodes to share similar coloring labels, while heterophilic nodes are assigned dissimilar ones to reduce overall conflicts in the graph. Accordingly, we propose a coloring matching loss as:

$$
\mathcal { L } _ { m } = \frac { 1 } { n } \sum _ { v _ { i } \in \mathcal { V } } \frac { 1 } { \left| \mathcal { N } ( v _ { i } ) \right| } \sum _ { v _ { j } \in \mathcal { N } ( v _ { i } ) } ( 1 - \hat { \omega } _ { i , j } ) \cdot \Delta ( \pi _ { i } , \pi _ { j } )
$$

where $\Delta ( \cdot , \cdot )$ denotes a similarity metric function, e.g., cosine similarity. This design in the Equation (7) enables CoRep to directly capture the semantic relations between node pairs based on intrinsic graph structure, leading to more discriminative node representations.

Coloring Redundancy Constraint. In practice, the coloring classifier may assign excessive or semantically uninformative color classes when fitting heterophilic structures, leading to redundant colors that introduce noise and reduce intra-class compactness. To mitigate this issue, we leverage the Gumbel-Softmax trick [19] to approximate discrete color sampling in a differentiable manner, allowing for more diverse color assignments, and propose a sparsity-inducing coloring redundancy constraint that encourages each node to be confidently assigned to a more relevant color to suppres diffuse and noisy color distributions:

$$
\mathcal { L } _ { d } = \sum _ { j \in \mathbb { Z } \backslash g } \Phi _ { m a x } \left( \{ \mathcal { C } _ { i j } ^ { c o l } \} _ { i \in [ n ] } \right) , \mathcal { C } _ { i } ^ { c o l } = \frac { \exp \left( ( \log ( \pi _ { i } ) + \varrho _ { i } ) / \tau _ { o } \right) } { \sum _ { j \in [ \chi _ { g } ] } \exp \left( ( \log ( \pi _ { j } ) + \varrho _ { j } ) / \tau _ { o } \right) }
$$

where $\Phi _ { m a x } : \mathbb { R } ^ { n }  \mathbb { R }$ is a column-wise max pooling operator, $\mathcal { C } _ { i } ^ { c o l }$ denotes a node’s color, $\varrho _ { i }$ denotes a sampled Gumbel random variate and $\tau _ { o }$ is a temperature parameter. In our work, we set a small $\tau _ { o }$ to encourage $\mathcal { C } _ { i } ^ { c o l }$ to approach a one-hot vector. $\dot { \mathcal { C } } _ { i } ^ { c o l }$ provides an effective way to explore diverse color assignments to avoid deterministic selection that may lead to suboptimal local minima.

Triplet Relation Ranking Loss. The coloring learning process described above relies on the reliability of edge relations. However, accurately evaluating these connections without supervision signals is inherently difficult. To dynamically calibrate the edge evaluation, we design a triplet relation ranking loss that controls the deviation between the homophily and heterophily degrees of node pairs and the similarity of their assigned coloring labels, ensuring that the output of the evaluator accurately reflects their relationships. Specifically, we randomly sample a node pair $( v _ { p } , v _ { q } )$ from the input graph and aim for all node pairs satisfy the following relationship: $\forall ( v _ { i } , v _ { j } ) \in \mathcal { E } _ { i , j } ^ { + } \ \succcurlyeq$ $( v _ { p } , v _ { q } ) \succcurlyeq \forall ( v _ { i } , v _ { j } ) \in \mathcal { E } _ { i , j } ^ { - }$ , where $\succcurlyeq$ represents an ordering relation such that $\iota _ { 0 } \succcurlyeq \iota _ { 1 }$ means $\iota _ { 0 }$ is ranked before $\iota _ { 1 }$ , $\mathcal { E } _ { i , j } ^ { + }$ and $\mathcal { E } _ { i , j } ^ { - }$ represent the sets of homophilic and heterophilic edges:

$$
\mathcal { E } _ { i , j } ^ { + } = \left\{ \left( v _ { i } , v _ { j } \right) \mid \left( v _ { i } , v _ { j } \right) \sim \Pi ^ { h o m o } \left( \hat { \omega } _ { i , j } \right) \right\} , \ \mathcal { E } _ { i , j } ^ { - } = \left\{ \left( v _ { i } , v _ { j } \right) \mid \left( v _ { i } , v _ { j } \right) \sim \Pi ^ { h e t e } \left( 1 - \hat { \omega } _ { i , j } \right) \right\}
$$

where $\Pi ^ { h o m o } \left( \hat { \omega } _ { i , j } \right)$ and $\Pi ^ { h e t e } \left( 1 - \hat { \omega } _ { i , j } \right)$ denote the probability distribution based on the scores $\hat { w } _ { i , j }$ and $1 - \hat { w } _ { i , j }$ , respectively. $\Pi ^ { h o m o } \left( \hat { \omega } _ { i , j } \right)$ is used to sample node pairs with higher homophily, while $\Pi ^ { h e t e } \left( 1 - \hat { \omega } _ { i , j } \right)$ is used to sample node pairs with higher heterophily. By leveraging the above triplet relation ranking to ensure that the similarity of node pairs with homophily is ranked higher than randomly sampled node pairs, while the similarity of node pairs with heterophily is ranked lower than randomly sampled node pairs, we can dynamically calibrate the joint optimization of edge evaluation and representation learning. To enforce this ordering, we propose a triplet relation ranking loss to penalize the ranking errors of node pairs:

$$
\mathcal { L } _ { r } = - \sum _ { e _ { i , j } \in \mathcal { E } } \left( 1 - \hat { \omega } _ { i , j } \right) \log \left( \sigma \left( \Delta _ { p , q } ^ { r n d } - \Delta _ { i , j } ^ { m a t } \right) \right) + \hat { \omega } _ { i , j } \log \left( 1 - \sigma \left( \Delta _ { p , q } ^ { r n d } - \Delta _ { i , j } ^ { m a t } \right) \right)
$$

where $\Delta _ { i , j } ^ { m a t } : = \Delta ( \pi _ { i } , \pi _ { j } )$ and $\Delta _ { p , q } ^ { r n d } : = \Delta ( \pi _ { p } , \pi _ { q } )$ denote the semantic similarity between $( v _ { i } , v _ { j } )$ and between $( v _ { p } , v _ { q } )$ , respectively.

# 3.5 Multi-hop Neighborhood Contrastive Learning

Due to the inherent heterophily of the graph structure, semantically similar nodes are often distributed in non-adjacent topological regions. Relying only on locally connected neighbors is insufficient to capture the global semantic consistency. To address this, we design a robust multi-hop neighborhood contrastive learning module that compels our model to preserve the semantic consistency of longrange neighbor nodes. This module identifies multi-hop neighbors with the same semantics through positive sample selection and aligns their representations using a contrastive loss.

Positive Sample Selection. To identify distant yet semantically related nodes, we propose to construct the global positive sample set using multi-hop neighbor nodes that share the same colors. Specifically, we leverage $\mathcal { C } _ { i } ^ { c o l }$ and $\dot { \mathcal { C } } _ { j } ^ { c o l }$ to determine whether two nodes $v _ { i }$ and $v _ { j }$ are semantically related. Based on this, the semantically related $\varkappa$ -hop neighbor nodes are selected as the positive sample set:

$$
\mathcal { P } _ { \mathcal { G } } ( v _ { i } ) = \left\{ v _ { j } \ | \ v _ { j } \in \mathcal { N } ^ { ( \varkappa ) } ( v _ { i } ) , \ \mathcal { C } _ { j } ^ { c o l } = \mathcal { C } _ { i } ^ { c o l } \right\}
$$

where $\mathcal { N } ^ { ( \varkappa ) } ( v _ { i } )$ denotes the neighbor nodes of node $v _ { i }$ within $\varkappa$ hops, which is defined as follows: $\mathcal { N } ^ { ( \varkappa ) } ( v _ { i } ) = \mathcal { N } ( v _ { i } )$ $\begin{array} { r } { \mathcal { N } ( v _ { i } ) \mathrm { i f } \varkappa = 1 ; \mathcal { N } ^ { ( \varkappa ) } ( v _ { i } ) = \mathcal { N } ^ { ( \varkappa - 1 ) } ( v _ { i } ) \cup \Big ( \bigcup _ { v _ { k } \in \mathcal { N } ^ { ( \varkappa - 1 ) } ( v _ { i } ) } \mathcal { N } ( v _ { k } ) \Big ) } \end{array}$ if $\varkappa > 1$ .

Multi-hop Neighborhood Contrastive Loss. Given the positive sample set above, we further design a multi-hop neighborhood contrastive loss, which aims to bring distant yet semantically related multi-hop neighbor nodes closer, while pushing apart other nodes. Specifically, we utilize a projector $f _ { v } : \mathbb { R } ^ { \bar { d } ^ { \dagger } }  \bar { \mathbb { R } } ^ { d ^ { \sharp } }$ to map each node representation into a $d ^ { \natural }$ -dimensional latent representation $z _ { i } = f _ { v } ( \vec { \mathsf { h } } _ { i } )$ for a fair comparison, where $\upsilon$ denotes the parameter of the projector. Inspired by the InfoNCE contrastive loss [59], the multi-hop neighborhood contrastive loss is defined as:

$$
\mathcal { L } _ { c } = - \frac { 1 } { n } \sum _ { v _ { i } \in \mathcal { V } } \frac { 1 } { | { \mathcal { P } } _ { \mathcal { G } } ( v _ { i } ) | } \sum _ { v _ { j } \in { \mathcal { P } } _ { \mathcal { G } } ( v _ { i } ) } \log \frac { \exp { ( \sin ( z _ { i } , z _ { j } ) / \tau _ { c } ) } } { v _ { k } \in \mathcal { V } \backslash { \mathcal { P } } _ { \mathcal { G } } ( v _ { i } ) } \exp { ( \sin ( z _ { i } , z _ { k } ) / \tau _ { c } ) }
$$

where $\mathrm { s i m } ( \cdot , \cdot )$ denotes consine similarity, and $\tau _ { c }$ is a temperature hyperparameter.

# 3.6 Overall Loss

As the coloring label distribution approaches uniformity, node representations become less distinguishable. We introduce an entropy regularization term $\begin{array} { r } { \mathcal { L } _ { e } = \dot { \sum _ { i \in [ [ n ] } } \pi _ { i } ^ { T } \log \pi _ { i } } \end{array}$ to encourage the J Kgeneration of more definitive coloring labels. Hence, the overall loss is then formulated as:

$$
\mathcal { L } = \mathcal { L } _ { m } + \alpha \mathcal { L } _ { d } + \beta \mathcal { L } _ { r } + \gamma \mathcal { L } _ { c } + \eta \mathcal { L } _ { e }
$$

where $\alpha , \beta , \gamma$ , and $\eta$ are trade-off hyperparameters. We present the overall algorithm in Appendix B.

# 3.7 Complexity Analysis

In this section, we analyze the time complexity of CoRep. Let $| \nu |$ and $| \mathcal { E } |$ be the number of nodes and edges. For the computation of positional encodings and multi-hop neighborhoods, their complexities are $O ( | \nu | | \mathcal { E } | d ^ { \sharp } )$ and $\mathcal { O } ( \vert \nu \vert \vert \varepsilon \vert \varkappa )$ . Note that these two steps are computed at once. For the edge evaluator and graph encoder, their costs are $\mathcal { O } ( | \mathcal { V } | d ^ { \circ } ( d + d ^ { \sharp } ) + | \mathcal { E } | d ^ { \circ } )$ and $\mathcal { O } ( L d ^ { \dagger } ( | \nu | + | \mathcal { E } | ) )$ . CoRep contains three core losses: ${ \mathcal { L } } _ { m }$ , $\mathcal { L } _ { r }$ , and $\mathcal { L } _ { c }$ , and their complexities are $\mathcal { O } ( \chi _ { \mathcal { G } } | \mathcal { E } | )$ , $\mathcal { O } ( \chi _ { \mathcal { G } } | \mathcal { E } | )$ , and $\mathcal { O } ( | \mathcal { V } | b \kappa d ^ { \natural } )$ , where $\kappa$ denotes the average number of positive samples $( \kappa \ll | \nu | )$ , and $b$ is the batch size of the loss. Detailed complexity analysis can be found in Appendix C.
