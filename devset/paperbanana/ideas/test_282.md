# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Overview of the VQ-Seg framework. The input image $x$ is encoded into continuous features $z$ , which are then quantized into a discrete codebook space via vector quantization (VQ). Quantized Perturbation Module (QPM) introduces controllable perturbations for consistency learning. The dual-branch architecture jointly optimizes image reconstruction and segmentation using the shared Post-VQ features. Additionally, a Post-VQ Feature Adapter (PFA) aligns the quantized features with semantic embeddings from a foundation model (FM).

## Method section

# 3 Methodology

# 3.1 Overview

Fig. 2 provides an overview of our Vector Quantization-based Semi-supervised Segmentation framework $\left( \mathrm { V Q - S e g } \right)$ . The input image is first encoded into continuous latent features, which are then quantized into a discrete codebook space via the Vector Quantization (VQ) module. To introduce structured perturbations for consistency learning, we propose the Quantized Perturbation Module (QPM), which shuffles codebook indices based on their learned distances, offering a stable and interpretable alternative to dropout. To compensate for potential visual information loss, VQ-Seg adopts a dual-branch architecture that jointly optimizes reconstruction and segmentation tasks using the shared Post-VQ feature space. Furthermore, the Post-VQ Feature Adapter (PFA) aligns quantized features with semantic embeddings from a pre-trained foundation model through patch-wise contrastive learning, enriching representation semantics and reducing drift.

Figure 2: Overview of the VQ-Seg framework. The input image $x$ is encoded into continuous features $z$ , which are then quantized into a discrete codebook space via vector quantization (VQ). Quantized Perturbation Module (QPM) introduces controllable perturbations for consistency learning. The dual-branch architecture jointly optimizes image reconstruction and segmentation using the shared Post-VQ features. Additionally, a Post-VQ Feature Adapter (PFA) aligns the quantized features with semantic embeddings from a foundation model (FM).

# 3.2 Theoretical Motivation

To analyze the sensitivity of the model to perturbations in the feature space, we interpret the KL divergence $\mathrm { K L } ( P \| Q )$ as a measure of the perturbation radius from the original distribution $P$ to the perturbed one $Q$ . This is inspired by distributionally robust optimization (DRO) [34, 35], where the worst-case risk is evaluated over an uncertainty set defined by a bounded KL divergence. Thus, the divergence reflects the extent to which the input perturbation has structurally shifted the feature representation. Supported by recent studies [36], for Dropout, the KL divergence between the posterior distribution $Q$ (induced by dropout) and a prior distribution $P$ can be approximated as:

$$
D _ { K L } ( P | | Q ) \approx \frac { 1 } { 2 } \left( \frac { p } { 1 - p } + \log ( 1 - p ) \right) ,
$$

where $p \in ( 0 , 1 )$ denotes the dropout rate. As $p$ increases, the approximation indicates a growing perturbation radius, with the KL divergence rising sharply (see Appendix A for a full derivation). Such behavior reveals the inherent instability of dropout from a theoretical standpoint: a large dropout rate causes the posterior distribution to deviate significantly from the prior, potentially leading to over-regularization and degraded learning performance, as supported by our empirical results (see Fig. 1). To mitigate this issue, we propose the Quantized Perturbation Module (QPM), which perturbs features within a discrete vector quantization (VQ) space, enabling a more structured and controllable mechanism for representation perturbation.

Figure 3: A concrete example of the Quantized Perturbation Mechanism (QPM) with a codebook size of $K = 4$ and a perturbation strength $\epsilon = 0 . 7$ . It illustrates the probabilistic transitions from the original codeword $c _ { 1 }$ (index 1) to itself and other codewords $( c _ { 2 } , c _ { 3 } , c _ { 4 } )$ with their respective probabilities $\pi ( j | 1 )$ , where the transition to $c _ { 2 }$ $(49 \% )$ exhibits the highest probability of replacement.

Figure 4: Architecture of the Post-Quantization Feature Adapter (PFA) designed for aligning postquantization features with a frozen Foundation Model (FM) via a patch-wise contrastive loss, $\mathcal { L } _ { \mathrm { a l i g n } }$ . The PFA initially employs a resizing operation followed by a $1 \times 1$ convolution to match the spatial resolution and channel dimensionality of the FM features, thereby facilitating subsequent semantic alignment.

# 3.3 Quantized Perturbation Module (QPM)

In our method, the encoder output $z = f _ { \mathrm { e n c } } ( x )$ represents a continuous feature embedding of the input medical image $x$ . This embedding is then projected into a discrete latent space by selecting the nearest codeword from a learnable codebook $\mathcal { C } \overset {  } { = } \{ \overset { \cdot } { c } _ { 1 } , \overset { \cdot } { c } _ { 2 } , . . . , \overset { \cdot } { c } _ { K } \}$ , where $K$ denotes the total number of codewords, i.e., the size of the codebook. The quantized codeword index $i$ is obtained by

$$
i = \arg \operatorname* { m i n } _ { j \in \{ 1 , . . . , K \} } \| z - c _ { j } \| .
$$

After the encoding step, we apply a perturbation strategy $\pi ( j \mid i )$ . For each original codeword $c _ { i }$ (with index $i$ ), a new codeword $c _ { j }$ (with index $j$ ) is sampled based on the conditional probability $\pi ( j \mid i )$ , and $c _ { j }$ replaces the original codeword as the input to the decoder. This procedure introduces a structured perturbation within the discrete latent space, resulting in a more controlled and interpretable form of regularization. To implement this perturbation, we first define a prior distribution $P ( c _ { i } )$ over the codebook $\mathcal { Z }$ . We assume a uniform distribution over all codewords:

$$
P ( c _ { i } ) = \frac { 1 } { K } , \quad \forall i \in \{ 1 , 2 , . . . , K \} .
$$

The perturbation strategy defines the conditional probability of transitioning from the current codeword $c _ { i }$ to another codeword $c _ { j }$ :

$$
\pi ( j \mid i ) = { \left\{ \begin{array} { l l } { 1 - \epsilon , } & { { \mathrm { i f ~ } } j = i } \\ { { \frac { \epsilon \exp ( - d ( c _ { i } , c _ { j } ) ) } { Z _ { i } } } , } & { { \mathrm { i f ~ } } j \neq i } \end{array} \right. }
$$

where $\epsilon \in [ 0 , 1 ]$ is a control term controlling the perturbation strength, $d ( c _ { i } , c _ { j } )$ is a distance metric between codewords $c _ { i }$ and $c _ { j }$ , and $\begin{array} { r } { Z _ { i } = \bar { \sum _ { k \neq i } } \mathrm { e x p } { \left( - d ( c _ { i } , c _ { k } ) \right) } } \end{array}$ is a normalization factor. The resulting perturbed distribution $Q ( c _ { j } | \epsilon )$ over the codewords is then given by:

$$
Q ( c _ { j } | \epsilon ) = \sum _ { i = 1 } ^ { K } P ( c _ { i } ) \pi ( j | i ) = \frac { 1 - \epsilon } { K } \delta _ { i j } + \frac { \epsilon } { K } \sum _ { i \neq j } \frac { \exp ( - d ( c _ { i } , c _ { j } ) ) } { \sum _ { k \neq i } \exp ( - d ( c _ { i } , c _ { k } ) ) } .
$$

The KL divergence between the prior distribution $P$ and the perturbed distribution $Q$ is:

$$
D _ { K L } ( P | | Q ) = \sum _ { j = 1 } ^ { K } P ( c _ { j } ) \log \left( \frac { P ( c _ { j } ) } { Q ( c _ { j } | \epsilon ) } \right) = - \frac { 1 } { K } \sum _ { j = 1 } ^ { K } \log \left( K Q ( c _ { j } | \epsilon ) \right) .
$$

Compared to Dropout, our QPM offers several advantages. The perturbed distribution $Q ( c _ { j } | \epsilon )$ is always well-defined and bounded, ensuring numerical stability (Detailed proof can be found in Appendix B). QPM is directly controlled via a single control term $\epsilon$ and is influenced by the learned codebook structure. Moreover, QPM introduces structured perturbations by probabilistically transitioning between learned codebook entries based on their distances, yielding a potentially more interpretable and controllable form of regularization compared to the stochastic perturbations inherent in Dropout (refer to an example presented in Fig. 3). The perturbation remains within the learned discrete latent space, offering a distinct approach to regularization.

# 3.4 Dual-Branch Architecture with Shared Post-VQ Space

Visual information inherently exists in a continuous space. The process of quantization, while enabling discrete representations, can lead to a loss of fine-grained details and potentially reduce the representational capacity for modeling intricate visual structures [37, 38]. To address this, we introduce a dual-branch architecture where the post-quantization feature space (Post-VQ Space), is concurrently utilized for both image reconstruction and the downstream segmentation task. By jointly optimizing the quantized feature space with respect to these two objectives, we encourage it to encode fundamental structural information, as well as segmentation-relevant representations. This dual utilization facilitates the preservation of essential visual information within the Post-VQ Space, without compromising the performance of the segmentation task.

As depicted in Fig. 2, both the teacher $( T )$ and student $( S )$ decoder networks adopt this design. Following the encoding stages and vector quantization, we obtain the discrete representations $q ( \hat { z _ { l } ^ { S } } )$ for $x _ { l }$ , $q ( z _ { a } ^ { S } )$ for $x _ { a }$ , $q ( z _ { u } ^ { S } )$ for $x _ { u }$ processed by the student, and $q ( z _ { u } ^ { T } )$ for $x _ { u }$ processed by the teacher. The QPM-perturbed quantized representation of the unlabeled data is denoted as $q ^ { \prime } ( \bar { z } _ { u } ^ { S } ) =$ QPM $( q ( z _ { u } ^ { S } ) )$ , which is used by the student network. These discrete representations, where $q ( \mathbf { z } ) \in$ $\{ \bar { q } ( z _ { l } ^ { S } ) , \bar { q } ( \acute { z } _ { a } ^ { S } ) , q ( z _ { u } ^ { T } ) , q ^ { \prime } ( z _ { u } ^ { S } ) \}$ , serve as the input to the image decoder $( D _ { i } )$ and the segmentation decoder $( D _ { s } )$ , as described by:

$$
\hat { x } = D _ { i } ( q ( \mathbf { z } ) ) , \hat { y } = D _ { s } ( q ( \mathbf { z } ) ) .
$$

The loss function for the labeled data $x _ { l }$ with its associated ground truth segmentation $y _ { l }$ is defined as:

$$
\mathcal { L } _ { l } = \mathcal { L } _ { r e c } ( x _ { l } , \hat { x } _ { l } ^ { S } ) + \mathcal { L } _ { s e g } ( y _ { l } , \hat { y } _ { l } ^ { S } ) .
$$

For the unlabeled data $x _ { u }$ , we employ a pseudo-labeling strategy. Initially, a predicted segmentation map is generated by the teacher network $T _ { \mathrm { d e c } }$ as $\mathbf { y } _ { u } ^ { T } = D _ { s } ^ { T } ( \bar { q } ( z _ { u } ^ { T } ) )$ , with a corresponding reconstructed image $\hat { x } _ { u } ^ { T } \overset { \cdot } { = } D _ { i } ^ { T } ( q ( z _ { u } ^ { T } ) )$ . Subsequently, a pseudo-label $\tilde { y } _ { u }$ is derived from $\mathbf { \hat { y } } _ { u } ^ { T }$ by selecting the class with the maximum probability (argmax operation). This pseudo-label $\tilde { y } _ { u }$ is then used as the target segmentation for the QPM-perturbed quantized representation $q ^ { \prime } ( z _ { u } )$ of the unlabeled data in the student network $S _ { \mathrm { d e c } }$ . The loss for the unlabeled data in the student network $S _ { \mathrm { d e c } }$ integrates both the reconstruction loss of the original unlabeled data and a segmentation loss based on the teacher-generated pseudo-label applied to the perturbed representation:

$$
\mathcal { L } _ { u } = \mathcal { L } _ { r e c } ( x _ { u } , \hat { x } _ { u } ^ { S } ) + \mathcal { L } _ { s e g } ( \tilde { y } _ { u } , \hat { y } _ { u } ^ { S } ) + \mathcal { L } _ { s e g } ( \tilde { y } _ { u } , \hat { y } _ { a } ^ { S } ) .
$$

The overall dual-branch loss is defined as:

$$
\mathcal { L } _ { \mathrm { d b } } = \mathcal { L } _ { l } + \lambda _ { u } \mathcal { L } _ { u }
$$

where $\lambda _ { u }$ is a hyperparameter that balances the contribution of the unlabeled loss $\mathcal { L } _ { u }$ relative to the labeled loss $\mathcal { L } _ { l }$ . $\mathcal { L } _ { r e c }$ denotes the $L _ { 1 }$ loss, and $\mathcal { L } _ { s e g }$ represents the Cross-Entropy loss. By jointly minimizing $\mathcal { L } _ { d b }$ , we encourage the shared quantized feature space to encode information beneficial for both reconstructing the input image and segmenting relevant structures. This synergistic optimization leverages supervision from labeled data and self-supervisory signals from unlabeled data via pseudo-labeling, where the teacher network generates pseudo-labels to guide the student network’s learning on the QPM-perturbed quantized representations of the unlabeled data.

# 3.5 Foundation Model-Guided Alignment for Post-VQ Space

Although vector quantization (VQ) compacts the feature space, its discretization process introduce semantic bias and loss of fine details [39], which is particularly detrimental in high-precision tasks such as medical image segmentation. To mitigate these issues, we propose a foundation model-guided alignment strategy, where a frozen foundation model (FM) serves as an external semantic prior to guide and regularize the Post-VQ representation. Specifically, we introduce a Post-VQ Feature Adapter (PFA) that transforms the quantized codebook embeddings into a semantically aligned space, as illustrated in Fig. 4. The PFA first resizes the VQ features and then applies a $1 \times 1$ convolution to match the spatial resolution and channel dimension of the FM features. Denoting the output of the PFA as $f ^ { \mathrm { p f a } } \in \mathbb { R } ^ { H ^ { \prime } \times W ^ { \prime } \times C ^ { \prime } }$ and the corresponding FM features as $f ^ { \mathrm { f m } }$ . We then apply a patch-wise contrastive learning objective [40, 41] to minimize the semantic discrepancy between the adapted VQ features and the FM representations:

$$
\mathcal { L } _ { \mathrm { a l i g n } } = - \frac { 1 } { H W } \sum _ { i = 1 } ^ { H W } \log \frac { \exp { \left( \sin ( f _ { i } ^ { \mathrm { p f a } } , f _ { i } ^ { \mathrm { f m } } ) / \tau \right) } } { \sum _ { j = 1 } ^ { H W } \exp { \left( \sin ( f _ { i } ^ { \mathrm { p f a } } , f _ { j } ^ { \mathrm { f m } } ) / \tau \right) } } ,
$$

where $\begin{array} { r } { \sin ( a , b ) = \frac { a ^ { \top } b } { \| a \| \| b \| } } \end{array}$ , and $\tau$ is the temperature parameter. $f _ { i } ^ { \mathrm { p f a } }$ and $f _ { i } ^ { \mathrm { f m } }$ represent the feature vectors at spatial location $i$ (flattened from the 2D grid) extracted from the adapted VQ features and the FM features, respectively, both with dimensionality $C ^ { \prime }$ . The indices $i \in \{ 1 , \ldots , H ^ { \prime } W ^ { \prime } \}$ correspond to all patch locations on the $H ^ { \prime } \times W ^ { \prime }$ spatial grid. The patch-wise formulation enables localized semantic supervision, allowing the model to align not just global representations but also fine-grained spatial semantics. By minimizing $\mathcal { L } _ { \mathrm { a l i g n } }$ , the discretized features are encouraged to retain rich and spatially semantic information that are consistent with the external FM prior, effectively mitigating the loss of detail and semantic drift introduced during quantization. In practice, we adopt DINOv2 [42] as the foundation model to provide semantic supervision.

# 3.6 Total Optimization Objective

Drawing upon the loss formulations in equations 10 and 11, the overall optimization objective of our framework is defined as follows:

$$
\begin{array} { r } { \mathcal { L } = \mathcal { L } _ { \mathrm { d b } } + \lambda _ { a } \mathcal { L } _ { \mathrm { a l i g n } } , } \end{array}
$$

where $\lambda _ { a }$ is a hyperparameter that balances the two loss terms. A decrease in $\mathcal { L } _ { \mathrm { d b } }$ indicates that the model is learning more effective representations for reconstructing images and segmenting relevant lesion regions. Furthermore, the optimization of $\mathcal { L } _ { \mathrm { a l i g n } }$ suggests that stronger consistency is achieved between quantized features and external foundation model priors, thereby mitigating detail loss and semantic shift introduced during the quantization process. Detailed discussions on the hyperparameter can be found in the ablation study part 4.5.
