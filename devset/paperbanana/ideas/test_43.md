# 2 Method

## Figure caption (what the figure must convey)

Figure 2: An overview of CAKE. The SGR module first enhances knowledge semantics through three synergistic mechanisms: structural disambiguation, relational enrichment, and semantic diversification. The CKE module introduces a graph-theoretic coloring mechanism that decouples semantically overlapping edits into orthogonal parameter subspaces to eliminate the editing conflicts.

## Method section

# 2 Method

Prior knowledge editing methods primarily rely on structured samples and encounter significant challenges when applied to unstructured text due to the inherent complexity of knowledge. These challenges manifest as representation ambiguity and semantic overlap, which constrain the effectiveness of editing. To address these issues, this paper proposes a Conflict-Aware Knowledge Editing framework for unstructured text in the wild (CAKE). The framework comprises two key components: (1) a Semantic-augmented Graph Representation module (SGR) (Section 2.2), and (2) a Conflict-aware Knowledge Editing (CKE) strategy (Section 2.3).

# 2.1 Preliminary: Wild Unstructured Knowledge Editing

Traditional knowledge editing methods rely on structured knowledge instances ${ \bf K } = \{ { \bf k } _ { i } \} =$ $\left\{ \left( \mathbf { s } _ { i } , \mathbf { r } _ { i } , \mathbf { o } _ { i } \right) \right\}$ , typically represented as triples, to perform model updates. $\mathbf { s } _ { i }$ and $\mathbf { o } _ { i }$ denote the subject and object entities and $\mathbf { r } _ { i }$ is the relation. During the editing training, the explicit input query is composed of the subject entity and the relation, i.e., $\mathbf { x } _ { i } = \mathbf { s } _ { i } \oplus \mathbf { r } _ { i }$ , while the object entity provides supervisory signals as the prediction target.

In contrast, Wild Unstructured Knowledge Editing (WUKE) task [12] necessitates updating language models using solely unstructured textual data — devoid of explicit query-target training pairs — while evaluating model fidelity through wild complex queries that reflect real-world linguistic diversity. A straightforward solution involves extracting discrete knowledge triples from unstructured text and naively replicating the structured editing paradigm by constructing artificial query-target pairs.

However, this adaptation fundamentally misaligns with the nature of unstructured knowledge: whereas structured editing operates on isolated triples $\mathbf { k } _ { i }$ during the whole training phase, WUKE requires single-edit injection of multiple interconnected triples extracted from cohesive textual contexts in only one edit. To clarify the symbolic distinction, we define $\mathbf { k } _ { i j } = ( \mathbf { e } _ { i } , \mathbf { r } _ { i j } , \mathbf { e } _ { j } )$ for WUKE’s interconnected triples contrasting with structured editing’s knowledge atomic $\mathbf { K } = \left\{ \mathbf { k } _ { i } \right\} = \left\{ \left( \mathbf { s } _ { i } , \mathbf { r } _ { i } , \mathbf { o } _ { i } \right) \right\}$ . $\mathbf { e } _ { i }$ and $\mathbf { e } _ { j }$ denote the subject and object entities and $\mathbf { r } _ { i j }$ is the relation. Corresponding pseudo-queries $\mathbf { x } _ { i j } = \mathbf { e } _ { i } \oplus \mathbf { r } _ { i j }$ could also be analogously constructed, yet ensuring query-answer training.

We adopt the classical parameter-preserving methods as [15], which preserve the original model performance more effectively by introducing additional parameters. Given a pretrained model $\mathcal { M }$ with layer weights $\mathbf { W }$ , an unstructured text $\mathbf { T }$ , and the extracted knowledge triples $\mathbf { K } = \{ \mathbf { k } _ { i j } \}$ , parameter-preserving methods augment W with extra parameters $\Delta \mathbf { W }$ . The forward pass of the editing layer of the input query $\mathbf { x } _ { i j }$ can be denoted as $\mathbf { h } _ { i j } = \mathbf { W } \mathbf { a } _ { i j } + \Delta \mathbf { W } \mathbf { a } _ { i j }$ , where $\mathbf { a } _ { i j }$ is the representation of $\mathbf { x }$ before feed into layer W. The editing process can be expressed as:

$$
\Delta \mathbf { W }  \Delta \mathbf { W } - \eta \cdot ( \frac { 1 } { \vert \mathbf { K } \vert } \sum _ { i j } \nabla \mathcal { L } _ { C E } ~ ( \mathbf { e } _ { j } , \mathcal { M } _ { t - 1 } ( \mathbf { x } _ { i j } ) ) )
$$

where $\eta$ is the learning rate, $\mathcal { M } _ { t - 1 }$ denotes the model after editing step $t - 1$ with the additional parameters, $\mathcal { L } _ { C E }$ is the cross-entropy loss.

In this paper, we propose the Conflict-Aware Knowledge Editing (CAKE) framework, which comprises two key components: a Semantic-augmented Graph Representation module to mitigate representation ambiguity, and a Conflict-aware Knowledge Editing strategy to resolve the editing conflicts caused by semantic overlap.

# 2.2 Semantic-augmented Graph Representation

The inherent semantic entanglement and complex interdependencies in unstructured text lead to ambiguous knowledge representations under conventional structure-based methods. To address this, we propose the Semantic-augmented Graph Representation (SGR) module, which holistically enhances knowledge encoding through synergistic structural, relational, and diversity-aware semantic reinforcement, optimizing representational granularity and preserving contextual integrity.

Graph-based Structural Disambiguation To holistically capture the latent topological configurations of textual knowledge, we perform dynamic graph induction to establish context-preserving knowledge structures. Unlike discrete triple extractions that fragment relational semantics, our graph-constrained representation paradigm systematically preserves inter-knowledge associations at paragraph-level granularity, maintaining ecological knowledge coherence through structural-semantic alignment. Specifically, we first design a structure-aware prompt template that steers the foundation model $\mathcal { M }$ to dynamically construct a knowledge graph from input text $\mathbf { T }$ , ensuring isomorphic mapping between the unstructured text and their underlying knowledge topology:

$$
\mathbf { G } = \{ \mathbf { E } , \mathbf { R } ^ { \mathrm { s } } \} = \mathcal { M } ( [ \mathbf { I } ^ { \mathrm { s } } , \mathbf { T } ] )
$$

where $\mathbf { E } = \{ \mathbf { e } _ { 1 } , \mathbf { e } _ { 2 } , \cdots , \mathbf { e } _ { n } \}$ denotes the entity set. ${ \bf R } ^ { \mathrm { s } } = \{ { \bf r } _ { i j } \}$ represents the direct relation set. Here $\mathbf { r } _ { i j }$ denotes the direct relation between entity $\mathbf { e } _ { i }$ and $\mathbf { e } _ { j }$ lexically instantiated in T, yielding a sparse graph structure. The prompt template $\mathbf { I } ^ { \mathrm { s } }$ begins with the instruction: “Extract an interconnected knowledge graph from the paragraph, emphasizing semantic relationships among the extracted triples.” Further details are provided in the Appendix.

Multi-hop Relational Enrichment While $\mathbf { G }$ encodes the explicit relations among entities in unstructured text $\mathbf { T }$ , its latent relational topology remains discontinuous. Establishing multi-hop relational inference pathways between entity pairs enhances comprehension of intricate semantics, enabling robust knowledge editing.

To enhance the semantic continuity, we further guide language model $\mathcal { M }$ to infer latent dependencies between distantly connected entities through $p$ -hop dependencies:

$$
\begin{array} { r l } & { \mathbf { r } _ { i j } = \mathcal { M } ( [ \mathbf { I } ^ { \mathrm { h } } , \mathbf { G } , \mathbf { T } , ( \mathbf { e } _ { i } , \mathbf { e } _ { j } ) ] ) , \mathrm { w h e r e } \ d _ { \mathbf { G } } ( \mathbf { e } _ { i } , \mathbf { e } _ { j } ) \in [ 2 , p ] } \\ & { \mathbf { R } ^ { \mathrm { s } }  \mathbf { R } ^ { \mathrm { s } } \cup \{ \mathbf { r } _ { i j } \} } \end{array}
$$

Where $\mathbf { I } ^ { \mathrm { h } }$ denotes the multi-hop reasoning instruction (begin with “Given a knowledge graph extracted from a text and two nodes, infer and describe the relationship connecting these two nodes.”), and $d _ { \mathbf { G } }$ indicates the path length between entities in $\mathbf { G }$ . The augmented relations $\mathbf { R } ^ { \mathrm { s } }$ allows cross-hop semantic bridges, effectively densifying the knowledge graph’s relational manifold while maintaining textual grounding constraints.

Paraphrase-driven Semantic Diversification To address generalization challenges in unstructured editing scenarios, we implement Paraphrase-driven Semantic Diversification, enhancing knowledge representation diversity through controlled lexical variation. For each relational fact $( \mathbf { e } _ { i } , \mathbf { r } _ { \mathrm { i j } } , \mathbf { e } _ { j } )$ from constructed knowledge $( \mathbf { r } _ { \mathrm { i j } } \in \mathbf { R } ^ { \mathrm { s \cdot } }$ ), we guide the model $\mathcal { M }$ through a lexical diversification instruction $\mathrm { I } ^ { \mathrm { d } }$ to generate paraphrastic variants $\mathbf { R } ^ { \mathrm { d } }$ to augment the semantic diversity:

$$
\begin{array} { r l } & { \{ \mathbf { r } _ { i j } ^ { \prime } \} = \mathcal { M } \big ( [ \mathrm { I ^ { d } } , \mathbf { G } , \mathbf { T } , ( \mathbf { e } _ { i } , \mathbf { r } _ { \mathrm { i j } } , \mathbf { e } _ { j } ) ] \big ) , \mathrm { w h e r e ~ } \mathbf { r } _ { \mathrm { i j } } \in \mathbf { R } ^ { \mathrm { s } } , } \\ & { \quad \mathbf { R } ^ { \mathrm { d } }  \mathbf { R } ^ { \mathrm { d } } \cup \{ \mathbf { r } _ { i j } ^ { \prime } \} } \end{array}
$$

The instruction template $\mathrm { I } ^ { \mathrm { d } }$ begins with “Rewrite each relation between connected nodes with a semantically equivalent alternative. ”) Crucially, the paraphrase-driven diversification operation establishes a bijective mapping between each original relation $\mathbf { r } _ { i j } \in \mathbf { R } ^ { \mathrm { s } }$ and its generated variant set $\{ \mathbf { r } _ { i j } ^ { \prime } \}$ , effectively transforming the initial simple graph $\mathbf { G }$ into a directed multigraph $\mathbf { G } ^ { \prime } =$ $( \mathbf { E } , \mathbf { R } ^ { \mathrm { s } } \cup \mathbf { R } ^ { \mathrm { d } } )$ with multiple parallel edges between entity pairs. This iterative augmentation of edge multiplicity enhances the graph’s capacity to encode divergent realizations while preserving semantic invariants, thereby improving robustness against distributional shifts in real-world queries.

The tripartite semantic enhancement framework systematically captures multifaceted relational semantics between entities through structural disambiguation, relation enrichment, and semantic diversification. This synergistic integration dynamically densifies the knowledge representation space derived from unstructured text, establishing comprehensive knowledge manifolds that holistically encode both explicit assertions and latent dependenciesfacilitating the precise knowledge editing.

# 2.3 Conflict-aware Knowledge Editing

Distinct knowledge units extracted from unstructured text exhibit dense semantic overlaps, which induces conflicting editing trajectories. Unlike conventional structured knowledge editing paradigms that process weakly correlated knowledge instances, unstructured text editing confronts semantic overlap phenomena— —instances where lexically congruent inputs demand divergent knowledge updates. During gradient-based optimization, these semantically equivalent but knowledge-divergent samples induce conflicting gradient directions.

Therefore, we propose a Conflict-aware Knowledge Editing (CKE) strategy, which formulates the conflicted editing as a graph-coloring problem. CKE first derive a knowledge conflict graph based on our semantic-augmented knowledge graph, and resolves conflicts by assigning distinct colors to conflicting knowledge triples, with each color mapping to an isolated parameter editing subspace.

Specifically, the conflict graph $\mathbf { G } _ { c } ^ { * } = ( \mathbf { K } , \Phi )$ is constructed, where each vertex $\mathbf { k } _ { i j }$ represents a knowledge instance $( \mathbf { e } _ { i } , \mathbf { r } _ { i j } , \mathbf { e } _ { j } )$ . The edge function $\phi : \mathbf { K } \times \mathbf { K }  \{ 0 , 1 \}$ is defined as:

$$
\phi ( \mathbf { k } _ { i j } , \mathbf { k } _ { p q } ) = { \left\{ \begin{array} { l l } { 1 } & { { \mathrm { i f } } \alpha \cdot \mathbb { I } ( \mathbf { e } _ { i } , \mathbf { e } _ { p } ) + \beta \cdot { \frac { | \mathbf { a } _ { i j } ^ { \top } \mathbf { a } _ { p q } | } { \| \mathbf { a } _ { i j } \| \cdot \| \mathbf { a } _ { p q } \| } } \geq \gamma } \\ { 0 } & { { \mathrm { o t h e r w i s e } } } \end{array} \right. }
$$

where $\mathbf { a } _ { i j }$ denotes the hidden representation of $\mathbf { x } _ { i j } = \mathbf { e } _ { i } \oplus \mathbf { r } _ { i j }$ at the editing layer and $\mathbb { I } ( \cdot )$ is the Kronecker delta indicator function. Hyperparameters $\alpha , \beta \in [ 0 , 1 ]$ control the weights of the subject entity sharing and the query(entity and relation) similarity, respectively, and $\gamma$ serves as the conflict determination threshold.

It is noteworthy that our conflict detection specifically targets knowledge triples with divergent object entities while maintaining shared subject entities or semantically similar relations. For parallel edges in $\mathbf { G } ^ { \prime }$ (i.e., triples $( \mathbf { e } _ { i } , \mathbf { r } _ { i j } , \mathbf { e } _ { j } )$ and $( \mathbf { e } _ { i } , \mathbf { r } _ { i j } ^ { \prime } , \mathbf { e } _ { j } )$ with identical subject-object pairs), we explicitly designate them as conflict-free instances and allocate them to the same editing expert. This design rationale explains why Equation 7 focuses solely on the relation component $\mathbf { r } _ { i } j$ and subject entity, as subject-relation pairs constitute the primary conflict determinant while object entities serve as resolution targets.

Following the construction of the knowledge conflict graph, we employ the Welsh-Powell algorithm to compute the vertex coloring scheme $f$ and determine the minimum chromatic number $L$ , where $f ( \mathbf { k } _ { i j } ) = \mathbf { c } _ { l }$ assigns the knowledge instance $\mathbf { k } _ { i j }$ to the $l$ -th color. We initialize a set of LoRA [15] parameter subspaces $\Delta \mathbf { W } _ { 1 } , . . . , \Delta \mathbf { W } _ { L }$ with each subspace updated via gradient descent:

$$
\Delta \mathbf { W } _ { l } \gets \Delta \mathbf { W } _ { l } - \eta \cdot \nabla \sum _ { f ( \mathbf { k } _ { i j } ) = \mathbf { c } _ { l } } \mathcal { L } \left( \mathcal { M } \left( \mathbf { x } _ { i j } \right) , \mathbf { e } _ { j } \right)
$$

where $\eta$ denotes the learning rate. During post-edit inference, due to the parameter independence among distinct LoRA experts, we aggregate their forward outputs via averaging. To effectively distinguish edited knowledge from the model’s original knowledge during inference, we maintain a dynamically preserved knowledge activation vector serving as a memory routing mechanism. Specifically, this memory router computes the similarity between the input activation and stored activation memories; if the similarity falls within a defined threshold, the input is considered within the edit scope. In such cases, outputs are generated by integrating all LoRA subspace parameters along with the original model parameters; otherwise, output relies solely on the original model parameters.

Through our SGR module and CKE strategy, we effectively enhance ambiguous semantics in unstructured texts while mitigating editing conflicts arising from semantic overlaps across heterogeneous knowledge components. This framework significantly improves knowledge editing performance in wild, unstructured textual environments.
