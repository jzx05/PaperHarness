# 2 Proposed Method

## Figure caption (what the figure must convey)

Figure 2: (a) The architecture of our CIDNet with $K$ stages (iterations). (b) The CASSI system uses an intensity-guided mask to modulate the chromaticity. (c) Diagram of asymmetric backbone for our Hybrid Spatial-Spectral Transformer (HSST), with a local window spatial attention (Spa-LWSA) in Encoder and Sparse TopK spectral self-attention module (Spec-TKSA) in Decoder. (d) Details of Spec-TKSA.

## Method section

# 2 Proposed Method

# 2.1 Degradation Model of CASSI

Inspired by chromaticity-intensity decomposition in RGB intrinsic image analysis, we extend this concept to the hyperspectral domain. Given a hyperspectral image cube $\mathbf { X } ~ { \ ' } \in ~ \mathbb { R } ^ { H \times W \times N _ { \lambda } }$ , we decompose it into a spatially smooth intensity image $\dot { \mathbf { I } } \in \mathbb { R } ^ { H \times W }$ and a chromaticity cube $\textbf { C } \in$ $\mathbb { R } ^ { H \times W ^ { \star } \times N _ { \lambda } }$ as:

$$
\mathbf { X } ( u , v , \lambda ) = \mathbf { C } ( u , v , \lambda ) \odot \mathbf { I } ( u , v ) ,
$$

where $( u , v )$ denotes spatial location, $\lambda$ is the spectral band index, and $\odot$ denotes pixel-wise multiplication. Specifically, the intensity image is defined as the average spectral energy per pixel:

$$
\begin{array} { r } { { \bf { I } } ( u , v ) = \frac { 1 } { N _ { \lambda } } \sum _ { \lambda = 1 } ^ { N _ { \lambda } } { \bf { X } } ( u , v , \lambda ) , } \end{array}
$$

We found that intensity image can be approximated as a PAN image in dual-camera CASSI. A detailed proof in this PAN-Intensity Equivalence is provided in supplement materials. Hence, the chromaticity is computed as the normalized spectral signature:

$$
\begin{array} { r } { \mathbf { C } ( u , v , \lambda ) = \frac { \mathbf { X } ( u , v , \lambda ) } { \mathbf { I } ( u , v ) + \epsilon } , } \end{array}
$$

where $\epsilon$ is a small constant to avoid division by zero. This decomposition separates the multiplicative effect of illumination ${ \bf \cal I } ( u , v )$ from the spectral reflectance $\mathbf { C } ( u , \bar { v } , \lambda )$ , which captures intrinsic scene properties. Importantly, $\mathbf { C }$ is invariant to changes in illumination intensity and direction, enabling more robust modeling of reflectance and spectral reconstruction under varying lighting conditions. After decomposition, the CASSI measurement process can be modeled as follows. The hyperspectral cube $\mathbf { X }$ is modulated by a coded aperture $\mathbf { M } ^ { 0 } \in \mathbb { R } ^ { H \times W }$ , resulting in a spatially coded cube:

$$
\mathbf { X } ^ { \prime } ( u , v , \lambda ) = \mathbf { C } ( u , v , \lambda ) \odot \mathbf { I } ( u , v ) \odot \mathbf { M } ^ { 0 } ( u , v ) .
$$

Now we can treat $\mathbf { I } ( u , v ) \odot \mathbf { M } ^ { 0 } ( u , v )$ as a new formation of coded mask $\mathbf { M } ^ { \prime } ( u , v ) = \mathbf { I } ( u , v ) \odot$ ${ \bf M } ^ { 0 } ( u , v )$ incorporating the spatial intensity. This leaves the chromaticity an unknown variable when the intensity is obtained beforehand. Following a typical CASSI formulation, the modulated cube $\mathbf { X } ^ { \prime }$ is then passed through a dispersive element that shifts each spectral band $\lambda _ { n _ { \lambda } }$ by a wavelengthdependent displacement $d ( \lambda _ { n _ { \lambda } } - \lambda _ { c } )$ along the spatial axis (e.g., the $x$ -axis). The sheared datacube can be expressed as:

$$
{ \bf X } ^ { \prime \prime } ( u , v , n _ { \lambda } ) = { \bf X } ^ { \prime } ( u , v + d ( \lambda _ { n _ { \lambda } } - \lambda _ { c } ) , \lambda _ { n _ { \lambda } } ) ,
$$

Figure 3: Simulation HSIs reconstruction comparisons of Scene 7 with 4 (out of 28) spectral channels. The left shows the spectral curves corresponding to the two red boxes of the RGB image. The top-right depicts the enlarged patches corresponding to the yellow boxes in the bottom HSIs. Zoom in for a better view.

where $\lambda _ { c }$ is the reference wavelength that remains unshifted. Finally, the 2D measurement $\textbf { Y } \in$ $\mathbb { R } ^ { H \times ( W + d \cdot ( N _ { \lambda } - 1 ) ) }$ acquired by the camera is a summation of all dispersed bands:

$$
\begin{array} { r } { \mathbf { Y } ( u , v ) = \sum _ { n _ { \lambda } = 1 } ^ { N _ { \lambda } } \mathbf { X } ^ { \prime \prime } ( u , v , n _ { \lambda } ) + \mathbf { N } ( u , v ) , } \end{array}
$$

where $\mathbf { N }$ is additive measurement noise. This can be written compactly in vectorized form as:

$$
\mathbf { y } = \Phi ( \mathbf { c } \odot \mathbf { i } ) + \mathbf { n } ,
$$

where $\mathbf { c } = \mathrm { v e c } ( \mathbf { C } ) , \mathbf { i } = \mathrm { v e c } ( \mathbf { I } )$ , $\Phi$ is the sensing matrix determined by the modulation and dispersion process, and $\mathbf { n }$ is the vectorized noise term. Given that the intensity map I is known (PAN or RGB image in dual-camera CASSI scheme), we formulate the chromaticity-based measurement model as a standard linear inverse problem:

$$
\mathbf { y } = \mathbf { H } \mathbf { c } + \mathbf { n } ,
$$

where c denotes the vectorized chromaticity, $\mathbf { H }$ is the effective sensing matrix that incorporates both the CASSI modulation-dispersion process and the known intensity modulation, and $\mathbf { n }$ is the vectorized noise.

# 2.2 Optimization Framework of CASSI

To characterize realistic imaging noise, we assume an anisotropic Gaussian noise model $\mathbf { n } \sim$ $\mathcal { N } ( \mathbf { 0 } , \pmb { \Sigma } )$ , where $\Sigma = \mathrm { d i a g } ( \sigma _ { 1 } ^ { 2 } , . . . , \sigma _ { M } ^ { 2 } ) $ represents the spatially varying noise covariance. Under a Bayesian framework, the posterior probability of the chromaticity c is given by $p ( \mathbf { c } \mid \mathbf { y } ) \propto p ( \mathbf { y } \mid \mathbf { c } ) \cdot p ( \mathbf { c } )$ , and the likelihood is:

Table 1: Data-consistency projection comparison.   
$$
\begin{array} { r } { p ( \mathbf { y } \mid \mathbf { c } , \pmb { \Sigma } ) \propto \exp \left( - \frac { 1 } { 2 } ( \mathbf { y } - \mathbf { H } \mathbf { c } ) ^ { \top } \pmb { \Sigma } ^ { - 1 } ( \mathbf { y } - \mathbf { H } \mathbf { c } ) \right) , } \end{array}
$$

and $p ( \mathbf { c } ) \propto \exp ( - \tau R ( \mathbf { c } ) )$ is a generic prior over chromaticity with regularization function $R ( \cdot )$ and weight $\tau > 0$ . Maximizing the posterior leads to the following Maximum A Posteriori (MAP) estimation problem:

$$
\begin{array} { r } { \hat { \mathbf { c } } = \mathrm { a r g m i n } _ { \mathbf { c } } \left( - \frac { 1 } { 2 } ( \mathbf { y } - \mathbf { H } \mathbf { c } ) ^ { \top } \mathbf { \Sigma } ^ { - 1 } ( \mathbf { y } - \mathbf { H } \mathbf { c } ) \right) + \tau R ( \mathbf { c } ) . } \end{array}
$$

When the noise is homoscedastic (i.e., $\pmb { \Sigma } = \sigma ^ { 2 } \mathbf { I }$ ), the problem reduces to the common quadratic form: $\begin{array} { r } { \hat { \mathbf { c } } = \mathrm { a r g m i n } _ { \mathbf { c } } \frac { 1 } { 2 } \| \mathbf { y } - \mathbf { H } \mathbf { c } \| _ { 2 } ^ { 2 } + \tau R ( \mathbf { c } ) } \end{array}$ . We rewrite Eq. (11) using an auxiliary variable $\mathbf { z }$ :

$$
\begin{array} { r } { \hat { \mathbf { c } } , \hat { \mathbf { z } } = \mathrm { a r g m i n } _ { \mathbf { c } , \mathbf { z } } \left( - \frac { 1 } { 2 } ( \mathbf { y } - \mathbf { H } \mathbf { c } ) ^ { \top } \mathbf { \Sigma } ^ { - 1 } ( \mathbf { y } - \mathbf { H } \mathbf { c } ) \right) + \tau R ( \mathbf { z } ) , \quad \mathrm { s . t . } \quad \mathbf { c } = \mathbf { z } . } \end{array}
$$

Using the half-quadratic splitting (HQS) framework, Eq. (12) is minimized by solving the following subproblems iteratively:

$$
\begin{array} { r l } & { { \mathbf { c } } ^ { ( k + 1 ) } = \operatorname { a r g m i n _ { c } } \left( - \frac { 1 } { 2 } ( { \mathbf { y } } - { \mathbf { H } } { \mathbf { c } } ) ^ { \top } { \boldsymbol { \Sigma } } ^ { - 1 } ( { \mathbf { y } } - { \mathbf { H } } { \mathbf { c } } ) \right) + \frac { \mu } { 2 } \| { \mathbf { c } } - { \mathbf { z } } ^ { ( k ) } \| _ { 2 } ^ { 2 } , } \\ & { { \mathbf { z } } ^ { ( k + 1 ) } = \operatorname { a r g m i n _ { z } } \frac { \mu } { 2 } \| { \mathbf { z } } - { \mathbf { c } } ^ { ( k + 1 ) } \| _ { 2 } ^ { 2 } + \tau R ( { \mathbf { z } } ) , } \end{array}
$$

where $\mu$ is a penalty parameter. The $\mathbf { c }$ -subproblem in Eq. (13) is quadratic and has a closed-form solution:

$$
\mathbf { c } ^ { ( k + 1 ) } = \left( \mathbf { H } ^ { \top } \Sigma ^ { - 1 } \mathbf { H } + \mu \mathbf { I } \right) ^ { - 1 } \left( \mathbf { H } ^ { \top } \Sigma ^ { - 1 } \mathbf { y } + \mu \mathbf { z } ^ { ( k ) } \right) .
$$

Note that $\mathbf { H } ^ { \top } \pmb { \Sigma } ^ { - 1 } \mathbf { H }$ is a fat matrix and $( \mathbf { H } ^ { \top } \Sigma ^ { - 1 } \mathbf { H } + \mu \mathbf { I } ) ^ { - 1 }$ will be difficult to compute and thus we simplify it based on the Sherman-Morrison-Woodbury formula,

$$
\left( \mathbf { H } ^ { \top } \Sigma ^ { - 1 } \mathbf { H } + \mu \mathbf { I } \right) ^ { - 1 } = \mu ^ { - 1 } \mathbf { I } - \mu ^ { - 2 } \mathbf { H } ^ { \top } \left( \Sigma + \mu ^ { - 1 } \mathbf { H } \mathbf { H } ^ { \top } \right) ^ { - 1 } \mathbf { H } .
$$

In CASSI systems, $\mathbf { H H } ^ { \top }$ is a diagonal matrix defined as $\mathbf { H } \mathbf { H } ^ { \top } \triangleq \operatorname { d i a g } \{ h _ { 1 } , \dots , h _ { n } \}$ . With $\pmb { \Sigma } \triangleq$ $\mathrm { d i a g } ( \sigma _ { 1 } ^ { 2 } , \dots , \sigma _ { M } ^ { 2 } )$ and detailed derivation in supplement materials, we obtain a generalized form of gradient descent, which is expressed as,

$$
\mathbf { c } ^ { ( k + 1 ) } = \mathbf { z } ^ { ( k ) } + \mathbf { H } ^ { \top } ( \mathbf { H } \mathbf { H } ^ { \top } + \mu \boldsymbol { \Sigma } ) ^ { - 1 } ( \mathbf { y } - \mathbf { H } \mathbf { z } ^ { ( k ) } ) .
$$

Define this gradient projection as $\mathbf { c } ^ { ( k + 1 ) } = \mathrm { p r o j } _ { \Sigma } ( \cdot )$ . Interestingly, we observed that this gradient projection resembles previous optimization-based methods but introduces a key change relates to the noise modeling. As summarized in Tab. 1, while traditional ISTA[36], GAP [19], and HQS [4] methods employ static data-consistency steps with fixed regularization, our method proposes a dynamic, spatially-adaptive correction mechanism. Finally, we update $\mathbf { z } ^ { ( k + 1 ) }$ using any proximal operator depending on the prior $R ( \cdot )$ ,

$$
\begin{array} { r } { { \bf z } ^ { ( k + 1 ) } = \mathrm { p r o x } _ { \tau / \mu \cdot R } ( { \bf c } ^ { ( k + 1 ) } ) . } \end{array}
$$

If the noise variance $\pmb { \Sigma }$ is known a priori, with Eq. (17) and Eq. (18), this concludes the efficient HQS derivation with anisotropic Gaussian noise. However, in practice, the noise map is unavailable and may vary dynamically across iterations (e.g., in $\mathrm { P n P }$ or unfolding methods). To effectively account for the degradation-varying characteristics in the CASSI system, we parameterize the anisotropic noise covariance $\pmb { \Sigma } ^ { ( k ) }$ and the denoising strength $\tau _ { k } / \mu _ { k }$ in a stage-specific manner. Both parameters are learned by a degradation-aware estimator $\mathcal { E }$ that takes as input the current iterate $\mathbf { z } ^ { ( k ) }$ and the measurement y:

$$
\{ \pmb { \Sigma } ^ { ( k ) } , \tau _ { k } / \mu _ { k } \} = \pmb { \mathcal { E } } ( \mathbf { z } ^ { ( k ) } , \mathbf { y } ) .
$$

The estimator $\mathcal { E }$ is implemented as a lightweight CNN that jointly captures spatial structure in $\mathbf { z } ^ { ( k ) }$ and the encoded degradation in y. A detailed network module is found in supplement materials. We denote $\pmb { \Sigma } ^ { ( k ) }$ and $\omega ^ { ( k ) } = \tau ^ { ( k ) } / \mu ^ { ( k ) }$ as the noise map for gradient projection and proximal mapping (denoiser) respectively (Dual Noise-Estimation Module (DNEM), as we refered to). The estimated $\pmb { \Sigma } ^ { ( k ) }$ reflects the anisotropic uncertainty in the current iterate, and modulates the linear update of $\mathbf { c } ^ { ( k + 1 ) }$ via Eq. (17), while $\boldsymbol { \omega } ^ { ( k ) }$ controls the noise level fed into the proximal denoiser for $\mathbf { z } ^ { ( \bar { k } + 1 ) }$ via Eq. (18). The final iterative process can be expressed as:

$$
\begin{array} { r l } & { \{ \pmb { \Sigma } ^ { ( k ) } , \omega ^ { ( k ) } \} = \mathcal { E } ( \mathbf { z } ^ { ( k ) } , \mathbf { y } ) , } \\ & { \qquad \mathbf { c } ^ { ( k + 1 ) } = \mathrm { p r o j } _ { \pmb { \Sigma } ^ { ( k ) } } \big ( \mathbf { z } ^ { ( k ) } \big ) = \mathbf { z } ^ { ( k ) } + \mathbf { H } ^ { \top } \big ( \mathbf { H } \mathbf { H } ^ { \top } + \pmb { \Sigma } ^ { ( k ) } \big ) ^ { - 1 } \big ( \mathbf { y } - \mathbf { H } \mathbf { z } ^ { ( k ) } \big ) , } \\ & { \qquad \mathbf { z } ^ { ( k + 1 ) } = \mathrm { p r o x } _ { \omega ^ { ( k ) } \cdot R } \big ( \mathbf { c } ^ { ( k + 1 ) } \big ) . } \end{array}
$$

Here, $\mu ^ { ( k ) }$ is omitted due to the usage of the network, $\mathbf { H }$ denotes the CASSI forward operator and $R ( \cdot )$ is a regularization prior, which could be total variation, or a learned denoiser as in our experiments. This stage-adaptive formulation enables flexible and efficient recovery under spatially variant degradation patterns.

To validate the effectiveness of our chromaticity-intensity decomposition strategy, we explore two integration paradigms: a traditional model-based iterative scheme and a deep unfolding network. The classical iterative algorithm is described in supplement materials, leveraging analytical priors and explicit update rules based on the degradation model. In contrast, our primary design adopts a learnable unfolding structure, as illustrated in Fig. 2. Each stage is composed of a learnable noise estimation, an analytical reconstruction step shown in Eq. (17) and a learned proximal denoiser. This framework offers the interpretability of traditional optimization while benefiting from the expressiveness and efficiency of deep networks.

Figure 4: Simulation: chromaticity reconstruction of Scene 8 with 4 (out of 28) spectral channels. The spectral curves correspond to the two red boxes in the RGB image (top-middle). The top-right depicts the zoomed patches corresponding to the yellow boxes in the bottom chromaticity.

# 2.3 Hybrid Spatial-Spectral Transformer

To better reconstruct the chromaticity component C, which inherently contains rich spatial textures and locally correlated spectral patterns (illustrated in Fig. 5), we propose an asymmetric UNet backbone using Hybrid Spatial-Spectral Transformer (HSST). This module is specifically designed to simultaneously learn the high-frequency details in spatial dimensions and sparse-local dependencies in the spectral domain, as shown in Fig. 2.

We adopt a dual-branch design: the spatial attention branch captures intra-image textures through a Swin Transformer in Encoder, while the spectral attention branch is tailored to exploit sparse and locally correlated spectral features using a TopK spectral attention mechanism in Decoder. This asymmetric design is inspired by [37] and motivated by experimental verification, where the asymmetric design has better reconstruction results.

Spectral Attention. Unlike the spectral correlation in HSIs, chromaticity spectra features exhibit structured sparsity and localized correlation, see Fig. 5. Motivated by this, we introduce a windowbased spectral TopK attention mechanism, where attention is applied across the spectral channels within each local spatial window. Specifically, each spectral token attends only to its $K$ most relevant spectral neighbors, enforcing both sparsity and locality.

Given an input feature cube $\mathbf { X } \in \mathbb { R } ^ { H \times W \times C }$ , we first divide it into non-overlapping spatial windows of size $N \times N$ , resulting in a batch of local cubes $\{ { \bf X } _ { w } \} \subset \mathbb { R } ^ { N ^ { 2 } \times C }$ . Within each window, we perform spectral self-attention across the $C$ channels for every spatial location. We begin by computing the query, key, and value embeddings using learned $1 \times 1$ convolutions:

Figure 5: Demonstration of sparse and local spectral correlation of chromaticity. Top: RGB contents of the benchmark testing data. Middle: spectral correlation coefficient matrices of the HSIs $( 2 8 \times 2 8 )$ . Bottom: Corresponding matrices by the chromaticity.

$$
\begin{array} { r } { \{ \mathbf { Q _ { i } } , \mathbf { K _ { i } } , \mathbf { V _ { i } } \} = \mathbf { C o n v _ { 1 \times 1 } } ( \mathbf { X } _ { w } ) \in \mathbb { R } ^ { N ^ { 2 } \times C \times d } , } \end{array}
$$

where $d$ is the embedding dimension per head. To model inter-channel dependencies, we transpose the last two dimensions and perform attention along the channel axis. For each position $i \in \{ 1 , { \stackrel { - } { \dots } } , N ^ { 2 } \}$ , the attention is computed as:

$$
\begin{array} { r } { \mathbf { A } _ { i } = \mathrm { S o f t m a x } \left( \mathrm { T o p K } ( \frac { \mathbf { Q } _ { i } \mathbf { K } _ { i } ^ { \top } } { \sqrt { d } } ) \right) \in \mathbb { R } ^ { C \times C } , } \end{array}
$$

Table 2: Comparisons of HSIs between CIDNet and SOTA methods on KAIST simulation dataset. PSNR (upper entry in each cell), and SSIM (lower entry in each cell) are reported. The best result is highlighted in bold.   
where TopK(·) retains only the TopK values per row and masks out the rest with $- \infty$ before applying softmax. This yields a sparse attention map across spectral channels for each spatial location $i$ in the window $\mathbf { \dot { Z } } _ { i } = \mathbf { A } _ { i } \mathbf { \dot { V } } _ { i } \in \mathbb { R } ^ { C \times d }$ . To improve the robustness and expressiveness of spectral modeling, we further adopt a multi-ratio strategy. Instead of selecting a single sparsity level, we generate multiple attention maps using different TopK ratios (e.g., $\{ 1 / \bar { 2 } , 2 / 3 , \bar { 3 } / 4 , \bar { 4 } / 5 \}$ of $C$ ), and then aggregate them adaptively. Specifically, let $\mathbf { A } ^ { ( r ) }$ denote the sparse attention computed under ratio $r$ , and $\alpha ^ { ( r ) }$ be a learnable scalar weight. The final attention output is then formulated as:

$$
\begin{array} { r } { \mathbf { Z } _ { i } = \sum _ { r \in \mathcal { R } } \alpha ^ { ( r ) } \cdot \mathrm { S o f t m a x } \big ( \mathbf { A } _ { i } ^ { ( r ) } \big ) \mathbf { V } _ { i } , } \end{array}
$$

where $\mathcal { R }$ denotes the set of TopK ratios. This fusion across multiple sparsity levels enables the network to capture both dominant and complementary spectral correlations, further improving spectral detail preservation. and reshaped back to the original window structure. After processing all windows, the outputs are stitched to reconstruct the full feature map. This spectral TopK attention not only reduces the computational burden from dense $O ( C ^ { 2 } )$ to $O ( K C )$ , but also explicitly captures the structured sparsity observed in reflectance spectra—where only a few wavelengths contribute significantly. Empirically, we find that this strategy enhances spectral sharpness and suppresses irrelevant crossband mixing. Following the standard Transformer architecture, we apply a conventional feedforward network after the sparse TopK attention, which is not the focus of our work.

Spatial Attention. Inspired by recent advances in Swin Transformers [18], we employ the Swin Transformer as our spatial modeling backbone. The input feature map $\mathbf { X } \in \mathbb { R } ^ { \bar { H } \times W \times C }$ is divided into non-overlapping windows of size $M \times M$ . Within each window, we perform multi-head self-attention (MSA) by computing

$$
\mathbf { Z } _ { \mathrm { s p a } } = \mathrm { M S A } \left( \mathrm { L N } ( \mathbf { X } ) \right) + \mathbf { X } , \quad \mathbf { Z } _ { \mathrm { o u t } } = \mathrm { F F N } \left( \mathrm { L N } ( \mathbf { Z } _ { \mathrm { s p a } } ) \right) + \mathbf { Z } _ { \mathrm { s p a } } ,
$$

where $\mathbb { L } \mathbb { N } ( \cdot )$ denotes layer normalization, and FFN is a standard feedforward network. The relative position bias and shifted-window mechanism in Swin Transformer enhance local texture modeling while maintaining global continuity across windows.
