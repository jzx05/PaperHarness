# 2 Methodology

## Figure caption (what the figure must convey)

Figure 4: The proposed framework for tabular LLMs, TAMO. Given a table input, the hypergraph-enhanced table encoder (Section 2.2) is used to capture the unique structure properties of the table modality. Simultaneously, we serialize the original table into a formatted text sequence. Finally, we input both the table structure and textual embeddings into LLMs, generating answers using the next token prediction paradigm. LoRA is optional.

## Method section

# 2 Methodology

# 2.1 Problem Definition

Following Wang et al. [2024b], table reasoning can be defined as a unified task that acts on samples formatted as triplets $( \mathcal { T } , \mathcal { Q } , \mathcal { A } )$ . Here, $\tau$ represents a pre-structured table containing information clearly organized in rows and columns, with cell types encompassing numerical values, text entries, and dates. $\mathcal { Q } = \{ q _ { 1 } , \overset { \cdot } { q } _ { 2 } , . . . , q _ { m } \}$ denotes the question or statement related to the table $\tau$ , typically in a natural language sequence with $m$ tokens. Meanwhile, $\mathcal { A }$ is the expected answer or output of $\mathcal { Q }$ , usually simplified into an $n$ -tokens sequence $\{ a _ { 1 } , a _ { 2 } , . . . , a _ { n } \}$ . Briefly, given the table $\tau$ and the question $\mathcal { Q }$ , the objective of table reasoning is to predict the corresponding answer $\mathcal { A }$ , i.e., $p ( { \bar { \mathcal { A } } } | \mathcal { T } , \bar { \mathcal { Q } } )$ .

# (a) Simple Flat Table

# 2.2 Hypergraph-enhanced Table Encoder

A table encoder is essential for our multimodal tabular LLMs paradigm. To develop the table encoder capable of learning structural information, we first address a fundamental question: “How to define the structural properties in tabular data?” As illustrated in Figure 3, we provide the answer based on prior human observations: (i)-most real-world tabular data possess a hierarchical structure, with ordinary flat tables being a special case of this hierarchy; (ii)-cells within each hierarchy and hierarchies at the same level exhibit permutation invariance. For example, arbitrarily swapping rows or columns in a table does not distort its original meaning. This implies that learning the relationships between table cells should not be pairwise but rather set-based. Building on the inherent hierarchical structure of tables, we introduce the hypergraph [Yadati et al., 2019] architecture to model tabular data. This approach incorporates both high-order hierarchical structure and permutation invariance as inductive biases, enabling the precise modeling of complex structural properties in tabular data. For the first time, it allows us to successfully model all types of tables, from simple flat tables to complex hierarchical forms [Cheng et al., 2022].

Figure 3: An example of converting arbitrary simple or complex tables into hypergraphs. A simple flat table is a special case of the complex hierarchical table. A hyperedge (e.g., table headers) in the hypergraph is a set of regular nodes. We construct the corresponding hypergraph format according to the hierarchical relationships of the table.

We re-construct the structure of tabular data via hypergraph. Specifically, a hypergraph $\mathcal { G } = ( \nu , \mathcal { E } )$ consists of a set of nodes $\nu$ and hyperedges $\mathcal { E }$ . Each hyperedge $e \in { \mathcal { E } }$ is a subset of $\nu$ , i.e., $e \subseteq \nu$ . For a table $\tau$ , we represent each leaf cell, defined as a cell that does not contain any other cells within the hierarchy, as a node $v \in \mathcal V$ and each branch cell, defined as a cell that contains other cells within the hierarchy, as a hyperedge $e \in { \mathcal { E } }$ . Each hyperedge $e$ consists of nodes that belong to its hierarchical level. For example, in a simple flat table, each table cell is a node, and each column or row is a hyperedge encompassing all nodes within that column or row. Under this modeling, altering rows or columns maintains a consistent graph structure (both nodes and edges), effectively reflecting the permutation invariance of tables.

Figure 4: The proposed framework for tabular LLMs, TAMO. Given a table input, the hypergraphenhanced table encoder (Section 2.2) is used to capture the unique structure properties of the table modality. Simultaneously, we serialize the original table into a formatted text sequence. Finally, we input both the table structure and textual embeddings into LLMs, generating answers using the next token prediction paradigm. LoRA is optional.

Furthermore, to model information propagation within the hypergraph structure, we employ HyperTrans [Chen et al., 2024], a hypergraph-structure-aware transformer, as the backbone architecture of the hypergraph-enhanced table encoder. The encoder architecture integrates two distinct multiset functions [Chien et al., 2021] to effectively capture higher-order hierarchical structures in hypergraphs. These multiset functions, characterized by their permutation invariance property, are combined sequentially as depicted in Eqa.1 and Eqa.2. Each layer of the table encoder comprises two primary components, with the initial component implementing a multiset function that aggregates node-level information to update hyperedge representations:

$$
\mathbf { x } _ { e } ^ { t + 1 } = F u s i o n ( \mathbf { x } _ { e } ^ { t } , M u l t i s e t _ { 1 } ( \{ \mathbf { x } _ { v } ^ { t } \mid v \in e \} ) ) ,
$$

where $t$ refers to the current layer number; $\mathbf { x } _ { v }$ is the embedding of the node $v ; { \bf x } _ { e }$ is the embedding of the hyperedge $e$ ; the fusion layer is employed to integrate hyperedge information from the last layers, typically utilizing a multilayer perceptron (MLP) network.

The second part is another multiset function that aggregates hyperedge information to update node representations:

$$
\mathbf { x } _ { v } ^ { t + 1 } = M u l t i s e t _ { 2 } ( \{ \mathbf { x } _ { e } ^ { t + 1 } \ \mid \ v \in e \} ) .
$$

Finally, we use the Set Transformer [Lee et al., 2019] to parameterize these multiset functions for learning. Each set attention block is defined as:

$$
\begin{array} { r } { M u l t i s e t ( \mathbf { X } ) = L a y e r N o r m ( \mathbf { H } + r F F ( \mathbf { H } ) ) , } \\ { H = L a y e r N o r m ( \mathbf { X } + M u l t i H e a d ( \mathbf { S } , \mathbf { X } , \mathbf { X } ) ) , } \end{array}
$$

where S is a trainable parameter vector; $r F F$ is the row-wise feedforward layer; LayerNorm is layer normalization [Ba et al., 2016]; MultiHead is the multi-head attention mechanism [Vaswani et al., 2017]. By facilitating the mutual propagation of information between nodes and hyperedges, the model effectively learns the complex hierarchical relationships among table cells thus outputting learnable table features. This approach conceptually reframes the table from a serialized string into a distinct modality, which we position as a complete multimodal reasoning framework distinct from modality-specific encoders. A detailed discussion on this positioning is provided in Appendix D.1.

# 2.3 A Modality Interface for Integrating Table Structure Representations with LLMs

Most LLMs [Meta, 2024, Jiang et al., 2023a, OpenAI, 2022, 2023] are pre-trained on large-scale unlabeled corpora in an autoregressive manner, thereby learning rich linguistic structures and patterns. To maximize the utilization of LLMs’ powerful text understanding and reasoning capabilities for table reasoning tasks, we design a fully autoregressive interface to integrate structure representations from the tabular modality with LLMs for table reasoning tasks. The overall framework of our proposed TAMO is shown in Figure 4. We inject the structure representations learned by the hypergraphenhanced table encoder in Section 2.2 into the LLMs in a manner similar to the soft prompt [Lester et al., 2021]. This allows the LLMs to globally perceive the structural information of the tabular data before reading the textual information, thereby enhancing their understanding and reasoning abilities regarding tabular tasks.

Aligning Table Structure Representations to LLM Semantic Space. Assuming the node representations obtained through the table encoder are $\hat { \mathbf { X } } _ { \mathcal { V } } = \{ \hat { \mathbf { x } } _ { v } | v \in \mathcal { V } \} \in \mathbb { R } ^ { | \mathcal { V } | \times d _ { g } }$ , and the hyperedge representations are $\hat { \mathbf { X } } _ { \mathcal { E } } = \{ \hat { \mathbf { x } } _ { e } | e \in \mathcal { E } \} \in \mathbb { R } ^ { | \mathcal { E } | \times d _ { g } }$ . $d _ { g }$ is the hidden dimension of the table encoder. We use a multilayer perceptron (MLP) network to learn the transformation of table structure representations $\mathbf { X } _ { s t }$ into the semantic space, where we adopt a single-layer MLP as the alignment projector for simplicity and efficiency:

$$
\mathbf { X } _ { s t } = M L P ( P o o l i n g ( \hat { \mathbf { X } } _ { \nu } , \hat { \mathbf { X } } _ { \varepsilon } ) ) \in \mathbb { R } ^ { d _ { l } } ,
$$

where pooling is an information aggregation function for nodes and hyperedges, set up as mean pooling in our experiment; $d _ { l }$ is the hidden dimension of LLMs.

Generating Answers based on both Tabular and Textual Modality Information. Following previous works [Zhang et al., 2023b, Wang et al., 2024b, Herzig et al., 2020], we serialize tabular data into formatted text sequences and obtain the text embeddings of tabular data $\mathbf X _ { t t } \in \mathbb R ^ { L _ { s } \times d _ { l } }$ through the LLMs’ embedding layer. $L _ { s }$ is the length of text sequences. For questions in natural language form, we obtain the corresponding question tokens $\mathbf { X } _ { q t } \doteq \mathbb { R } ^ { L _ { q } \times d _ { l } }$ through the embedding layer similarly. $L _ { q }$ is the length of question sequences. The final answer is generated following the next token prediction paradigm:

$$
p ( { \cal A } | { \cal T } , \underline { { { Q } } } ) = \prod _ { i } ^ { n } p ( a _ { i } \mid { \bf X } _ { s t } , { \bf X } _ { t t } , { \bf X } _ { q t } , a _ { j < i } ) ,
$$

where $n$ is the number of answer tokens $\mathcal { A } = \{ a _ { 1 } , a _ { 2 } , . . . , a _ { n } \}$ . During training on downstream table reasoning datasets, we can choose to freeze the parameters of the LLMs and only learn the table encoder and alignment layers. We retain both input streams as they serve complementary, non-redundant roles. The serialized text $\mathbf { X } _ { t t }$ provides the fine-grained semantic content (the “what”), which LLMs are exceptionally skilled at processing. The hypergraph-based structure embedding $\mathbf { X } _ { s t }$ provides the global relational context (the “where”), such as row-column relationships and hierarchies, which is inherently lost during serialization. The necessity of both modalities is empirically validated in our ablation study (Appendix C.4), which shows that the graph-only approach fails on generative tasks and the full TAMO model significantly outperforms the text-only counterpart, confirming the synergistic benefit. This method allows us to capture structure representations in the tabular modality while integrating them with LLMs in a cost-effective and scalable manner.
