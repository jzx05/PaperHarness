# 4 Zero-shot compression-based denoiser

## Figure caption (what the figure must convey)

Figure 1: Zero-Shot Neural Compression Denoiser (ZS-NCD). Learning phase: a neural compression model (architecture shown in Fig. 5 of the supplementary material) is trained on overlapping patches extracted from a single noisy image. Denoising phase: each pixel is reconstructed by averaging predictions across neighboring patches processed by the trained model.

## Method section

# 4 Zero-shot compression-based denoiser

We refer to a general class of learning-based denoisers that operate by compressing noisy images using neural compression as the Neural Compression Denoiser (NCD). In this framework, denoising is achieved by identifying a low-complexity reconstruction from the output of a neural compression model. In the previous section, we characterized the performance of such denoisers in a setting where the compression code is fixed in advance, either learned from external data or designed using classical methods, and applied independently of the noisy input. This setup is not zero-shot, as it relies on prior training or code design. Inspired by this idea, we now propose a fully unsupervised variant: the Zero-Shot Neural Compression Denoiser (ZS-NCD). In ZS-NCD, a neural compression network is trained directly on patches extracted from a single noisy image, without access to clean targets or external data. This section describes the ZS-NCD architecture and optimization procedure in detail.

Proposed zero-shot denoiser: ZS-NCD Let $\mathcal { P } _ { ( i , j ) } : \mathbb { R } ^ { h \times w }  \mathbb { R } ^ { k \times k }$ denote the patch extraction operator, which returns a $k \times k$ patch whose top-left corner is at pixel $( i , j )$ . Let $f _ { \pmb { \theta } _ { 1 } }$ and $g _ { \pmb { \theta } _ { 2 } }$ denote the encoder and decoder networks, parameterized by weights $\pmb { \theta } _ { 1 }$ and $\pmb { \theta } _ { 2 }$ , respectively. Define $\mathcal { T }$ as the set of all coordinates $( i , j ) \in \{ 1 , \therefore , h - k + 1 \} \times \{ 1 , \dots , w - k + 1 \}$ from which a valid $k \times k$ patch can be extracted.

Given a single noisy image $\textbf {  { y } }$ , the ZS-NCD is trained to minimize the following patchwise objective:

$$
( \hat { \theta } _ { 1 } , \hat { \theta } _ { 2 } ) = \underset { ( \theta _ { 1 } , \theta _ { 2 } ) } { \operatorname { a r g m i n } } \sum _ { ( i , j ) \in \mathbb { Z } } \left( \mathcal { L } _ { K } \big ( g _ { \theta _ { 2 } } ( f _ { \theta _ { 1 } } ( \mathcal { P } _ { ( i , j ) } ( y ) ) ) , \mathcal { P } _ { ( i , j ) } ( y ) \big ) - \lambda \log \mathbb { P } \big ( f _ { \theta _ { 1 } } ( \mathcal { P } _ { ( i , j ) } ( y ) ) \big ) \right) ,
$$

where $\mathbb { P } \big ( f _ { \pmb { \theta } _ { 1 } } ( \mathcal { P } _ { ( i , j ) } ( \pmb { y } ) ) \big )$ denotes the likelihood (or entropy model) of the latent code produced by the encoder, and $\lambda > 0$ is a hyperparameter controlling the trade-off between fidelity and compressibility.

1: Initialize: $\lambda ^ { ( 0 ) } > 0$ , tol > 0, $\zeta \in ( 0 , 1 )$   
2: for $k = 0 , 1 , \ldots , K _ { \mathrm { m a x } } - 1$ do   
3: Estimate $\hat { \pmb x } ^ { ( k ) }$ from (9).   
4: Compute residual $r ^ { ( \dot { k } ) ^ { \prime } } = \| \hat { \pmb { x } } ^ { ( k ) } - \pmb { y } \| ^ { 2 }$ .   
5: Compute scale factor $\beta = ( r ^ { ( k ) } - n \sigma _ { z } ^ { 2 } ) / n \sigma _ { z } ^ { 2 }$ . : : : if $| \beta | \overset { \cdot } { \leq }$ tol then   
$^ { 7 }$ break else $\lambda ^ { ( k + 1 ) } : = \left\{ \lambda ^ { ( k ) } / ( 1 + \zeta | \beta | ) , \quad \beta > 0 \right.$

10: end if   
11: end for   
12: Return: $\lambda ^ { * } = \lambda ^ { ( k ) }$

Figure 3: Effect of $\lambda$ in denoising Mouse Nuclei image.

In (8), $K = k ^ { 2 }$ , and the function $\mathcal { L } _ { K } : \mathbb { R } ^ { K } \times \mathbb { R } ^ { K } \to \mathbb { R } _ { + }$ is a distortion loss determined by the noise model, as defined in Section 3. For example, in the AWGN case, $\mathcal { L } _ { K }$ corresponds to the squared $\ell _ { 2 }$ norm of the distance between a noisy patch and its neural compression reconstruction. Note that $f _ { \pmb { \theta } _ { 1 } }$ maps the input into a discrete latent space, which is non-differentiable and thus incompatible with standard gradient-based optimization. To address this, we follow the neural compression framework of [32], using a continuous relaxation during training (e.g., uniform noise injection) and applying actual discretization only at test time. The entropy term $\mathbb { P }$ is modeled using a factorized, non-parametric density [34].

After training, the denoised image is obtained by applying the encoder and decoder to each patch and averaging the overlapping outputs. For each pixel $( i , j )$ , let $\mathcal { T } _ { ( i , j ) } \subset \mathcal { T }$ denote the set of patch locations such that $\mathcal { P } _ { ( i ^ { \prime } , j ^ { \prime } ) }$ includes the pixel $( i , j )$ . The final estimate at location $( i , j )$ is given by

$$
\hat { x } _ { ( i , j ) } = \frac { 1 } { | \mathcal { Z } _ { ( i , j ) } | } \sum _ { ( i ^ { \prime } , j ^ { \prime } ) \in \mathcal { T } _ { ( i , j ) } } \left. g _ { \theta _ { 2 } } \big ( f _ { \theta _ { 1 } } \big ( \mathcal { P } _ { ( i ^ { \prime } , j ^ { \prime } ) } ( \pmb { y } ) \big ) \big ) \right| _ { ( i - i ^ { \prime } , j - j ^ { \prime } ) } ,
$$

where $| \mathcal { T } _ { ( i , j ) } |$ denotes the number of patches covering pixel $( i , j )$ , and $\big | _ { ( a , b ) }$ denotes the $( a , b )$ -th pixel of the patch output. For interior pixels away from the boundary, $| \mathcal { T } _ { ( i , j ) } | = K$ . As shown later in Section 5, this aggregating of reconstructed patches significantly enhances denoising performance.

Setting the hyperparameter $\boldsymbol { \lambda }$ The ZS-NCD objective in (8) includes a hyperparameter, $\lambda$ , which balances reconstruction fidelity and compressibility. Interpreted through the lens of lossy compression, varying $\lambda$ allows the model to explore different rate-distortion trade-offs. However, in the context of denoising, our goal is not compression but accurate signal recovery from the noisy observation $\textbf {  { y } }$ This raises the central question: how should $\lambda$ be selected to optimize denoising performance? In the following, we explain our approach for setting $\lambda$ under both AWGN model and Poisson noise model.

Case $I ;$ : Gaussian noise. Let $\hat { \pmb x }$ denote the output of the ZS-NCD denoiser, and consider the AWGN model ${ \pmb y } = { \pmb x } + { \pmb z }$ with $z \sim \mathcal { N } ( 0 , \sigma _ { z } ^ { 2 } I _ { n } )$ . Then,

$$
\begin{array} { r } { \frac 1 n \mathbb { E } \big [ \| y - \hat { x } \| _ { 2 } ^ { 2 } \big ] = \frac 1 n \mathbb { E } \big [ \| y - x + x - \hat { x } \| _ { 2 } ^ { 2 } \big ] = \sigma _ { z } ^ { 2 } + \frac 1 n \| x - \hat { x } \| _ { 2 } ^ { 2 } + \frac 2 n \mathbb { E } \big [ z ^ { T } ( x - \hat { x } ) \big ] , } \end{array}
$$

the first term is the noise variance, and the second is the true denoising error. While $_ { z }$ and $\hat { \pmb x }$ are not fully independent, they are intuitively weakly correlated in successful denoising regimes, where the estimate $\hat { \textbf { \textit { x } } }$ depends only indirectly on the noise. Thus, the cross term is expected to be small: $\begin{array} { r } { \frac { 1 } { n } \mathbb { E } \big [ \pmb { z } ^ { \top } ( \pmb { x } - \hat { \pmb { x } } ) \big ] \overset { * } { \approx } 0 } \end{array}$ . This approximation suggests that, ideally, under low-noise regimes, $\textstyle { \frac { 1 } { n } } \| y - { \hat { x } } \| _ { 2 } ^ { 2 }$ is expected to be close to $\sigma _ { z } ^ { 2 }$ . Based on this insight, we propose a simple and effective heuristic for choosing $\lambda$ : select $\lambda$ such that $\begin{array} { r } { \frac { 1 } { n } \lVert \pmb { y } - \hat { \pmb { x } } \rVert _ { 2 } ^ { 2 } } \end{array}$ is closest to the known noise variance $\sigma _ { z } ^ { 2 }$ . This procedure can be implemented efficiently via a tree-based search strategy, as described in Algorithm 1. To apply Algorithm 1, one needs an estimate of the noise power $\sigma _ { z } ^ { 2 }$ . This is a well-studied problem and there exist robust algorithms for estimating the variance of noise [2, 53]. For example, in [2], it is shown that the noise power can be estimated from the median of the absolute differences of wavelet coefficients.

Finally, we observe that the performance of ZS-NCD is relatively robust to the choice of $\lambda$ . For instance, on the Nuclei dataset (Figure 3), ZS-NCD outperforms the state-of-the-art zero-shot learning based denoiser, ZS-Noise2Noise, across a wide range of $\lambda$ values, for both $\sigma _ { z } = 1 0$ and $\sigma _ { z } = 2 0$ . A similar approach can also be applied to the case of Poisson noise, as well.

Case II: Poisson noise In the case of Poisson noise, in addition to estimating $\lambda$ , we need to estimate $\alpha$ , which is used to normalize the measurements, in both the MSE-based and the MLE-based methods. Note that in the case of Poisson noise, $\mathbb { E } [ y _ { i } ] = \alpha x _ { i }$ , and therefore, with high probability, $\begin{array} { r } { \frac { 1 } { n } \sum _ { i = 1 } ^ { n } y _ { i } \approx \alpha \frac { 1 } { n } \sum _ { i = 1 } ^ { n } x _ { i } } \end{array}$ . Using this observation, and assuming that $\textstyle { \frac { 1 } { n } } \sum _ { i = 1 } ^ { n } x _ { i } \approx 0 . { \overline { { 5 } } }$ , we estimate $\alpha$ as $\begin{array} { r } { \hat { \alpha } = \frac { 2 } { n } \sum _ { i = 1 } ^ { n } y _ { i } } \end{array}$ =1 . We then use the estimated noise level $\hat { \alpha }$ n i=1  to normalize both MSE and MLE based optimization for denoising Poisson noise. See Table 1 for the result of this noise parameter estimation on a sample image. Having an estimate of noise parameter $\alpha$ , we then follow a similar procedure we used in the case of AWGN to set the parameter $\lambda$ . Specifically, we write the MSE between normalized $\textbf {  { y } }$ and the denoised image $\hat { \pmb x }$ as

$$
\begin{array} { l } { \displaystyle \frac { 1 } { n } \mathbb { E } \big [ \| y / \alpha - \hat { x } \| _ { 2 } ^ { 2 } \big ] = \displaystyle \frac { 1 } { n } \mathbb { E } \big [ \| y / \alpha - x + x - \hat { x } \| _ { 2 } ^ { 2 } \big ] } \\ { \displaystyle \qquad = \frac { 1 } { n \alpha } \sum _ { i = 1 } ^ { n } x _ { i } + \frac { 1 } { n } \| x - \hat { x } \| _ { 2 } ^ { 2 } + \frac { 2 } { n } \mathbb { E } \big [ ( y - \alpha x ) ^ { T } ( x - \hat { x } ) \big ] . } \end{array}
$$

Again, assuming that wclose to zero, and using $\textstyle { \frac { 1 } { n } } \sum _ { i = 1 } ^ { n } x _ { i } \approx 0 . 5$ e regime, i.e., the second and tapproximation, it follows that $\textstyle { \frac { 1 } { n } } \mathbb { E } \left[ \| y / \alpha - { \hat { x } } \| _ { 2 } ^ { 2 } \right] \approx { \frac { 1 } { 2 \alpha } }$ .   
This implies that, in the case of Poisson noise, we can still use Algorithm 1 to find $\lambda$ , after updating   
$\| \hat { \pmb x } ^ { ( k ) } - \dot { \pmb y } \| ^ { 2 } > n \sigma _ { z } ^ { 2 }$ $\| \hat { \pmb x } ^ { ( k ) } - \pmb y \| ^ { 2 } > \frac { 1 } { 2 \alpha }$ . We ee 1, wh piricallyh indica bservs that $\mathbf { M S E } ( \pmb { y } / \alpha , \hat { \pmb { x } } )$ in training oximation of t $\scriptstyle { \frac { 1 } { 2 \alpha } }$ $\scriptstyle { \frac { 1 } { 2 \alpha } }$ $\lambda$ $\alpha$ $\hat { \alpha }$   
and use $\textstyle { \frac { 1 } { 2 { \hat { \alpha } } } }$ as a valid threshold to set $\lambda$ .

Table 1: Analyzing the estimation of Poisson noise parameter for Barbara image in Set11 (MSE values are reported in terms of PSNR).   
![](images/08dc4f54eee93e90af8074ff4191fa62a73b54bd050954a5bb7d0114d25df21e.jpg)
