# 3 Methodology

## Figure caption (what the figure must convey)

Figure 3: The overall framework of the proposed GMPQ-TE method. (a) Analyze a minibatch of data with the same label and obtain Betti time. (b) Calculate TE based on Betti time distribution. (c) Linear programming problem constructed by TE to derive optimal generalizable quantization policy.

## Method section

# 3 Methodology

# 3.1 Topological Analysis

As shown in Figure 3, given the input data with the same label $\mathcal { X } \in \mathbb { R } ^ { c \times h \times w }$ , a neural network with $L$ -layers can be considered as an input-to-output mapping function consisting of $L$ functions. The output feature maps of each function are $\mathcal { O } \in \bar { \mathbb { R } } ^ { c ^ { * } \times h ^ { * } \times w ^ { * } }$ , which can be unfolded along the channel dimension to obtain $c ^ { * }$ feature maps $( \mathcal { F } = \{ f ^ { ( 1 ) } , f ^ { ( 2 ) } , . . . , f ^ { ( c ^ { * } ) } \} )$ . Each feature map $f ^ { ( i ) } \in \mathbb { R } ^ { h ^ { * } \times w ^ { * } 2 }$ can be viewed as a grid structure $U ^ { ( i ) } \in \mathbb { R } ^ { h ^ { * } \times w ^ { * } }$ . Intuitively, the spatial patterns within the elements reveal specific regular relationships among their coordinate indices. It is natural to capture such relationship using graph structure and tackle it through topological analysis.

Graph Construction. We construct the edge-weighted graph $\mathcal { G } = ( V , E )$ for the grid structure $U ^ { ( i ) }$ , where $V$ and $E$ are the vertex set and the edge set, respectively. The weighted adjacency matrix $\mathbf { W }$ of $\mathcal { G }$ is defined as $\mathbf { W } \in \mathbb { R } ^ { h ^ { * } \times w ^ { * } } : W _ { j , k } = U _ { j , k } ^ { ( i ) }$ U (i)j,k, where (j, k) denotes the coordinate index of the location of an element in W and $U ^ { ( i ) }$ . Note that each element of W is the weight of edge in $\mathcal { G }$ , which conveys the intensity of the corresponding point in the $U ^ { ( i ) }$ . Based on the typical implementation of the sublevel set (see Eq. 1), we can construct the undirected subgraphs $\mathcal { G } ^ { ( v ) } = ( V ^ { ( v ) } , E ^ { ( v ) } )$ , where $V ^ { ( v ) } = V$ and $E ^ { ( v ) } \subset E$ . Its weighted adjacency matrix is denoted as $\mathbf { W } ^ { ( v ) }$ .

$$
\mathbf { W } _ { j , k } ^ { ( v ) } = \mathbf { I } ( \mathbf { W } _ { j , k } \geq w ^ { ( v ) } )
$$

where $\mathbf { I } ( . )$ is indicator function. $w ^ { ( v ) }$ is the $v$ -th value in the descend ordering of elements of $\mathbf { W } ^ { ( v ) }$ . If $\mathbf { W } _ { j , k }$ is larger than or equal to $w ^ { ( v ) }$ , then W(v)j,k equals 1, and conversely, it equals 0. Graph filtration requires to construct subgraphs based on the weights of the edges. If the weights of the edges are not symmetric, it may lead to some unreasonable graph structures, such as wrong edge connections or unidirectional connections Zhao and Zhang [2022]. To ensure that W(v)j,k is symmetric, we make the following adjustment.

$$
\mathbf { W } ^ { ( v ) } = \operatorname* { m a x } ( \mathbf { W } ^ { ( v ) } , ( \mathbf { W } ^ { ( v ) ^ { T } } ) )
$$

By utilizing Eq. 2, we obtain the graph filtration $\mathcal { G } _ { ( 1 ) } \subset \mathcal { G } _ { ( 2 ) } \subset \cdots \subset \mathcal { G }$ . In this sublevel set filtration (i.e., $\mathcal { G } _ { i }$ ), the process commences with the vertex set. The edge weights are then ranked from the maximum $w _ { \mathrm { m a x } }$ to the minimum $w _ { \mathrm { m i n } }$ , and the threshold parameters are systematically decreased from $w _ { \mathrm { m a x } }$ to $w _ { \mathrm { m i n } }$ . At each step, the corresponding edges are incorporated to form the threshold subgraph $\mathcal { G } ^ { ( v ) }$ .

Clique Filtration. To further explore the structural information among the elements in the threshold subgraphs, we use topological invariants to capture high-level abstraction of structural information. Here, each subgraph $\bar { \boldsymbol g } ^ { ( v ) }$ is converted to clique complex $\kappa _ { v }$ based on persistent homology method Horak et al. [2009]. In this way, we can get clique complex filtration $( { \mathcal { K } } _ { 1 } \subset { \mathcal { K } } _ { 2 } \subset \cdots \subset { \mathcal { K } } )$ corresponding to graph filtration.

The clique complex filtration describes the evolution of structural information in graph $\mathcal { G }$ along with the decreasing threshold parameter $( v )$ .

Betti Curve and Birth Time. $k$ -th Betti number can be regarded as the number of $\mathbf { k }$ -dimensional circle or hole in complex. Due to the fact that grid structure $U$ is a matrix of $h ^ { * } \times w ^ { * }$ , the complex contains no higher-order structures (e.g., circle). Thus, each element $( \mathcal { K } _ { v } )$ in clique complex filtration is quantified by 1-st Betti number $\beta _ { 1 } ( { \cal K } _ { v } )$ based on persistent homology theory Hatcher [2002], which can characterize the number of circle structural information in complex $\kappa _ { v }$ .

$$
\mathcal { K } _ { v } \mapsto \beta _ { 1 } ( \mathcal { K } _ { v } )
$$

Intuitively, many meaningful patterns in $U ^ { ( i ) }$ would lead to the circle structure in the clique complex filtration. The number of circle is typically used as an important quantitative index for expressing patterns. Hence, the 1-st Betti number $\beta _ { 1 } ( \boldsymbol { K } _ { v } )$ , $v \in \{ 1 , \cdot \cdot \cdot , h ^ { * } \}$ could be arranged into so called 1-st Betti curves $\beta ( U ^ { ( i ) } , v )$ for $U ^ { ( i ) }$ . Here, we employ birth time $b ( U ^ { ( } i ) )$ ) to interpret and extract core characterization of 1-st Betti curves $\beta ( U ^ { ( i ) } , v )$ .

$$
b ( U ^ { ( i ) } ) = \operatorname* { i n f } \{ v \mid \beta ( U ^ { ( i ) } , v ) \neq 0 \}
$$

Birth time refers to the moment when circle structure begins to appear (i.e., (Betti number $\neq 0$ )) in the clique complex filtration. It signifies essential changes in filtration, indicating that regularized spatial patterns of notable components begin to emerge within $U ^ { ( i ) }$ . Conversely, when no spatial pattern is detected in the components of $U ^ { ( i ) }$ , $\beta ( U ^ { ( i ) } , v )$ remains 0, indicating the absence of a birth time. This situation typically arises when the function fails to effectively represent the images (i.e., the majority of the values in $U ^ { ( i ) }$ are equal to 0). We provide an example about Betti curve and and birth time in App. B.

# 3.2 Topological Entropy

If one layer is quantization-insensitive, the output feature maps can still perceive common features about a set of images with the same label at lower bit-width. This is, the birth time obtained from each realization of $U ^ { ( i ) }$ should be relatively close. In other words, the performance of a quantizationinsensitive layer for a certain label should remain stable across all images with the same label. This is the key idea behind assessing the performance of layer.

Birth Time Distribution. Sampling a set of images with the same label can be regarded as statistical experiments. Thus, birth time is a random variable (denoted as $b ( m , U ^ { ( i ) } ) )$ . We construct the probability space $( \Omega , \Sigma , P )$ for $b ( m , U ^ { ( i ) } )$ , where the elements in sample space $\Omega$ are the unit $U ^ { ( i ) }$ resulted from the images with same label, $\Sigma$ could be set as common discrete $\sigma$ -field and probability measure $P$ is uniformly distributed on $\Omega$ since each image has an equal chance to be selected as the input of network model. This probability space satisfies the following probability distribution,

$$
P _ { U ^ { ( i ) } } ( x ) = P ( b ( m , U ^ { ( i ) } ) = x ) = \frac { \sum _ { j = 1 } ^ { \# ( \Omega ) } \mathbf { I } ( b ( U ^ { ( i ) } ) = x ) } { \# ( \Omega ) } ,
$$

The degree of concentration of $P _ { U ^ { ( i ) } } ( x )$ gives a direct view of the expressiveness of $U ^ { ( i ) }$ for the images with the same label. Specifically, if the distribution presents close to a degenerate-like style, it means that the underlying common features of the images with the same label could be stably perceived by $U ^ { ( i ) }$ . On the contrary, the distribution presents close to a uniform-like style when features are perceived almost blindly, indicating that $U ^ { ( i ) }$ is invalid for the images with the same label. In summary, the degree of concentration of $P _ { U ^ { ( i ) } } ( x )$ is supposed to be a quantification sensitivity indicator of $U ^ { ( i ) }$ .

Considering a function with $c ^ { * }$ output features, we use the weighted entropy to further measure the quantification sensitivity of output features of the function (called TE $\mathcal { H }$ ).

$$
\mathcal { H } = - \sum _ { i = 1 } ^ { c ^ { * } } \theta _ { i } * \mathcal { H } _ { i }
$$

where

$$
\mathcal { H } _ { i } = - \sum _ { x } ^ { | \mathcal { X } | } P _ { U ^ { ( i ) } } ( x ) \log P _ { U ^ { ( i ) } } ( x ) , \quad \theta _ { i } = \frac { \mathcal { H } _ { i } } { \sum _ { i = 1 } ^ { c ^ { * } } \mathcal { H } _ { i } }
$$

where $\mathcal { H } _ { i }$ and $w _ { i }$ are the TE and weight corresponding to $U ^ { ( i ) }$ , respectively. A lower $\mathcal { H } _ { i }$ means that $U ^ { ( i ) }$ exhibits quantization-insensitive. Thus, a lower weight $\theta _ { i }$ should be assigned for a lower $\mathcal { H } _ { i }$ .

# 3.3 Linear Programming for MPQ

TE directly indicates the quantification sensitivity of the layers (i.e., functions) in the network without taking into account the different dataset distributions, guiding the configuration of a generalizable quantization policy. Generally, sensitive layers should be assigned a larger bit-width to enhance their representational capability Liu et al. [2018]. Thus, we assign a larger bit-width to layers with higher TE to maximize representational capability.

We perform extensive experiments that present sufficient and reliable evidence for such an assertion. Specifically, we first sample various quantization policies for ResNet-18 and Faster R-CNN. We then perform fine-tuning to optimize model performance. Simultaneously, the overall TE of the sampled models is calculated separately. Interestingly, as shown in Figure 4, we find that model TE and performance are positively correlated with the sum of TE of each layer. Based on this finding, we set minimizing TE as our objective function and formulate a linear programming problem to derive final quantization policy.

Figure 4: Relationship between TE and accuracy/mAP for different quantization policies on ResNet18, ResNet-50, SDD & VGG-16 and Faster R-CNN & ResNet-18.

$$
\begin{array} { r l } & { \mathrm { O b j e c t i v e } \quad \displaystyle \operatorname* { m i n } _ { \boldsymbol { \mathcal { B } } } \sum _ { i = 1 } ^ { L } \mathcal { H } ^ { ( i ) } * \mathcal { B } ^ { ( i ) } } \\ & { \mathrm { C o n s t r a i n t } \quad \displaystyle \sum _ { i = 1 } ^ { L } M ^ { ( { \boldsymbol { \mathcal { B } } } ^ { ( i ) } ) } \leq \mathcal { T } , \quad \boldsymbol { \mathcal { B } } ^ { ( i ) } \in \mathbb { N } ^ { + } , \quad \mathcal { H } ^ { ( i ) } > \mathcal { H } ^ { ( j ) } \implies \mathcal { B } ^ { ( i ) } > \mathcal { B } ^ { ( j ) } . } \end{array}
$$

where $\boldsymbol { M } ^ { ( B ^ { ( i ) } ) }$ represents the model size of the $i$ -th layer under $\boldsymbol { B } ^ { ( i ) }$ bit-width quantization, while $\tau$ denotes the target model size. $\boldsymbol { B }$ refers to the optimal bit-width configuration, where all $\boldsymbol { B } ^ { ( i ) }$ are integers (i.e., $\bar { \boldsymbol { B } } ^ { ( i ) } \in \mathbb { N } ^ { + } )$ . A larger TE corresponds to a larger bit-width configuration (i.e., ${ \mathcal { H } } ^ { ( i ) } > { \mathcal { H } } ^ { ( j ) } \implies B ^ { ( i ) } > B ^ { ( j ) } $ ). Maximizing the objective function involves assigning a larger bit-width to more unstable layers, thereby implicitly enhancing the representational capacity of the model. Notably, Eq. 8 can be solved in only a few seconds on a single CPU. Furthermore, we theoretically prove a performance degradation bound for GMPQ-TE (see App. C.3).

Remark: The objective of MPQ is to allocate bit-widths $\begin{array} { r l r } { ( B _ { i } } & { { } \in } & { \mathbb { N } ^ { + } ) } \end{array}$ to each layer $( i \in \{ 1 , \ldots , L \} )$ er a , s.t. $T$ to mi, where otal performance degradation denotes the task loss increase $\begin{array} { r } { \operatorname* { m i n } _ { \{ B _ { i } \} } \sum _ { i = 1 } ^ { L } \Delta \mathcal { L } _ { i } ( B _ { i } ) } \end{array}$ $\begin{array} { r } { \sum _ { i = 1 } ^ { L } M ( B _ { i } ) \leq T } \end{array}$ $\Delta \mathcal { L } _ { i } ( B _ { i } )$ due to quantization of layer , and $M ( B _ { i } )$ is the corresponding resource cost. We define TE the birth-time distribution $P _ { U ^ { ( i ) } } ( x )$ of same-label inputs at layer $i$ . A high $H _ { i }$ implies structural inconsistency and greater sensitivity to quantization. Quantization introduces perturbations to the weights. For layer $i$ , the quantized weight is given by $\hat { W } _ { i } = W _ { i } + \delta W _ { i }$ , $\| \delta W _ { i } \| \le \varepsilon$ .

Assuming a Lipschitz continuous forward operator $f ^ { ( i ) }$ , the pre- and post-quantization feature maps are $U ^ { ( i ) } \ = \ f ^ { ( i ) } ( W _ { i } , X ) , \quad \hat { U } ^ { ( i ) } \ = \ f ^ { ( \bar { i } ) } ( \hat { W } _ { i } , \dot { X } )$ . By Lipschitz continuity, the output deviation is bounded by $\| U ^ { ( i ) } - \hat { U } ^ { ( i ) } \| \le L _ { i } \cdot \| W _ { i } - \hat { W } _ { i } \| \le L _ { i } \varepsilon$ . This perturbation in feature space leads to structural changes in the persistence diagrams, with bottleneck distance bounded by $d _ { B } ( D ( U ^ { ( i ) } ) , D ( \hat { U } ^ { ( i ) } ) ) \leq \Vert U ^ { ( i ) } - \hat { U } ^ { ( i ) } \Vert$ . Given that entropy is computed over the birth-time histogram derived from the persistence diagram, we can infer the $\ell _ { 1 }$ difference in their birth-time distributions $\| P _ { U ^ { ( i ) } } - P _ { \hat { U } ^ { ( i ) } } \| _ { 1 } \leq \alpha _ { i } \cdot \| W _ { i } - \hat { W } _ { i } \| \leq \alpha _ { i } \varepsilon$ . Shannon entropy is Lipschitz continuous with respect to $\ell _ { 1 }$ distance, yielding the following bound $| H _ { i } ^ { ( 0 ) } - H _ { i } ^ { ( B ) } | \le C _ { i } \cdot \| P _ { U ^ { ( i ) } } - P _ { \hat { U } ^ { ( i ) } } \| _ { 1 } \le C _ { i } \alpha _ { i } \varepsilon$ We now relate entropy variation to task loss degradation. The increase in loss can be estimated by a second-order Taylor expansion $\begin{array} { r } { \Delta \mathcal { L } _ { i } \leq \frac { 1 } { 2 } \lambda _ { i } \| \tilde { \delta W } _ { i } \| ^ { 2 } + \frac { 1 } { 6 } \kappa _ { i } \| \delta W _ { i } \| ^ { 3 } } \end{array}$ . We further observe that the $L _ { 1 }$ distance between the birth-time distributions before and after quantization can be upper bounded in terms of TE. Specifically, since Shannon entropy is Lipschitz-continuous with respect to its input distribution, we have $\Phi \left( \lVert P _ { U ^ { ( i ) } } - P _ { \hat { U } ^ { ( i ) } } \rVert _ { 1 } \right) \leq \Phi \left( \lvert H _ { i } ^ { ( 0 ) } - H _ { i } ^ { ( B ) } \rvert \right)$ . This confirms that TE is an upper-bound surrogate of quantizatiopropose a TE-guided MPQ objective $\begin{array} { r } { \operatorname* { m i n } _ { \{ B _ { i } \} } \sum _ { i = 1 } ^ { L } H _ { i } \cdot B _ { i } } \end{array}$ degradas.t. $\begin{array} { r } { \sum _ { i = 1 } ^ { L } M ( B _ { i } ) \leq T } \end{array}$ insight, we. To ensure alignment with sensitivity ranking, we enforce $H _ { i } > H _ { j } \Rightarrow B _ { i } > B _ { j }$ . This ordering remains consistent during training due to entropy drift stability, as shown by $\begin{array} { r l } { | H _ { i } ^ { ( t ) } - H _ { i } ^ { ( 0 ) } | \leq \Delta _ { q , i } \log M _ { i } \cdot L _ { i } } & { { } \Rightarrow } \end{array}$ $\mathrm { s i g n } ( H _ { i } - H _ { j } ) = \mathrm { s i g n } ( H _ { i } ^ { ( t ) } - H _ { j } ^ { ( t ) } )$ , where $\mathrm { s i g n } ( H _ { i } - H _ { j } )$ denotes the relative ordering between layer sensitivities. This ensures that layers identified as more sensitive in the initial phase continue to receive higher precision during optimization. Thus, TE is suitable for mixed-precision quantization with sufficient theoretical justification.
