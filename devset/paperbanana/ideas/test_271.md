# 3.2 Network overview

## Figure caption (what the figure must convey)

Figure 1: The proposed mesh movement network.

## Method section

# 3.2 Network overview

The proposed UGM2N is illustrated in Fig. 1. The model takes the initial mesh with solution as input, and node patches are constructed from all mesh nodes, with input features generated using flow field variables. The coordinates of mesh nodes within each patch are normalized to $[ 0 , 1 ] \times [ 0 , \bar { 1 ] }$ via 0-1 normalization, then encoded through node and edge encoders to obtain embeddings. These embeddings are processed by multiple deform blocks and a node decoder, producing adapted node coordinates for each patch, which are denormalized to restore the original mesh. The flow field features of the updated mesh are obtained through Delaunay Triangulation-based interpolation on the original mesh, and the adapted mesh serves as the initial input for the next iteration, with the process repeating for a maximum of $E$ epochs.

Figure 1: The proposed mesh movement network.

Node patches. Inspired by vision Transformers [11], the proposed model processes individual mesh node patches, unlike M2N or UM2N, which take the entire mesh as input. This patch-based approach significantly improves local feature representation while maintaining computational efficiency and scalability, mirroring the local optimization principles employed in mesh smoothing techniques.

In each adaptive epoch, the input consists of an initial mesh with a flow field solution, denoted as $\mathcal { M } = \{ \mathcal { V } , \mathbf { \bar { U } } , \mathcal { E } \}$ , where $\mathcal { V } = \{ \mathbf { x } _ { 1 } , \dotsc , \mathbf { x } _ { N } \}$ represents node coordinates, $\mathcal { E }$ denotes connectivity, and $\mathbf { U } = \{ \mathbf { u } _ { 1 } , \dots , \mathbf { u } _ { N } \}$ contains flow variables on the nodes. A node patch ${ \mathcal { P } } _ { i } = \{ \mathbf { X } _ { i } , { \mathcal { E } } _ { i } \}$ is defined as the node itself, its first-order neighbors, and their connections (excluding inter-neighbor connections). Patch normalization scales nodes to a unit square, reducing learning difficulty and accommodating varying mesh sizes. It is worth noting that normalization does not introduce additional computational overhead, as it can be efficiently implemented using vectorized operations.

The flow field features are incorporated into the patch features using a mesh density function derived from the Hessian matrix:

$$
\begin{array} { r l } & { M ( \mathbf { x } _ { i } ) = \left( 1 + \alpha \frac { \left\| \mathbf { H } ( u _ { i } ) \right\| } { \operatorname* { m a x } _ { j } \left\| \mathbf { H } ( u _ { j } ) \right\| } \right) I , } \\ & { m ( \mathbf { x } _ { i } ) = 1 + \alpha \frac { \left\| \mathbf { H } ( u _ { i } ) \right\| } { \operatorname* { m a x } _ { j } \left\| \mathbf { H } ( u _ { j } ) \right\| } , } \end{array}
$$

where $\alpha$ is a constant, $u _ { i } = \| \mathbf { u } _ { i } \| _ { 2 }$ , $I$ is the identity matrix, and $\| \mathbf { H } ( u _ { i } ) \|$ is the Frobenius norm of the Hessian. The scalar $m ( \mathbf { x } _ { i } )$ is concatenated with node coordinates (yielding a 3D input for 2D meshes) as the model’s input.

Mesh coordinate computation based on Graph Transformer model. The adapted node coordinates are computed using a lightweight model. Node and edge features (central-to-neighbor coordinate vectors) are first encoded via dedicated MLP encoders, followed by $L$ deform blocks for graph feature extraction. We employ a residual-connected Graph Transformer [36] in each block, proving effective despite its simplicity. The adapted patch coordinates are then computed through the node MLP decoder, and the centering mesh node within each patch (the pink node in Fig. 1) is denormalized to the original mesh space through vectorized operations. For boundary nodes, we ignore them and do not perform adaptation, since the output coordinates are unlikely to lie precisely on the boundary.

Iterative mesh adaptation with dynamic termination. Inspired by iterative mesh smoothing, multiepoch mesh adaptation is employed to progressively refine node distribution during inference2, the Hessian norm values are updated between epochs via Delaunay triangulation-based interpolation from original to adapted nodes, providing initialization for subsequent adaptations. While this process could theoretically continue indefinitely, convergence is not guaranteed and mesh validity may degrade (see App. B.2 for discussions). A fixed epoch count would limit optimization capability; instead, we propose a metric-based adaptive strategy that dynamically determines termination based on optimization progress. This approach will be detailed following the presentation of our unsupervised loss function.

# 3.3 M-Uniform loss

Unlike existing methods, which adopted supervised loss functions to align predicted meshes with reference meshes, our approach addresses two key challenges in practical applications: (1) the frequent unavailability of high-quality reference meshes, especially for multi-physics or geometrically complex problems, and (2) the poor zero-shot generalization to novel PDE types beyond the training distribution. These limitations motivate our development of an unsupervised adaptation method.

As introduced in the Section 3.1, enforcing the mesh equidistribution condition offers a novel approach. Eq. 1 requires that the integral of $m ( \mathbf { x } )$ over any mesh element $K$ be constant. However, since $m ( \mathbf { x } )$ is only known at mesh nodes, exact integration is infeasible. We thus relax the strict $M$ -Uniform condition to an approximate $M$ -uniform condition:

$$
\begin{array} { c } { \displaystyle { \int _ { K } m _ { K } d { \bf x } = m _ { K } | K | = \frac { \sigma _ { h } } { N _ { e } } , \forall K \in \mathcal { M } , } } \\ { \displaystyle { m _ { K } = \sqrt { \operatorname* { d e t } ( M _ { K } ) } , M _ { K } = \frac { 1 } { | K | } \int _ { K } M ( { \bf x } ) d { \bf x } , } } \end{array}
$$

where $| K |$ represents the volume of the mesh element $K$ and $\sigma _ { h }$ is a constant. Here, $M _ { K }$ is approximated via nodal averages: for a triangular element $K$ with nodes $K _ { 1 } , K _ { 2 } , K _ { 3 }$ , $M _ { K } =$ $\begin{array} { r } { \frac { 1 } { 3 } \sum _ { j = 1 } ^ { 3 } M ( \mathbf { x } _ { K _ { j } } ^ { \prime } ) } \end{array}$ (note that $M ( \mathbf { x } ^ { \prime } )$ require interpolation to obtain), where $\mathbf { x } _ { i } ^ { \prime }$ is the adapted position of node $i$ output by the model. Together with Eq. 2 and 3, we can obtain $\begin{array} { r } { m _ { K } = \frac 1 3 \sum _ { j = 1 } ^ { 3 } m ( \mathbf { x } _ { K _ { j } } ^ { \prime } ) } \end{array}$ Building upon these foundations, we can define a metric function for element $K$ :

$$
{ \mathcal { L } } _ { K } = m _ { K } | K | .
$$

Let $K _ { l } ^ { i }$ be the mesh element $l$ in the patch of mesh node $i$ . Rewriting Eq. 4 in terms of the local mesh node $i$ , we require that $\mathcal { L } _ { K _ { l } ^ { i } }$ be as uniform as possible around mesh node $i$ . We measure the variation in $\mathcal { L } _ { K _ { l } ^ { i } }$ among different mesh elements using a variance-based loss function:

$$
\mathcal { L } _ { \mathrm { v a r } } \left( \mathcal { P } _ { i } \right) = \frac { 1 } { N _ { i } } \sum _ { l = 1 } ^ { N _ { i } } \left( \mathcal { L } _ { K _ { l } ^ { i } } - \overline { { \mathcal { L } _ { K _ { l } ^ { i } } } } \right) ^ { 2 } ,
$$

where $N _ { i }$ is the number of mesh elements in the patch $\mathcal { P } _ { i }$ , and $\overline { { \mathcal { L } _ { K _ { l } ^ { i } } } } = \textstyle \frac { 1 } { N _ { i } } \sum _ { l = 1 } ^ { N _ { i } } \mathcal { L } _ { K _ { l } ^ { i } }$ . Then, the proposed M-Uniform loss function can be writen as:

$$
\begin{array} { r } { \mathcal { L } _ { M } \left( \theta \right) = \lambda \mathbb { E } _ { i \in \{ 1 , \dots , N \} } \mathcal { L } _ { \mathrm { v a r } } \left( \mathcal { P } _ { i } \right) , } \end{array}
$$

where $\theta$ is the model parameters, and $\lambda = 1 0 0$ is a scaling constant. This approach shares conceptual similarities with PINNs, where local constraints—residual conditions in PINNs and the M-Uniform condition here—guide the learning process. By enforcing mesh equidistribution condition at the node level, the model can adapt mesh node positions without supervised data, ensuring generalization to arbitrary adaptive scenarios. Crucially, unlike existing adaptive methods (e.g., M2N or UM2N), training does not require the full mesh as input. Instead, it can be trained on individual mesh nodes. For example, during mini-batch training, we can sample a subset of mesh nodes from the mesh and achieve efficient training through graph batching3. Moreover, this approach further reduces the required amount of data, as the number of data samples is proportional to the number of mesh nodes rather than the number of meshes.

During iterative mesh adaptation, we compute the global uniformity metric $\mathcal { L } _ { \mathrm { v a r } } \left( \mathcal { M } ^ { \prime } \right)$ over the entire adapted mesh $\mathcal { M } ^ { \prime }$ after each epoch to assess equidistribution compliance:

$$
\mathcal { L } _ { \mathrm { v a r } } \left( \mathcal { M } ^ { \prime } \right) = \frac { 1 } { N _ { e } } \sum _ { l = 1 } ^ { N _ { e } } \left( \mathcal { L } _ { K _ { l } } - \overline { { \mathcal { L } _ { K _ { l } } } } \right) ^ { 2 } ,
$$

where $N _ { e }$ is the number of mesh elements in $\mathcal { M } ^ { \prime }$ , and $\begin{array} { r } { \overline { { \mathcal { L } _ { K _ { l } } } } = \frac { 1 } { N _ { e } } \sum _ { l = 1 } ^ { N _ { e } } \mathcal { L } _ { K _ { l } } } \end{array}$ . The model stops the iterative mesh adaptation when $\mathcal { L } _ { \mathrm { v a r } } \left( \mathcal { M } ^ { \prime } \right)$ no longer decreases. During inference, we set a fixed upper limit for the number of iterations—specifically, we set the maximum number of mesh adaptation epochs as 10. The full adaptation algorithm is detailed in App. B.1, and the theoretical analysis of the effectiveness of the loss function to optimize mesh distribution is provided in App. B.2.
