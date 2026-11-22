# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Main framework of OrderMind. OrderMind captures spatially-aware manipulation ordering representations that encode both object-object relationships and object-manipulator interactions in cluttered environments. The spatial context understanding module aggregates spatial information from local geometry, while the temporal priority structuring module integrates local object features with global scene context. OrderMind predicts the manipulation priority for each object, and by sorting these priorities, we can obtain the manipulation order.

## Method section

# 3 Methodology

As illustrated in Fig. 2, we propose OrderMind, a unified framework for learning spatial-aware manipulation ordering in cluttered scenes. OrderMind integrates scene comprehension with manipulation ordering, enabling robots to perform real-time manipulation ordering in cluttered environments. This section describes how we define order-aware representation (Sec. 3.1), how to learn the spatial-aware manipulation ordering (Sec. 3.2), and how to construct reliable order annotations (Sec. 3.3).

# 3.1 Problem Formulation

We define the manipulation ordering challenge as learning a mapping $f : \mathcal { T } \times \mathrm { S E } ( 3 )  \mathcal { O }$ , where $\mathcal { T } \subset \mathbb { R } ^ { H \times W \times 4 }$ denotes the space of RGB-D images, SE(3) represents the pose space of the robotic end-effector, and $\mathcal { O } = \{ \mathbf { O } , \Sigma \}$ . The output $\mathcal { O }$ comprises two key components: a set of object representations $\mathbf { O } = \{ \mathbf { o } _ { 1 } , \mathbf { o } _ { 2 } , \ldots , \mathbf { o } _ { n } \}$ , and a manipulation sequence $\boldsymbol { \Sigma } \stackrel { - } { = } \{ \sigma _ { 1 } , \sigma _ { 2 } , . . . , \sigma _ { n } \}$ that defines the operational priority order.

Each object representation $\mathbf { o } _ { i }$ integrates both intrinsic attributes such as extent and category, and extrinsic attributes such as position and orientation, collectively capturing the spatial context necessary for reasoning about manipulation order. The model assigns each object a continuous priority score $s _ { i } \in \mathbb { R }$ based on these spatial-aware representations, and the sequence $\Sigma$ is derived by sorting these scores. This approach enables fine-grained differentiation between manipulation priorities rather than simple ordinal rankings, particularly valuable when certain objects require significantly higher operational precedence.

Figure 2: Main framework of OrderMind. OrderMind captures spatially-aware manipulation ordering representations that encode both object-object relationships and object-manipulator interactions in cluttered environments. The spatial context understanding module aggregates spatial information from local geometry, while the temporal priority structuring module integrates local object features with global scene context. OrderMind predicts the manipulation priority for each object, and by sorting these priorities, we can obtain the manipulation order.

# 3.2 Spatial-Aware Manipulation Ordering

To support optimal prediction of manipulation order, we design both a spatial context understanding module and a temporal priority structuring module, which tightly integrate spatial-aware arrangements and manipulation ordering.

Spatial Context Understanding. Occlusions and inter-object support in cluttered scenes make it necessary to reason about spatial and physical relationships rather than visual appearance alone. To enable accurate manipulation ordering in cluttered environments, we focus on extracting spatial-aware representations that capture both local and global scene structure. We represent each object using its 3D bounding box center and associated intrinsic and extrinsic attributes. The intrinsic attributes describe inherent properties such as semantic class and physical extent, while the extrinsic ones define the object’s pose in the world coordinate system. The object centers collectively form a sparse point cloud representing the 3D scene layout. Based on this point cloud, we construct a spatial graph where nodes correspond to objects and edges reflect geometric proximity.

To model inter-object spatial dependencies, we apply a $\mathbf { k }$ -Nearest Neighbors strategy to build a localized spatial graph around each object. As shown in Fig. 3, we treat the center point of each object as a vertex in the graph and connect each object to its neighbors with an edge. Each vertex in this graph incorporates both intrinsic and extrinsic attributes. For each center $p _ { j }$ , messages from its spatial neighbors $\mathcal { N } _ { k } ( i )$ are aggregated to form spatial-aware features that encode local geometric structure, as described in Equation 1:

$$
\mathrm { F u s i o n } \left( f _ { i } , f _ { j } \right) = \mathcal { M } ( \mathrm { L i n e a r } ( \mathrm { C o n c a t e } ( f _ { i } , f _ { j } - f _ { i } ) ) ) , \quad \forall p _ { j } \in \mathcal { N } _ { k } ( i ) ,
$$

This design captures how physical proximity and spatial alignment influence the feasibility of manipulation actions. In line with PointNet-style architectures [40, 41], feature aggregation is performed using max pooling $\mathcal { M }$ across neighborhoods to produce compact object-level embeddings.

In addition to object-object interactions, we model the spatial relationship between each object and the robot. This is encoded by computing the relative transformation between each object’s pose and the end-effector’s current state, providing important cues for operational accessibility. These robot-centric features are integrated into the object representation to further refine the spatial-aware embedding. By jointly encoding object geometry, visual cues, and robot-relative spatial structure, our method constructs a rich spatial-aware representation that supports effective manipulation ordering in cluttered environments.

Figure 3: Details of Spatial Context Understanding Module. A spatial graph is constructed from object-centric point clouds to capture scene layout in cluttered environments. Local geometric structure is extracted using a $\mathrm { k }$ -Nearest Neighbors strategy, and spatial-aware features are aggregated through neighborhood pooling to support manipulation ordering.

Temporal Priority Structuring. Once spatial-aware features are extracted, the model transitions from structural perception to manipulation-oriented ordering by learning to prioritize objects according to their contextual importance. To this end, we design an attention mechanism to dynamically integrate object-specific information with scene-level cues.

Firstly, a set of object ordering tokens extracted from the image encoder is aggregated via global max pooling to form a high-level scene representation, denoted as $G$ . This global context encodes the layout of the scene, capturing occlusion patterns, object stacking, and spatial symmetry. Each object token $Q$ is then refined through self-attention, which incorporates inter-object interactions and aligns the object tokens with one another. Formally, the attention flow is defined as:

$$
[ Q ^ { \prime } , G ]  \mathrm { S e l f - A t t n } ( [ Q , G ] ) , \qquad Q ^ { \prime \prime }  \mathrm { C r o s s - A t t n } ( Q ^ { \prime } , [ G , F ] , [ G , F ] ) ,
$$

where $[ \cdot , \cdot ]$ denotes the concatenate operation, $F$ denotes the original visual features and $Q ^ { \prime }$ represents updated object embeddings after intra-token refinement. Secondly, the cross-attention module allows each object token to query both the global context $G$ and its associated visual representation $F ^ { \prime }$ , enabling the model to extract manipulation-relevant cues while maintaining spatial coherence. Finally, the ordering token are decoded into a set of priority scores, which represent the manipulation priority for each object under the current spatial layout.

The output $Q ^ { \prime \prime }$ encodes spatial-aware priority for each object, implicitly modeling manipulation priority under geometric and physical constraints. By leveraging structured attention, our method enforces consistency between local feasibility and global accessibility, resulting in manipulation orderings that are both spatially grounded and temporally executable.

Preferential Order Alignment. To model spatial-aware manipulation ordering from supervision in the form of discrete annotated orders, we first align predicted and ground-truth objects via bipartite matching. Let $o$ and $\hat { o }$ denote ground-truth and predicted objects, respectively. We formulate the assignment using the Hungarian algorithm, where object similarity serves as the matching cost $\hat { \sigma } = \underset { \sigma } { \arg \operatorname* { m i n } } \sum _ { i = 1 } ^ { N } \mathcal { L } _ { \mathrm { h u n g a r i a n } } \left( o _ { i } , \hat { o } _ { \sigma ( i ) } \right)$ . When the object correspondence $\hat { \sigma }$ established, we align the prediction of ordering preference with ground truth order by comparing pairwise relations. Instead of directly predicting discrete ranks, the model learns to produce continuous scores $\hat { s }$ to implicitly align sorted order with the annotated order. The objective is expressed as follows:

$$
\mathcal { L } _ { \mathrm { o r d e r } } = \sum _ { j = 1 } ^ { N } \sum _ { k = 1 } ^ { N } w _ { j k } \cdot \mathbb { 1 } _ { \{ o _ { j } < o _ { k } \} } \log \left( 1 + \exp \left( \hat { s } _ { \hat { \sigma } ( k ) } - \hat { s } _ { \hat { \sigma } ( j ) } \right) \right) ,
$$

where $w _ { j k } = \log ( 1 + | o _ { j } - o _ { k } | )$ is a logarithmic weighting term that emphasizes ordering consistency for object pairs with large ground-truth rank differences.

This formulation allows the model to infer object priority through relative comparisons in the score space, rather than committing to exact rank values. The transition from discrete index annotations to continuous score predictions enables the model to capture more reasonable preferences in manipulation order, especially in cases where certain objects dominate the ordering due to spatial accessibility or structural dependencies. By sorting these predicted scores, the final output ordering naturally aligns with spatial constraints and task demands.

# 3.3 Spatial Priors Order Labeling

Learning spatial-aware manipulation ordering relies on well-structured annotations that reflect object interaction priorities in cluttered environments. In our framework, these manipulation orders are generated by a VLM [42]. To enhance the quality and consistency of these labels, we introduce two spatial priors to serve as auxiliary signals during the generation process. These priors influence how the large model interprets spatial relationships, ensuring that the predicted orderings align with common physical and operational patterns observed in cluttered scenes.

Independence Prior. This prior encourages the early manipulation of objects that are spatially separated from others on the horizontal plane. In cluttered environments, such independent objects can be accessed more safely, as their removal is unlikely to cause physical interference with neighboring items. For each object $\mathbf { o } _ { i } \in \mathbf { O }$ , we compute its projected area $A _ { i }$ by projecting its 3D bounding box onto the horizontal support surface. The pairwise distance between two objects is defiined as $d ( A _ { i } , A _ { j } ) = \operatorname* { i n f } \{ \| p _ { i } - p _ { j } \| _ { 2 } \mid p _ { i } \in A _ { i }$ , $p _ { j } \in A _ { j } \}$ . An object is considered spatially independent when the minimum distance from $A _ { i }$ to all other $A _ { j }$ is no less than a threshold $\tau$ , which is selected based on the size of the suction end-effector and a required safety margin:

$$
I _ { \mathrm { i n d e p } } ( \mathbf { o } _ { i } , \mathbf { O } ) = \left\{ { \begin{array} { l l } { 1 , } & { { \mathrm { i f } } \displaystyle \operatorname* { m i n } _ { j \neq i } d ( A _ { i } , A _ { j } ) \geq \tau } \\ { 0 , } & { { \mathrm { o t h e r w i s e } } } \end{array} } \right. ,
$$

where objects satisfying this condition are generally safe to manipulate first, providing useful spatial cues for generating physically consistent manipulation order labels.

Local Optimality Prior. This prior captures vertical accessibility by identifying objects that are not occluded from above. In cluttered environments, vertical stacking is frequent, and selecting objects from the top layers helps avoid disturbing other items and maintains the scene’s stability. For object $\mathbf { o } _ { i } \in \mathbf { O }$ and its 3D bounding box $B _ { i }$ , we define $z _ { \operatorname* { m a x } } ( \mathbf { o } _ { i } ) = \operatorname* { s u p } \left\{ z \mid ( x , y , z ) \in B _ { i } \right\}$ as the height of its topmost point. The volume above $\mathbf { o } _ { i }$ is defined as the upward extension of its projected area:

$$
V _ { \mathrm { a b o v e } } ( \mathbf { o } _ { i } ) = \left\{ ( x , y , z ) \in \mathbb { R } ^ { 3 } \mid ( x , y ) \in A _ { i } \land z > z _ { \operatorname* { m a x } } ( \mathbf { o } _ { i } ) \right\} .
$$

An object is locally optimal when no other object intersects with this vertical space:

$$
I _ { \mathrm { t o p m o s t } } ( \mathbf { o } _ { i } , \mathbf { O } ) = \left\{ \begin{array} { l l } { 1 , } & { \mathrm { i f } \forall k \neq i , B _ { k } \cap V _ { \mathrm { a b o v e } } ( \mathbf { o } _ { i } ) = \emptyset } \\ { 0 , } & { \mathrm { o t h e r w i s e } } \end{array} \right. ,
$$

where objects that satisfy this criterion are likely to be directly accessible from above. This prior provides useful spatial context to help the model generate orders that respect scene stability and reduce structural disruption during manipulation.
