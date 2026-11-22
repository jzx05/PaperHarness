# 4 Methodology

## Figure caption (what the figure must convey)

Figure 2: A diagram depicting the inference architecture of Projection–Manifold Regularized Latent Diffusion shows that each PRLD step comprises an alternating optimization cycle between the MICP mechanism and the LMG mechanism.

## Method section

# 4 Methodology

Denote the multi-source image inputs as $i ^ { m } \in \mathbb { R } ^ { H \times W \times C }$ and $i ^ { n } \in \mathbb { R } ^ { H \times W \times C }$ , and assume a pre-trained latent diffusion model consisting of an encoder $\mathcal { E } ( \cdot )$ , a decoder $\mathcal { D } ( \cdot )$ , and a latent noise–prediction network $s _ { \theta } ( \cdot )$ . Following Eq. (4), we reformulate image fusion as a diffusion inference process constrained by multiple source images. At the t-th sampling iteration, two critical mechanisms are integrated: the multi-source information consistency projection mechanism $\mathcal { F } _ { \boldsymbol { \theta } } ( \cdot )$ and the latent manifold-preservation guidance mechanism $\mathcal { P } _ { \mathcal { M } } ( \cdot )$ , defined as:

$$
z _ { t - 1 } = \sqrt { \bar { \alpha } _ { t - 1 } } \underbrace { \mathcal { F } _ { \theta } \big ( \hat { z } _ { 0 } ^ { t } , \{ y _ { i } \} _ { i = 1 } ^ { 2 } \big ) } _ { \mathrm { ( M C P ~ m e c h a n i s m ) } } + \sqrt { 1 - \bar { \alpha } _ { t - 1 } - \sigma _ { t } ^ { 2 } } s _ { \theta } ( z _ { t } , t ) - \underbrace { \lambda \mathcal { P } _ { \mathcal { M } } \big ( \hat { z } _ { 0 } ^ { t } , \{ y _ { i } \} _ { i = 1 } ^ { 2 } \big ) } _ { \mathrm { ( L M G ~ m e c h a n i s m ) } } + \sigma _ { t } \epsilon .
$$

Here, the cumulative noise attenuation coefficient is defined as $\begin{array} { r } { \bar { \alpha } _ { t } \ = \ \prod _ { s = 1 } ^ { t } ( 1 - \beta _ { s } ) } \end{array}$ , and the noise modulation term is specified by σt = η $\begin{array} { r } { \sigma _ { t } = \eta \sqrt { \frac { 1 - \bar { \alpha } _ { t - 1 } } { 1 - \bar { \alpha } _ { t } } \left( 1 - \frac { \bar { \alpha } _ { t } } { \bar { \alpha } _ { t - 1 } } \right) } } \end{array}$ where $\eta \in [ 0 , 1 ]$ . For the multi-source image set $\{ y _ { i } \} _ { i = 1 } ^ { 2 } = \{ i ^ { m } , i ^ { n } \}$ , the parameter $\lambda$ governs the strength of the manifold constraint. The clean signal estimate at iteration $t$ , denoted $\hat { z } _ { 0 } ^ { t }$ , is obtained via Tweedie’s formula [12] $\begin{array} { r } { \hat { z } _ { 0 } ^ { t } = \frac { z _ { t } - \sqrt { 1 - \bar { \alpha } _ { t } } s _ { \theta } ( z _ { t } , t ) } { \sqrt { \bar { \alpha } _ { t } } } } \end{array}$ . In the following, we provide a detailed exposition.

# 4.1 Alternating optimization with projection strategy and manifold constraints

Multi-source information consistency projection mechanism. As formulated in Eq. (6), the proposed MICP mechanism embeds multi-source image information via the efficient projection of $\hat { z } _ { 0 } ^ { t }$

onto the constrained manifold spanned by the multi-source image set $\{ y _ { i } \} _ { i = 1 } ^ { 2 } = \{ i ^ { m } , i ^ { n } \}$ . Inspired by [31], the fusion constraint loss is concisely expressed as follows:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { F u s i o n } } \big ( \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) \big ) = \gamma _ { \mathrm { i n t } } \| \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) - \operatorname* { m a x } ( i ^ { m } , i ^ { n } ) \| _ { 2 } ^ { 2 } + \gamma _ { \mathrm { g r a d } } \| \nabla \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) - \operatorname* { m a x } ( \nabla i ^ { m } , \nabla i ^ { n } ) \| _ { 2 } ^ { 2 } , } \end{array}
$$

where $\operatorname* { m a x } ( { \mathord { \cdot } } )$ denotes the element-wise maximum, $\nabla$ represents the gradient operator, and $\gamma _ { \mathrm { i n t } }$ , γgrad are coefficients balancing the intensity and gradient loss terms. To improve optimization efficiency, we introduce a two-stage projection strategy, as illustrated in Fig. 2. This strategy decomposes the projection into a coarse structural component $\mathcal { D } ^ { s } ( \hat { z } _ { 0 } ^ { t } )$ , which captures the overarching shape and form, and a fine detail component $\mathcal { D } ^ { d } ( \hat { z } _ { 0 } ^ { t } )$ , which refines texture and local details, hereafter denoted as $\mathcal { D } ^ { s }$ and $\mathcal { D } ^ { d }$ , respectively.

In the first stage, we solve the unconstrained quadratic program $\begin{array} { r } { \operatorname* { m i n } _ { \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) } \left. \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) - \operatorname* { m a x } ( i ^ { m } , i ^ { n } ) \right. _ { 2 } ^ { 2 } } \end{array}$ , which is designed to ensure a coarse aggregation of the pixel-wise structures from multiple sources. By computing and analyzing the partial derivatives of this objective function, the resulting optimality conditions can be written compactly as the following projection system:

$$
( \pmb { A } ^ { s } ) ^ { \top } \pmb { A } ^ { s } \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) = ( \pmb { A } ^ { s } ) ^ { \top } \pmb { b } ^ { s } , \quad \mathrm { w h e r e } ~ \pmb { A } ^ { s } = \mathbf { I } .
$$

Here, I denotes the identity matrix, and $\pmb { b } ^ { s } = \{ i ^ { m } \in \pmb { \mathscr { O } } i ^ { n } \} \in \mathbb { R } ^ { H \times W \times C }$ . For instance, in infrared-visible image fusion, $\uplus$ represents the $\operatorname* { m a x } ( { \mathord { \cdot } } )$ operator. By employing the conjugate gradient method, we efficiently obtain the coarse structural component $\mathcal { D } ^ { s }$ , which is produced by the first-stage projection of $\mathcal { D } ( \hat { z } _ { 0 } ^ { t } )$ .

In contrast to conventional fusion strategies that jointly balance structure and detail, our method explicitly separates texture enhancement as an additive refinement layer. During the second stage, building upon the retained coarse structural component $\mathcal { D } ^ { s }$ , we optimize and add a fine detail component $\mathcal { D } ^ { \Breve { d } }$ to recover high-frequency texture information from the multi-source images $\{ \mathbf { y } _ { i } \} _ { i = 1 } ^ { 2 }$ . The detail projection follows two key principles: (i) maximize the preservation of source image textures, and (ii) minimize interference with the previously embedded structural information. Accordingly, by extending the texture loss in Eq. (7), the optimization objective for $\mathcal { D } ^ { d }$ can be expressed as:

$$
\operatorname* { m i n } _ { \mathcal { D } ^ { d } } \left\{ \underbrace { \left\| \nabla ( \mathcal { D } ^ { s } + \mathcal { D } ^ { d } ) - \operatorname* { m a x } ( \nabla i ^ { m } , \nabla i ^ { n } ) \right\| _ { 2 } ^ { 2 } } _ { \mathrm { D e t a i l - c o n s t r a i n t e r m } } + \underbrace { \omega \| \mathcal { D } ^ { d } \| _ { 2 } ^ { 2 } } _ { \mathrm { R e g u l a r i z a t i o n ~ t e r m } ~ 1 } + \underbrace { \phi \| \nabla ^ { 2 } \mathcal { D } ^ { d } \| _ { 2 } ^ { 2 } } _ { \mathrm { R e g u l a r i z a t i o n ~ t e r m } ~ 2 } \right\} .
$$

Here, the detail-constraint term enforces texture consistency with the multi-source images and thus implements principle (i), whereas the first regularizer penalizes excessive modifications to the coarse structural component and thereby enforces principle (ii). The second regularizer suppresses rasterization artifacts by penalizing the Laplacian of the detail component. The nonnegative weights $\omega$ and $\phi$ trade off these objectives to maximize texture fidelity subject to structural preservation. By differentiating Eq. (9) with respect to $\mathcal { D } ^ { d }$ and rearranging the resulting stationarity condition, we obtain the following projection system:

$$
\begin{array} { r l r } & { } & { \pmb { A } ^ { d } \odot ( \pmb { A } ^ { d } ) ^ { \top } \mathcal { D } ^ { d } = \nabla _ { x } ^ { \top } \pmb { b } _ { x } ^ { d } + \nabla _ { y } ^ { \top } \pmb { b } _ { y } ^ { d } , } \\ & { } & \\ & { } & { \mathrm { w h e r e ~ } \pmb { A } ^ { d } \odot ( \pmb { A } ^ { d } ) ^ { \top } = \bigg ( \omega \mathbf { I } + \nabla _ { x } ^ { \top } \nabla _ { x } + \nabla _ { y } ^ { \top } \nabla _ { y } + \phi ( \nabla ^ { 2 } ) ^ { \top } \nabla ^ { 2 } \bigg ) , } \\ & { } & \\ & { } & { \mathrm { l e r e ~ } \pmb { b } _ { x } ^ { d } = \operatorname* { m a x } \big ( \nabla _ { x } i ^ { m } , \nabla _ { x } i ^ { n } \big ) - \nabla _ { x } \mathcal { D } ^ { s } , \quad \pmb { b } _ { y } ^ { d } = \operatorname* { m a x } \big ( \nabla _ { y } i ^ { m } , \nabla _ { y } i ^ { n } \big ) - \nabla _ { y } \mathcal { D } ^ { s } , } \end{array}
$$

where $\nabla _ { x }$ and $\nabla _ { y }$ denote the horizontal and vertical gradient operators, respectively. This projection system can be efficiently solved using the conjugate gradient method.

Owing to the VAE’s inherent insensitivity to high-frequency components, we apply a Gaussian filter $\bar { \boldsymbol { g } } ( \cdot )$ to the outputs of the projection system as a preprocessing step. The high-frequency residual $\mathcal { R }$ obtained from this filtering is then added back to the final generated result to restore fine-grained details. Accordingly, the multi-source information consistency projection mechanism can be formulated as follows:

$$
\mathcal { F } _ { \theta } \big ( \hat { z } _ { 0 } ^ { t } , \{ y _ { i } \} _ { i = 1 } ^ { 2 } \big ) = ( \mathcal { E } \circ \mathcal { G } ) \Big ( ( 1 - \bar { \alpha } _ { t } ) \big ( \mathcal { D } ^ { s } + \mathcal { D } ^ { d } \big ) + \bar { \alpha } _ { t } \hat { z } _ { 0 } ^ { t } \Big ) .
$$

Latent manifold-preservation guidance mechanism. The LMG mechanism is a posterior sampling process based on a latent diffusion model. By applying the VAE encoder and decoder to both

the multi-source images $\{ y _ { i } \} _ { i = 1 } ^ { 2 }$ and $\hat { z } _ { 0 } ^ { t }$ , we compute residuals in both the image domain and the latent domain. We backpropagate the corresponding gradients and combine them to update and refine $\hat { z } _ { 0 } ^ { t }$ . Consequently, the LMG operator can be written as:

$$
\mathcal { P } _ { \mathcal { M } } \left( \hat { z } _ { 0 } ^ { t } , \{ y _ { i } \} _ { i = 1 } ^ { 2 } \right) = \nabla _ { z _ { t } } \mathcal { L } _ { \mathrm { F u s i o n } } \left( \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) \right) + \gamma _ { \mathrm { l a t e n t } } \nabla _ { z _ { t } } \left\| \hat { z } _ { 0 } ^ { t } - \mathcal { E } ( \operatorname* { m a x } ( i ^ { m } , i ^ { n } ) ) \right\| _ { 2 } ^ { 2 } .
$$

${ \mathcal { L } } _ { \mathrm { F u s i o n } }$ is a pixel-domain loss that aligns $\hat { z } _ { 0 } ^ { t }$ with the multi-source images $\{ y _ { i } \} _ { i = 1 } ^ { 2 }$ . This loss comprises both intensity and texture terms. A complementary term, inspired by [37], serves as a latent-space regularizer designed to suppress biases introduced by pixel-space guidance. The scalar coefficient $\gamma _ { \mathrm { l a t e n t } }$ controls the strength of this latent regularization.

Alternating optimization. Although the LMG mechanism can guide the latent diffusion process via posterior sampling to embed information from the multi-source image set $\{ y _ { i } \} _ { i = 1 } ^ { 2 }$ , this guidance often incurs significant information loss and degrades the fidelity of the generated images, as discussed in our experiments. Therefore, to balance effective information embedding with latent manifoldpreservation guidance, we adopt an alternating-optimization scheme that switches between the MICP mechanism and the LMG mechanism. The optimization strategy is as follows:

$$
\left( \mathcal { F } _ { \theta } ( \cdot ) , \mathcal { P } _ { \mathcal { M } } ( \cdot ) \right) = \left\{ \begin{array} { l l } { \big ( \mathcal { F } _ { \theta } \left( \hat { z } _ { 0 } ^ { t } , \{ y _ { i } \} _ { i = 1 } ^ { 2 } \right) , 0 \big ) , } & { \mathrm { i f ~ ( M I C P ~ s t e p ) , } } \\ { \big ( \hat { z } _ { 0 } ^ { t } , \mathcal { P } _ { \mathcal { M } } \left( \hat { z } _ { 0 } ^ { t } , \{ y _ { i } \} _ { i = 1 } ^ { 2 } \right) \big ) , } & { \mathrm { i f ~ ( L M G ~ s t e p ) . } } \end{array} \right.
$$

# 4.2 Integrated interference operator set

We assemble a canonical interference operator set of $N$ typical operators, $\{ \mathbf { { I I } } _ { i } \} _ { i = 1 } ^ { N }$ , including overexposure and underexposure, Gaussian blur, motion blur, bicubic downsampling, etc. By integrating the set of degradation operators through both mechanisms, our framework alleviates degradation artifacts in image fusion without requiring paired data to train a degradation-inversion model. When the degradation types $\Pi _ { i }$ and $\Pi _ { j }$ are respectively applied to the input images $\{ y _ { i } \} _ { i = 1 } ^ { 2 }$ , referring to Eq. (8), the first-stage projection strategy of the MICP mechanism, after integrating the set of degradation operators, can be expressed as follows:

$$
( A _ { \Pi } ^ { s } ) ^ { \top } A _ { \Pi } ^ { s } \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) = ( A _ { \Pi } ^ { s } ) ^ { \top } b ^ { s } .
$$

Here, $\mathbf { I I }$ denotes the aggregation of $\Pi _ { i }$ and $\Pi _ { j }$ , and its combination with the corresponding images is related to the fusion weight coefficients at the pixel and texture levels. Building upon Eq. (10), an upon incorporating the degradation-operator set, the MICP mechanism’s second-stage projection strategy can be succinctly formulated as:

$$
\begin{array} { r l } & { A _ { \mathbf { I } } ^ { d } \odot ( A _ { \mathbf { I } } ^ { d } ) ^ { \top } \mathcal { D } ^ { d } = \mathbf { I } ^ { \top } \nabla _ { x } ^ { \top } b _ { x } ^ { d } + \mathbf { I } ^ { \top } \nabla _ { y } ^ { \top } b _ { y } ^ { d } , } \\ { \mathrm { \ \ \nearrow \ } A _ { \mathbf { I } } ^ { d } \odot ( A _ { \mathbf { I } } ^ { d } ) ^ { \top } = \bigg ( \omega \mathbf { I } ^ { \top } \mathbf { I } + \mathbf { I } ^ { \top } \nabla _ { x } ^ { \top } \nabla _ { x } \mathbf { I } + \mathbf { I } ^ { \top } \nabla _ { y } ^ { \top } \nabla _ { y } \mathbf { I } + \phi \mathbf { I } ^ { \top } ( \nabla ^ { 2 } ) ^ { \top } \nabla ^ { 2 } \mathbf { I } \bigg ) \mathcal { D } ^ { d } , } \\ { \mathrm { \ \ / { h e r e \ } } b _ { x } ^ { d } = \operatorname* { m a x } \big ( \nabla _ { x } i ^ { m } , \nabla _ { x } i ^ { n } \big ) - \mathbf { I I } \nabla _ { x } \mathcal { D } ^ { s } , } & { b _ { y } ^ { d } = \operatorname* { m a x } \big ( \nabla _ { y } i ^ { m } , \nabla _ { y } i ^ { n } \big ) - \mathbf { I I } \nabla _ { y } \mathcal { D } ^ { s } . } \end{array}
$$

Analogously, the LMG mechanism $\mathcal { P } _ { \mathcal { M } } \left( \hat { z } _ { 0 } ^ { t } , \{ \pmb { y } _ { i } \} _ { i = 1 } ^ { 2 } \right)$ can be formulated as:

$$
\mathcal { P } _ { M } \big ( \hat { z } _ { 0 } ^ { t } , \{ y _ { i } \} _ { i = 1 } ^ { 2 } \big ) = \nabla _ { z _ { t } } \mathcal { L } _ { \mathrm { F u s i o n } } \big ( \mathbf { I } ( \mathcal { D } ( \hat { z } _ { 0 } ^ { t } ) ) \big ) + \gamma _ { \mathrm { l a t e n t } } \nabla _ { z _ { t } } \big \| \hat { z } _ { 0 } ^ { t } - \mathcal { E } \big ( \Psi ( \operatorname* { m a x } ( i ^ { m } , i ^ { n } ) ) \big ) \big \| _ { 2 } ^ { 2 } .
$$

Here, the operator $\Psi \big ( \operatorname* { m a x } ( i ^ { m } , i ^ { n } ) \big )$ can be represented by the following equation:

$$
\boldsymbol { \Psi } \left( \operatorname* { m a x } ( i ^ { m } , i ^ { n } ) \right) = \boldsymbol { \Pi } ^ { \top } ( \operatorname* { m a x } ( i ^ { m } , i ^ { n } ) ) + \hat { z } _ { 0 } ^ { t } - \boldsymbol { \Pi } ^ { \top } \boldsymbol { \Pi } \hat { z } _ { 0 } ^ { t } .
$$

Additional implementation details and derivations are provided in Appendix A.
