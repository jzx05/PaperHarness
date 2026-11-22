# 3 Method

## Figure caption (what the figure must convey)

Figure 5: Model Structure. (a) We propose two training-free architectures for in-context editing using large-scale DiTs, adapted from (a) T2I-DiT and (b) inpainting-DiT. Both adopt a diptych framework: left panel $=$ source image, right panel $=$ editing output, consistent with Fig. 2. (b) While both show limited performance, we adopt the inpainting paradigm for further fine-tuning due to its simplicity (no image inversion required). Our method integrates parameter-efficient adaptation with dynamic expert routing for specialized feature processing.

## Method section

# 3 Method

In this section, we first explore in-context editing capabilities within original DiT generative models and propose our in-context edit framework for instruction-based image editing (§3.1). After thorough analysis, we perform minimal fine-tuning to significantly improve editing quality and robustness of our editing paradigm (§3.2). Finally, we present early filter inference-time scaling (§3.3) to optimize initialization noise for better generation quality.

# 3.1 Exploration of DiT’s In-context Edit Ability

In-Context Edit Framework. Inspired by recent advances in large-scale Diffusion Transformer (DiT) models [27, 26, 43, 24], which demonstrate robust contextual capabilities, we investigate image editing via in-context generation. As illustrated in fig. 2(a), our approach mimics an AI painter that generates edited images (right panel) by interpreting a reference image (left panel) and an edit instruction. By leveraging DiT’s strong generation fidelity and inherent contextual awareness, we aim to enable direct image editing without requiring module modifications or extensive finetuning.

We propose two training-free frameworks based on text-to-image DiT (ICEdit-T2I) and inpainting DiT (ICEdit-Inpaint), respectively, as shown in fig. 5(a). For the ICEdit-T2I framework, we introduce an implicit reference image injection method. We perform image inversion [44, 13, 14, 19, 18] on the reference image, preserving attention values across layers and steps. These values are injected into tokens representing the left side of a diptych for image reconstruction, while the right side is generated based on the edit instruction within a predefined prompt during in-context generation.

Conversely, the ICEdit-Inpaint framework offers a more straightforward approach. By accepting a reference image, we construct a side-by-side image, where the left-hand side is reconstructed as a reference image, and the right-hand side is the "edited" result. The whole process is guided by a fixed mask, which consistently covers half of the diptych, and an edit prompt to produce the edited output.

Figure 5: Model Structure. (a) We propose two training-free architectures for in-context editing using large-scale DiTs, adapted from (a) T2I-DiT and (b) inpainting-DiT. Both adopt a diptych framework: left panel $=$ source image, right panel $=$ editing output, consistent with Fig. 2. (b) While both show limited performance, we adopt the inpainting paradigm for further fine-tuning due to its simplicity (no image inversion required). Our method integrates parameter-efficient adaptation with dynamic expert routing for specialized feature processing.

Unlike prior DiT-based approaches [27, 26, 24], our method eliminates the need for intricate position and condition encoding designs or retraining, as illustrated in fig. 2. Instead, it purely leverages the diptych image structure and the inherent processing capabilities of DiT.

In-Context Edit Prompt. Diffusion models typically struggle to interpret editing instructions due to a mismatch between the embedding spaces of descriptive prompts and editing instructions. Previous approaches [1, 2, 3, 4, 42], rely on extensive training with large-scale editing datasets to enable generative diffusion models to understand editing instructions. In contrast, we propose leveraging the inherent contextual understanding of powerful Diffusion Transformers (DiTs) to perform instruction-based image editing without heavy training.

We experimented with three prompt types to enable a DiT model (e.g., FLUX) to edit a given image, as shown in fig. 3. First, directly inputting the editing instruction into the model often fails to produce accurate results, frequently altering the entire image layout. Second, we designed an in-context edit prompt (IC prompt) that embeds the instruction within a descriptive structure: “A diptych with two side-by-side images of the same scene. On the right, the scene is identical to the left but {instruction}.” This IC prompt significantly improves the model’s ability to interpret instructions, yielding approximately a $70 \%$ increase in editing success rate, as reported in table 3. Finally, we tested a training-free approach using global descriptive captions for both source and target images, similar to prior methods [44, 14, 16, 13]. While achieving better quality and instruction adherence, this method relies on impractical, detailed image descriptions, undermining seamless instruction-based editing. Thus, we adopt the IC prompt in our framework and further refine it through fine-tuning.

Discussion of the Training-Free Framework: Figure 4 presents the editing outcomes of the T2I and inpainting frameworks on the Emu Testset, guided by the IC prompt. While both frameworks demonstrate some editing capability, their zero-shot performance is unsatisfactory, particularly in preserving unedited regions, which limits their practical utility (quantitative eval in table 3). We attribute this to the lack of learned image-to-image editing priors. This limitation could be mitigated through lightweight adjustments, such as finetuning or test-time scaling. Given that the ICEdit-T2I framework requires time-consuming image inversion, we favor the ICEdit-Inpaint framework for its straightforward operation, which facilitates further finetuning.

Figure 6: Illustration of Inference-Time Scaling Strategy (§3.3). The upper rows demonstrate that edit success can be assessed within a few initial steps. These early results are used to filter the optimal initial noise with VLM judges.

# 3.2 Efficient Fine-tuning for Enhanced Editing

We define our inpainting-based editing method as a function $\mathcal { E }$ mapping a source image $I _ { s }$ and edit instruction $T _ { e }$ to the edited output $I _ { t }$ :

$$
I _ { t } = \mathcal { E } ( I _ { s } , T _ { e } ) = \mathcal { D } ( I _ { I C } , M , T _ { I C } ) ,
$$

where $\mathcal { D }$ is the inpainting DiT, $I _ { I C }$ is the in-context image with $I _ { s }$ on the left, $M$ is a fixed binary mask to reconstruct $I _ { s }$ , and $T _ { I C }$ is the in-context edit prompt derived from $T _ { e }$ .

To boost performance, we curate a compact dataset (50K samples) from public sources (§4) and apply LoRA fine-tuning [45, 27] to multi-modal DiT blocks, achieving a $150 \%$ improvement in editing success (table 3) despite the small dataset. However, tasks like style transfer and object removal remain challenging, as a single LoRA structure struggles to handle diverse editing tasks requiring distinct latent feature manipulations.

Mixture of LoRAs. To overcome these limitations, we propose a Mixture-of-Experts (MoE) inspired LoRA structure within the DiT block (fig. 5(b)), inspired by MoE architectures [46, 47, 31]. We integrate $N$ parallel LoRA experts into the multi-modal attention block’s output projection layer, using standard LoRA elsewhere. A routing classifier selects experts based on visual tokens and text embeddings. Each expert, a LoRA module with rank $r$ and scaling factor $\alpha$ , contributes to the output:

$$
{ \mathrm { O u t p u t } } = { \mathrm { B a s e L a y e r } } ( x ) + { \frac { \alpha } { r } } \sum _ { i = 1 } ^ { N } G ( x ) _ { i } \cdot B _ { i } \cdot A _ { i } \cdot x ,
$$

where $B _ { i } \in \mathbb { R } ^ { d \times r }$ , $A _ { i } \in \mathbb { R } ^ { r \times k }$ , $\boldsymbol { x } \in \mathbb { R } ^ { k }$ , and $G ( x ) _ { i }$ is the routing probability. We use a sparse MoE setup, selecting the top- $k$ experts: $G ( x ) _ { i } = \mathrm { s o f t m a x } ( \mathrm { T o p K } ( g ( x ) , \bar { k } ) ) _ { i } .$ , where $\mathrm { T o p K } ( \cdot , k )$ retains the top- $k$ entries, setting others to $- \infty$ , ensuring efficiency and versatility for diverse editing tasks.

# 3.3 Early Filter Inference Time Scaling

During inference, we find that initial noise significantly shapes editing outcomes, with some inputs producing results better aligned with human preferences (see fig. 9), a pattern supported by recent studies [30, 29]. This variability drives us to investigate inference-time scaling to improve editing consistency and quality. In instruction-based editing, we observe that success in instruction alignment often become evident in few inference steps (see fig. 6), a characteristic compatible with rectified flow DiT models [48, 49]. These models traverse latent space efficiently, delivering high-quality outputs with few denoising steps—sometimes as few as one [50]. Thus, unlike generation tasks that demand more steps for detail and quality, we can evaluate edit success with only a few steps.

Based on this insight, we propose an Early Filter Inference Time Scaling strategy. We start by sampling $M$ initial noise candidates and generating a preliminary $m$ -step edit for each, where $m \ll n$ (the full denoising steps). A visual large language model (VLM) [51, 52, 53] then assesses these $M$ early outputs for instruction compliance, using a bubble sort-inspired pairwise comparison to iteratively pinpoint the top candidate, akin to selecting the maximum value (see fig. 6). This optimal seed is subsequently refined with $n$ -step denoising to produce the final image. Our approach quickly identifies good noise early, while VLM selection ensures the output aligns with human preferences. Further details are provided in the supplementary materials (Sup. Mat.).

Figure 7: Comparison with baseline models on the Emu Edit test set (§4.1). Our method demonstrates superior performance in both edit-instruction accuracy and preservation of non-edited regions compared to the baseline models. ü Zoom in for detailed view.   
edited images, we follow [4, 2] to compute CLIP [54, 55], DINO [56, 57], and L1 metrics, measuring
