# 3.2 Overview

## Figure caption (what the figure must convey)

Figure 2: A brief illustration of our proposed framework. First, we aggregate semantic information of objects within the scene from diffusion features to form the object agent queries. Next, we propose a dual-query mechanism to eliminate local visual details from the object agent queries, preventing interference with 3D semantic representation. Finally, the optimized object agent queries are used as an interface to infuse inter-object semantic dependencies into the 3D representation, guiding the model to learn domain-invariant features.

## Method section

# 3.2 Overview

With diffusion models successfully enhancing segmentation generalization in the 2D vision domain drawing on strong instance semantic priors, a natural question arises: How can the prior knowledge encoded in diffusion models be leveraged to bolster the generalization of 3D semantic segmentation? As illustrated in Figure 2, we propose XDiff3D, a cross-modal learning framework for cross-domain 3D semantic segmentation based on diffusion models, which consists of three key ingredients: (1) aggregating object semantic information from the prior knowledge encoded in diffusion features to generate object agent queries (Section 3.3), (2) suppressing potential intricate visual details embedded within the object agent queries (Section 3.4), and (3) leveraging the optimized object agent queries as an interface to perform cross-modal semantic enhancement (Section 3.5).

# 3.3 Construction of Object Agent Queries

Given that diffusion models operate in compressed latent spaces, traditional calibration-based hard associations between LiDAR points and image pixels become unreliable. To fully harness the rich instance semantic priors captured by diffusion features, we construct object agent queries from the diffusion space and employ them as an interface for infusing semantic knowledge into the 3D feature space, with the goal of enhancing the generalization capability of 3D semantic segmentation.

Diffusion Feature Extraction. Before that, we need to extract diffusion features. To do this, we begin by encoding the source image $x$ into a latent code $z _ { 0 } = \mathcal { E } ( x )$ via a pretrained encoder $\mathcal { E }$ . Subsequently, we introduce noise to $z _ { 0 }$ according to Equation 1, yielding the noisy latent code $z _ { t }$ . Finally, we apply the noise predictor $\epsilon _ { \theta } ( \cdot )$ to perform the denoising process to get diffusion features:

$$
f _ { s d } ^ { ( i ) } = \epsilon _ { \theta } ^ { i } \left( z _ { t } , t , \mathcal { T } ( e ) \right) , \mathrm { w i t h } 1 \leq i \leq M
$$

where $\tau$ denotes the t encoder, $f _ { s d } ^ { ( i ) }$ represents the $i$ -th layer features from the diffusion model, $e$ is the empty text, and $M$ is the total number of diffusion feature layers.

Aggregating Instance Semantic Features. We employ multiple sets of learnable queries, each corresponding to a specific layer of diffusion features. Specifically, for the $i$ -th layer of diffusion features, we map them to key $( \mathbf { K } ^ { i } )$ and value $( \mathbf { V } ^ { i } )$ vectors, while a corresponding set of randomly initialized learnable queries is mapped to query $( \mathbf { Q } ^ { i } )$ vectors:

$$
\mathbf { Q } ^ { i } = q _ { i n i t } ^ { i } \mathbf { W } _ { Q } ^ { i } , ~ \mathbf { K } ^ { i } = f _ { s d } ^ { i } \mathbf { W } _ { K } ^ { i } , ~ \mathbf { V } ^ { i } = f _ { s d } ^ { i } \mathbf { W } _ { \nu } ^ { i } , ~ \mathrm { w i t h } ~ q _ { i n i t } ^ { i } \in \mathbb { R } ^ { r \times c }
$$

where $\mathbf { W } _ { \mathcal { Q } } ^ { i } , \mathbf { W } _ { \mathcal { K } } ^ { i }$ and $\mathbf { W } _ { \mathcal { V } } ^ { i }$ are linear projection matrices, $q _ { i n i t } ^ { i }$ denotes randomly initialized learnable queries, $c$ is the dimension of $q _ { i n i t } ^ { i }$ , and $r$ is the sequence length of $q _ { i n i t } ^ { i }$ . Next, the layer-wise object agent queries are formed as follows:

$$
\hat { q } _ { i n s } ^ { i } = \mathrm { F F N } \left( \frac { \exp \left( s ^ { i } \right) } { \sum _ { j = 1 } ^ { h w } \exp \left( s ^ { i } \right) } \times \mathbf { V } ^ { i } \right) , ~ s ^ { i } = \frac { \mathbf { Q } ^ { i } ( \mathbf { K } ^ { i } ) ^ { T } } { \sqrt { d ^ { i } } } , ~ \mathrm { w i t h } ~ \hat { q } _ { i n s } ^ { i } \in \mathbb { R } ^ { r \times d }
$$

where $\hat { q } _ { i n s } ^ { i }$ are the object agent queries of the $i$ -th diffusion layer, $d ^ { i }$ is a scaling factor, and FFN consists of a linear mapping followed by an activation layer. $h$ and $w$ denote the height and width of the similarity matrix $\hat { s } ^ { i }$ , respectively. After the final layer, $M$ , we compute both the maximum and average components across all layer-wise object agent queries to obtain the global object agent queries:

$$
q _ { i n s } = \left( \operatorname* { m a x } _ { i = 1 , 2 , \ldots , M } \hat { q } _ { i n s } ^ { i } + \frac { 1 } { M } \sum _ { i = 1 } ^ { M } \hat { q } _ { i n s } ^ { i } \right) \times W _ { a } + b _ { a } \mathrm { , ~ w i t h ~ } q _ { i n s } \in \mathbb { R } ^ { r \times c }
$$

where $W _ { a }$ and $b _ { a }$ signify the weights and biases, respectively. Average queries encode global contextual information to improve robustness to noise, while max queries emphasize the most prominent and distinctive signals, highlighting key semantic features. As a result, the object agent queries establish implicit associations with scene instances and learn the semantic dependencies among objects embedded in diffusion features. Acting as an interface, these queries guide the 3D feature representations to move beyond isolated individuals, enabling the model to grasp consistent semantic patterns across diverse scenario domains.

# 3.4 Dual-queries Consistency Scheme

As diffusion models are inherently designed for generative tasks, their feature spaces encode not only high-level instance semantics but also intricate local visual details. These details, though irrelevant to 3D semantic segmentation, may be inadvertently propagated into object agent queries during interaction process and disrupt the learning of 3D semantic representations. To this end, we propose a dual-query consistency scheme to decouple potential local visual details from the object agent queries.

Dual-queries Design. To achieve this, we first construct an auxiliary set of object agent queries $q _ { i n s } ^ { \prime }$ guided by diffusion features at higher timesteps $t ^ { \prime }$ , following the procedure described in Section 3.3. Different timesteps in the diffusion process correspond to successive stages of denoising. Higher timesteps introduce stronger noise that blurs local visual details, while the overall semantic structure of the scene remains largely preserved. As a result, the primary difference between the diffusion features at timestep $t ^ { \prime }$ and $t$ lies in the superficial visual details.

Principal Component Extraction and Consistency Constraint. Recently, SoMA [65] reveals that the principal components derived from singular value decomposition (SVD) of weight matrices in vision foundation models (VFMs) capture generalized world knowledge, which underpins their strong generalization capability. Inspired by this, the object agent queries, as learnable parameters, are expected to exhibit similar properties with principal components that emphasize domain-invariant instance semantic knowledge rather than intricate visual details. To this end, we first perform singular value decomposition (SVD) on the two sets of object agent queries:

$$
q _ { i n s } = U \Sigma \mathcal { V } ^ { T } , \quad q _ { i n s } ^ { \prime } = U ^ { \prime } \Sigma ^ { \prime } \mathcal { V } ^ { T , \prime } , \quad \mathrm { w i t h ~ } U \in \mathbb { R } ^ { r \times r } , ~ \Sigma \in \mathbb { R } ^ { r \times c } , ~ \mathcal { V } \in \mathbb { R } ^ { c \times c }
$$

where $U$ (or $U ^ { \prime }$ ) and $\nu$ (or $\mathcal { V } ^ { \prime }$ ) are the left and right singular vectors, $\Sigma$ (or $\Sigma ^ { \prime }$ ) is a diagonal matrix whose entries are singular values arranged in descending order. We select the top- $k$ singular values along with their associated components in $U$ (or $U ^ { \prime }$ ) and $\nu$ (or $\mathcal { V } ^ { \prime }$ ) to generate the quantized object agent queries $q _ { i n s \_ p c }$ and $q _ { i n s \_ p c } ^ { \prime }$ :

$$
q _ { i n s _ { - p c } } = U _ { [ : ; k ] } \Sigma _ { [ : k ] } \gamma _ { [ : k , : ] } ^ { T } , \ q _ { i n s _ { - p c } } ^ { \prime } = U _ { [ : , k ] } ^ { \prime } \Sigma _ { [ : k ] } ^ { \prime } \gamma _ { [ : k , : ] } ^ { T , \prime } , \ \mathrm { w i t h } \ q _ { i n s _ { - p c } } \in \mathbb { R } ^ { r \times c } , \ q _ { i n s _ { - p c } } ^ { \prime } \in \mathbb { R } ^ { r \times c }
$$

Subsequently, we impose a consistency constraint between the two sets of quantized agent queries:

$$
{ \mathcal { L } } _ { \mathrm { c o n s i s t } } = \sum _ { \hat { r } = 1 } ^ { r } q _ { i n s \_ p c } ^ { \prime } ( \hat { r } ) \log \frac { q _ { i n s \_ p c } ^ { \prime } ( \hat { r } ) } { \mathrm { M L P } ( q _ { i n s \_ p c } ) ( \hat { r } ) }
$$

where the MLP includes a linear transformation followed by layer normalization. By enforcing a consistency constraint, the principal components of the object agent queries are effectively guided to focus on instance semantic distribution rather than local visual details. This is because encoding excessive visual details within the principal components of the object agent queries would result in substantial discrepancies between the two sets of queries, $q _ { i n s \_ p c }$ and $q _ { i n s \_ p c } ^ { \prime }$ . Thus, the consistency loss reduces these discrepancies, ensuring that only semantic dependencies among objects are retained in the constructed object agent queries, while irrelevant visual details are effectively suppressed.

# 3.5 Cross-modal Semantic Enhancement

Our ultimate goal is to improve the cross-domain generalization of 3D segmentation models. To this end, we leverage object agent queries as an interface for cross-modal semantic alignment, which subsequently enables the refinement of 3D feature representations to better capture semantic dependencies among objects across domains.

Cross-modal Semantic Alignment. Before that, we first generate the 3D object agent queries corresponding to the point cloud features. Similarly, we introduce multiple sets of learnable queries, each corresponding to a specific layer of the 3D backbone. These queries are projected into query vectors, while the associated 3D features are transformed into key and value vectors. A cross-attention mechanism is then employed to facilitate interaction between the learnable queries and 3D features, yielding layer-specific 3D agent queries. To generate the final 3D object agent query, we aggregate the outputs from all layers using both max and average pooling, followed by an MLP projection. For clarity, the previously introduced object agent queries derived from diffusion features are referred to as 2D object agent queries in the remainder of this paper. Next, we perform a dot product operation on the 2D object agent queries $q _ { i n s \_ p c }$ with the 3D object agent queries $q _ { 3 D }$ to obtain a similarity map:

$$
S = \mathrm { S o f t m a x } \left( q _ { 3 D } \times \mathrm { L i n e a r } ( q _ { i n s \_ p c } ) ^ { T } \right) , \quad \mathrm { w i t h } \ : S \in \mathbb { R } ^ { r \times r }
$$

where Linear is a two-layer MLP with layer normalization. The dot product operation produces a similarity matrix $S$ , explicitly linking instance semantic information between the 2D and 3D object agent queries. Subsequently, we leverage $S$ to recompose the semantic information from the 2D object agent queries, resulting in a new set of enhanced 3D object agent queries $\hat { q } _ { 3 D }$ infused with the object-wise semantic dependencies conveyed by the 2D queries:

$$
\hat { q } _ { 3 D } = \mathrm { M L P } ( S \times q _ { i n s \_ p c } + q _ { 3 D } ) , \quad \mathrm { w i t h ~ } \hat { q } _ { 3 D } \in \mathbb { R } ^ { r \times c }
$$

Feature Refinement and Mask Prediction. The enhanced 3D object agent queries $\hat { q } _ { 3 D }$ act as supervisory signals to guide the original 3D agent queries in actively modeling inter-instance semantic dependencies during their construction process. Inspired by UniDSeg [55] and xMUDA [19], we refine the segmentation features in the 3D decoder using $\hat { q } _ { 3 D }$ , while encouraging $q _ { 3 D }$ to mimic this refinement process:

$$
\begin{array}{c} \hat { f } _ { 3 D _ { - } a u g } ^ { s } = \mathrm { M L P } ( \mathrm { S o f t m a x } ( f _ { 3 D } ^ { s } \times ( \hat { q } _ { 3 D } ) ^ { T } ) \times \hat { q } _ { 3 D } ) , \hat { f } _ { 3 D } ^ { s } = \mathrm { M L P } ( \mathrm { S o f t m a x } ( f _ { 3 D } ^ { s } \times ( q _ { 3 D } ) ^ { T } ) \times q _ { 3 D } )  \\ { \mathcal { L } _ { \mathrm { s u p } } ^ { s } = \displaystyle \sum _ { j = 1 } ^ { K } L _ { \delta } ( \hat { f } _ { 3 D } ^ { s } , \hat { f } _ { 3 D _ { - } a u g } ^ { s } ) , \quad \mathrm { w i t h ~ } L _ { \delta } ( x , y ) = \left\{ \begin{array} { l l } { 0 . 5 ( x - y ) ^ { 2 } } & { \mathrm { i f ~ } | x - y | < 1 } \\ { | x - y | - 0 . 5 } & { \mathrm { o t h e r w i s e } } \end{array} \right. } \end{array}
$$

Table 1: Performance comparison of domain adaptive and domain generalized 3D semantic segmentation methods in four typical settings. Top three results are highlighted as best second and third , respectively. xM denotes the result which is obtained by taking the mean of the predicted 2D and 3D probabilities after softmax.   
where $f _ { 3 D } ^ { s }$ denotes $s$ -th stage features of the 3D decoder and $1 \leq s \leq S$ . After the final stage, $S$ , the refined segmentation features $\hat { f } _ { 3 D } ^ { S }$ are fed into a 3D convolution to generate the final segmentation predictions:

$$
\mathcal { L } _ { \mathrm { s e g } } = \mathcal { L } _ { \mathrm { c e } } ( \mathrm { C o n v } ( \hat { f } _ { 3 D } ^ { S } ) , Y )
$$

where $Y$ denotes the point cloud labels and $\mathcal { L } _ { \mathrm { c e } }$ denotes the cross-entropy loss.

Full Objective. Ultimately, the overall objective of the training process is defined as follows:

$$
\mathcal { L } _ { t o t a l } = \mathcal { L } _ { \mathrm { s e g } } + \gamma \mathcal { L } _ { \mathrm { s u p } } + \lambda \mathcal { L } _ { \mathrm { c o n s i s t } }
$$

where $\gamma$ and $\lambda$ are hyperparameters. Notably, all operations involving 2D object agent queries and diffusion models are discarded during inference to ensure our framework remains concise and general.
