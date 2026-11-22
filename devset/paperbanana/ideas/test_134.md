# 3 Models

## Figure caption (what the figure must convey)

Figure 1: Computation flow. The upper part illustrates the embedding process for a single LIA formula, as described in Sections 3.2 to 3.5. The lower part shows the disjunct selection mechanism, described in Section 3.6.

## Method section

# 3 Models

We now describe our approach to generating simple interpolants, following the lines described in Section 2.2. Since every LIA formula can be converted to its disjunctive normal form, below we always treat an input formula of an interpolation problem as a set (or sequence) of conjunctive formulas. Each formula in this set is referred to as a disjunct.

# 3.1 Motivation

A naive way to improve upon the logical methods in Section 2.2 is to replace the counterexampleguided selection of formulas with learned heuristics. There are however two major drawbacks with this approach. The first is that it would require multiple invocations of both the model and the SMT solver throughout the computation. This is because we are essentially constructing the subsets of the two input formulas from the bottom up. Each time the SMT solver provides feedback on the validity of a candidate interpolant, the model is called to make a prediction. A new candidate is then composed, and the process is repeated. This becomes increasingly expensive as the input formulas grow larger. The second drawback is the lack of a clear definition of ground truth in this setting. Given any timestep $t$ and the selected subsets $( S _ { A } ) _ { t }$ and $( S _ { B } ) _ { t }$ , it is possible that no disjunct from the two input formulas, if added to $( S _ { A } ) _ { t }$ or $( S _ { B } ) _ { t }$ , will immediately yield a valid interpolant between $A$ and $B$ . In such cases, no definitive signal can be provided to properly train the model.

A better way to achieve a similar improvement is to lazily sample the disjuncts in a top-down manner. That is, we want the model to directly construct subsets $S _ { A } \subset A$ and $S _ { B } \subset B$ such that the interpolant between them is also a valid interpolant between $A$ and $B$ . Once these subsets are identified, we only need to run the interpolation solver once on them.

This is a challenging task. Mathematically, any interpolant between $A$ and $B$ is also a valid interpolant between any $S _ { A } \subset A$ and $S _ { B } \subset B$ . However, it is not generally true that there exist $S _ { A } \subset A$ and $S _ { B } \subset B$ such that any interpolant between them is a valid interpolant between $A$ and $B$ .

In practice, lazily sampling a small number of disjuncts from $A$ and $B$ often suffices to find an interpolant for $A$ and $B$ [1]. However, this heavily depends on the underlying mechanics of the interpolation solver. Given the same $S _ { A } \subset A$ and $S _ { B } \subset B$ , different solvers may produce different interpolants, and not all of them are necessarily valid interpolants for $A$ and $B$ .

This implies that an ideal model will inevitably need to internalize certain aspects of the target solver’s behavior. Modern SMT solvers such as Z3 have complex codebases and decades of carefully tuned optimizations. It would be fascinating if even a portion of such a solver could be approximated by a relatively small model.

We emphasize the importance of a lightweight approach and intentionally avoid relying on large language models (LLMs). This choice is motivated by the fact that both the speed and accuracy of interpolation solving are critical for downstream verification tasks.

To achieve this, we develop a model with two components: an encoder that learns representations of disjunction-free LIA formulas using a message-passing graph neural network, followed by an attention-based selector network that selects appropriate disjuncts from the original input formulas. The high-level computation flow is illustrated in Figure 1.

# 3.2 Encoding LIA Formulas

Given a LIA formula, we first obtain its graph representation by converting it into the corresponding abstract syntax tree (AST). Each node in the formula graph is represented by a feature vector $\bar { \mathbf { x } } _ { i } \in \mathbb { R } ^ { \bar { d } }$ , where $d = 1 + d _ { t } + 1 + 1$ , comprising:

• A discrete node type indicator $t _ { i } \in \{ 0 , 1 , 2 \}$ representing operators, variables, and constants, respectively

Figure 1: Computation flow. The upper part illustrates the embedding process for a single LIA formula, as described in Sections 3.2 to 3.5. The lower part shows the disjunct selection mechanism, described in Section 3.6.

• A learnable token embedding vector $\mathbf { e } _ { i } \in \mathbb { R } ^ { d _ { t } }$ capturing semantic information • A depth value $h _ { i } \in \mathbb { N }$ indicating the node’s position in the formula tree • A raw value $v _ { i } \in \mathbb { Z }$ for constant nodes (zero-padded for non-constants)

A LIA formula is thus represented by a set of node features along with the corresponding edge information, which are then processed by a message-passing graph neural network to compute feature embeddings.

We use a message-passing neural network architecture specifically designed to learn representations of integer arithmetic formulas. The model employs a hierarchical feature embedding scheme followed by multiple rounds of message passing to capture both local arithmetic constraints and the global structure of the formula.

# 3.3 Feature Embedding

The raw node features are transformed into a latent representation through a multi-component embedding network:

$$
\begin{array} { r l } & { \mathbf { z } _ { i } ^ { t y p e } = \mathbf { E m b } _ { t y p e } ( t _ { i } ) \in \mathbb { R } ^ { d _ { h } / 4 } } \\ & { \mathbf { z } _ { i } ^ { t o k e n } = \mathbf { M } \mathbf { L } \mathbf { P } _ { t o k e n } ( \mathbf { e } _ { i } ) \in \mathbb { R } ^ { d _ { h } / 2 } } \\ & { \mathbf { z } _ { i } ^ { d e p t h } = \mathbf { M } \mathbf { L } \mathbf { P } _ { d e p t h } ( h _ { i } ) \in \mathbb { R } ^ { d _ { h } / 8 } } \\ & { \mathbf { z } _ { i } ^ { v a l u e } = \mathbf { M } \mathbf { L } \mathbf { P } _ { v a l u e } ( v _ { i } ) \in \mathbb { R } ^ { d _ { h } / 8 } } \end{array}
$$

where $d _ { h }$ is the hidden dimension. These embeddings are concatenated and passed through a feature combination network:

$$
\begin{array} { r } { \mathbf h _ { i } ^ { ( 0 ) } = \mathrm { L a y e r N o r m } ( \mathbf M \mathbf L \mathbf P _ { c o m b } ( [ \mathbf z _ { i } ^ { t y p e } ; \mathbf z _ { i } ^ { t o k e n } ; \mathbf z _ { i } ^ { d e p t h } ; \mathbf z _ { i } ^ { v a l u e } ] ) ) } \end{array}
$$

The resulting node embeddings are then refined through multiple rounds of message passing: in each round, a message is computed for every edge based on the concatenation of the source and target node embeddings, passed through a multi-layer perceptron (MLP), and then aggregated additively at the target node.

# 3.4 Message Passing

Our message passing scheme iteratively updates node representations over $L$ layers. At each layer $l$ , the message function $M ^ { ( l ) }$ and update function $U ^ { ( l ) }$ are defined as:

$$
\begin{array} { l } { { \displaystyle { \bf { m } } _ { i , j } ^ { ( l ) } = M ^ { ( l ) } ( { \bf { h } } _ { i } ^ { ( l ) } , { \bf { h } } _ { j } ^ { ( l ) } ) = \bf { M L P } } _ { m s g } ^ { ( l ) } ( [ { \bf { h } } _ { i } ^ { ( l ) } ; { \bf { h } } _ { j } ^ { ( l ) } ] ) } \ ~  \\ { { \displaystyle ~ { \bf { a } } _ { i } ^ { ( l ) } = \sum _ { j \in \mathcal { N } ( i ) } { \bf { m } } _ { i , j } ^ { ( l ) } } \ ~ } \\ { { \displaystyle { \bf { h } } _ { i } ^ { ( l + 1 ) } = U ^ { ( l ) } ( { \bf { h } } _ { i } ^ { ( l ) } , { \bf { a } } _ { i } ^ { ( l ) } ) = \mathrm { L a y e r N o r m } ( { \bf { h } } _ { i } ^ { ( l ) } + { \bf { M L P } } _ { u p d } ^ { ( l ) } ( [ { \bf { h } } _ { i } ^ { ( l ) } ; { \bf { a } } _ { i } ^ { ( l ) } ] ) ) } \ ~ } \end{array}
$$

where $\mathcal { N } ( i )$ denotes the neighbors of node $i$ in the formula graph. Residual connections and layer normalization are applied at each layer to stabilize training.

# 3.5 Formula-Level Representation

After the message-passing phase, node embeddings are aggregated into a single graph-level vector. Specifically, we compute the final latent representation for the formula using the node embeddings in its AST. The final graph representation is obtained by combining global mean and sum pooling operations:

$$
\mathbf { g } = \frac { 1 } { 2 } ( \mathrm { m e a n p o o l } ( \{ \mathbf { h } _ { i } ^ { ( L ) } \} _ { i = 1 } ^ { N } ) + \mathrm { s u m p o o l } ( \{ \mathbf { h } _ { i } ^ { ( L ) } \} _ { i = 1 } ^ { N } ) )
$$

followed by a final transformation:

$$
\mathbf { y } = \mathbf { M } \mathbf { L } \mathbf { P } _ { o u t } ( \mathbf { g } )
$$

This architecture explicitly captures both local arithmetic relationships through message passing and global formula structure through hierarchical embedding and pooling mechanisms. The resulting formula-level embedding is then ready for downstream tasks, including—but not limited to—our lazy sampling method for interpolation solving. The process of encoding a (disjunction-free) LIA formula and computing its latent representation is illustrated in the upper part of Figure 1.

# 3.6 Selector Network

By the nature of interpolation solving, the two input formulas must be interdependent when deciding whether a particular disjunct is necessary. Each disjunct in $A$ should be aware of every disjunct in $B$ , and vice versa, in order to compute a valid interpolant. Moreover, since we are particularly interested in identifying redundancy within the input formulas, each formula in $A$ (respectively, in $B$ ) should also attend to other formulas within $A$ (or $B$ ). For this reason, we employ self-attention rather than cross-attention in the selector network.

Given the two sequences of embeddings for formulas in $A$ and $B$ computed by the GNN, we first concatenate them to obtain a matrix of formula embeddings $\mathbf { X } \in \mathbb { R } ^ { N \times d }$ , where $N$ is the total number of formulas in $A \cup B$ , and $d$ is the embedding dimension.

To preserve set membership information, each embedding in $\mathbf { X }$ is augmented with a learnable positional encoding. Specifically, a trainable vector $\mathbf { e } _ { A } \in \mathbb { R } ^ { d }$ is added to all embeddings corresponding to formulas in set $A$ , and a separate vector ${ \bf e } _ { B } \in \mathbb { R } ^ { d }$ is added to those from set $B$ . This produces set-aware input embeddings:

$$
{ \tilde { \mathbf { X } } } = \mathbf { X } + \mathbf { E } , \quad { \mathrm { w h e r e } } \quad \mathbf { E } _ { i , j , : } = \left\{ { \begin{array} { l l } { \mathbf { e } _ { A } } & { { \mathrm { i f ~ } } \sec { \mathrm { ~ i d } } \mathbf { s } _ { i , j } = 0 \quad ( { \mathrm { i n d i c a t i n g ~ s e t ~ } } A ) } \\ { \mathbf { e } _ { B } } & { { \mathrm { i f ~ } } \sec { \mathrm { ~ i d } } \mathbf { s } _ { i , j } = 1 \quad ( { \mathrm { i n d i c a t i n g ~ s e t ~ } } B ) } \end{array} } \right.
$$

This enriched input $\tilde { \mathbf { X } }$ is passed through a series of self-attention and feedforward blocks, enabling each disjunct to attend to all others in the combined input. In particular, self-attention computes attention weights $\alpha _ { i j }$ that quantify the influence of formula $j$ on formula $i$ , allowing the model to reason about interdependencies and relative importance across $A \cup B$ .This is especially valuable when certain formulas are redundant or contextually less informative. The combination of set-aware encoding and self-attention allows the selector to make globally informed decisions about which disjuncts are most relevant in context.

The resulting tensor is then passed through a feedforward scoring head, which projects each formula embedding to a scalar score used to rank disjuncts from the input formulas.
