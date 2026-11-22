# 3.1 Overview of HSAN

## Figure caption (what the figure must convey)

Figure 1: Overview of the HSAN framework, showing the hierarchical semantic scene graph, optimal transport-based planning, and graph-aware control modules.

## Method section

# 3.1 Overview of HSAN

As illustrated in Figure 1, HSAN comprises three main modules: (1) Hierarchical Semantic Scene Graph Construction, (2) Optimal Transport-Based Topological Planning, and (3) Graph-Aware Low-Level Control. At each decision step $t$ , the scene graph module constructs a multi-level representation of the environment, capturing objects, regions, and zones. The topological planner uses optimal transport to select a long-term goal node, generating a high-level path. The low-level controller executes this path using a sequence of actions, guided by a graph-aware policy. The process iterates until the agent reaches the target or exceeds the maximum steps.

Figure 1: Overview of the HSAN framework, showing the hierarchical semantic scene graph, optimal transport-based planning, and graph-aware control modules.

# 3.2 Hierarchical Semantic Scene Graph Construction

To enable robust scene understanding, we construct a hierarchical semantic scene graph $\mathcal { G } _ { t } = ( \mathcal { N } _ { t } , \mathcal { E } _ { t } )$ at each step $t$ , where $\mathcal { N } _ { t }$ represents nodes (objects, regions, zones) and $\mathcal { E } _ { t }$ denotes edges encoding spatial and semantic relationships. The graph is built in a bottom-up manner, inspired by cognitive hierarchical models of spatial reasoning Kuipers [2000].

Object-Level Representation. At the lowest level, we extract object instances from the panoramic observation ${ \mathcal { O } } _ { t }$ using a pre-trained semantic segmentation model, Grounded-SAM Liu et al. [2023], Kirillov et al. [2023]. For each detected object $o _ { i }$ , we compute its 3D coordinates $( x _ { i } , y _ { i } , z _ { i } )$ by projecting depth information onto the global coordinate system using the agent’s pose $\mathcal { P } _ { t }$ . A VLM (e.g., LLaVA-Onevision Li et al. [2024b]) generates a textual description $d _ { i }$ , including category, attributes, and functionality (e.g., “wooden chair near a window”). Each object node $n _ { i } \in \mathcal N _ { t }$ is represented as a tuple $( x _ { i } , y _ { i } , z _ { i } , d _ { i } , f _ { i } )$ , where $f _ { i } \in \mathbb { R } ^ { D }$ is the visual feature extracted by a SigLIP encoder Zhai et al. [2023].

Region-Level Aggregation. Objects are grouped into regions based on spatial proximity and semantic coherence. We define a region as a set of objects within a geodesic distance threshold $\delta = 1 . 5 \mathrm { m }$ . To cluster objects, we use spectral clustering on a similarity graph, where edge weights are defined by a Gaussian kernel:

$$
w _ { i j } = \exp \left( - \frac { \| \mathbf { p } _ { i } - \mathbf { p } _ { j } \| _ { 2 } ^ { 2 } } { 2 \sigma ^ { 2 } } - \lambda \cdot \sin ( d _ { i } , d _ { j } ) \right) ,
$$

where $\mathbf { p } _ { i } = \left( x _ { i } , y _ { i } , z _ { i } \right)$ , $\sin ( d _ { i } , d _ { j } )$ is the cosine similarity of textual embeddings, $\sigma = 0 . 5$ , and $\lambda = 0 . 2$ . The spectral clustering algorithm minimizes the normalized cut of the graph, producing region nodes $r _ { k } \in \mathcal N _ { t }$ , each associated with a centroid $\mathbf { c } _ { k }$ , a aggregated description $d _ { k }$ , and a feature vector $\begin{array} { r } { f _ { k } = \frac { 1 } { \left| \boldsymbol { r } _ { k } \right| } \sum _ { i \in \boldsymbol { r } _ { k } } f _ { i } } \end{array}$ .

Zone-Level Integration. Regions are further aggregated into zones (e.g., kitchen, bedroom) using a connectivity-based algorithm. We initialize a zone with the region node of highest connectivity (based on the number of adjacent navigable nodes in the environment). A VLM evaluates adjacent regions to determine if they belong to the same zone by comparing their descriptions and spatial layout. The zone node $z _ { m } \in \mathcal { N } _ { t }$ is represented by a centroid $\mathbf { c } _ { m }$ , a description $d _ { m }$ (e.g., “modern kitchen with appliances”), and a feature fm = 1|z | $\begin{array} { r } { f _ { m } = \frac { 1 } { | z _ { m } | } \sum _ { k \in z _ { m } } f _ { k } } \end{array}$ . Edges $\mathcal { E } _ { t }$ connect nodes across levels based on containment (e.g., object to region, region to zone) and spatial proximity.

Graph Update. At each step, new observations are integrated into $\mathcal { G } _ { t }$ . We use a localization function $\mathcal { F } _ { L }$ to match new nodes to existing ones based on Euclidean distance and feature similarity. If $\| \mathbf { p } _ { \mathrm { n e w } } - \mathbf { p } _ { i } \| _ { 2 } < \gamma$ and $\sin ( f _ { \mathrm { n e w } } , f _ { i } ) > \tau$ , the existing node is updated; otherwise, a new node is added. This ensures the graph remains compact and accurate.

# 3.3 Optimal Transport-Based Topological Planning

To select long-term navigation goals, we formulate the planning problem as an optimal transport (OT) task, which balances semantic relevance to the instruction and spatial accessibility. Let $\mathcal { N } _ { t } ^ { g ^ { - } } \subset \mathcal { N } _ { t }$ be the set of ghost nodes (unexplored but observed) and the stop node. We aim to select a goal node $n ^ { * } \in \mathcal { N } _ { t } ^ { g }$ that minimizes the navigation cost while aligning with $\mathcal { T }$ .

Semantic Relevance Scoring. For each ghost node $n _ { i } \in \mathcal { N } _ { t } ^ { g }$ , we compute a semantic relevance score $s _ { i }$ with respect to the instruction $\mathcal { T }$ . The instruction is encoded into a sequence of embeddings $\mathbf { W } = \{ \mathbf { w } _ { 1 } , \ldots , \mathbf { w } _ { L } \}$ using a pre-trained text encoder Kenton and Lee [2019]. The node description $d _ { i }$ is similarly encoded into $\mathbf { d } _ { i }$ . The relevance score is:

$$
s _ { i } = \operatorname* { m a x } _ { j = 1 , \ldots , L } \frac { \mathbf { w } _ { j } ^ { \top } \mathbf { d } _ { i } } { \left\| \mathbf { w } _ { j } \right\| \left\| \mathbf { d } _ { i } \right\| } .
$$

This score captures the maximum alignment between the instruction and the node’s semantic context.

Spatial Accessibility. The spatial cost of reaching node $n _ { i }$ is defined as the geodesic distance $\mathrm { d i s t } ( n _ { i } , \mathcal { P } _ { t } )$ on the navigable mesh, approximated using Dijkstra’s algorithm on a discretized grid derived from the depth observations. To account for exploration efficiency, we introduce an exploration penalty $\rho _ { i }$ , set to 0 for nodes adjacent to unexplored areas (frontier nodes) and 1 otherwise.

Optimal Transport Formulation. We model the goal selection as an OT problem between two probability distributions: a uniform distribution over ghost nodes µ = 1|N g| $\begin{array} { r } { \mu = \frac { 1 } { | \mathcal { N } _ { t } ^ { g } | } \sum _ { i = 1 } ^ { | \mathcal { N } _ { t } ^ { g } | } \delta _ { n _ { i } } } \end{array}$ | δni and a target distribution $\nu$ biased toward semantically relevant nodes. The cost matrix $\dot { \mathbf { C } } \in \mathbb { R } ^ { | \mathcal { N } _ { t } ^ { g } | \times | \mathcal { N } _ { t } ^ { g } | }$ is defined as:

$$
C _ { i j } = \left\{ \begin{array} { l l } { \operatorname { d i s t } ( n _ { i } , \mathcal { P } _ { t } ) + \alpha \cdot \rho _ { i } - \beta \cdot s _ { i } } & { \mathrm { i f ~ } i = j , } \\ { \infty } & { \mathrm { o t h e r w i s e } } \end{array} \right.
$$

where $\alpha = 0 . 5$ , $\beta = 1 . 0$ . The OT problem seeks a transport plan $\mathbf { T }$ minimizing:

$$
\operatorname* { m i n } _ { \mathbf { T } } \langle \mathbf { C } , \mathbf { T } \rangle \quad \mathrm { s . t . } \quad \mathbf { T 1 } = \mu , \quad \mathbf { T } ^ { \top } \mathbf { 1 } = \nu , \quad \mathbf { T } \geq 0 ,
$$

where $\langle \cdot , \cdot \rangle$ denotes the Frobenius inner product. We solve this using the Sinkhorn algorithm Cuturi [2013], which efficiently computes the optimal transport plan. The goal node $n ^ { * }$ is selected as:

$$
n ^ { * } = \arg \operatorname* { m a x } _ { i } T _ { i i } ,
$$

where $T _ { i i }$ represents the mass transported to node $n _ { i }$ . The OT framework ensures a balance between semantic alignment and spatial efficiency, as proven by the following theorem.

Theorem 3.1 (Optimality of Goal Selection). The OT-based goal selection minimizes the expected navigation cost under a semantic relevance constraint, provided the cost matrix $\mathbf { C }$ is lower semicontinuous and the distributions $\mu , \nu$ are absolutely continuous with respect to the Lebesgue measure.

Proof. By Kantorovich’s duality Villani [2008], the OT problem is equivalent to finding potentials $\phi , \psi$ such that:

$$
\operatorname* { s u p } _ { \phi , \psi } \int \phi d \mu + \int \psi d \nu \quad \mathrm { s . t . } \quad \phi ( x ) + \psi ( y ) \leq C ( x , y ) .
$$

Since $\mathbf { C }$ is diagonal (i.e., $C _ { i j } = \infty$ for $i \neq j$ ), the transport plan $\mathbf { T }$ is also diagonal, and the problem reduces to a weighted assignment. The Sinkhorn algorithm converges to the unique optimal solution under the given conditions, ensuring that the selected node $n ^ { * }$ minimizes the cost $C _ { i i }$ while satisfying the semantic constraint encoded in $\nu$ . Absolute continuity ensures the existence of a unique transport plan. □

Once $n ^ { * }$ is selected, a topological path $\mathcal { P } _ { t } = \{ p _ { 1 } , . . . , p _ { M } \}$ is computed using Dijkstra’s algorithm on $\mathcal { G } _ { t }$ .

# 3.4 Graph-Aware Low-Level Control

The control module translates the topological path $\mathcal { P } _ { t }$ into a sequence of low-level actions. We employ a graph-aware reinforcement learning (RL) policy $\pi _ { \theta }$ , trained to navigate to subgoal nodes while avoiding obstacles.

Policy Architecture. The policy takes as input the current observation ${ \mathcal { O } } _ { t }$ , the agent’s pose $\mathcal { P } _ { t }$ , and the subgraph $\mathcal G _ { t } ^ { s } \subset \mathcal G _ { t }$ centered around the current node. The subgraph is encoded using a Graph Convolutional Network (GCN) Kipf and Welling [2017], producing node embeddings $\mathbf { h } _ { i }$ . The observation is processed by a SigLIP encoder to yield visual features $\mathbf { v } _ { t }$ . The state representation is:

$$
\mathbf { s } _ { t } = [ \mathbf { v } _ { t } ; \mathrm { m e a n } ( \{ \mathbf { h } _ { i } \} ) ; \mathcal { P } _ { t } ; \mathbf { p } _ { \mathrm { n e x t } } ] ,
$$

where $\mathbf { p } _ { \mathrm { n e x t } }$ is the position of the next subgoal in $\mathcal { P } _ { t }$ . A multi-layer perceptron outputs action probabilities $\pi _ { \boldsymbol { \theta } } \big ( a _ { t } | \mathbf { s } _ { t } \big )$ .

Training. The policy is trained using Proximal Policy Optimization (PPO) Schulman et al. [2017a] with a reward function:

$$
r _ { t } = \left\{ \begin{array} { l l } { 1 . 0 } & { \mathrm { i f ~ s u b g o a l ~ r e a c h e d , } } \\ { - 0 . 0 1 \cdot \mathrm { d i s t } ( \mathcal { P } _ { t } , p _ { \mathrm { n e x t } } ) } & { \mathrm { o t h e r w i s e , } } \\ { - 1 . 0 } & { \mathrm { i f ~ c o l l i s i o n ~ o c c u r s . } } \end{array} \right.
$$

The GCN is pre-trained on the Matterport3D graph dataset to predict node connectivity, enhancing its ability to capture topological relationships.

Obstacle Avoidance. To handle collisions, we implement a “Tryout” heuristic similar to Luo et al. [2022]. If a FORWARD accion results in no movement, the agent tries alternative headings in $\{ - 9 0 ^ { \circ } , - 6 0 ^ { \circ } , \ldots , 9 0 ^ { \circ } \}$ until progress is made or all options are exhausted.

# 3.5 Training and Inference

Pre-Training. The VLM and GCN are pre-trained on the Matterport3D dataset. The VLM is fine-tuned for object description generation using a contrastive loss on image-text pairs. The GCN is pre-trained to predict edge existence in navigation graphs.

Fine-Tuning. The full HSAN model is fine-tuned on VLN-CE datasets (e.g., R2R-CE, RxR-CE) using a student-forcing approach Krantz et al. [2020]. The loss function combines the OT-based planning loss and the RL policy loss:

$$
\mathcal { L } = \mathbb { E } _ { t } \left[ - \log p ( a _ { t } ^ { * } | \mathcal { G } _ { t } , \mathcal { T } ) + \lambda _ { \mathrm { R L } } \cdot \mathcal { L } _ { \mathrm { P P O } } \right] ,
$$

where $a _ { t } ^ { * }$ is the teacher action from an expert demonstrator, and $\lambda _ { \mathrm { R L } } = 0 . 1$ .

Inference. During testing, HSAN iteratively constructs the scene graph, selects goals via OT, and executes actions using the RL policy. The episode terminates if the STOP action is triggered or the maximum steps (15 for R2R-CE, 25 for RxR-CE) are exceeded.
