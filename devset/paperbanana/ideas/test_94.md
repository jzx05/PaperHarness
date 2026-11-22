# 4 Methodology

## Figure caption (what the figure must convey)

Figure 4: Overview of the Swin-XLFM architecture.

## Method section

# 4 Methodology

The overall architecture of XLFM-Former is illustrated in Figure 4. It consists of a Swin Transformerbased encoder and a CNN decoder for progressive 3D volume reconstruction. While the encoder and decoder structures follow standard hierarchical modeling and upsampling designs, we refer the reader to Appendix A for implementation and architectural details. Here, we focus on the three core innovations: view-masked pretraining (MVM-LF), optical rendering consistency loss (ORC Loss), and the design rationale tailored to XLFM geometry.

# 4.1 Optical Rendering Consistency Loss (ORC Loss)

To ensure that reconstructed volumes not only match the ground truth structurally but also remain consistent with the underlying physical imaging process, we introduce a differentiable renderingbased supervision term: the Optical Rendering Consistency Loss (ORC Loss). This loss enforces that the predicted 3D volume, when passed through the XLFM system’s forward model characterized by its Point Spread Function (PSF) produces a synthetic light field image that aligns with the observation derived from ground truth. Although one might consider comparing the reconstructed volume directly to the measured light-field image, we empirically found this approach to be highly unstable. The raw measurement contains substantial sensor noise, dark current, and scattering artifacts, which introduce non-physical gradients during training. In contrast, using the PSF-based forward projection of the ground-truth volume provides a clean and structured supervision signal, ensuring that the network learns the optical consistency without being distracted by measurement noise.

Let $\mathcal { V } _ { \mathrm { p r e d } }$ and $\mathcal { V } _ { \mathrm { G T } }$ denote the predicted and ground truth 3D volumes, respectively. Let $h$ be the known system-specific PSF, modeled as a 3D convolution kernel. The forward-rendered images are obtained by convolving each volume with $h$ :

$$
\mathbf { I } _ { \mathrm { p r e d } } = h * \mathcal { V } _ { \mathrm { p r e d } } , \quad \mathbf { I } _ { \mathrm { G T } } = h * \mathcal { V } _ { \mathrm { G T } } .
$$

The ORC Loss is defined as the mean squared error between these two forward projections:

$$
\mathcal { L } _ { \mathrm { O R C } } = \Vert \mathbf { I } _ { \mathrm { p r e d } } - \mathbf { I } _ { \mathrm { G T } } \Vert _ { 2 } ^ { 2 } = \Vert h * \mathcal { V } _ { \mathrm { p r e d } } - h * \mathcal { V } _ { \mathrm { G T } } \Vert _ { 2 } ^ { 2 } .
$$

By minimizing $\mathcal { L } _ { \mathrm { O R C } }$ , the model is regularized to produce volumetric outputs that not only reconstruct anatomical structure but also render physically plausible observations under the XLFM imaging model — effectively bridging data-driven learning with wave-optical consistency.

# 4.2 Masked View Modeling for Light Fields (MVM-LF)

To enhance self-supervised learning and inter-view modeling in XLFM, we propose Masked View Modeling for Light Fields (MVM-LF) as a pretraining strategy, enabling the model to reconstruct missing views and capture global scene structures.

Pretrained Encoder: The encoder architecture and input representation in MVM-LF are identical to those used in XLFM reconstruction. This consistency ensures that the learned features during pretraining are directly transferable to the supervised reconstruction task. The pretrained encoder, denoted as $f _ { \theta }$ , serves as the initialization for the XLFM reconstruction model.

Lightweight Decoder: Inspired by self-supervised masked reconstruction frameworks, we adopt a lightweight decoder consisting of a series of convolutional layers. The decoder is responsible for predicting the missing views during pretraining. Once training is completed, the decoder is discarded, and only the pretrained encoder is retained for fine-tuning in the XLFM reconstruction task.

Masking Strategy: The core principle of MVM-LF is to randomly mask a proportion $r _ { m }$ of the input views and force the network to reconstruct them based solely on the unmasked views. This proxy task compels the model to learn a joint representation of the global structure and inter-view dependencies. In practice, the masked sub-aperture views are zero-filled while their positions are preserved in the input tensor. Formally, given a set of sub-aperture views:

$$
{ \mathcal { U } } = \{ U _ { 1 } , U _ { 2 } , \ldots , U _ { N _ { u } } \} ,
$$

we define the masked subset as:

$$
\mathcal { U } _ { \mathrm { m a s k } } = \{ U _ { i } \mid i \in \mathcal { M } \} ,
$$

where $\mathcal { M }$ is a randomly sampled index set satisfying $| \mathcal { M } | = r _ { m } N _ { u }$ with $r _ { m } = 0 . 7$ (i.e., $70 \%$ of the views are masked). The network is trained to reconstruct the missing views as:

$$
\hat { \mathcal { U } } _ { \mathrm { m a s k } } = f _ { \theta } ( \mathcal { U } \setminus \mathcal { U } _ { \mathrm { m a s k } } ) .
$$

The loss function for MVM-LF is defined as the mean squared error (MSE) between the predicted and ground truth masked views:

$$
\mathcal { L } _ { \mathrm { M V M - L F } } = \sum _ { U _ { i } \in \mathcal { U } _ { \mathrm { m a s k } } } \| U _ { i } - \hat { U } _ { i } \| _ { 2 } ^ { 2 } .
$$

No architecture-specific changes were made during pretraining except adapting the output head, making the MVM-LF strategy applicable to any backbone capable of handling multi-view inputs.

# 4.3 Loss Function

For the pre-training task, we only use $\ell _ { 2 }$ loss. For the XLFM reconstruction task, we complete the reconstruction by minimizing the following loss combination.

$$
\begin{array} { r l } & { \mathcal { L } _ { \mathrm { t o t a l } } = \displaystyle \frac { 1 } { \lambda _ { 1 } } \mathcal { L } _ { \mathrm { M S \mathrm { \_ } S S I M } } + \frac { 1 } { \lambda _ { 2 } } \mathcal { L } _ { \mathrm { E d g e } } + \frac { 1 } { \lambda _ { 3 } } \mathcal { L } _ { \mathrm { P S N R } } } \\ & { \quad \quad \quad \quad \quad + \displaystyle \frac { 1 } { \lambda _ { 4 } } \mathcal { L } _ { \mathrm { M S E } } + \frac { 1 } { \lambda _ { 5 } } \mathcal { L } _ { \mathrm { O R C } } . } \end{array}
$$

The detailed loss function presented in the Supplementary Section C.
