# 3.4 Meta Neural Graph Operator Decoder

## Figure caption (what the figure must convey)

Figure 3: MaNGO Decoder: Our simulator takes a latent representation and an initial state as input. The initial state is combined and iteratively processed to generate a trajectory of graphs. By alternating between a message-passing network for spatial processing and a 1D CNN for temporal processing, the simulator produces accurate dynamic simulations.

## Method section

# 3.4 Meta Neural Graph Operator Decoder

We propose a novel MaNGO decoder architecture that combines elements of MeshGraphNet (MGN) [19] and the Equivariant Graph Neural Operator (EGNO) [22]. EGNO predicts graph sequences using equivariant GNN layers and temporal convolutions in Fourier space. While beneficial in some settings, these equivariance constraints can limit performance when not required. We discuss this limitation in Appendix B, where we mathematically show that EGNO struggles on certain tasks. Alternatively, MGN models graph sequences autoregressively using Message Passing Networks (MPNs), which are highly effective for graph-based simulations [19]. However, autoregressive prediction is not ideal when paired with the current meta-learning training setup, see Appendix E for further discussions. To address these limitations, MaNGO retains the strengths of neural operator methods by replacing the equivariant GNN layers with MPNs and equivariant convolutions with a 1D CNN (see Figure 3). Formally, we use the MaNGO decoder to realize $\mathbf { y } = \operatorname { d e c } _ { \theta } ( \mathbf { x } , \mathbf { r } )$ (omitting the task index $l$ for readability). Thus, we define a single MaNGO block as a mapping

$$
( \mathbf { m } _ { e , 1 : T } ^ { k } , \mathbf { m } _ { v , 1 : T } ^ { k } ) \mapsto ( \mathbf { m } _ { e , 1 : T } ^ { k + 1 } , \mathbf { m } _ { v , 1 : T } ^ { k + 1 } ) ,
$$

following the notation in Section 2. The initial edge and note features $( \mathbf { m } _ { e , 1 : T } ^ { 0 } , \mathbf { m } _ { v , 1 : T } ^ { 0 } )$ are extracted from $( \mathbf { x } , \mathbf { r } )$ by copying $\mathbf { r }$ to every node feature and replicating the initial graph $T$ times. Additionally, we include time embeddings for every time step $t$ and use relative positions as edge features. Further details on the feature creation are provided in Appendix C. As a first step of the MaNGO block, we leverage the MPN for a spatial update, that is, we process the edge and node features according to Equation (1) for each timestep separately to obtain a new tuple $( \mathbf { \bar { m } } _ { e , 1 : T } ^ { k + 1 } , \mathbf { \tilde { m } } _ { v , 1 : T } ^ { k + 1 } )$ . The temporal update is subsequently performed using a 1D residual convolutional layer, that is,

Figure 3: MaNGO Decoder: Our simulator takes a latent representation and an initial state as input. The initial state is combined and iteratively processed to generate a trajectory of graphs. By alternating between a message-passing network for spatial processing and a 1D CNN for temporal processing, the simulator produces accurate dynamic simulations.

$$
\mathbf { m } _ { v , 1 : T } ^ { k + 1 } = \mathbf { C o n v } _ { 1 \mathrm { D } } ^ { \theta } ( \tilde { \mathbf { m } } _ { v , 1 : T } ^ { k + 1 } ) + \tilde { \mathbf { m } } _ { v , 1 : T } ^ { k + 1 } .
$$

After $K$ MaNGO blocks the final node features $\mathbf { m } _ { v , 1 : T } ^ { K }$ are used for predicting the node positions for every time-step. Specifically, a displacement vector is computed using a parameterized network $f ^ { \theta }$ , that is, $\mathbf { d } _ { v , t } = \mathbf { \bar { \rho } } f ^ { \theta } ( \mathbf { \hat { m } } _ { v , t } ^ { K } )$ to obtain node positions $\mathbf { p } _ { v , t }$ as $\mathbf { p } _ { v , t } = \mathbf { p } _ { v , 0 } + \mathbf { d } _ { v , t }$ .

The resulting positions $\mathbf { p } _ { v , t }$ define the graph sequence y over time. In this work, we do not predict input-dependent variances, and instead use a fixed $\operatorname* { d e c } _ { \theta } ^ { \Sigma } ( \mathbf { x } , \mathbf { r } ) : = 1$ to stabilize and simplify the training scheme. If variances are required, for example, for uncertainty estimation, they can be easily predicted from the decoder as well. By alternating between spatial message passing and temporal convolution, the MaNGO simulator efficiently models time-series graph data while avoiding the pitfalls of equivariance over-constraints and autoregressive prediction.
