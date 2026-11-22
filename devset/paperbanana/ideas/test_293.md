# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: The illustration of a single layer of the proposed MvCGE.

## Method section

# 3 Methodology

Notation We define an attributed graph as $\mathcal { G } = ( \nu , \mathcal { E } , \mathbf { X } )$ , where $\nu$ is the node set with cardinality $| \nu | = N$ , and $\mathcal { E }$ is the edge set. The graph’s topology is represented by its adjacency matrix $\mathbf { \dot { A } } \in \{ 0 , 1 \} ^ { N \times N }$ . The node attributes are represented by a feature matrix $\mathbf { \bar { X } } \in \mathbb { R } ^ { \mathbf { \breve { N } } \times D }$ , where $D$ is the dimension of the node features. The degree matrix $\mathbf { D } \in \mathbb { R } ^ { N \times N }$ is a diagonal matrix where $\begin{array} { r } { \mathbf { D } _ { i i } = \sum _ { j } \mathbf { A } _ { i j } } \end{array}$ . The graph Laplacian is defined as $\mathbf { L } = \mathbf { D } - \mathbf { A }$ or $\mathbf { L } = \mathbf { I } - \mathbf { \bar { D } } ^ { - \frac { 1 } { 2 } } \mathbf { A } \mathbf { D } ^ { - \frac { 1 } { 2 } }$ for its symmetric version. A multi-view graph describes a set of graphs $\{ \mathcal { G } _ { v } : v \in [ V ] \}$ where the node set $\nu$ is associated with heterogeneous information. The $v$ -th graph can be defined as $\mathcal { G } _ { v } = ( \nu , \mathcal { E } _ { v } , \mathbf { X } )$ with corresponding adjacency matrix $\mathbf { A } _ { v }$ and shared attribute $\mathbf { X }$ .

Figure 2: The illustration of a single layer of the proposed MvCGE.

Motivation In this subsection, we will discuss existing paradigms from the lens of graph filters. To begin with, it is known that the Laplacian matrix can be decomposed as $\mathbf { L } = \mathbf { U } \bar { \mathbf { M } } \bar { \mathbf { U } } ^ { \top }$ , which essentially induces a Fourier transform on the graph domain, where eigenvectors correspond to Fourier components and eigenvalues represent frequencies of the graph. Take $\mathbf { X }$ as the input signal, the general form of a graph convolutional layer can be written as

$$
\hat { \mathbf { X } } = f _ { \Theta } ( \mathcal { G } , \mathbf { X } ) ,
$$

where $f _ { \Theta }$ is a function parameterized with $\Theta$ . For the early spectral GNNs [Bruna et al., 2014], the function is specified as $h _ { \Theta } ( { \mathbf { L } } ) \mathbf { X }$ , where $h _ { \Theta } ( \mathbf { L } )$ is a parameterized graph filter. Due to the high computational burden, researchers then proposed to approximate the graph filter by a polynomial [Defferrard et al., 2016], as

$$
f _ { \Theta } ( \mathcal { G } , { \mathbf { X } } ) = \sum _ { t = 0 } ^ { T } \theta _ { t } { \mathbf { L } } ^ { t } { \mathbf { X } } ,
$$

where $\Theta = \{ \theta _ { t } : t \in [ T ] \}$ are the parameters. [Defferrard et al., 2016] achieved fast localized filters by using Chebyshev expansion, and the famous GCN [Kipf and Welling, 2017] further fixed $T = 2$ and simplified the convolution to bridge the spectral and spatial GNNs in a unified form. Therefore, without loss of generality, we describe the recursive formula of multi-layer modern GNNs:

$$
\mathbf { H } ^ { ( l + 1 ) } = f _ { \ u { \Theta } ^ { ( l ) } } ( \mathcal { G } , \mathbf { H } ^ { ( l ) } ) ,
$$

where $\mathbf { H } ^ { ( l ) } \in \mathbb { R } ^ { N \times D _ { l + 1 } }$ is the input of the $l$ -th layer, which is initialized by $\mathbf { H } ^ { ( 0 ) } = \mathbf { X }$ , and $\Theta ^ { ( l ) }$ can be regarded as the extended multi-channel parameters of the graph filter. Training GNNs through optimizing the graph filter parameters $\Theta ^ { ( l ) }$ in each layer results in their powerful performance in graph-based machine learning tasks.

These GNNs have been rapidly applied to more complex and realistic multi-view graph scenarios. To ensure consistency across views, many approaches typically adopt a unified and shared model across all views. This strategy naturally enables highly collaborative learning among views by the weight sharing, which leads to good consistency, but it often struggles to effectively model the multiplex graph structures inherent to diverse views. Considering any two views, we typically aim for the graph filter to produce results that exhibit consensus rather than significant disagreement. However, the effectiveness of a shared graph filter applied to two graph structures is significantly influenced by the spectral gap between these graphs. Discussions on the transferability or stability of graph filters are usually based on demanding assumptions [Ruiz et al., 2020; Gama et al., 2020; Levie et al., 2021]. In other words, when the structures of the two graphs differ substantially, it becomes challenging to ensure that the graph filter achieves optimal performance across both views. An intuitive solution is to assign a separate graph filter to each view, allowing each view to learn parameters tailored to its own needs. This approach has been widely considered. However, while it takes into account more complementarities compared to a shared filter, it inevitably swings to the other extreme by sacrificing consistency in the architecture. Furthermore, the number of sub-modules is directly related to the number of views, which limits its flexibility. To address these limitations, we aim to engineer an MGNN framework that ensures scalable integration of inter-view dynamics, thereby better capturing and balancing the consistency and complementarity.

Overall Framework To begin with, let us consider the input from the $v$ -th view and define the following layer-wise formulation:

$$
\mathbf { H } _ { v } ^ { ( l + 1 ) } = \mathcal { F } _ { \Phi ^ { ( l ) } } ( \mathcal { G } _ { v } , \mathbf { H } _ { v } ^ { ( l ) } ) ,
$$

where $\mathbf { H } _ { v } ^ { ( l ) }$ denotes the $v$ -th graph embedding at the $l$ -th layer with $\mathbf { H } _ { v } ^ { ( 0 ) } = \mathbf { X }$ , and the function $\mathcal { F } _ { \Phi ^ { ( l ) } }$ with trainable parameter set $\bar { \Phi } ^ { ( \bar { l } ) }$ is assembled by multiple graph convolutions:

$$
\mathcal { F } _ { \Phi ^ { ( l ) } } ( \mathcal { G } _ { v } , \mathbf { H } _ { v } ^ { ( l ) } ) = \mathcal { R } _ { \Psi ^ { ( l ) } } \big ( \big \{ f _ { \Theta _ { m } ^ { ( l ) } } ( \mathcal { G } _ { v } , \mathbf { H } _ { v } ^ { ( l ) } ) : m \in [ M ] \big \} \big ) ,
$$

where $\mathcal { R } _ { \Psi ^ { ( l ) } }$ denotes the routing function parameterized by $\Psi ^ { ( l ) }$ , and $\Phi ^ { ( l ) } = \{ \Psi ^ { ( l ) } , \Theta _ { m } ^ { ( l ) } : m \in [ M ] \}$ . Building upon this, we introduce an ensemble of multiple graph filters, $\mathcal { F } _ { \Phi ^ { ( l ) } }$ , aiming to leverage graph filters equipped with distinct parameters to collaboratively process graph information from different views. Specifically, by designing the router $\mathcal { R } _ { \Psi ^ { ( l ) } }$ , appropriate combinations of graph filters are selected to handle potentially heterogeneous structures from various views. Subsequently, we consider processing a multi-view graph and constructing a multi-layer network. The proposed MvCGE framework calculates the final representation $\mathbf { H } \in \mathbb { \breve { R } } ^ { N \times C }$ by

$$
\mathbf { H } = \mathcal { A } _ { \Xi } \big ( \big \{ \mathbf { H } _ { v } = \mathcal { F } _ { \Phi } ( \mathcal { G } _ { v } , \mathbf { X } ) : v \in [ V ] \big \} \big ) ,
$$

where $\mathbf { H } _ { v } \in \mathbb { R } ^ { N \times C }$ is the $v$ -th learned final embedding, $A _ { \Xi }$ is a multi-view aggregation function with parameter set $\Xi$ , and $\mathcal { F } _ { \Phi }$ is defined by concatenating $L$ layer-wise functions:

$$
\mathcal { F } _ { \Phi } : = \mathcal { F } _ { \Phi ^ { ( 0 ) } } \circ \mathcal { F } _ { \Phi ^ { ( l ) } } \circ \cdot \cdot \cdot \circ \mathcal { F } _ { \Phi ^ { ( L - 1 ) } } ,
$$

The entire function $\mathcal { F } _ { \Phi ^ { ( l ) } }$ is expected to be shared across views, thereby facilitating inherent inter-view interactions. In our framework, $\mathcal { F } _ { \Phi }$ is shared across views, and this characteristic ensures sufficient interaction between the graphs of different views at the architectural level. That is, all parameters $\Phi$ in the model are trained across the graphs of all views to capture consensus. Additionally, each layer $\mathcal { F } _ { \Phi ^ { ( l ) } }$ of $\mathcal { F } _ { \Phi }$ integrates multiple graph experts $f _ { \boldsymbol { \Theta } _ { m } ^ { ( l ) } }$ , which ensures that the model has sufficient capacity to adapt to the data of each view, thereby capturing their complementarities. Note that the number of graph experts $M$ is independent of the number of views $V$ , which provides the model with additional flexibility. Therefore, MvCGE strikes a balance between the inherent requirements for consistency and complementarity in multi-view learning. After outlining the framework of MvCGE, the following subsection will discuss the details and specific implementation.

Layer-wise Collaborative Graph Experts For the aforementioned design ideas, we implement our framework by drawing inspiration from the concept of MoE. Formally, given the input of the $v$ -th view in the $l$ -th layer $\mathbf { H } _ { v } ^ { ( l ) }$ , we specify that $\mathcal { F } _ { \Phi ^ { ( l ) } }$ aggregate decisions from several graph experts by

$$
[ \mathbf { H } _ { v } ^ { ( l + 1 ) } ] _ { i , : } = \sum _ { m \in [ M ] } [ \mathbf { Gamma } _ { v } ^ { ( l ) } ] _ { i , m } f _ { \bigotimes _ { m } ^ { ( l ) } } \big ( \mathcal { G } _ { v } , \mathbf { H } _ { v } ^ { ( l ) } \big ) _ { i , : } ,
$$

where $\mathbf { r } _ { v } ^ { ( l ) } \in \mathbb { R } ^ { N \times M }$ is the $v$ -th routing matrix that contains the routing weights of all the graph filters in the $l$ -th layer, which acts as graph experts in this framework. Through this layer-wise design, each layer of MvCGE can be viewed as an independent MoE and is controlled by a specific router, allowing for more flexible selection and combination of graph experts.

Next, we specify the routing function $\mathcal { R } _ { \Psi ^ { ( l ) } }$ , whose role is to select the appropriate combinations of experts for each node in each view. We propose an improved graph-aware top- $k$ gating mechanism. Specifically, we denote the gating weight of the $i$ -th sample in the $v$ -th view to the $m$ -th expert as

$$
\begin{array} { r l } & { [ \mathbf { \Gamma } _ { v } ^ { ( l ) } ] _ { i , m } = \mathrm { S o f t m a x } \big ( g _ { \Psi ^ { ( l ) } } ( \mathcal { G } _ { v } , \mathbf { H } _ { v } ^ { ( l ) } ) _ { i , : } \big ) } \\ & { \mathrm { s . t . } \ \big \| g _ { \Psi ^ { ( l ) } } ( \mathcal { G } _ { v } , \mathbf { H } _ { v } ^ { ( l ) } ) _ { i , : } \big \| _ { 0 } = K , \forall i \in [ n ] , } \end{array}
$$

where the gating module $g _ { \Psi } ( \iota )$ outputs an $m$ -dimensional vector acting as the weights for integrating outputs from diverse experts. Note that this module has a constraint to ensure sparse gating. In

multi-view graph learning scenarios, the design of $g _ { \Psi } ( l )$ is critical, as it is key to preserving view specificity. It must both perceive the graph and view-level patterns.

$$
g _ { \Psi ^ { ( l ) } } ( \mathcal { G } _ { v } , \mathbf { H } _ { v } ^ { ( l ) } ) _ { i , : } = \mathrm { T o p } K \big ( [ \mathcal { P } ( \{ [ \mathbf { H } _ { v } ^ { ( l ) } ] _ { i , j } , j \in \mathcal { S } _ { i } \} ) ] | \mathcal { P } ( \mathbf { H } _ { v } ^ { ( l ) } ) ] \mathbf { W } _ { \mathrm { g a t e } } ^ { ( l ) } \big ) .
$$

where $\mathcal { P }$ is a pooling function and $s _ { i }$ is the node set associated with a sampled local subgraph of node $i$ . Therefore, $\bar { \mathcal { P } } ( \{ [ \mathbf { H } _ { v } ^ { ( l ) } ] _ { i , j } , j \in \mathcal { S } _ { i } \} )$ and $\mathcal { P } ( \mathbf { H } _ { v } ^ { ( l ) } )$ respectively encode the local graph structure and view-specific global information. $\mathbf { W } _ { \mathrm { g a t e } } \in \mathbb { R } ^ { N \times M }$ is the trainable parameter matrix mapping the input to clean and noisy gating scores, respectively. $\mathrm { T o p } K$ is the top- $K$ function defined as $\mathrm { T o p } _ { k } ( \mathbf { \bar { x } } ) _ { i } = \mathbf { x } _ { i } \cdot \mathbb { I } \{ \mathbf { x } _ { i } \geq \delta \}$ with $\mathbb { I }$ being the indicator function and $\delta$ being the $K$ -th largest value of $\mathbf { x }$ , such that only the experts with top- $K$ gating weight are selected.

Acceleration Trick When processing large-scale graphs, graph convolution operations can become a major bottleneck due to the massive number of edges. The employment of multiple graph experts imposes additional computational overhead. Therefore, we consider further specializing the graph experts and propose an acceleration trick. We formalize the graph expert as

$$
f _ { \boldsymbol { \Theta } _ { m } ^ { ( l ) } } ( \mathcal { G } _ { v } , { \bf H } _ { v } ^ { ( l ) } ) = \zeta ( { \bf P } _ { v } { \bf H } _ { v } ^ { ( l ) } \boldsymbol { \Theta } _ { m } ^ { ( l ) } ) ,
$$

where $\zeta$ is a non-linear activation function, $\mathbf { P } _ { v }$ is a filtering operator for the view $v$ , and $\Theta _ { m } ^ { ( l ) } \in$ $\mathbb { R } ^ { D _ { l } \times D _ { l + 1 } }$ is the trainable weight matrix.. Here, we consider a class of simplified spectral GNNs where the filter parameters are treated as being encoded in the trainable weights $\Theta _ { m } ^ { ( l ) }$ , thereby decoupling a parameter-free operator $\mathbf { P } _ { v }$ . For example, it can be the Chebyshev polynomial $\sum _ { t = 0 } ^ { T } \mathrm { T } _ { t } ( \mathbf { L } _ { v } )$ for ChebNet [Defferrard et al., 2016], and $\mathbf { I } - \mathbf { L } _ { v }$ for GCN [Kipf and Welling, 2017]. For this class of graph experts, we only need to compute the parameter-free graph filtering once per MvCGE layer. This result is then shared among different experts, which apply their distinct trainable weights for different graph convolutions. This considerably accelerates the entire framework.

Regularization Although MvCGE ensures consistency through a flexible architecture, its training faces challenges that could lead to model collapse, thereby losing the complementary information between views.

Load Equilibrium: From the optimization perspective, due to the gating mechanism [Shazeer et al., 2017], in some cases MvCGE may overly rely on a group of graph experts while preventing others from being trained. This imbalance is self-reinforcing, causing the selected experts to proliferate, while other experts become increasingly unlikely to be chosen. Ultimately, MvCGE will collapse into a model with only a few experts activated, losing the advantage of capturing view-specific information. To address this, we introduce a load equilibrium loss. For the $v$ -th view, let

$$
\rho _ { v } ^ { m } = \frac { 1 } { N } \sum _ { i } [ \boldsymbol { \Gamma } _ { v } ^ { ( l ) } ] _ { i , m } , \ \omega _ { v } ^ { m } = \frac { 1 } { N } \sum _ { i } \mathbb { I } \{ [ \boldsymbol { \Gamma } _ { v } ^ { ( l ) } ] _ { i , m } > 0 \}
$$

be the average gating weight and load of expert $m$ , we have

$$
\mathcal { L } _ { \mathrm { e q m } } = \frac { 1 } { V } \sum _ { v = 1 } ^ { V } \frac { 1 } { M } \sum _ { m = 1 } ^ { M } \omega _ { v } ^ { m } \cdot \rho _ { v } ^ { m } \log \rho _ { v } ^ { m } ,
$$

where we consider the intra-view and then the inter-view equilibrium. By minimizing $\mathcal { L } _ { \mathrm { e q m } }$ , each graph experts are encouraged to have similar selection scores and frequency.

Graph Discrepancy: From the perspective of the latent space, even if load equilibrium is ensured and different graph experts are given equal training opportunities, they may collapse into similar latent spaces. Different graph experts are supposed to perform distinct filtering on multi-view graphs, rather than collapsing into a single graph filter. To address this challenge, we take a single-layer MvCGE as an example to elucidate the computational mechanism of the graph discrepancy loss. Given the $v$ -th view graph $\mathcal { G } _ { v }$ , let $f _ { \Theta _ { m } }$ and $f _ { \Theta _ { m ^ { \prime } } }$ denote any two distinct graph experts, the expert-specific embeddings are defined as:

$$
[ \mathbf { Z } _ { v } ^ { m } ] _ { i , : } = [ \Gamma _ { v } ] _ { i , m } f _ { \Theta _ { m } } ( \mathcal { G } _ { v } , \mathbf { X } ) _ { i , : } ,
$$

Table 1: Macro F1 and Micro F1 scores of all methods on multi-view datasets (mean value of ten runs), where the best and the second-best results are highlighted in orange and blue, respectively.   
where $\mathbf { \Gamma } _ { \mathbf { r } }$ denotes the routing matrix and $\mathbf { Z } _ { v } ^ { m }$ denotes the expert-specific embedding generated by expert $f _ { \Theta _ { m } }$ . Similarly, we obtain $\mathbf { Z } _ { v } ^ { m ^ { \prime } }$ for the other graph expert. Then the two embeddings are fed into the readout function, or called pooling function as

$$
\begin{array} { r } { \mathbf { z } _ { v } ^ { m } = \mathcal { P } ( \mathbf { Z } _ { v } ^ { m } ) . } \end{array}
$$

Here, $\mathbf { z } _ { v } ^ { m }$ can be interpreted as a global graph embedding that encapsulates the semantic and structural information captured by expert $f _ { \Theta _ { m } }$ . Recent studies have demonstrated that readout functions paired with GNNs can effectively perform graph isomorphism computations [Xu et al., 2019]. Therefore, we combine the readout function with a layer of GNN to form a model $\mathcal { Q }$ . Then for all $V$ views, these graph embeddings $\{ \mathbf { z } _ { v } ^ { m } : v \in [ V ] \}$ are treated as samples drawn from a distribution $\mathbb { P } _ { \mathcal { Q } _ { m } }$ induced by the function $f _ { \Theta _ { m } }$ where $\mathcal { Q } _ { m } = \mathcal { P } \circ f _ { \Theta _ { m } }$ .

After that, we leverage Maximum Mean Discrepancy (MMD) [Gretton et al., 2012] to quantify the discrepancy between distributions from different graph experts:

$$
\begin{array} { r } { \mathcal { M } _ { \mathcal { H } } ^ { 2 } ( \mathbb { P } _ { \mathcal { Q } } , \mathbb { P } _ { \mathcal { Q } ^ { \prime } } ) = \| \mu _ { \mathcal { Q } _ { m } } - \mu _ { \mathcal { Q } _ { m ^ { \prime } } } \| _ { \mathcal { H } } ^ { 2 } = \mathbb { E } _ { \mathbb { P } _ { \mathcal { Q } } } \big [ \kappa ( \mathbf { z } _ { v } ^ { m } , \mathbf { z } _ { v ^ { \prime } } ^ { m } ) \big ] + \mathbb { E } _ { \mathbb { P } _ { \mathcal { Q } ^ { \prime } } } \big [ \kappa ( \mathbf { z } _ { v } ^ { m ^ { \prime } } , \mathbf { z } _ { v ^ { \prime } } ^ { m ^ { \prime } } ) \big ] - 2 \mathbb { E } _ { \mathbb { P } _ { \mathcal { Q } } , \mathbb { P } _ { \mathcal { Q } ^ { \prime } } } \big [ \kappa ( \mathbf { z } _ { v } ^ { m } , \mathbf { z } _ { v ^ { \prime } } ^ { m ^ { \prime } } ) \big ] , } \end{array}
$$

where $\kappa$ is a kernel function, e.g., Radial Basis Function kernel $\begin{array} { r } { \kappa ( \mathbf { z } , \mathbf { z } ^ { \prime } ) = \exp ( \frac { \| \mathbf { z } - \mathbf { z } ^ { \prime } \| ^ { 2 } } { 2 \sigma ^ { 2 } } ) } \end{array}$ . Graph embeddings $\mathbf { z }$ and $\mathbf { z } ^ { \prime }$ are sampled from distribution $\mathbb { P } _ { \mathcal { Q } }$ and $\mathbb { P } _ { \mathcal { Q } ^ { \prime } }$ respectively. $\mu _ { \mathbb { P } _ { Q } }$ and $\mu _ { \mathbb { P } _ { Q ^ { \prime } } }$ are the means of distributions $\mathbb { P } _ { \mathcal { Q } _ { m } }$ and $\mathbb { P } _ { \mathcal { Q } _ { m ^ { \prime } } }$ in the reproducing kernel Hilbert space (RKHS) $\mathcal { H }$ respectively. Then we introduce the generalization of MMD

$$
\mathcal M _ { \mathcal H } ^ { 2 } ( { \mathbb P } _ { \mathcal Q } , { \mathbb P } _ { { \mathcal Q } ^ { \prime } } ) = \operatorname* { s u p } \left\{ \| \mu _ { \mathcal Q } - \mu _ { { \mathcal Q } ^ { \prime } } \| _ { \mathcal H } ^ { 2 } : \kappa \in \mathcal K \right\} ,
$$

where $\kappa$ is a family of kernels. According to [Gretton et al., 2012], we specifically estimate MMD by

$$
\mathcal { M } _ { \mathcal { H } } ^ { 2 } ( \mathbb { P } _ { \mathbb { Q } } , \mathbb { P } _ { \mathcal { Q } ^ { \prime } } ) = \operatorname* { s u p } _ { \kappa \in \mathbb { K } } \left[ \frac { 1 } { V ^ { 2 } } \sum _ { v } \sum _ { v ^ { \prime } } \kappa ( \mathbf { z } _ { v } ^ { m } , \mathbf { z } _ { v ^ { \prime } } ^ { m } ) + \frac { 1 } { V ^ { 2 } } \sum _ { v } \sum _ { v ^ { \prime } } \kappa ( \mathbf { z } _ { v } ^ { m ^ { \prime } } , \mathbf { z } _ { v ^ { \prime } } ^ { m ^ { \prime } } ) - \frac { 2 } { V ^ { 2 } } \sum _ { v } \sum _ { v ^ { \prime } } \kappa ( \mathbf { z } _ { v } ^ { m } , \mathbf { z } _ { v ^ { \prime } } ^ { m ^ { \prime } } ) \right] .
$$

Consequently, considering the multi-layer case, we propose the graph discrepancy loss:

$$
\mathcal { L } _ { \mathrm { d s p } } = - \frac { 1 } { L } \sum _ { l } \frac { 1 } { M ( M - 1 ) } \sum _ { m < m ^ { \prime } } \mathcal { M } _ { \mathcal { H } } ^ { 2 } \Bigl ( \mathbb { P } _ { \mathcal { Q } _ { m } ^ { ( l ) } } , \mathbb { P } _ { \mathcal { Q } _ { m ^ { \prime } } ^ { ( l ) } } \Bigr ) ,
$$

where $\mathcal { Q } _ { m } ^ { ( l ) } = \mathcal { P } \circ f _ { \Theta _ { m } ^ { ( l ) } }$ is a model combining a readout function and a graph expert. Utilizing the two losses together ensures that the graph experts receive similar opportunities and learn meaningful latent representations, thereby promoting MvCGE to capture complementary information.

Training Strategy The proposed MvCGE is trained using the following objective function

$$
\mathcal { L } = \mathcal { L } _ { \mathrm { t s k } } + \alpha \mathcal { L } _ { \mathrm { e q m } } + \beta \mathcal { L } _ { \mathrm { d s p } } ,
$$

Table 2: Macro F1 and Micro F1 scores of all methods on single-view datasets (mean value of ten runs), where the best and the second-best results are highlighted in orange and blue, respectively.   
Figure 3: The visualization of representations learned by MHGCN, AMOGCN, HMGE, and MvCGE on the YELP dataset.

where $\mathcal { L } _ { \mathrm { t s k } }$ is the downstream task loss. The widely used Cross-Entropy loss is adopted for the semi-supervised classification task:

$$
\mathcal { L } _ { \mathrm { t s k } } = - \sum _ { i \in \Omega } \sum _ { j } \mathbf { Y } _ { i , j } \log \hat { \mathbf { Y } } _ { i , j } ,
$$

where $\hat { \mathbf { Y } } , \mathbf { Y } \in \mathbb { R } ^ { | \Omega | \times C }$ are predicted and groud-truth labels, and $\Omega$ is the training set. Note that $\hat { \mathbf { Y } } _ { i , : } = \mathrm { S o f t m a x } ( \mathbf { H } _ { i , : } )$ .
