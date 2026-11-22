# 4 Methodology

## Figure caption (what the figure must convey)

Figure 3: Framework Overview. Stage 1: LH-VAE training employs progressive degradation perturbation, degradation-invariant visual semantic loss $\boldsymbol { L } _ { I N V }$ , and latent space equivariance loss $L _ { E q v }$ to construct a robust, generalizable latent space. Stage 2: Latent space restoration leverages $R _ { \theta }$ and high-frequency-guided LoRA fine-tuning, with Fidelity-oriented HF-LoRA (FHF-LoRA) for the encoder and Perception-oriented HF-LoRA (PHF-LoRA) for the decoder, enabling adjustable fidelity and perceptual quality via parameter $\alpha$ during inference. Results of $\alpha$ tuning are shown in the upper panel, with metrics normalized positively, where higher values indicate better performance.

## Method section

# 4 Methodology

Building on Section 3, this chapter details our proposed Latent Harmony two-stage synergistic framework. This framework, through latent space regularization in the first stage and high-frequency guided controllable refinement in the second stage, addresses the trade-offs between: (1) latent space generalization and reconstruction fidelity, (2) VAE co-optimization with downstream tasks versus structural preservation, and (3) the final output’s perceptual quality versus fidelity.

# 4.1 Stage One: Constructing a Generalizable Latent Space Representation

The objective of this stage is to train a Variational Autoencoder (VAE) comprising an encoder $E _ { \phi }$ and a decoder $D _ { \psi }$ , such that it learns a latent space $Z$ robust to various degradations. The base training follows the standard VAE objective, optimizing a loss $L _ { V A E }$ that includes an L1 reconstruction loss on clean images $I _ { c l e a n }$ and a KL divergence regularizer:

$$
L _ { V A E } = \parallel D _ { \psi } ( E _ { \phi } ( I _ { c l e a n } ) ) - I _ { c l e a n } \parallel _ { 1 } + \lambda _ { K L } \cdot \mathbf { K L } \left[ q _ { \phi } ( z \mid I _ { c l e a n } ) \parallel p ( z ) \right]
$$

Figure 3: Framework Overview. Stage 1: LH-VAE training employs progressive degradation perturbation, degradation-invariant visual semantic loss $\boldsymbol { L } _ { I N V }$ , and latent space equivariance loss $L _ { E q v }$ to construct a robust, generalizable latent space. Stage 2: Latent space restoration leverages $R _ { \theta }$ and high-frequency-guided LoRA fine-tuning, with Fidelity-oriented HF-LoRA (FHF-LoRA) for the encoder and Perception-oriented HF-LoRA (PHF-LoRA) for the decoder, enabling adjustable fidelity and perceptual quality via parameter $\alpha$ during inference. Results of $\alpha$ tuning are shown in the upper panel, with metrics normalized positively, where higher values indicate better performance.

To counteract the standard VAE latent space’s sensitivity to degradations, particularly in highfrequency components , we introduce a progressive degradation perturbation strategy(PDPS). During training, increasingly severe degradations are applied to $I _ { \mathrm { c l e a n } }$ over time $t$ . This perturbation is probabilistic and can take one of three forms: no perturbation, synthetic degradation, or interpolation with a paired real degraded image $I _ { \mathrm { d e g } }$ . The severity of synthetic degradations is controlled by an increasing function $\operatorname { s e v } ( t )$ , and the interpolation with $I _ { \mathrm { d e g } }$ is controlled by an increasing coefficient $\beta ( t )$ . Formally, the perturbed image $I _ { \mathrm { d e g } } ^ { \prime }$ is generated as:

$$
I _ { \mathrm { d e g } } ^ { \prime } = \left\{ \begin{array} { l l } { I _ { \mathrm { c l e a n } } } & { \mathrm { w i t h ~ p r o b a b i l i t y ~ } p _ { 0 } } \\ { \mathrm { S y n t h D e g } ( I _ { \mathrm { c l e a n } } , \mathrm { s e v } ( t ) ) } & { \mathrm { w i t h ~ p r o b a b i l i t y ~ } p _ { 1 } } \\ { ( 1 - \beta ( t ) ) I _ { \mathrm { c l e a n } } + \beta ( t ) I _ { \mathrm { d e g } } } & { \mathrm { w i t h ~ p r o b a b i l i t y ~ } p _ { 2 } } \end{array} \right.
$$

where $p _ { 0 } + p _ { 1 } + p _ { 2 } = 1$ . $\operatorname { S y n t h D e g } ( I , \operatorname { s e v } ( t ) )$ applies a randomly selected set of synthetic degradations (e.g., Gaussian noise, blur, JPEG compression) to image $I$ , with their severity controlled by $\operatorname { s e v } ( t )$ , a monotonically increasing function of $t$ . The interpolation coefficient $\beta ( t ) \in [ 0 , 1 ]$ is also a monotonically increasing function of $t$ , signifying a progressively stronger influence of the paired degraded image. This progressive approach ensures learning stability.

On this basis, two key regularization losses are incorporated. The degradation invariance visual semantic loss $\boldsymbol { L } _ { I N V }$ leverages semantic features $f _ { V F M } = \mathrm { V F M } ( I _ { c l e a n } )$ extracted from a pre-trained DINOv2 [41] model as a reference, enforcing the encoder $E _ { \phi }$ to align the encoding $z _ { d e g } ^ { \prime } = \bar { E } _ { \phi } ( I _ { d e g } ^ { \prime } )$ of the perturbed image with this reference, learning a degradation-invariant content representation:

$$
L _ { I n v } = d ( z _ { d e g } ^ { \prime } , f _ { V F M } )
$$

where $d ( \cdot , \cdot )$ denotes a distance metric in the feature space. Additionally, the latent space equivariance loss $L _ { E q v }$ constrains the consistency between the decoded result of a randomly downsampled latent encoding $z _ { d o w n } = \mathrm { D o w n } _ { s } ( z _ { c l e a n } )$ and the corresponding downsampled image $I _ { d o w n } =$ $\mathrm { D o w n } _ { s } ( I _ { c l e a n } )$ , enhancing scale robustness and reducing reliance on high-frequency components:

$$
L _ { E q v } = \left. D _ { \psi } ( z _ { d o w n } ) - I _ { d o w n } \right. _ { 1 }
$$

The joint optimization objective for this stage combines these terms as:

$$
L _ { S t a g e 1 } = L _ { V A E } + \lambda _ { I n v } L _ { I n v } + \lambda _ { E q v } L _ { E q v }
$$

Optimizing this objective yields VAE parameters $( \phi ^ { * } , \psi ^ { * } )$ that define a latent space exhibiting stronger cross-degradation consistency and more balanced frequency characteristics, establishing

Figure 4: Visual results for four types of degradation removal with other all-in-one methods.

a generalizable foundation for subsequent restoration, albeit potentially at the cost of reducing high-frequency information useful for reconstruction.

# 4.2 Stage Two: High-Frequency Guided Controllable Low-Rank Adaptation

This stage aims to achieve high-quality image restoration using the generalizable latent space $( \phi ^ { * } , \psi ^ { * } )$ from Stage One, while compensating for lost high-frequency details and providing controllability over the final output. Initially, a latent space restoration network $R _ { \theta }$ is introduced, which processes the encoded degraded latent $z _ { d e g } = E _ { \phi ^ { * } } ( I _ { d e g } )$ to predict a restored latent $z _ { r e s } = R _ { \theta } ( z _ { d e g } )$ . This network is trained solely with a standard restoration loss, keeping VAE’s parameters $( \phi ^ { * } , \psi ^ { * } )$ frozen:

$$
L _ { R e s } = \left\| D _ { \psi ^ { * } } ( z _ { r e s } ) - I _ { c l e a n } \right\| _ { 1 }
$$

Gradients update only the parameters $\theta$ via $\theta  \theta - \eta \nabla _ { \theta } L _ { R e s }$

Subsequently, to finely restore high-frequency information without compromising the acquired generalization, high-frequency-guided Low-Rank Adaptation (HF-LoRA) fine-tuning is applied to the pre-trained VAE. Low-rank updates $\Delta \phi _ { L o R A }$ and $\Delta { \psi } _ { L o R A }$ are introduced to the base parameters $\phi ^ { * }$ and $\psi ^ { * }$ , such that $\phi = \phi ^ { * } + \Delta \phi _ { L o R A }$ and $\psi = \psi ^ { * } + \Delta \psi _ { L o R A }$ . The LoRA parameters $\theta _ { L o R A } = \left\{ \Delta \phi _ { L o R A } , \Delta \psi _ { L o R A } \right\}$ are optimized solely by a specific high-frequency alignment loss $L _ { H F }$ , decoupled from the main restoration loss $L _ { R e s }$ , to preserve the latent space structure learned in Stage One. We design Fidelity-oriented HF-LoRA (FHF-LoRA) for the encoder, guided by a high-frequency alignment loss to enhance fidelity, and perception-oriented HF-LoRA (PHF-LoRA) for the decoder, guided by a high-frequency perception loss to improve perceptual quality, with both modules trained using an alternating optimization strategy.

When optimizing the FHF-LoRA $( \Delta \phi _ { L o R A } )$ , the decoder uses its frozen base parameters $\psi ^ { * }$ , with the objective being a high-frequency fidelity loss $\boldsymbol { L } _ { H F _ { F i d } }$ that extracts high-frequency structures from the degraded input consistent with the ground truth:

$$
L _ { H F _ { F i d } } = \| \mathrm { H F } \left( D _ { \psi ^ { * } } ( E _ { \phi ^ { * } + \Delta \phi _ { L o R A } } ( I _ { d e g } ) ) \right) - \mathrm { H F } ( I _ { c l e a n } ) \| _ { 1 }
$$

When optimizing the PHF-LoRA $( \Delta \psi _ { L o R A } )$ , the encoder uses its frozen base parameters $\phi ^ { * }$ , with the objective being a high-frequency perceptual loss $L _ { H F _ { P e r c } }$ to generate visually natural and sharp high-frequency textures, enhancing perceptual quality. This loss is implemented as a GAN-based loss $L _ { H F _ { G A N } }$ , minimizing the adversarial loss for the generator (decoder LoRA) to deceive a highfrequency discriminator $D _ { H F }$ . The discriminator $D _ { H F }$ is optimized by adversarial loss:

$$
{ \cal L } _ { H F _ { G A N } } = - \mathbb { E } _ { I _ { d e g } } \left[ \log D _ { H F } \left( \mathrm { H F } \left( D _ { \psi ^ { * } + \Delta \psi _ { L o R A } } ( R _ { \theta } ( E _ { \phi ^ { * } } ( I _ { d e g } ) ) ) \right) \right) \right]
$$

# 4.3 Inference-Time Control

The differentiated LoRA modules, trained with distinct losses and alternating optimization— $\Delta \phi _ { L o R A }$ for fidelity extraction and $\Delta { \psi } _ { L o R A }$ for perceptual generation—provide flexibility during inference. Users can introduce a control parameter $\alpha \in [ 0 , 1 ]$ to dynamically adjust the contributions of the encoder and decoder LoRA modules to the final result, for instance, via $\phi = \phi ^ { * } + \alpha \Delta \phi _ { L o R A }$ and $\psi = \psi ^ { * } + ( 1 - \alpha ) \Delta \psi _ { L o R A }$ . This mechanism enables a tailored trade-off between maximizing fidelity and optimizing perceptual quality, depending on application requirements.

Table 1: Comparison to state-of-the-art on four degradations. PSNR (dB, ↑), SSIM $( \uparrow )$ , and LPIPS (↓), and FS represents full-size 4K image inference. FLOPs are computed for an input size of $2 5 6 \times 2 5 6$ . Best and second best performances are highlighted.   
Table 2: Comparison to state-of-the-art on six degradations. PSNR (dB, ↑), SSIM $( \uparrow )$ , LPIPS (↓) and FS represents full-size 4K image inference. FLOPs are computed for an input size of $2 5 6 \times 2 5 6$ Best and second best performances are highlighted.   
![](images/86233ac18ee6d5c035f71edbfe5ed9ba53bf4a395832874f1d141283c09e3c8d.jpg)
