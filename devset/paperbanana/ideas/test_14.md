# 3 Methodology

## Figure caption (what the figure must convey)

Figure 1: (a) Overall framework of H3-DDG. (b) Many-body attention mechanisms across hierarchical levels and their attention patterns. The first layer constructs a full-residue graph and applies 2-body message passing; the second layer performs spatial pooling to form a mutation-centered hypergraph and applies 3-body attention between hyperedges; the third layer extracts fine-grained subgraphs around mutation sites and applies localized 4-body attention within each mutation subgraph. (c) Detailed computational flow of the 4-body attention module within the mutation subgraph.

## Method section

# 3 Methodology

In this section, we introduce H3-DDG, a Hypergraph-driven, Hierarchical, and Higher-order interaction network designed to predict binding free energy changes $( \Delta \Delta G )$ in protein-protein interactions (PPIs). The overall workflow is illustrated in Figure 1.

# 3.1 Preliminaries and Notations

We represent a protein graph as $G = ( V , E )$ , where each node $i \in V$ represents a residue with feature vector $\mathbf { h } _ { i }$ , and each edge $( i , j ) \in E$ encodes interactions via feature vector $\mathbf { e } _ { i j }$ .

Building on ProteinMPNN-DDG [10] and BA-DDG [18], which link $\Delta \Delta G$ prediction with inverse folding, we also fine-tune a pretrained inverse folding model (ProteinMPNN [6]) to tackle this task. H3-DDG extends the capabilities of the inverse folding model by introducing hierarchical graph construction and many-body higher-order attention, enabling it to effectively capture complex dependencies across multiple mutation sites and improve protein representation learning.

To predict binding free energy $\Delta G$ , we compute amino acid probabilities and use negative loglikelihoods as a surrogate. For a wild-type (wt) complex and its mutant (mut) counterpart, the binding

free energy change is defined as:

$$
\Delta \Delta G = \Delta G \mathrm { _ { m u t } } - \Delta G \mathrm { _ { w t } } .
$$

# 3.2 Hierarchical Graph Construction for Multi-Scale Modeling

Residue-Level Graph. As described in Section 3.1, each residue $i$ is represented by a feature vector $\mathbf { h } _ { i }$ , and each edge $( i , j )$ encodes spatial or chemical interactions via feature vector ${ \bf e } _ { i j }$ .

Following the approch of ProteinMPNN [6], residues are represented using key atoms: N, $\mathbf { \boldsymbol { C } } \alpha$ , C, O, and $C \beta$ , To construct the amino acid-level graph. Edges are formed by identifying the top- $k$ nearest neighbors based on $\mathbf { C } \alpha { - } \mathbf { C } \alpha$ distances. Each edge $( i , j )$ incorporates geometric features using radial basis functions (RBFs) [4] over 25 atom pair distances (e.g., N–N, C–C). For a given distance $d _ { i j }$ , the RBF is defined as:

$$
\mathrm { R B F } _ { i j } ^ { ( k ) } = \exp \left( - \left( \frac { d _ { i j } - \mu _ { k } } { \sigma } \right) ^ { 2 } \right) , \quad k = 1 , \ldots , K ,
$$

where $\mu _ { k }$ are $K$ predefined centers and $\sigma$ is the bandwidth.

These $\mathrm { R B F } _ { i j }$ features are concatenated with relative positional encodings $\mathrm { P E } _ { i j }$ , which include sequence offsets and chain identities. The final edge features ${ \bf e } _ { i j }$ are computed as:

$$
\mathbf { e } _ { i j } = \mathrm { L a y e r N o r m } \left( W _ { e } \cdot \left[ \mathrm { P E } _ { i j } \parallel \mathrm { R B F } _ { i j } \right] \right) ,
$$

where $W _ { e }$ is the learnable parameters and $[ \cdot \| \cdot ]$ denotes concatenation. This graph effectively captures residue-level spatial and chemical interactions while preserving sequence context.

Mutation-Centered Hypergraph. Directly applying higher-order attention on amino acid-level graphs is computationally expensive, with complexity scaling as $\mathcal { O } ( N ^ { 3 } )$ or $\mathcal { O } ( N ^ { 4 } )$ , as demonstrated in [16, 30]. To address this challenge, we construct a mutation-centered hypergraph that reduces computational complexity while preserving critical local and global interactions.

We construct the hypergraph by clustering residues into hyperedges that capture higher-order spatial dependencies. Clustering is initialized at mutation sites to prioritize biologically salient regions, then expanded by iteratively adding residues with maximal Euclidean distance from existing centroids. Each residue is assigned to its nearest centroid based on $\mathbf { \boldsymbol { C } } \alpha$ coordinates. Hyperedge features $\mathbf { h } ^ { ( e ) }$ are computed via mean-pooling over constituent residue embeddings h, yielding a compact representation that preserves structural topology and improves computational efficiency.

This mutation-centered hypergraph construction ensures that the influence of mutation sites is retained during graph compression and facilitates the efficient modeling of higher-order interactions. For further implementation details, refer to Appendix A.1.

Fine-Grained Mutation Subgraph. To capture the local effects of mutations, we extract finegrained subgraphs centered on each mutation site. These subgraphs include all residues with $\mathbf { \boldsymbol { C } } \alpha$ atoms within an $8 \mathbf { \breve { A } }$ radius of the mutation centroid in 3D space, preserving key structural and biochemical contexts. Node and edge features in these subgraphs, denoted as $\mathbf { h } ^ { ( m ) }$ and $\mathbf { e } ^ { ( m ) }$ , respectively, enable localized analysis of conformational changes and energetic impacts, providing a focused view of mutation-induced effects on binding affinity.

# 3.3 Many-Body Attention Network

In this section, we describe the many-body attention mechanisms applied at different hierarchical levels of the graph. These include pairwise (2-body) message passing over the residue-level graph, triplet (3-body) attention between hyperedges in the mutation-centered hypergraph, and quadruplet (4-body) attention within fine-grained mutation subgraphs, as illustrated in Figure 1(b).

2-body Message Passing in Residue-level Graph. We utilize a message passing mechanism to jointly update node features $\mathbf { h } _ { i }$ and edge features ${ \bf e } _ { i j }$ in the residue-level graph (Section 3.2). Node-wise messages $\Delta \mathbf { h } _ { i }$ are computed by projecting concatenated node and edge features through

a multi-layer perceptron (MLP):

$$
\Delta \mathbf { h } _ { i } = \sum _ { j \in \mathcal { N } ( i ) } W _ { m 3 } \cdot \phi ( W _ { m 2 } \cdot \phi ( W _ { m 1 } \cdot [ \mathbf { h } _ { i }  \mathbf { e } _ { i j } ] ) ) ,
$$

where $[ \cdot \| \cdot ]$ denotes vector concatenation, $\phi$ is the GELU activation, and $W _ { m 1 } , W _ { m 2 } , W _ { m 3 }$ are learnable projection matrices. The node features $\mathbf { h } _ { i }$ are updated via a residual edge with layer normalization and a position-wise feed-forward network (FFN):

$$
\begin{array} { r l } & { \mathbf { h } _ { i } \gets \mathrm { L a y e r N o r m } \left( \mathbf { h } _ { i } + \mathrm { D r o p o u t } ( \Delta \mathbf { h } _ { i } ) \right) , } \\ & { \mathbf { h } _ { i } \gets \mathrm { L a y e r N o r m } \left( \mathbf { h } _ { i } + \mathrm { D r o p o u t } ( \mathrm { F F N } ( \mathbf { h } _ { i } ) ) \right) . } \end{array}
$$

Edge features $\mathbf { e } _ { i j }$ are updated using the updated node features through a similar MLP-based mechanism:

$$
\mathbf { e } _ { i j } \gets \mathrm { L a y e r N o r m } ( \mathbf { e } _ { i j } + \mathrm { D r o p o u t } ( W _ { m 3 } ^ { \prime } \cdot \phi ( W _ { m 2 } ^ { \prime } \cdot \phi ( W _ { m 1 } ^ { \prime } \cdot [ \mathbf { h } _ { i }  \mathbf { e } _ { i j } ] ) ) ) ) .
$$

This mechanism enables the model to integrate residue-level spatial and chemical interactions efficiently across the residue-level graph.

3-body Attention Mechanism for Hyperedge Interactions. Building on the global structural context learned from 2-body message passing in the full-residue graph, we implement a 3-body attention mechanism to capture higher-order interactions between hyperedges in the mutation-centered hypergraph (Section 3.2). Here, each hyperedge is represented by its feature vector $\mathbf { h } ^ { ( e ) }$ , capturing the residue cluster-level information.

To model pairwise relationships between hyperedges, we first construct a pairwise interaction tensor f (e)ij $f _ { i j } ^ { ( e ) } \in \mathbb { R } ^ { N \times N \times D }$ , where $N$ is the number of hyperedges and $D$ is the feature dimension. Here, $i$ and $j$ index hyperedges in the hypergraph. Each element $f _ { i j } ^ { ( e ) }$ is computed as:

$$
f _ { i j } ^ { ( e ) } = \phi ( \mathbf { h } _ { i } ^ { ( e ) } ) \otimes \phi ( \mathbf { h } _ { j } ^ { ( e ) } ) ,
$$

where $\phi$ is a non-linear activation function (e.g., GELU) and $\otimes$ denotes the outer product.

An asymmetric attention mechanism is employed by linearly projecting $f _ { i j } ^ { ( e ) }$ through learnable weight matrices and biases to obtain the query vector $\mathbf q _ { i j } = W _ { q } f _ { i j } ^ { ( e ) } + b _ { q }$ , key vector $\mathbf { k } _ { j k } = W _ { k } f _ { j k } ^ { ( e ) } + b _ { k }$ , and value vector ${ \bf v } _ { j k } = W _ { v } f _ { j k } ^ { ( e ) } + b _ { v }$ . In addition, the mechanism introduces a bias term $\mathbf { b } _ { i k }$ and a gating vector $\mathbf { g } _ { i k }$ via separate linear projections for adaptive modulation. The triplet attention scores $a _ { i j k }$ are then computed using a gated softmax function:

$$
a _ { i j k } = \mathrm { S o f t m a x } \left( \frac { \mathbf { q } _ { i j } \cdot \mathbf { k } _ { j k } } { \sqrt { d } } + \mathbf { b } _ { i k } \right) \cdot \sigma ( \mathbf { g } _ { i k } ) ,
$$

where Softmax ensures that the attention weights are normalized over hyperedge neighbors, and $\sigma ( \mathbf { g } _ { i k } )$ applies a sigmoid activation to adaptively modulate the attention.

Each hyperedge aggregates attention-weighted messages from its spatial neighbors, and the aggregated features are fused with the corresponding full-residue node feature $\mathbf { h } _ { r ( i ) }$ via residual addition, followed by layer normalization:

$$
\mathbf { h } _ { r ( i ) } \gets \mathrm { L a y e r N o r m } \left( \mathbf { h } _ { r ( i ) } + \mathrm { D r o p o u t } \left( \sum _ { j \in \mathcal { N } ( i ) } \sum _ { k } a _ { i j k } \cdot \mathbf { v } _ { j k } \right) \right) .
$$

Here, $r ( i )$ denotes the mapping from hyperedge index $i$ to the corresponding residue index in the residue-level graph.

4-body Attention Mechanism around Mutation Sites. To capture higher-order interactions in the mutation environment, we extend the 3-body attention mechanism to 4-body attention on the Fine-Grained Mutation Subgraph (Section 3.2), where $\mathbf { h } ^ { ( m ) }$ and $\mathbf { e } ^ { ( m ) }$ denote the node and edge features of the mutation subgraph. This subgraph focuses on residues within an $8 \mathring \mathrm { A }$ radius of the mutation site, enabling the model to learn localized interactions among residue quadruples. The extension increases computational complexity by only a constant factor, preserving scalability while capturing more complex interactions. The full computational process is illustrated in Figure 1(c).

Specifically, we construct two interaction tensors to encode localized multi-residue interactions as inputs to the 4-body attention mechanism:

$$
f _ { i j } ^ { ( m ) } = \phi ( \mathbf { h } _ { i } ^ { ( m ) } ) \odot \phi ( \mathbf { h } _ { j } ^ { ( m ) } ) , \quad f _ { j k l } ^ { ( m ) } = \phi ( \mathbf { h } _ { j } ^ { ( m ) } ) \odot \phi ( \mathbf { e } _ { k l } ^ { ( m ) } ) .
$$

Here, $\phi$ is a non-linear activation function (e.g., GELU), and $\otimes$ denotes the outer product. The tensors $f _ { i j } ^ { ( m ) } \in \mathbb { R } ^ { N \times N \times D }$ and $f _ { j k l } ^ { ( m ) } \in \mathbb { R } ^ { N \times E \times D }$ respectively encode node-node and node-edge interactions, where $N$ and $E$ are the number of residues and edges on the mutation subgraph, and $D$ is the feature dimension. Indices $i , j , k , l$ refer to nodes within the mutation subgraph.

Inspired by cross-attention, the tensors $f _ { i j } ^ { ( m ) }$ and $f _ { j k l } ^ { ( m ) }$ are projected into query, key, and value vectors:

$$
\mathbf { q } _ { i j } = W _ { q } \cdot f _ { i j } ^ { ( m ) } , \quad \mathbf { k } _ { j k l } = W _ { k } \cdot f _ { j k l } ^ { ( m ) } , \quad \mathbf { v } _ { j k l } = W _ { v } \cdot f _ { j k l } ^ { ( m ) }
$$

$$
{ \bf b } _ { i k l } = W _ { b } \cdot f _ { i k l } ^ { ( m ) } , \quad { \bf g } _ { i k l } = W _ { g } \cdot f _ { i k l } ^ { ( m ) } ,
$$

where $W _ { q } , W _ { k } , W _ { v } , W _ { b }$ , and $W _ { g }$ are learnable projection matrices.

The quadruplet attention scores $a _ { i j k l }$ are computed via a gated softmax function:

$$
a _ { i j k l } = \mathrm { S o f t m a x } \left( \frac { \mathbf { q } _ { i j } \cdot \mathbf { k } _ { j k l } } { \sqrt { d } } + \mathbf { b } _ { i k l } \right) \cdot \sigma ( \mathbf { g } _ { i k l } ) .
$$

Each node in the mutation subgraph aggregates attention-weighted messages from its spatial neighbors, and the aggregated features are fused with the original node features via a residual connection, followed by dropout and layer normalization:

$$
\mathbf { h } _ { i } ^ { ( m ) } \gets \mathrm { L a y e r N o r m } \left( \mathbf { h } _ { i } ^ { ( m ) } + \mathrm { D r o p o u t } ( \sum _ { j \in \mathcal { N } ( i ) } \sum _ { k , l } a _ { i j k l } \cdot \mathbf { v } _ { j k l } ) \right) .
$$

This 4-body attention mechanism enables the model to encode complex, localized interaction motifs around mutation sites, thereby improving its ability to predict binding free energy changes with structural and biophysical fidelity.

# 3.4 Prediction Module and Learning Objective

Following the multi-scale representation learning with many-body attention in Section 3.3, we obtain a residue-level representation $\mathbf { h } \in \mathbb { R } ^ { N \times d }$ . Let $s = \{ s _ { 1 } , \ldots , s _ { N } \}$ be the amino acid sequence. Inspired by autoregressive models like ProteinMPNN, we model $\bar { P } ( s _ { i } \mid s _ { < i } , \mathbf { h } )$ to compute the negative log-likelihoods ${ \mathcal E } _ { \mathrm { w t } }$ and ${ \mathcal E } _ { \mathrm { m u t } }$ for wild-type and mutant sequences. As in RDE-Network [26] and BA-DDG [18], single-chain contributions are subtracted to isolate binding effects, yielding energy-like scores:

$$
\Delta \Delta G _ { \mathrm { p r e d } } = \Delta G _ { \mathrm { m u t } } - \Delta G _ { \mathrm { w t } } = \left( \mathcal { E } _ { \mathrm { m u t } } ^ { \mathrm { c o m p l e x } } - \mathcal { E } _ { \mathrm { m u t } } ^ { \mathrm { m o n o m e r } } \right) - \left( \mathcal { E } _ { \mathrm { w t } } ^ { \mathrm { c o m p l e x } } - \mathcal { E } _ { \mathrm { w t } } ^ { \mathrm { m o n o m e r } } \right) .
$$

We minimize the mean squared error between $\Delta \Delta G _ { \mathrm { p r e d } }$ and $\Delta \Delta G _ { \mathrm { t r u e } }$ over $n$ training samples:

$$
\mathcal { L } _ { \mathrm { M S E } } = \frac { 1 } { n } \sum _ { i = 1 } ^ { n } \left( \Delta \Delta G _ { \mathrm { p r e d } } - \Delta \Delta G _ { \mathrm { t r u e } } \right) ^ { 2 } .
$$
