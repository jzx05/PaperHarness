# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The framework of MRGC, which introduces three complementary graph manifold learning modules into the GC process: constraining the intrinsic dimension, smoothing classification boundaries via manifold curvature limits, and encouraging class manifold decoupling. These modules address the increase in classification complexity within the condensed graph induced by attacks.

## Method section

# 3 Method

Problem Formulation. Consider a poisoned graph $\hat { \mathcal { G } } { = } \{ \hat { \mathbf { X } } , \hat { \mathbf { A } } , \hat { \mathbf { Y } } \}$ with $n$ nodes, where $\hat { \bf X }$ denotes node features, $\hat { \bf A }$ denotes adjacency matrix, and $\hat { \mathbf Y }$ denotes node labels. The goal is to synthesize a compact graph $\mathcal { G } ^ { \prime } = \mathbf { X } ^ { \prime } , \mathbf { A } ^ { \prime } , \mathbf { Y } ^ { \prime }$ with $n ^ { \prime } \ll n$ nodes, in a way that is resilient to adversarial attacks, so that GNNs trained on $\mathcal { G } ^ { \prime }$ can still perform well on test nodes in the original graph $\hat { \mathcal G }$ .

$$
\operatorname* { m i n } _ { \mathcal { G } ^ { \prime } } \mathbb { E } _ { \Phi \sim P _ { \Phi } } [ \mathcal { L } _ { \mathrm { t a s k } } ( g _ { \Phi } ( \mathcal { G } ^ { \prime } ) , \hat { \mathcal { G } } _ { \mathrm { t e s t } } ) ] ,
$$

where $g _ { \Phi } ( \mathcal { G } ^ { \prime } )$ denotes the GNN trained on $\mathcal { G } ^ { \prime }$ , and $\mathcal { L } _ { \mathrm { t a s k } }$ denotes the task-specific loss.

Framework. As depicted in Figure 2, we mitigate the increase in classification complexity induced by attacks and enhance GC robustness from three complementary perspectives: $\bullet$ Reduce the intrinsic dimension (Section 3.1). We estimate and constrain the intrinsic dimension of the condensed graph during the GC process. $\otimes$ Minimize the complexity of class boundaries (Section 3.2). By regularizing the curvature of class manifolds in the condensed graph, we achieve smoother geometric decision boundaries between classes. $\otimes$ Resolve class ambiguity (Section 3.3). We minimize the overlapping volume between class manifolds to reduce classification ambiguity and enhance class separability.

# 3.1 Intrinsic Dimension Manifold Regularization

From Figure 1(c), we empirically observe that adversarial attacks will significantly increase the intrinsic dimension of the condensed graph. Here, we first theoretically analyze the relationship between the intrinsic dimension and the graph condensation process and then propose a differentiable method to estimate the intrinsic dimension of the condensed graph. Finally, we impose constraints on the intrinsic dimension throughout the entire condensing process.

Intrinsic dimension is the minimum number of coordinates required to describe the data [2]. Following the widely adopted manifold assumption which states that high-dimensional data lie on a lower-dimensional manifold, the intrinsic dimension refers to the dimensionality of this underlying manifold [3, 46]. Here, we begin by presenting the following Theorem 1.

Figure 2: The framework of MRGC, which introduces three complementary graph manifold learning modules into the GC process: constraining the intrinsic dimension, smoothing classification boundaries via manifold curvature limits, and encouraging class manifold decoupling. These modules address the increase in classification complexity within the condensed graph induced by attacks.

Theorem 1. Given a graph $\mathcal { G }$ with n nodes, let $\mathcal { G } ^ { \prime }$ with $n ^ { \prime }$ nodes denote the much smaller synthetic graph generated through graph condensation, which is comparable to $\mathcal { G }$ in terms of training GNNs. We have the following:

$$
\operatorname { I D } ( { \mathcal { G } } ^ { \prime } ) < \operatorname { I D } ( { \mathcal { G } } ) ,
$$

where $\operatorname { I D } ( \cdot )$ denotes the intrinsic dimension of graph data.

Theorem 1 indicates that graph condensation is a graph intrinsic dimension decreasing process, synthesizing a condensed graph that lies in a data manifold with a lower dimension. The proof can be found in Appendix A. Building on this, we further propose the following Theorem 2:

Theorem 2. Building on Theorem $^ { l }$ , let $\mathcal { G } _ { * } ^ { \prime }$ denotes the synthetic graph generated through graph condensation, where the original graph $\mathcal { G } _ { * }$ is under attack. Then we have:

$$
\mathrm { I D } ( { \mathcal G } ^ { \prime } ) < \mathrm { I D } ( { \mathcal G } _ { \ast } ^ { \prime } ) .
$$

Theorem 2 indicates that the adversarial attack poses an increasing intrinsic dimension in the condensed graph. Details of the proof are provided in Appendix A.

Through the theoretical analysis in Theorem 1 and Theorem 2, protecting the key intrinsic dimension decreasing characteristic of GC is important for improving its robustness against attacks. In this work, we propose a novel approach to calculate the dimension of the graph manifold where the condensed graph resides and use it as a regularization term to constrain the intrinsic dimension of the condensed graph. Specifically, we use the embedding vectors after two rounds of message passing, $\mathbf { Z } ^ { \prime } = ( \mathbf { A } ^ { \prime } ) ^ { 2 } \bar { \mathbf { X } } ^ { \prime }$ , as the node representation, which incorporates both feature and structure information. Let ${ \mathcal { M } } ( { \mathcal { G } } ^ { \prime } )$ denote the manifold on which the condensed graph $\mathcal { G } ^ { \prime }$ lies, embedded in $\mathbb { R } ^ { d ^ { \prime } }$ . Then, $\{ \mathbf { Z } _ { i } \} _ { i = 1 } ^ { n ^ { \prime } }$ represents the discrete set of observations sampled from ${ \mathcal { M } } ( { \mathcal { G } } ^ { \prime } )$ . The intrinsic dimension of $\mathcal { G } ^ { \prime }$ is defined as the dimension of ${ \mathcal { M } } ( { \mathcal { G } } ^ { \prime } )$ under the low-dimension manifold assumption [3], denoted as $\mathrm { d i m } ( \mathcal { M } ( \mathcal { G } ^ { \prime } ) )$ . According to [49], $\dim ( { \mathcal { M } } ( { \mathcal { G } } ^ { \prime } ) )$ is given by:

$$
\mathrm { d i m } ( \mathcal { M } ( \mathcal { G } ^ { \prime } ) ) = \sum _ { i = 1 } ^ { d ^ { \prime } } \int _ { \mathcal { M } ( \mathcal { G } ^ { \prime } ) } \| \nabla _ { \mathcal { M } ( \mathcal { G } ^ { \prime } ) } \alpha _ { i } ( \mathbf { z } ^ { \prime } ) \| d \mathbf { z } ^ { \prime } .
$$

Here, $\nabla _ { \mathcal { M } ( \mathcal { G } ^ { \prime } ) } \alpha _ { i } \big ( \mathbf { z } ^ { \prime } \big )$ represents the gradient of coordinate function $\alpha _ { i }$ on ${ \mathcal { M } } ( { \mathcal { G } } ^ { \prime } )$ at point $\mathbf { z } ^ { \prime }$ , where $\alpha _ { i } ( { \bf z } ^ { \prime } ) = z _ { i } ^ { \prime }$ . Directly solving Eq. (4) requires constructing the explicit function of ${ \mathcal { M } } ( { \mathcal { G } } ^ { \prime } )$ , which is challenging to derive from the discrete observations $\{ { \bf Z } _ { i } ^ { \prime } \} _ { i = 1 } ^ { n ^ { \prime } }$ . In this work, we adopt the Laplacian

approximation [69] to solve Eq. (4):

$$
\int _ { \mathcal { M } ( \mathcal { G } ^ { \prime } ) } \| \nabla _ { \mathcal { M } ( \mathcal { G } ^ { \prime } ) } \alpha _ { i } ( \mathbf { z } ^ { \prime } ) \| d \mathbf { z } ^ { \prime } \sim | \mathcal { M } ( \mathcal { G } ^ { \prime } ) | S _ { \mathbf { Z } ^ { \prime } } ( \alpha _ { i } ) ,
$$

where $\begin{array} { r } { S _ { \mathbf { Z } ^ { \prime } } ( \alpha _ { i } ) = \sum _ { p , q } \exp ( - \frac { \| \mathbf { Z } _ { p } ^ { \prime } - \mathbf { Z } _ { q } ^ { \prime } \| _ { 2 } ^ { 2 } } { 2 \epsilon ^ { 2 } } ) \big ( \alpha _ { i } ( \mathbf { Z } _ { p } ^ { \prime } ) - \alpha _ { i } ( \mathbf { Z } _ { q } ^ { \prime } ) \big ) } \end{array}$ is the graph Laplacian operator with hyperparameter $\epsilon$ , and $| { \mathcal { M } } ( { \mathcal { G } } ^ { \prime } ) |$ is the volume of the manifold. Based on the geometric interpretation of singular values [1], the volume $| { \mathcal { M } } ( { \mathcal { G } } ^ { \prime } ) |$ is proportional to the product of the singular values $\{ \sigma _ { i } \} _ { i = 1 } ^ { d ^ { \prime } }$ of node representation matrix $\mathbf { Z } ^ { \prime }$ , i.e., $\begin{array} { r } { | \mathcal { M } ( \mathcal { G } ^ { \prime } ) | \propto \prod _ { i = 1 } ^ { d ^ { \prime } } \sigma _ { i } } \end{array}$ . The covariance matrix of $\mathbf { Z } ^ { \prime }$ is defined as $\begin{array} { r } { \Sigma _ { \mathbf { Z } } ^ { \prime } = \frac { 1 } { n } ( \mathbf { Z } ^ { \prime } ) ^ { \top } \mathbf { Z } ^ { \prime } } \end{array}$ . By the relationship between singular values and eigenvalues, the eigenvalues of $\Sigma _ { \mathbf { Z } } ^ { \prime }$ (denoted by $\{ \lambda _ { i } \} _ { i = 1 } ^ { d ^ { \prime } } )$ are related to the singular values of $\mathbf { Z }$ as $\begin{array} { r } { \lambda _ { i } = \frac { \sigma _ { i } ^ { 2 } } { n } } \end{array}$ . Thus, the volume $| { \mathcal { M } } ( { \mathcal { G } } ^ { \prime } ) |$ can be expressed as:

$$
| \mathcal { M } ( \mathcal { G } ^ { \prime } ) | \propto \sqrt { \operatorname* { d e t } ( \Sigma _ { \mathbf { Z } ^ { \prime } } + \mathbf { I } ) } ,
$$

where $\mathbf { I }$ is to ensure that the covariance matrix $\Sigma _ { \mathbf { Z ^ { \prime } } }$ is positive definite, and $\operatorname* { d e t } ( \cdot )$ denotes the determinant operation. Finally, the intrinsic dimension manifold regularization loss during graph condensation is defined as:

$$
\mathcal { L } _ { d i m } = \sqrt { \operatorname* { d e t } ( \Sigma _ { \mathbf { Z ^ { \prime } } } + \mathbf { I } ) } \cdot \sum _ { i = 1 } ^ { d ^ { \prime } } S _ { \mathbf { Z ^ { \prime } } } ( \alpha _ { i } ) .
$$

# 3.2 Curvature-Aware Manifold Smoothing

The complexity of class boundaries, determined by the geometry of class manifolds, is a key factor in classification difficulty [44]. Attacks can increase this complexity in condensed graphs, weakening GC robustness. To quantify it, we measure the Gaussian curvature [51], where larger absolute values indicate more intricate boundaries. Each node’s curvature is computed, and the weighted sum of absolute values is used as a regularization term. Weights reflect each node’s influence in message passing and are derived from Ricci curvature [56].

Let ${ \mathcal { M } } ( { \mathcal { G } } _ { c } ^ { \prime } )$ denote the class- $c$ manifold containing nodes with label $c$ , represented by $\{ \mathbf { Z } _ { i } ^ { \prime } \mid \mathbf { Y } _ { i } ^ { \prime } = c \}$ . Our goal is to compute the Gaussian curvature of each node on $\boldsymbol { \mathcal { M } } ( \boldsymbol { \mathcal { G } } \boldsymbol { c } ^ { \prime } )$ . We estimate the curvature at node $i$ by fitting a quadratic hypersurface $f _ { \Theta } ( { \bf o } ) = { \bf o } ^ { \top } \Theta { \bf o }$ to its local neighborhood, where $\Theta$ is the surface parameter. The curvature is obtained as the determinant of the Hessian of $f _ { \Theta } ( \pmb { \xi } )$ [47]. Specifically, we project neighbors of node $i$ onto its tangent space, and use these projections as inputs to fit the hypersurface. The targets are the corresponding projections onto the normal vector at node $i$ , capturing how neighbors deviate from the tangent space and thus reflecting local manifold geometry.

We estimate the normal vector $\mathbf { u } _ { i }$ at node $i$ using its $k$ -nearest neighbors in Euclidean space [4]:

$$
\operatorname* { m i n } _ { \mathbf { u } _ { i } } \sum _ { j = 1 } ^ { k } \left( ( \mathbf { Z } _ { i } ^ { j } - \mathbf { c } _ { i } ) ^ { \top } \mathbf { u } _ { i } \right) ^ { 2 } , \quad \mathrm { s u b j e c t } \mathrm { t o } \mathbf { u } _ { i } ^ { \top } \mathbf { u } _ { i } = 1 ,
$$

where $\mathbf { Z } _ { i } ^ { j }$ denotes the node representation of $j$ -th neighborhood and $\begin{array} { r } { \mathbf { c } _ { i } = \frac { 1 } { k } \sum _ { j = 1 } ^ { k } \mathbf { Z } _ { i } ^ { j } } \end{array}$ is the center of neighborhoods. To solve Eq. (8), we define the Lagrangian function:

$$
\mathcal { L } ( \mathbf { u _ { i } } , \lambda ) = \sum _ { j = 1 } ^ { k } ( ( \mathbf { Z } _ { i } ^ { j } - \mathbf { c } _ { i } ) \mathbf { u } _ { i } ) ^ { 2 } - \lambda ( \mathbf { u } _ { i } ^ { \top } \mathbf { u } _ { i } - 1 ) ,
$$

Define $\mathbf { Y } = \mathbf { Z } _ { i } - \mathbf { c } _ { i } \mathbf { 1 } ^ { \top }$ . Solving the Karush-Kuhn-Tucker conditions for Eq. (9) shows that the normal vector $\mathbf { u } _ { i }$ corresponds to the eigenvector associated with the smallest eigenvalue of $\mathbf { Y } ^ { \top } \mathbf { Y }$ ; details are provided in Appendix A. Let $\left\{ \lambda _ { 1 } , \ldots , \lambda _ { d ^ { \prime } } \right\}$ and $\{ \pmb { \xi } _ { 1 } , \dots , \pmb { \xi } _ { d ^ { \prime } } \}$ be the eigenvalues and corresponding eigenvectors of $\mathbf { Y } ^ { \top } \mathbf { Y }$ , sorted in descending order. Since $\mathbf { Y } ^ { \top } \mathbf { Y }$ is symmetric and positive semidefinite, we have $\lambda _ { 1 } \geq \cdots \geq \lambda _ { d ^ { \prime } } \geq 0$ and $\pmb { \xi } _ { a } ^ { \top } \pmb { \xi } _ { b } = 0$ for all $a \neq b$ . The $( d ^ { \prime } - 1 )$ - dimensional tangent space at node $i$ is spanned by $\langle \pmb { \xi } _ { 1 } , \dots , \pmb { \xi } _ { d ^ { \prime } - 1 } \rangle$ , and the projections of $i$ ’s $k$ neighbors onto this space form the matrix $\mathbf { O } _ { i } \in \mathbb { R } ^ { k \times ( d ^ { \prime } - 1 ) }$ , defined as:

$$
\mathbf { O } _ { i } = \left[ \mathbf { o } _ { 1 } , \mathbf { o } _ { 2 } , \ldots , \mathbf { o } _ { k } \right] ^ { \top } ,
$$

where each $\mathbf { o } _ { j } \in \mathbb { R } ^ { d ^ { \prime } - 1 }$ corresponds to the projection of $( \mathbf { Z } _ { i } ^ { j } - \mathbf { c } _ { i } )$ onto the tangent space:

$$
\mathbf { o } _ { j } = [ ( \mathbf { Z } _ { i } ^ { j } - \mathbf { c } _ { i } ) \cdot \pmb { \xi } _ { 1 } , \ldots , ( \mathbf { Z } _ { i } ^ { j } - \mathbf { c } _ { i } ) \cdot \pmb { \xi } _ { d ^ { \prime } - 1 } ] .
$$

Then we propose the following proposition:

Proposition 1. By fitting the quadratic hypersurface $\begin{array} { r } { f _ { \Theta } ( \mathbf { o } ) \nu i a \operatorname* { m i n } _ { \Theta } \sum _ { j = 1 } ^ { k } ( \frac { 1 } { 2 } \mathbf { o } _ { j } ^ { \top } \Theta \mathbf { o } _ { j } - t _ { j } ) ^ { 2 } } \end{array}$ , where $t _ { j } = ( \mathbf { Z } _ { i } ^ { j } - \mathbf { Z } _ { i } ) { \cdot } \mathbf { u } _ { i }$ represents the projection along the normal vector, the Gaussian curvature of the class manifold at node $i$ is given by $K ( i ) { = } 2 \mathrm { d e t } ( \mathrm { M a t } ( { \bf Q } ^ { - 1 } { \bf p } ) )$ . Here $\mathbf { Q } { \in } \mathbb { R } ^ { ( d ^ { \prime } - 1 ) ^ { 2 } \times ( d ^ { \prime } - 1 ) ^ { 2 } }$ is a fourth-order tensor expressed as a matrix with entries $\begin{array} { r } { \mathbf { Q } _ { a , b , c , d } = \sum _ { j = 1 } ^ { k } o _ { j a } o _ { j b } o _ { j c } o _ { j d } , } \end{array}$ and $\mathbf { p } \in \mathbb { R } ^ { ( d ^ { \prime } - 1 ) ^ { 2 } }$ is $a$ second-order tensor with entries $\begin{array} { r } { \mathbf { p } _ { a , b } = \sum _ { j = 1 } ^ { k } t _ { j } o _ { j a } o _ { j b } } \end{array}$ . The operator $\operatorname { M a t } ( \cdot )$ reshapes $\mathbf { Q } ^ { - 1 } \mathbf { p }$ into an $( d ^ { \prime } - 1 ) \times ( d ^ { \prime } - 1 )$ matrix, and $\operatorname* { d e t } ( \cdot )$ denotes the determinant operation.

Proposition 1 provides a closed-form expression for the Gaussian curvature at node $i$ , with the proof deferred to Appendix A. However, averaging curvature across all nodes ignores the varying structural roles of individual nodes. In particular, nodes at community boundaries, which serve as bridges for inter-community message passing, have a greater influence on the geometric complexity of class boundaries. To account for this, we reweight each node’s Gaussian curvature using Ricci curvature [56], an edge-based metric that reflects structural connectivity. Lower Ricci curvature values on edges indicate stronger bridging roles, highlighting the corresponding node’s importance. We adopt the Ollivier definition [48], where the Ricci curvature between nodes $( i , j )$ is defined as $\kappa ( i , j ) = 1 - \mathcal { W } ( m _ { i } ^ { \alpha } , m _ { i } ^ { \alpha } ) / \mathcal { D } ( i , j )$ , where $\mathcal { W } ( \cdot , \cdot )$ is the Wasserstein distance of order 1, $\mathcal { D } ( \cdot , \cdot )$ denotes the shortest-path distance, and $m _ { u } ^ { \alpha }$ represents the mass distribution, which is defined as:

$$
\begin{array} { r } { m _ { i } ^ { \alpha } ( j ) = \left\{ \begin{array} { l l } { \alpha , } & { \mathrm { i f ~ } j = i , } \\ { ( 1 - \alpha ) \frac { { \bf A } _ { i j } } { \mathrm { d e g } ( i ) } , } & { \mathrm { i f ~ } j \in \mathcal { N } ( i ) , } \\ { 0 , } & { \mathrm { o t h e r w i s e } , } \end{array} \right. } \end{array}
$$

where $\mathcal { N } ( i )$ denotes the neighbors of node $i$ , $\begin{array} { r } { \deg ( i ) \ = \ \sum _ { j \in \mathcal { N } ( i ) } \mathbf { A } _ { i j } } \end{array}$ , and $\alpha$ is the smoothing parameter and is typically set to 0.5. The strategy for measuring the Ricci curvature of node $i$ is to average the curvatures of its connected edges [9], expressed as $\begin{array} { r } { \kappa ( i ) = \frac { { \bf A } _ { i j } } { \deg ( i ) } \sum _ { j \in { \cal N } ( i ) } \kappa ( i , j ) } \end{array}$ Finally, the Gaussian curvature regularization term, denoted as ${ \mathcal { L } } _ { \mathrm { c u r } }$ , is defined as:

$$
\mathcal { L } _ { \mathrm { c u r } } = \sum _ { c } \sum _ { i \in \mathcal { V } _ { c } } \mathrm { N o r m } ( - \kappa ( i ) ) \cdot | K ( i ) | ,
$$

where $\operatorname { N o r m } ( { \mathord { \cdot } } )$ denotes min-max normalization to $[ 0 , 1 ]$ , and $\mathcal { V } _ { c }$ denotes nodes belonging to class $c$

# 3.3 Class-Wise Manifold Decoupling

Class ambiguity is the third critical factor that contributes to the classification complexity [25, 44]. To preserve the classification complexity reduction property of GC and improve its robustness, it is essential to avoid class ambiguity in the condensed graph, ensuring that the classes remain well-separated with clear decision boundaries. To avoid the class ambiguity arising in condensed graphs under attacks, we propose measuring the overlap between class manifolds by calculating the difference between the sum of the volumes of individual class manifolds and the volume of the entire data manifold. Minimizing this difference defines our class-wise manifold decoupling objective, which can be expressed as follows:

$$
\mathcal { L } _ { \mathrm { s e p } } = \left( \sum _ { c } | \mathcal { M } ( \mathcal { G } _ { c } ^ { \prime } ) | - | \mathcal { M } ( \mathcal { G } ^ { \prime } ) | \right) ^ { 2 } ,
$$

where $| \mathcal { M } ( \mathcal { G } _ { c } ^ { \prime } ) |$ represents the volume of class- $c$ manifold. This approach facilitates sufficient decoupling between class manifolds to mitigate class ambiguity, thereby effectively reducing classification complexity in the condensed graph.

Training Pipeline. We initialize node features in the condensed graph by randomly selecting nonoutlier nodes from the original graph, where outliers are identified based on the Euclidean distances of their features. Other initialization follows [33]. The training loss is as follows:

$$
\mathcal { L } = \mathcal { L } _ { \mathrm { G C } } + \alpha \mathcal { L } _ { \mathrm { d i m } } + \beta \mathcal { L } _ { \mathrm { c u r } } + \gamma \mathcal { L } _ { \mathrm { s e p } } ,
$$

where ${ \mathcal { L } } _ { \mathrm { G C } }$ denotes the loss function of GC backbone, as MRGC is a plug-and-play framework, and $\alpha , \beta , \gamma$ are hyperparameters. Detailed pipeline are in Appendix D.

Complexity Analysis. The Intrinsic Dimension Manifold Regularization Module requires $\mathcal { O } ( n ^ { \prime } d ^ { \prime } +$ $( d ^ { \prime } ) ^ { 3 } { \bar { ) } }$ operations. The Curvature-Aware Manifold Smoothing consists of two parts: Gaussian curvature computation, with a complexity of $\mathcal { O } ( n ^ { \prime } ( ( d ^ { \prime } ) ^ { 6 } + k ) )$ , and Ricci curvature computation, which requires $\mathcal { O } ( ( n ^ { \prime } ) ^ { 2 } )$ operations. The Class-Wise Manifold Decoupling Module has a complexity of $\mathcal { O } \bar { ( } c ( d ^ { \prime } ) ^ { 3 } )$ , where $c$ denotes the number of classes. It is worth noting that the practical computational cost remains efficient because $n ^ { \prime }$ , the number of nodes in the condensed graph, is small by design. Additionally, we apply PCA [11] to reduce the feature dimensionality before computing the regularization terms, ensuring that $d ^ { \prime }$ stays manageable. Details are provided in Appendix D.
