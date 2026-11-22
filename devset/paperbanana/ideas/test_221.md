# 3 Methodology

## Figure caption (what the figure must convey)

Figure 2: Our method comprises: (1) A synchronous diffusion model that jointly generates HOI videos and motions (Sec. 3.3). (2) A vision-aware interaction diffusion model that generates 3D hand pose trajectories and point clouds from the former’s outputs (Sec. 3.4), then feeds them back into the synchronized denoising process to establish closed-loop optimization (Sec. 3.5).

## Method section

# 3 Methodology

We define the HOI video and motion generation task as follows: Given a reference image frame $\pmb { I } \in \mathbb { R } ^ { H \times W \times 3 }$ and a textual prompt $_ { P }$ , generate the future video $V \in \mathbb { R } ^ { N \times H \times W \times 3 }$ and 3D motion sequence $M = \{ ( h _ { i } , o _ { i } ) \} _ { i = 1 } ^ { N }$ with $N$ time steps. Here $\pmb { h } _ { i } \in \mathbb { R } ^ { J \times 3 }$ and $\pmb { o } _ { i } \in \mathbb { R } ^ { K \times 3 }$ are the hand joints trajectories and object point clouds, each has $J$ and $K$ nodes respectively. The following sections detail each component of our approach. See the Appendix for training/inference pseudocode and additional details.

Figure 2: Our method comprises: (1) A synchronous diffusion model that jointly generates HOI videos and motions (Sec. 3.3). (2) A vision-aware interaction diffusion model that generates 3D hand pose trajectories and point clouds from the former’s outputs (Sec. 3.4), then feeds them back into the synchronized denoising process to establish closed-loop optimization (Sec. 3.5).

# 3.1 Preliminary: Basic Large Video Generation Model

The core of large video generation models is diffusion and its reverse denoising process [19]. The diffusion process adds Gaussian noise to video latent codes $_ { z }$ step-by-step using $q ( \boldsymbol { z } _ { t } | \boldsymbol { z } _ { t - 1 } ) \ =$ $\mathcal { N } ( z _ { t } ; \sqrt { \alpha _ { t } } z _ { t - 1 } , \beta _ { t } { \pmb I } )$ , where $\beta _ { t } \in [ 0 , 1 ]$ increases monotonically with time step $t$ , and $\alpha _ { t } = 1 - \beta _ { t }$ . Repeated application of this formula yields the marginal distribution:

$$
q ( z _ { t } | z _ { 0 } ) = \mathcal { N } ( z _ { t } ; \sqrt { \bar { \alpha } _ { t } } z _ { 0 } , ( 1 - \bar { \alpha } _ { t } ) I ) , \quad \bar { \alpha } _ { t } = \prod _ { 1 } ^ { t } ( 1 - \beta _ { t } ) .
$$

The above distribution converges to an isotropic Normal distribution when $t$ grows large.

Correspondingly, the reverse denoising generator $\mathcal { G }$ with trainable weights $\theta$ predicts the clean latent code $\hat { z } _ { 0 , \theta }$ , and is optimized by:

$$
\mathcal { L } _ { \mathrm { x _ { 0 } - p r e d i c t i o n } } = \mathbb { E } _ { z , c , t , \epsilon \sim \mathcal { N } ( 0 , I ) } \left[ \| z _ { 0 } - \mathcal { G } _ { \theta } ( z _ { t } , c , t ) \| _ { 2 } ^ { 2 } \right] .
$$

During the inference phase, the trained model is utilized to iteratively denoise from pure Gaussian noise step by step, following the procedure:

$$
\left\{ \begin{array} { l l } { \hat { z } _ { 0 , \theta } = \mathcal { G } _ { \theta } ( z _ { t } , c , t ) , } \\ { z _ { t - 1 } \sim \mathcal { N } \left( \displaystyle \frac { \sqrt { \alpha _ { t } } \big ( 1 - \bar { \alpha } _ { t - 1 } \big ) } { 1 - \bar { \alpha } _ { t } } z _ { t } + \frac { \sqrt { \bar { \alpha } _ { t - 1 } } \big ( 1 - \alpha _ { t } \big ) } { 1 - \bar { \alpha } _ { t } } \hat { z } _ { 0 , \theta } , \frac { 1 - \bar { \alpha } _ { t - 1 } } { 1 - \bar { \alpha } _ { t } } ( 1 - \alpha _ { t } ) I \right) . } \end{array} \right.
$$

Finally, we obtain the clean denoised latent code $\hat { \boldsymbol { z } } _ { 0 } ^ { \star }$ , which is then decoded to the raw video space.

# 3.2 Framework Overview

Based on the insight that visual appearance and motion dynamics share inherent physical laws of the real world, we propose an end-to-end framework that unifies HOI video and 3D motion generation by integrating visual priors with dynamic constraints. Our framework consists of two key components. The first is SViMo, which focuses on video generation (Fig. 2, top; Sec. 3.3). It extends a pre-trained image-to-video foundation model into a joint video-motion generation architecture. During joint denoising, SViMo dynamically aligns visual appearance with high-level motion signals, improving both visual quality and motion plausibility. Notably, the motion representations in SViMo refer not to explicit 3D hand trajectories or object point cloud sequences. Because there is a significant gap between 3D motion data and 2D video representations, directly modeling explicit 3D motions would disrupt the pre-trained foundation model’s visual priors and degrade performance. Instead, we project explicit 3D interactions onto the 2D image plane to create “rendered motion videos” as intermediate representations for SViMo. The second component is VID, which generates explicit 3D motions (Fig. 2, bottom; Sec. 3.4). It maps the output of SViMo, both the generated video and the 2D rendered motion video, into target 3D interactions, i.e., hand-object trajectories and object point clouds. Additionally, the collaboration between SViMo and VID forms a closed-loop feedback pipeline, ensuring consistency between generated videos and 3D motions (Sec. 3.5).

# 3.3 Synchronized Video-Motion Diffusion

The SViMo learns to predict the video and motion, given the time step, text prompt, and reference image: $( \hat { z } _ { 0 } ^ { V } , \hat { z } _ { 0 } ^ { M } ) = \mathcal { G } _ { \theta } \left( ( z _ { t } ^ { V } , z _ { t } ^ { M } ) , ( P , I ) , t \right)$ . The entire video-motion generation process comprises feature embedding, multimodal feature modulation and fusion, and joint denoising.

Feature Embedding. Time step $t$ is sampled from a uniform distribution and then added sinusoidal position encoding, followed by a simple two-layer linear mapping to obtain the time embedding $e _ { t } \in$ $\mathbb { R } ^ { d _ { \mathrm { t i m e } } }$ . For the text prompt, we use a frozen pre-trained language model, Google T5 [48], to extract text embedding $\bar { e _ { \mathrm { t e x t } } } \in \bar { \mathbb { R } ^ { L \times d _ { p } } }$ , and then calculate the semantics features $\scriptstyle f _ { \mathrm { t e x t } }$ with linear projection, where $L$ is the max length of textual tokens. Thirdly, for the original reference image $\pmb { I }$ , to ensure a certain level of robustness, we first add random noise yielding $I _ { \mathrm { n o i s e d } }$ . Then, we compute the compressed latent code $z _ { I }$ through a 3D video VAE, $\begin{array} { r } { z _ { I } = \mathcal { E } ( I _ { \mathrm { n o i s e d } } ) \in \mathbb { R } ^ { \frac { H } { r h } \times \frac { W } { r w } \times d _ { \mathrm { V A E } } } } \end{array}$ . Additionally, for the target video $V$ , we also map it to the latent space with the same VAE. Then the noised latent code $\begin{array} { r } { z _ { t } ^ { V } \ \in \ \mathbb { R } ^ { ( \frac { N - 1 } { r n } + 1 ) \times \frac { H } { r h } \times \frac { W } { r w } \times \bar { d } _ { \mathrm { V A E } } } } \end{array}$ are obtained based on the forward diffusion process in Eq. 1. To better align it with the image condition signal during the video denoising process, we repeat the image feature $z _ { I }$ along the temporal axis, and concatenate them along the channel-axis to get video feature embedding $\begin{array} { r } { \hat { e } _ { V } \in \mathbb { R } ^ { ( \frac { \hat { N } - 1 } { r n } + 1 ) \times \frac { H } { r h } \times \frac { W } { r w } \times ( 2 \times d _ { \mathrm { V A E } } ) } = z _ { t } ^ { V } \oplus z _ { I } } \end{array}$ . Then the visual feature is patchified through a 2D stride convolution, esulting in $\begin{array} { r } { \pmb { f } _ { \mathsf { V } } \in \mathbb { R } ^ { \left[ \left( \frac { N - 1 } { r n } + 1 \right) \times \frac { H } { 2 \times r h } \times \frac { W } { 2 \times r w } \right] \times d } } \end{array}$ . The rendered motion video is encoded through the same VAE and diffused to obtain $ { \boldsymbol { z } } _ { t } ^ { M }$ . In contrast, to get motion embedding $e _ { M }$ , the diffused latent code here are concatenated with interaction guidance $\tilde { z } _ { 0 } ^ { M }$ provided by VID (Sec. 3.4), rather than being combined with $z _ { I }$ . After that, the motion feature $f _ { M }$ is obtained in the same way as that of $f _ { V }$ .

Multimodal Feature Modulation and Fusion. In our SViMo framework, the DiT token sequence comprises three distinct modalities: text tokens $\pmb { f } _ { \mathrm { t e x t } } .$ , video tokens $f _ { V }$ and motion tokens $f _ { M }$ , which differ significantly in both feature spaces and numerical scales. To bridge these disparities while preserving modality-specific characteristics, we adopt a triple modality adaptive modulation method that learns modulation parameters from the timestep signal $e _ { t }$ . These parameters determine the scaling, shifting, and gating operations of each modality’s features separately. Additionally, a 3D full-attention mechanism is employed to capture intra- and inter-modal relationships. Take the processing of text features as an example, the DiT Block $\boldsymbol { B }$ proceeds as follows:

$$
\begin{array} { r } { \mathcal { B } ( \cdot ) = \left\{ \begin{array} { c } { \{ \alpha _ { \mathrm { t e x t } } ^ { i } , \beta _ { \mathrm { t e x t } } ^ { i } , \gamma _ { \mathrm { t e x t } } ^ { i } \} _ { i = 1 } ^ { 2 } = \mathrm { M L P } ( e _ { t } ) , } \\ { f _ { \mathrm { t e x t } } ^ { \prime } = \mathrm { L N } ( f _ { \mathrm { t e x t } } ) \odot ( 1 + \alpha _ { \mathrm { t e x t } } ^ { 1 } ) + \beta _ { \mathrm { t e x t } } ^ { 1 } , } \\ { f _ { \mathrm { t e x t } } ^ { \prime } = f _ { \mathrm { t e x t } } ^ { \prime } + \gamma _ { \mathrm { t e x t } } ^ { 1 } \odot \cap _ { \mathrm { t e x t } } \left( 3 \mathrm { D F A } \left( \cup ( f _ { \mathrm { t e x t } } ^ { \prime } , f _ { V } ^ { \prime } , f _ { M } ^ { \prime } ) \right) \right) , \Bigg \} \mathrm { s a m e ~ f o r ~ } f _ { V } \mathrm { ~ a n d ~ } f _ { M } , } \\ { f _ { \mathrm { t e x t } } ^ { \prime \prime } = \mathrm { L N } ( f _ { \mathrm { t e x t } } ^ { \prime } ) \odot ( 1 + \alpha _ { \mathrm { t e x t } } ^ { 2 } ) + \beta _ { \mathrm { t e x t } } ^ { 2 } , } \\ { f _ { \mathrm { t e x t } } ^ { \prime \prime } = f _ { \mathrm { t e x t } } ^ { \prime \prime } + \gamma _ { \mathrm { t e x t } } ^ { 2 } \odot \cap _ { \mathrm { t e x t } } \left( \mathrm { F F D } \left( \cup ( f _ { \mathrm { t e x t } } ^ { \prime } , f _ { V } ^ { \prime } , f _ { M } ^ { \prime } ) \right) \right) , } \end{array} \right. } \end{array}
$$

where “3DFA” and “FFD” are unified multi-head 3D full-attention and feedforward layers, $\cup$ and $\cap$ denote token concatenation and segmentation along the sequence dimension, respectively.

Video-Motion Joint Denoising. The video and motion features output by the final DiT block then go through an MLP to reconstruct the VAE latent codes, yielding $\hat { z } _ { 0 } ^ { V }$ for video and $\hat { z } _ { 0 } ^ { M }$ for motion. Finally, the SViMo is optimized according to Eq. 2:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { S V i M o } } = \mathbb { E } _ { ( z ^ { V } , z ^ { M } ) , ( P , I ) , t , \epsilon } \left[ \| z _ { 0 } ^ { V } - \mathcal { G } _ { \theta } ( z _ { t } ^ { V } , ( P , I ) , t ) \| _ { 2 } ^ { 2 } + \| z _ { 0 } ^ { M } - \mathcal { G } _ { \theta } ( z _ { t } ^ { M } , ( P , I ) , t ) \| _ { 2 } ^ { 2 } \right] . } \end{array}
$$

# 3.4 Vision-aware 3D Interaction Diffusion

The VID $\mathcal { M } _ { \phi }$ generates the explicit 3D hand pose trajectories $\hat { h } _ { 0 }$ and object point cloud sequences $\hat { \bf { o } } _ { 0 }$ given latent codes of videos $z _ { t } ^ { V }$ and motions (rendered motion video) $ { \boldsymbol { z } } _ { t } ^ { M }$ at any time. The framework operates as follows: First, a dual-stream 3D convolutional module encodes multi-scale spatiotemporal features from both video and motion codes. Then they are fused and subsequently injected into the 3D interaction denoising modules through cross-attention mechanisms to synthesize 3D HOI trajectory sequences. Following the ${ \bf { X } } _ { 0 }$ -prediction formula in Eq. 2, the model is optimized through the following loss function:

$$
\left\{ \begin{array} { l } { ( \hat { h } _ { 0 , \phi } , \hat { o } _ { 0 , \phi } ) = \mathcal { M } _ { \phi } \left[ ( h _ { t } , o _ { t } ) , ( z _ { t } ^ { V } , z _ { t } ^ { M } ) , t \right] , } \\ { \mathcal { L } _ { \mathrm { V I D } } = \mathbb { E } _ { ( h , o ) , ( \hat { z } _ { \theta } ^ { V } , \hat { z } _ { \theta } ^ { M } ) , t , \epsilon } \left[ \mathrm { M S E } ( h _ { 0 } , \hat { h } _ { 0 , \phi } ) + \mathrm { D } _ { \mathrm { c h a m f e r } } ( o _ { 0 } , \hat { o } _ { 0 , \phi } ) \right] . } \end{array} \right.
$$

# 3.5 Close-loop Feedback and Training Objectives

Close-loop Feedback. To enhance the mutual promotion and co-evolution between SViMo and VID, and improve the consistency between video and 3D motions, we design a closed-loop feedback mechanism. This mechanism includes two pathways: interaction guidance and gradient constraint. Specifically, for the straightforward interaction guidance strategy (Eq. 7, row 1st), we first generate the 3D interaction from the video and motion inputs of SViMo: $( \tilde { h } _ { 0 } , \tilde { o } _ { 0 } ) \ =$ $\mathcal { M } _ { \mathrm { n o - g r a d } } \bar { \left( \right)} ( h _ { t } , o _ { t } ) , ( z _ { t } ^ { V } , z _ { t } ^ { M } ) , t $ , then projected it onto the 2D image plane to obtain rendered motion video $\tilde { M }$ , which are subsequently embedded into the VAE latent space yielding $\tilde { z } _ { 0 } ^ { M }$ . Finally, it is concatenated with the noised motion latent code $ { \boldsymbol { z } } _ { t } ^ { M }$ mentioned in Sec. 3.3, forming an additional interaction guidance for the SViMo. On the other hand, the input of VID could come from the output of the SViMo. Therefore, the gradient of VID will be backpropagated into the SViMo during the training process, forming a gradient constraint path and thereby promoting its optimization (Eq. 7, row 2nd).

$$
\left\{ \begin{array} { l l } { ( z _ { t } ^ { V } , z _ { t } ^ { M } ) \xrightarrow { \mathrm { V I D } _ { \mathrm { n o g n d } } } ( \tilde { h } _ { 0 } , \tilde { \sigma } _ { 0 } ) \xrightarrow { \mathrm { P r o j . } } \tilde { M } \xrightarrow { \mathrm { V A E } \mathcal { E } } _ { 0 } \xrightarrow { M \mathrm { f o r . } \mathrm { G u i d . } \mathrm { t o S V i M o } } ( z _ { t } ^ { V } , z _ { t } ^ { M } \oplus \tilde { z } _ { 0 } ^ { M } ) , } \\ { ( z _ { t } ^ { V } , z _ { t } ^ { M } \oplus \tilde { z } _ { 0 } ^ { M } ) \xrightarrow { \mathrm { S v M o . } } ( \hat { z } _ { 0 } ^ { V } , \hat { z } _ { 0 } ^ { M } ) \xrightarrow { \mathrm { V o r . } } ( \hat { h } _ { 0 } , \hat { \sigma } _ { 0 } ) \xrightarrow { \mathrm { I o s s . } } \mathcal { L } _ { \mathrm { V I D } } . } \end{array} \right.
$$

Training Objectives. The training process of our method involves two phases: initially warming up the VID based on Eq. 6, followed by closed-loop training where the SViMo and the VID are jointly optimized according to Eq. 6 and Eq. 5: $\mathcal { L } = \omega _ { 1 } \mathcal { L } _ { \mathrm { S V i M o } } + \omega _ { 2 } \mathcal { L } _ { \mathrm { V I D } }$ .
