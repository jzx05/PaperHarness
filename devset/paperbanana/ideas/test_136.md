# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The framework of the proposed CPMN.

## Method section

# 3 Method

In this section, we elaborate on the proposed Contrastive Prototype Matching network (CPMN) for learning a unified clustering partition from fully incomplete multi-view data. As illustrated in Fig. 2, CPMN consists of three novel modules, namely correspondence-free graph contrastive learning, prototype graph matching, and prototype contrastive learning, which will be detailed in Sec. 3.1-3.3

In fully incomplete multi-view clustering, paired information across views is absent. That is, all instances have features from only one view, or the correspondences between views are completely unknown. Formally, given a fully incomplete multi-view dataset $\mathcal { X } = \{ X ^ { ( v ) } \} _ { v = 1 } ^ { V }$ with $N$ instances in $V$ views. $X ^ { ( v ) } = \{ x _ { 1 } ^ { ( v ) } , . . . , x _ { N } ^ { ( v ) } \} \in \mathbb { R } ^ { N \times d _ { v } }$ denotes the feature matrix in the $v$ -th view, where $d _ { v }$ is the feature dimension. For instances with only one view, we introduce an indicator matrix $\bar { W } \in \{ 0 , 1 \} ^ { N \times V }$ to indicate the completeness of views, where $W _ { i , v } = 1$ if instance $x _ { i }$ exists in the $v$ -th view, and $W _ { i , v } = 0$ otherwise. Thus, for any instance $x _ { i }$ of a fully incomplete dataset, $\begin{array} { r } { \sum _ { v = 1 } ^ { V } W _ { i , v } = 1 } \end{array}$ . For datasets without known correspondences, an indicator vector $U \in \{ 0 , 1 \} ^ { N }$ is used to record the aligned instances, where $U _ { i } = 1$ means the -th instance is aligned in all views, otherwise $U _ { i } = 0$ . Thus, for a fully incomplete dataset, $U _ { i } = 0$ for all $i \in [ 1 , \bar { N } ]$ . Our goal is to partition these $N$ instances into $C$ clusters.

# 3.1 Correspondence-Free Graph Contrastive Learning

To effectively address the challenges of FIMC, the initial crucial step in our CPMN is to learn latent representations for each view independently, while simultaneously encouraging cross-view consistency without relying on paired data. This stage, termed correspondence-free graph contrastive learning, is designed to uncover underlying structural similarities across views. It achieves this by first reconstructing individual view data to preserve view-specific information, and then employing a novel graph-based contrastive learning strategy to promote coherence between the learned view-specific representations, thereby laying a foundation for subsequent prototype generation and matching.

A key component for learning these initial view-specific representations is the foundational backbone network: view-specific autoencoders. For each view $v$ , the architecture comprises an encoder $E _ { v } : \mathbb { R } ^ { d _ { v } }  \mathbb { R } ^ { d _ { z } }$ and a corresponding decoder $D _ { v } : \mathbb { R } ^ { d _ { z } }  \mathbb { R } ^ { d _ { v } }$ . The encoder maps the input data x(vi to a low-dimensional latent representation $z _ { i } ^ { ( v ) } = E _ { v } ( x _ { i } ^ { ( v ) } )$ , and the decoder attempts to reconstruct the original input $\hat { x } _ { i } ^ { ( v ) } = D _ { v } ( z _ { i } ^ { ( v ) } )$ . The model is trained by minimizing the weighted reconstruction error for observed instances in each view, formulated as:

$$
L _ { R E C } = \sum _ { v } \sum _ { i } W _ { i , v } | | \hat { x } _ { i } ^ { ( v ) } - x _ { i } ^ { ( v ) } | | _ { 2 } ^ { 2 }
$$

While view-specific autoencoders can capture latent features within individual views, they do not inherently model cross-view relationships, resulting in divergent latent spaces that impede view alignment. Prevailing cross-view contrastive learning in multi-view clustering typically addresses this using cross-view instance pairs [16, 6, 22]. However, the absence of view correspondences in FIMC renders such pairwise instance selection infeasible. To overcome this limitation, we propose a correspondence-free graph contrastive learning strategy based on mutual $k$ -nearest neighbors (MNN), which establishes pseudo-alignment through feature affinity without relying on prior correspondences. To learn discriminative representations while simultaneously mitigating cross-view discrepancies, CPMN involves the separate construction of intra-view and cross-view MNN graphs, which subsequently guide the establishment of positive pairs.

For intra-view consistency, positive pairs are identified based on the MNN criterion applied to the latent representations. Specifically, a pair of representations $( z _ { i } ^ { ( v ) } , z _ { j } ^ { ( v ) } )$ from the same view $v$ is designated as positive if $z _ { j } ^ { ( v ) }$ is found among the $k$ -nearest neighbors of $z _ { i } ^ { ( v ) }$ , and conversely, $z _ { i } ^ { ( v ) }$ is also present among the $k$ -nearest neighbors of $z _ { j } ^ { ( v ) }$ . All other pairs within this view are treated as negative pairs. To quantify the affinity between these pairs, cosine similarity is utilized:

$$
S _ { i j } ^ { ( v ) } = \mathrm { s i m } ( z _ { i } ^ { ( v ) } , z _ { j } ^ { ( v ) } ) = \frac { ( z _ { i } ^ { ( v ) } ) ^ { T } z _ { j } ^ { ( v ) } } { \| z _ { i } ^ { ( v ) } \| \| z _ { j } ^ { ( v ) } \| }
$$

The objective is to pull together the representations of connected samples in the graph while pushing apart unconnected ones. Thus, the loss function can be formulated as:

$$
L _ { \mathrm { S G L } } ^ { ( v ) } = - \sum _ { i } \frac { 1 } { | \mathcal { P } _ { i } ^ { ( v ) } | } \sum _ { j \in \mathcal { P } _ { i } ^ { ( v ) } } \log \frac { \exp ( S _ { i j } ^ { ( v ) } / \tau ) } { \sum _ { k \ne i } \exp ( S _ { i k } ^ { ( v ) } / \tau ) }
$$

where $\mathcal { P } _ { i } ^ { ( v ) }$ is the set of indices of instances forming positive pairs with $z _ { i } ^ { ( v ) }$ within view $v$ , and $\tau$ is the temperature parameter.

Complementing the intra-view learning, cross-view positive pairs are established between different views, enabling alignment without correspondences. Considering a two-view example, positive pairs $( z _ { i } ^ { ( v _ { a } ) } , z _ { j } ^ { ( v _ { b } ) } )$ are similarly established if they are MNNs of each other across views $v _ { a }$ and $v _ { b }$ . All other pairings between these views are treated as negative pairs. Cosine similarity is again employed to measure the similarity, denoted as S(va,vb)ij $S _ { i j } ^ { ( v _ { a } , v _ { b } ) ^ { - } } = \mathrm { s i m } ( z _ { i } ^ { ( v _ { a } ) } , z _ { j } ^ { ( v _ { b } ) } )$ . Cross-view graph contrastive learning aims to uncover and align latent structures, thereby achieving partial representation consistency despite the absence of correspondence.The loss function takes a similar form to the single-view contrastive loss:

$$
L _ { \mathrm { C G L } } ^ { ( v _ { a } , v _ { b } ) } = - \sum _ { i } \frac { 1 } { | \mathcal { P } _ { i } ^ { ( v _ { a } , v _ { b } ) } | } \sum _ { j \in \mathcal { P } _ { i } ^ { ( v _ { a } , v _ { b } ) } } \log \frac { \exp ( S _ { i j } ^ { ( v _ { a } , v _ { b } ) } / \tau ) } { \sum _ { k } \exp ( S _ { i k } ^ { ( v _ { a } , v _ { b } ) } / \tau ) }
$$

$\mathcal { P } _ { i } ^ { ( v _ { a } , v _ { b } ) }$ is the set of indices of instances from view $v _ { b }$ forming positive pairs with $z _ { i } ^ { ( v _ { a } ) }$

The overall objective for this initial stage of correspondence-free graph contrastive learning, denoted as ${ \mathcal { L } } _ { \mathrm { C F G C } }$ , integrates the aforementioned losses:

$$
\mathcal { L } _ { \mathrm { C F G C } } = L _ { \mathrm { R E C } } + \lambda L _ { \mathrm { G L } } , \quad L _ { \mathrm { G L } } = \sum _ { v } L _ { \mathrm { S G L } } ^ { ( v ) } + \sum _ { v _ { a } } \sum _ { v \neq v _ { a } } L _ { \mathrm { C G L } } ^ { ( v _ { a } , v _ { b } ) }
$$

where $\lambda$ is a trade-off parameter between the two losses.

Following the representation learning guided by ${ \mathcal { L } } _ { \mathrm { C F G C } }$ , initial view-specific cluster structures are derived. Specifically, K-Means is applied to the latent representations $Z ^ { ( v ) }$ to obtain preliminary clustering assignments and a set of prototypes $\mathcal { C } ^ { ( v ) } \in \mathbb { R } ^ { C \times d _ { z } }$ . These prototypes are crucial for the subsequent graph matching.

# 3.2 Prototype Graph Matching

Following the correspondence-free contrastive learning, we successfully obtain view-specific representations and initial cluster prototypes for each view. However, these prototypes are independently derived and thus lack explicit cross-view correspondences. To bridge this gap, we devise a prototype graph matching strategy to establish correspondence to enable cross-view learning and fusion.

To establish an alignment between the independently derived sets of prototypes from different views (e.g., view $v _ { a }$ and view $v _ { b }$ ), we formulate this challenge as a principled optimization problem, specifically the classic Linear Assignment Problem (LAP), which can be modeled via bipartite graph matching. In our model, one set of nodes in the bipartite graph consists of the $C$ prototypes from view $v _ { a }$ , denoted $\mathcal { C } ^ { ( v _ { a } ) } = \{ c _ { 1 } ^ { ( v _ { a } ) } , . . . , c _ { C } ^ { ( v _ { a } ) } \}$ , and the other set comprises the $C$ prototypes from view $v _ { b }$ , $\mathcal { C } ^ { ( v _ { b } ) } = \{ c _ { 1 } ^ { ( v _ { b } ) } , . . . , c _ { C } ^ { ( v _ { b } ) } \}$ . An edge between a prototype $c _ { i } ^ { ( v _ { a } ) }$ and a prototype $c _ { j } ^ { ( v _ { b } ) }$ represents a potential correspondence, and the core task is to find the most plausible one-to-one mapping between these two sets.

To quantify the suitability of each potential match, we construct a cost matrix $M ^ { ( v _ { a } , v _ { b } ) } \in \mathbb { R } ^ { C \times C }$ , where M (va,vb) represents the cost of matching the $i$ -th prototype from view $v _ { a }$ , with the $j$ -th prototype from view $v _ { b }$ . This cost is based on the dissimilarity between prototypes, which is formulated as:

$$
M _ { i j } ^ { ( v _ { a } , v _ { b } ) } = \frac { 1 } { \exp ( \sin ( c _ { i } ^ { ( v _ { a } ) } , c _ { j } ^ { ( v _ { b } ) } ) ) } , ~ \sin ( c _ { i } ^ { ( v _ { a } ) } , c _ { j } ^ { ( v _ { b } ) } ) = \frac { { ( c _ { i } ^ { v _ { a } } ) } ^ { \top } c _ { j } ^ { v _ { b } } } { \| c _ { i } ^ { v _ { a } } \| \| c _ { j } ^ { v _ { b } } \| }
$$

where $c _ { i } ^ { v _ { a } }$ denotes the $i$ -th prototype from view $v _ { a }$ .

The goal is to find an optimal permutation of indices, $\pi : { \mathcal { C } } ^ { ( v _ { a } ) } \to { \mathcal { C } } ^ { ( v _ { b } ) }$ , that establishes a one-to-one mapping. This mapping assigns each prototype c(va)i in view va to a unique prototype c(vb)π(i) in view $v _ { b }$ , such that the cumulative cost of all matches is minimized. This objective can be expressed as:

$$
\operatorname* { m i n } _ { \pi } \sum _ { i = 1 } ^ { C } M _ { i , \pi ( i ) }
$$

This formulation guarantees that the problem is solvable in polynomial time. We find the globally optimal solution using the efficient Hungarian algorithm [13]. The output of the algorithm is the optimal matching, providing a mapping from the prototype indices of view $v _ { a }$ to those of view $v _ { b }$ .

The established correspondence between prototypes creates a vital bridge for transferring clustering information across views. This enables us to incorporate cross-view category information into contrastive learning, using the category information in one view to guide the clustering in another.

# 3.3 Prototype Contrastive Learning

Leveraging the globally optimal prototype alignment, this stage transitions the learning objective from structure discovery to semantic refinement. It utilizes the matched prototypes as robust categorical anchors to refine both representations and prototypes. By contrasting instances with these anchors, this module elevates the alignment objective from the initial MNN-based structural similarity to a higher-order, globally consistent semantic alignment in the latent space. Additionally, for dynamic updates to cluster assignments and prototypes, a learnable clustering layer is used to replace the previous K-means methodology.

This prototype contrastive learning leverages the prototype mapping $\pi : { \mathcal { C } } ^ { ( v _ { a } ) } \to { \mathcal { C } } ^ { ( v _ { b } ) }$ established previously to guide representation refinement. For a given representation z(va)i , let j be the index of the prototype $c _ { j } ^ { ( v _ { a } ) }$ to which it is assigned within view $v _ { a }$ . The core idea is to encourage $z _ { i } ^ { ( v _ { a } ) }$ to be simultaneously similar to its assigned prototype $c _ { j } ^ { ( v _ { a } ) }$ and to the corresponding prototype in view $v _ { b }$ cπ(j) . This objective is realized through two complementary loss components, defined as:

$$
\begin{array} { r } { L _ { \mathrm { S P L } } ^ { ( v ) } = - \displaystyle \sum _ { i } \log \frac { \exp ( S c _ { i j } ^ { ( v ) } / \tau ) } { \sum _ { c = 1 } ^ { C } \exp ( S c _ { i c } ^ { ( v ) } / \tau ) } , ~ } \\ { L _ { \mathrm { C P L } } ^ { ( v _ { a } , v _ { b } ) } = - \displaystyle \sum _ { i } \log \frac { \exp ( S c _ { i j } ^ { ( v _ { a } , v _ { b } ) } / \tau ) } { \sum _ { c = 1 } ^ { C } \exp ( S c _ { i c } ^ { ( v _ { a } , v _ { b } ) } / \tau ) } } \end{array}
$$

Here, for instance $z _ { i } ^ { ( v ) }$ , the index $j$ in the numerators $S c _ { i j } ^ { ( v ) }$ and $S c _ { i j } ^ { ( v _ { a } , v _ { b } ) }$ refers to its assigned prototype index for the positive term. Thus, $L _ { \mathrm { S P L } } ^ { ( v ) }$ promotes the proximity of each representation $z _ { i } ^ { ( v ) }$ to its assigned prototype $c _ { j } ^ { ( v ) }$ within view $v$ SPL . Concurrently, $L _ { \mathrm { C P L } } ^ { ( v _ { a } , v _ { b } ) }$ fosters alignment by encouraging $z _ { i } ^ { ( v _ { a } ) }$ from view $v _ { a }$ to be closer to the cross-view corresponding prototype $c _ { \pi ( j ) } ^ { ( v _ { b } ) }$ in view $v _ { b }$ . The terms $S c _ { i j } ^ { ( v ) } = \sin ( z _ { i } ^ { ( v ) } , c _ { j } ^ { ( v ) } )$ and $S c _ { i j } ^ { ( v _ { a } , v _ { b } ) } = \sin ( z _ { i } ^ { ( v _ { a } ) } , c _ { \pi ( j ) } ^ { ( v _ { b } ) } )$ represent the cosine similarity between representations and prototypes, within or across views respectively.

To further enhance cluster coherence and embedding discriminability, a self-supervision strategy inspired by [7] is integrated within the learnable clustering layers. For each instance $z _ { i } ^ { ( v ) } , q _ { i k } ^ { ( v ) }$ denotes its soft assignment to prototypes $c _ { k } ^ { ( v ) }$ , which is computed using the Student’s t-distribution [20] as:

$$
q _ { i k } ^ { ( v ) } = \frac { ( 1 + | | z _ { i } ^ { ( v ) } - c _ { k } ^ { ( v ) } | | _ { 2 } ^ { 2 } ) ^ { - 1 } } { \sum _ { j = 1 } ^ { C } ( 1 + | | z _ { i } ^ { ( v ) } - c _ { j } ^ { ( v ) } | | _ { 2 } ^ { 2 } ) ^ { - 1 } }
$$

Subsequently, an auxiliary target distribution $p _ { i k } ^ { ( v ) }$ is formulated by sharpening $q _ { i k } ^ { ( v ) }$ as:

$$
p _ { i k } ^ { ( v ) } = \frac { { ( q _ { i k } ^ { ( v ) } ) ^ { 2 } } / { \sum _ { j } q _ { j k } ^ { ( v ) } } } { { \sum _ { k ^ { \prime } } \left( ( q _ { i k ^ { \prime } } ^ { ( v ) } ) ^ { 2 } / \sum _ { j } q _ { j k ^ { \prime } } ^ { ( v ) } \right) } }
$$

The clustering refinement is then driven by minimizing the Kullback-Leibler (KL) divergence between the current soft assignment distribution $Q ^ { ( v ) }$ and the target distribution $P ^ { ( v ) }$ for each view:

$$
L _ { \mathrm { C L U } } = \sum _ { v } \sum _ { i } D _ { \mathrm { K L } } ( P _ { i } ^ { ( v ) } | | Q _ { i } ^ { ( v ) } )
$$

where P (v) and $Q _ { i } ^ { ( v ) }$ are the target distribution and current soft assignment vectors for instance $z _ { i } ^ { ( v ) }$ , respectively, and $D _ { \mathrm { K L } }$ denotes the KL divergence.

The overall optimization objective for the prototype contrastive learning stage is a weighted sum of the clustering loss and the prototype contrastive losses:

$$
\mathcal { L } _ { \mathrm { P C L } } = L _ { \mathrm { C L U } } + \gamma L _ { \mathrm { P L } } , \quad L _ { \mathrm { P L } } = \sum _ { v } L _ { \mathrm { S P L } } ^ { ( v ) } + \sum _ { v _ { a } } \sum _ { v _ { b } \neq v _ { a } } L _ { \mathrm { C P L } } ^ { ( v _ { a } , v _ { b } ) }
$$

where $\gamma$ is a trade-off parameter between the two losses. Joint optimization of these terms produces discriminative representations and refined prototypes, culminating in a robust clustering solution for fully incomplete multi-view data.
