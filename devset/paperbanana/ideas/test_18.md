# 3 Method

## Figure caption (what the figure must convey)

Figure 3: Overview of the pipeline. ShiftPE and SSA are integrated into specific layers of Flux, replacing the MM-Attention.

## Method section

# 3 Method

# 3.1 Preliminary

Diffusion Transformer (DiT). DiT [32] models enhance generative performance through Transformer-based architectures, which process latent representations such as image tokens $\mathbf { X \in }$ $\mathbb { R } ^ { N \times d }$ and text tokens $\mathbf { C } \in \mathbb { R } ^ { M \times d }$ , where d is the embedding dimension and $N / M$ denote sequence lengths. In addition, these models typically encode positional information into tokens through Rotary Position Embedding (RoPE) [42], thereby embedding positional awareness into each token to achieve enhanced generation quality.

Figure 3: Overview of the pipeline. ShiftPE and SSA are integrated into specific layers of Flux, replacing the MM-Attention.

Multi-Modal Attention(MM-Attention). Some DiT models (e.g. Flux [1]) employ multi-modal attention to replace the self-attention and cross-attention mechanisms commonly used in traditional diffusion models. Specifically, image tokens $\mathbf { X }$ and text tokens $\mathbf { C }$ are projected through a set of projection matrices to obtain the corresponding representations of query $\mathbf { Q } _ { \{ i m g , t x t \} }$ , key $\mathbf { K } _ { \{ i m g , t x t \} }$ and value $\mathbf { V } _ { \{ i m g , t x t \} }$ . This process is formulated as follows:

$$
\begin{array} { r l } & { \{ \mathbf { Q } , \mathbf { K } , \mathbf { V } \} _ { i m g } = \mathbf { W } _ { i m g } ^ { \{ Q , K , V \} } \mathbf { X } , \mathbf { \Phi } \{ \mathbf { Q } , \mathbf { K } , \mathbf { V } \} _ { i m g } \in \mathbb { R } ^ { N \times d _ { k } } } \\ & { \{ \mathbf { Q } , \mathbf { K } , \mathbf { V } \} _ { t x t } = \mathbf { W } _ { t x t } ^ { \{ Q , K , V \} } \mathbf { C } , \mathbf { \Phi } \{ \mathbf { Q } , \mathbf { K } , \mathbf { V } \} _ { t x t } \in \mathbb { R } ^ { M \times d _ { k } } } \end{array}
$$

where $\mathbf { W } _ { \{ i m g , t x t \} } ^ { \{ Q , K , V \} }$ denote the projection matrices for the image and text tokens, $d _ { k }$ is the embedding dimension in attention. The $\mathbf { Q } _ { \{ i m g , t x t \} }$ , ${ \bf K } _ { \{ i m g , t x t \} }$ and $\mathbf { V } _ { \{ i m g , t x t \} }$ are concatenated along the sequence length dimension to obtain the complete $\mathbf { Q } \ \in \ \mathbb { R } ^ { ( M + N ) \times d _ { k } }$ , $\mathbf { K } \in \mathbb { R } ^ { ( M + N ) \times d _ { k } }$ , and $\mathbf { V } \in \mathbb { R } ^ { ( M + N ) \times d _ { k } }$ :

$$
\mathbf { Q } = \mathrm { C o n c a t } ( \mathbf { Q } _ { t x t } , \mathbf { Q } _ { i m g } ) , \mathbf { K } = \mathrm { C o n c a t } ( \mathbf { K } _ { t x t } , \mathbf { K } _ { i m g } ) , \mathbf { V } = \mathrm { C o n c a t } ( \mathbf { V } _ { t x t } , \mathbf { V } _ { i m g } ) .
$$

After that, the final output is computed using the following formula:

$$
{ \mathrm { A t t e n t i o n } } ( \mathbf { Q } , \mathbf { K } , \mathbf { V } ) = { \mathrm { S o f t m a x } } \left( { \frac { \mathbf { Q } \mathbf { K } ^ { \mathrm { T } } } { \sqrt { d _ { k } } } } \right) \mathbf { V } .
$$

# 3.2 Task Formulation

In this paper, our objective is to generate a set of images $\mathcal { T } = \{ I _ { 1 } , I _ { 2 } , . . . , I _ { N } \}$ that align with an input text prompts set $\mathcal { T } = \{ T _ { 1 } , \bar { T _ { 2 } } , . . . , T _ { N } \}$ , while maintaining consistent style across all generated images. Notably, each prompt in the input text prompts set $\tau$ incorporates a shared style descriptor. To facilitate the achievement of this objective, we designate one image in the image set $\mathcal { T }$ as the reference image $I ^ { r e f }$ , while the remaining images are defined as target images $I ^ { t a r }$ . The style of all target images $I ^ { t a r }$ are enforced to approximate the style of the reference image $I ^ { r e f }$ . Furthermore, the query, key, and value representations of the reference image $I ^ { r e f }$ throughout the generation process are denoted as ${ \bf Q } ^ { r e f } , { \bf K } ^ { r e f }$ , and ${ \bf V } ^ { r e f }$ , respectively. The query, key, and value representations of the target images $I ^ { t a r }$ are denoted as $\mathbf { Q } ^ { t a r } , \mathbf { K } ^ { t a r }$ , and $\mathbf { V } ^ { t a r }$ .

# 3.3 Vanilla Attention Sharing

Existing style-aligned image generation technique[16] based on U-Net [37] architecture and selfattention can be directly applied to DiT diffusion models. For clarity, we refer to this approach as

Figure 4: Visualization of attention map. We visualize the attention map corresponding to the query feature indicated by the red box on the generated image $I ^ { t a r }$ . When using RoPE, $I ^ { t a r }$ over-attends to spatially aligned regions in $I ^ { r e f }$ , leading to high similarity between generated and reference images. ShiftPE introduces shifted positional indices for $I ^ { r e f }$ , enabling more appropriate attention to semantically corresponding regions (e.g., attention weights spread around the snowy area periphery).

Vanilla Attention Sharing. Specifically, for the query, the vanilla attention sharing aligns $\mathbf { Q } ^ { t a r }$ with $\mathbf { Q } ^ { r e f }$ through Adaptive Instance Normalization (AdaIN)[20] to form the final query $\mathbf { Q } ^ { F }$ . For the key, $\mathbf { K } ^ { t a r }$ is aligned with ${ \bf K } ^ { r e f }$ through AdaIN to produce the transformed key $\hat { \textbf { K } } ^ { t a r }$ . After which, $\hat { \textbf { K } } ^ { t a r }$ is concatenated with ${ \bf K } ^ { r e f }$ along the sequence length dimension to form the final key ${ \bf K } ^ { F }$ . For the value, vanilla attention sharing directly concatenates $\mathbf { V } ^ { t a r }$ and ${ \bf V } ^ { r e f }$ along the sequence length dimension to construct the ultimate value $\mathbf { \dot { V } } ^ { F }$ . This process is formulated as follows:

$$
\begin{array} { r l } & { \mathbf { A d a I N } ( x , y ) = \sigma ( y ) \left( \displaystyle \frac { x - \mu ( x ) } { \sigma ( x ) } \right) + \mu ( y ) , } \\ & { \mathbf { Q } ^ { F } = \mathbf { A d a I N } ( \mathbf { Q } ^ { t a r } , \mathbf { Q } ^ { r e f } ) \in \mathbb { R } ^ { ( M + N ) \times d _ { k } } , } \\ & { \mathbf { K } ^ { F } = \mathbf { C o n c a t } ( \hat { \mathbf { K } } ^ { t a r } , \mathbf { K } ^ { r e f } ) \in \mathbb { R } ^ { 2 ( M + N ) \times d _ { k } } , \mathbf { \Phi } \mathbf { w h e r e } \hat { \mathbf { K } } ^ { t a r } = \mathbf { A d a I N } ( \mathbf { K } ^ { t a r } , \mathbf { K } ^ { r e f } ) , } \\ & { \mathbf { V } ^ { F } = \mathbf { C o n c a t } ( \mathbf { V } ^ { t a r } , \mathbf { V } ^ { r e f } ) \in \mathbb { R } ^ { 2 ( M + N ) \times d _ { k } } , } \end{array}
$$

with $\mu ( \cdot )$ and $\sigma ( \cdot )$ representing the mean and standard deviation. In the target image $I ^ { t a r }$ generation process, the query, key, and value in MM-Attention are replaced by ${ \bf Q } ^ { F } , \breve { { \bf K } } ^ { F }$ , and $\mathbf { \dot { V } } ^ { F }$ , respectively, with the results computed according to Equation 3.

# 3.4 The limitation of Vanilla Attention Sharing in DiT

Applying Vanilla Attention Sharing to DiT, while seemingly a straightforward strategy, results in a notable collapse in performance. As illustrated in Figure 2 (b), this direct approach severely degrades text controllability and causes prominent content leakage from the reference image, leading to a catastrophic failure mode where all generated images become mere copies of the reference. This raises a critical question: Why does Vanilla Attention Sharing fail so markedly within the DiT?

To answer this, we conduct a systematic investigation into the interplay between attention sharing mechanism and the DiT. Our investigation reveals that the root cause is not a flaw in the attention sharing mechanism per se, but a subtle yet critical issue we term Positional Collision. While RoPE provides unique spatial coordinates $( i , j )$ for each token within a single image’s $h \times w$ latent grid, the vanilla sharing scheme inadvertently assigns identical positional embeddings to tokens at the same coordinates $( i , j )$ in both the reference and target images. This collision induces a erroneous bias, forcing tokens to disproportionately attend to their spatial counterparts across images, irrespective of content or textual guidance, as illustrated in Figure 4 (RoPE). To resolve this, we introduce a simple yet effective solution derived from this insight: Shifted Position Embedding (ShiftPE). The core idea is to ensure the reference and target images occupy distinct, non-overlapping coordinate spaces. We achieve this by virtually placing the reference image “next to" the target images, remapping its positional indices from $( i , j )$ to $( i , j + w )$ , a visual depiction is provided in Figure 3 (ShiftPE). As shown in Figure 4 (ShiftPE), ShiftPE resolves the positional collision, decoupling the spatial representations and thereby eliminating the content leakage. This frees the attention mechanism to focus on regions of high semantic and stylistic relevance, rather than being constrained by rigid spatial correspondence.

# 3.5 Advanced Attention Sharing

While ShiftPE effectively resolves the problem of positional collision in Vanilla Attention Sharing, unlocking state-of-the-art performance demands a solution that works well with the specifics of the DiT architecture. The DiT components are not inherently designed for the attention sharing. Therefore, we introduce a series of advanced modifications that enable smooth, effective cooperation with DiT’s structure, significantly enhancing style consistency and generation quality.

A {phone , knight on a horse, train passing a village, tomato in a bowl} in cartoon drawing style.

Figure 5: Visualization of results generated by applying our method in different layers of Flux.   
Figure 6: Generalization from Arbitrary Style Reference. Our method successfully generate diverse images conditioned on external, user-provided style references.

Selective Shared Attention. Vanilla Attention Sharing shares the entire key and value, but it is noteworthy that in MM-Attention, the key and value are derived from both image and text tokens. This implies that full attention sharing of key and value not only propagates information from reference image but also inadvertently shares information from its corresponding prompt, which is apparently unreasonable. To address this, we propose an intuitive yet effective solution: selectively sharing key and value derived from image tokens, shown in Figure 3 This strategy not only effectively enhances the alignment between target images and their corresponding prompts but also reduces computational overhead. Finally, the $\mathbf { Q } ^ { \breve { F } }$ , ${ \bf K } ^ { F }$ and ${ \bf V } ^ { F }$ can be expressed as follow:

$$
\begin{array} { r l } & { \mathbf { Q } ^ { F } = \mathrm { C o n c a t } ( \mathbf { Q } _ { t x t } ^ { t a r } , ~ \hat { \mathbf { Q } } _ { i m g } ^ { t a r } ) \in \mathbb { R } ^ { ( M + N ) \times d _ { k } } , ~ \mathrm { w h e r e } ~ \hat { \mathbf { Q } } _ { i m g } ^ { t a r } = \mathrm { A d a I N } ( \mathbf { Q } _ { i m g } ^ { t a r } , \mathbf { Q } _ { i m g } ^ { r e f } ) , } \\ & { ~ \mathbf { K } ^ { F } = \mathrm { C o n c a t } ( \mathbf { K } _ { t x t } ^ { t a r } , ~ \hat { \mathbf { K } } _ { i m g } ^ { t a r } , \mathbf { K } _ { i m g } ^ { r e f } ) \in \mathbb { R } ^ { ( M + 2 N ) \times d _ { k } } , ~ \mathrm { w h e r e } ~ \hat { \mathbf { K } } _ { i m g } ^ { t a r } = \mathrm { A d a I N } ( \mathbf { K } _ { i m g } ^ { t a r } , \mathbf { K } _ { i m g } ^ { r e f } ) , } \\ & { ~ \mathbf { V } ^ { F } = \mathrm { C o n c a t } ( \mathbf { V } _ { t x t } ^ { t a r } , ~ \mathbf { V } _ { i m g } ^ { t a r } , ~ \mathbf { V } _ { i m g } ^ { r e f } ) \in \mathbb { R } ^ { ( M + 2 N ) \times d _ { k } } . } \end{array}
$$

Controllable Style Consistency Via Key Scaling. In practical applications, controlling the strength of style consistency between generated imagstyle consistency, we introduce a scaling factor $\lambda$ is often required. To . Specifically, we scale $\mathbf { K } _ { i m g } ^ { r e f }$ e flexible control ovby the scaling factor $\lambda$ and concatenate it with $\mathbf { K } _ { t x t } ^ { t a r }$ and $\hat { \mathbf { K } } _ { i m g } ^ { t a r }$ to form the modified ${ \bf K } ^ { F }$ :

$$
{ \bf K } ^ { F } = \mathrm { C o n c a t } ( { \bf K } _ { t x t } ^ { t a r } , \hat { { \bf K } } _ { i m g } ^ { t a r } , \boldsymbol { \lambda } \cdot { \bf K } _ { i m g } ^ { r e f } ) .
$$

This design allows us to adjust the attention weights by varying $\lambda$ . As $\lambda$ increases, the consistency of style between the generated images becomes stronger.

Layer-Selective Application. The experimental results show that applying our method across all MM-Attention modules can lead to unnatural generations and textual inconsistencies in the output.

Table 1: Quantitative comparison with other methods. We evaluate the generated image sets in terms of text alignment $( S _ { t e x t } )$ , style consistency $\langle S _ { s t y }$ and $S _ { d i n o , \ l }$ ). The symbols $\uparrow$ indicate higher values are better. Best result is marked in bold, and the second-best results are marked in underline.   
Inspired by prior studies [43, 7, 45, 9, 34], different layers in diffusion models capture and process distinct information. Following a similar strategy, we achieve improved performance by applying our method only within a specific subset of layers $\phi$ . Specifically, setting $\phi$ to [19, 57) (the Single Blocks of Flux) yields optimal results. As shown in Figure 5, this approach not only enhances the naturalness of generated images but also maintains consistency with prompts and preserves stylistic coherence across image collections. Further experimental details can be found in Section 4.3.

# 3.6 Seamlessly Adapt to Any Style Reference

A core principle of our method is the injection of style information via attention sharing, which is predicated on access to the Q, K, and $\mathbf { V }$ features from the style reference image. While these features are directly available if the reference is synthesized by the diffusion model itself, this assumption severely limits the method’s applicability in real-world cases where users provide their own images. To bridge this critical gap, we propose a novel and simple feature extraction pipeline for arbitrary external images. This pipeline achieves this by directly leveraging the forward diffusion process. For any given timestep t, we first add a noise to the reference image’s latent representation. This procedure yields a noisy latent, which emulates the intermediate state during the standard generation process. By feeding this noisy latent into the diffusion model, we can query its intermediate layers to obtain the Q, K, and $\mathbf { V }$ features. We showcase qualitative results in Figure 6 and provide pseudocode in the Appendix A.

# B Additional Compare With Image Editing Methods

Some zero-shot image editing methods can also be applied to style-aligned image generation tasks. We selected two Flux-based editing methods for comparison: RF-Solver [46] and RF-Edit [38]. Figure 12 presents qualitative comparison results between our method and editing methods. Image editing methods often exhibit insufficient editing strength when handling significant image edits such as modifying the main content of the image, leading to persistent retention of original content in the edited results. Table 4 presents the quantitative comparison results between our method and these two methods. As can be observed, our method achieves significantly higher scores on $S _ { t e x t }$ , $S _ { s t y }$ , and $S _ { d i n o }$ compared to these two baseline methods. It is worth noting that zero-shot editing methods, limited by the instability of editing processes, often require meticulous parameter adjustments to achieve satisfactory results, which limits their practical applicability. In contrast, our method exhibits strong robustness and can typically achieve favorable outcomes in most scenarios without necessitating fine-tuning.

Figure 12: Qualitative comparison between our method and other zero-shot image editing methods.

Table 4: Quantitative comparison with zero-shot image editing methods. Best result is marked in bold.   
{a geometric cat, a fragmented portrait, still life with fruit, a cubist guitar} in cubism style   
Figure 13: Generation results of applying AlignedGen to other MM-DiT models. The left side presents images generated by the original model, while the right side displays images generated after applying our method.
