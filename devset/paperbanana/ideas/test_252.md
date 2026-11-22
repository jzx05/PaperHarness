# 3 Method: High Quality Image Synthesis via Private Textual Intermediaries

## Figure caption (what the figure must convey)

Figure 1: Overview of the Synthesis via Private Textual Intermediaries (SPTI) framework for differentially private (DP) synthetic data generation. Top left: $D P$ fine-tuning framework. A pretrained model is fine-tuned on private data under DP constraints, and the resulting model is used to generate DP synthetic data. Top right: Private Evolution $( P E )$ on images. This method begins by randomly generating candidate samples, which are then compared to private data. Samples are selected based on a voting mechanism and further perturbed to produce a new generation of samples. Bottom: Synthesis via Private Textual Intermediaries (SPTI) framework. Private image data is served as reference. A modified Augmented Private Evolution (Aug-PE) method [53] is then applied to generate DP synthetic text data, which is subsequently transformed into DP synthetic images using a diffusion model API.

## Method section

# 3 Method: High Quality Image Synthesis via Private Textual Intermediaries

Before describing our method, we first outline the high-level motivation. The goal of differentially private (DP) synthetic data generation is to mimic the distribution of private data, no matter how rare or complex the private data are, e.g., high-resolution or UI-like images, while preserving privacy. However, directly synthesizing such images by using Private Evolution [27] poses two key challenges. First, rare cases are difficult to generate if they are far from typical data distribution that the model has learned on. Second, high-resolution images require the model to correctly render all fine-grained details across a large output space, which is particularly challenging for generation models.

To address these issues, we shift the problem from the image domain to the text domain by introducing textual intermediaries. Text representations are semantically rich yet lower-dimensional, making them significantly more amenable to efficient DP synthesis. Recent advances have shown that privately trained language models [59] or DP synthetic text [53] can achieve strong utility while satisfying DP. Moreover, text serves as a universal interface for multimodal generation: a single caption can condition powerful off-the-shelf models to generate images, videos, audio, and more. This makes our approach have the potential to be broadly applicable across modalities, though we focus on image synthesis in this work.

We propose Synthesis via Private Textual Intermediaries (SPTI), a novel framework that leverages this insight. SPTI first converts private images into captions, applies our newly-designed Private Evolution (PE) algorithm to these descriptions under a DP guarantee, and then synthesizes images using a text-to-image generator. This design ensures strong privacy while maintaining high utility. An overview is shown in Figure 1.

# 3.1 The Design of Synthesis via Private Textual Intermediaries

Our SPTI consists of three stages: (1) using image-to-text model to caption private images to obtain text descriptions, (2) applying Private Evolution to the text data under DP constraints, and (3) using text-to-image model to generate synthetic images using the evolved text. The process is outlined in Algorithm 1.

Images to Texts. Given a private image dataset $\mathcal { D }$ , we begin by captioning each image into a textual description using an off-the-shelf image captioning model. This results in a corpus of private text data $\tau$ , which serves as a proxy for the original image data during subsequent privacy-preserving operations.

Private Evolution in Text Space. Augmented Private Evolution (Aug-PE) [53] is an iterative, population-based method for generating synthetic text data under DP constraints. We modify it by replacing its voting mechanism with a new voting strategy. At each iteration, a pool of candidate texts is generated, evaluated, and selected. For selection, we assign each candidate a probability using Image Voting process, which is described with detail in Section 3.2. We then select the candidates by this probability to produce the next generation. This process preserves privacy while exploring the text space efficiently. We provide a detailed version of this modified algorithm 2 in Appendix A.

Evolved Texts to Images. Once we obtain the evolved synthetic text set $\tau ^ { \prime }$ , we use a high-quality text-to-image diffusion model (e.g., state-of-the-art open-source models [44] or commercial APIs) to convert each text back into an image. Since the evolution occurred entirely in the text domain, the resulting images are inherently DP-compliant due to post processing properties of DP.

RANDOM_API and VARIATION_API. Our method follows Aug-PE [53] method, also applying RANDOM_API and VARIATION_API in our algorithm Aug_PE_Image_Voting. For RANDOM_API, we prompt the LLMs to generate random image captions from scratch, denoted as RANDOM_API $( N )$ . This means RANDOM_API will generate $N$ samples. For VARIATION_API, we also prompt the LLMs to generate variations of the given image captions, denoted as VARIATION_API $( \mathcal { C } )$ . This means VARIATION_API will generate variants of equal quantity from text data $\mathcal { C }$ .

Algorithm 1 SPTI: Privately Synthesize High-Resolution Images via Synthesis via Private Textual Intermediaries

Require: Private image dataset $\mathcal { D }$ , Aug_PE_Image_Voting   
Ensure: Synthetic images $\mathcal { D } ^ { \prime }$   
1: Convert $\mathcal { D }$ to text descriptions $\tau$ using a captioning model   
2: Apply Private Evolution: T ′ = Aug_PE_Image_Voting $( \tau )$   
3: Generate images $\mathcal { D } ^ { \prime }$ from $\mathcal { T } ^ { \prime }$ using a text-to-image diffusion model   
4: return $\mathcal { D } ^ { \prime }$

# 3.2 Private Evolution in Textual Space with Voting by Image Representations

Running Aug-PE on image captions can generate synthetic captions that are similar to those of the original private images in the text domain. However, the final text-to-image models work in a random and complex way. As a result, even accurate captions in the text domain may not necessarily produce images that closely match the original private ones in the image domain.

Based on this insight, we propose Image Voting (Algorithm 2), a cross-modal selection mechanism integrated into the PE process. Rather than selecting candidate texts solely based on textual similarity, we first generate images from the candidate texts using the text-to-image model. These synthesized images are then embedded using an image encoder (e.g., Inception-v3 [46, 39]), along with the private images.

For each private image embedding, we identify its nearest neighbor among the generated image embeddings (e.g., via Euclidean distance). The corresponding synthetic text associated with the nearest image is assigned one vote. After accumulating votes across all private images and adding noise, we normalize the vote counts into a probability distribution over candidate texts, which is then used to sample the next generation. This reverse-nearest-neighbor approach prioritizes synthetic texts that produce images broadly aligned with the private dataset. Additionally, the Image Voting process notably requires no textual reference, as it directly leverages the private images themselves as guidance during generation.

# 3.3 Privacy Analysis

We analyze the privacy guarantees of our proposed SPTI framework, which synthesizes image data under differential privacy (DP) by operating in the text space. Our goal is to ensure that the final synthetic images $\mathcal { D } ^ { \prime }$ are generated through a process that satisfies $( \varepsilon , \delta )$ -DP with respect to the private dataset $\mathcal { D }$ .

Privacy-Critical Step. The only step in the SPTI pipeline that accesses the private data is the Private Evolution module, specifically through the similarity-based voting mechanism in algorithm Aug_PE_Image_Voting (Algorithm 2). This module operates on embeddings of the private image dataset $\mathcal { D }$ and is used to guide the sampling of synthetic text candidates. Thus, our privacy analysis focuses on this step.

Voting Mechanism. For each private image embedding, we identify its nearest neighbor among the generated image embeddings , and increment a vote count histogram $H$ indexed by the candidate text that produced the nearest image. This step corresponds to a histogram query over the private data.

To ensure differential privacy, we add Gaussian noise ${ \mathcal { N } } ( 0 , \sigma ^ { 2 } \mathbf { I } )$ to the vote histogram $H$ , which is equivalent to applying the Gaussian mechanism to a function with bounded sensitivity.

Sensitivity Analysis. The histogram query has $L _ { 2 }$ sensitivity at most 1, since each private image contributes a vote to only one candidate (i.e., changing a single image can affect the histogram by at most 1 in one coordinate). This satisfies the precondition for the Gaussian mechanism.

According to the Gaussian mechanism [4], adding noise of variance $\sigma ^ { 2 }$ per coordinate to a function with $L _ { 2 }$ sensitivity 1 ensures $( \varepsilon , \delta )$ -DP, provided:

$$
\Phi \left( \frac { 1 } { 2 \sigma } - \varepsilon \sigma \right) - e ^ { \varepsilon } \Phi \left( - \frac { 1 } { 2 \sigma } - \varepsilon \sigma \right) \leq \delta .
$$

Privacy Composition. According to the adaptive composition theorem of Gaussian mechanisms [9], applying the above Gaussian mechanism across $G$ iterations satisfy $( \varepsilon , \delta )$ -DP, provided:

$$
\Phi \left( \frac { \sqrt { G } } { 2 \sigma } - \frac { \varepsilon \sigma } { \sqrt { G } } \right) - e ^ { \varepsilon } \Phi \left( - \frac { \sqrt { G } } { 2 \sigma } - \frac { \varepsilon \sigma } { \sqrt { G } } \right) \leq \delta .
$$

Post-processing Immunity. All downstream steps in SPTI—including text mutation and image generation via a fixed diffusion model—depend solely on the privatized output of the voting mechanism. By the post-processing property of DP, these steps incur no additional privacy cost.

Overall Guarantee. Hence, SPTI satisfies $( \varepsilon , \delta )$ -differential privacy with respect to the private image dataset $\mathcal { D }$ , provided that the noise scale $\sigma$ is properly chosen to satisfy Eq. 1.
