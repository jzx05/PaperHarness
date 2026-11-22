# 4 Method

## Figure caption (what the figure must convey)

Figure 4: The training pipelines of PRM (a) and LRM (b), and sampling pipelines of SPO (c) and LPO (d). Compared to PRM, LRM can directly process latent images $x _ { t }$ at various noise levels without requiring $\hat { x } _ { 0 , t }$ prediction and VAE decoding. Therefore, LPO can perform sampling entirely within the noisy latent space throughout the full denoising process, covering $t \in [ 0 , 9 5 0 ]$ .

## Method section

# 4 Method

To address the limitations of PRMs, we propose the Latent Reward Model (LRM) in Sec. 4.1, leveraging diffusion models for reward modeling. To facilitate its training, we propose a Multi-Preference Consistent Filtering (MPCF) strategy in Sec. 4.2. Finally, the Latent Preference Optimization (LPO) is introduced in Sec. 4.3 to optimize diffusion models directly in the noisy latent space.

# 4.1 Latent Reward Model

Architecture of LRM. LRM leverages features of the U-Net and text encoder in the diffusion model for preference prediction, as depicted in Fig. 3. Specifically, the textual features $\bar { f } _ { p } \in \mathbb { R } ^ { n _ { l } \times \bar { n } _ { p } }$ are extracted from the prompt $p$ by the text encoder, where $n _ { l }$ and $n _ { p }$ denote the number of tokens and the dimension of textual features, respectively. Following CLIP [9], we use the last token $\dot { f } _ { e o s } \in \mathbb { R } ^ { 1 \times \bar { n } _ { p } }$ to represent the entire prompt and incorporate a text projection layer to obtain the final textual features $\mathbf { \bar { \boldsymbol { T } } } \in \mathbb { R } ^ { 1 \times n _ { d } }$ , where $n _ { d }$ represents the final dimension of textual and visual features. Each noisy latent image $x _ { t }$ is passed through the UNet to interact with textual features $f _ { p }$ . The visual features of U-Net are average pooled along the spatial dimension, resulting in the multiscale down-block features $V _ { d o w n }$ and middle-block features $V _ { m i d }$ as follows

Figure 3: The architecture of LRM. The VAE encoder is only used during training.

Figure 4: The training pipelines of PRM (a) and LRM (b), and sampling pipelines of SPO (c) and LPO (d). Compared to PRM, LRM can directly process latent images $x _ { t }$ at various noise levels without requiring $\hat { x } _ { 0 , t }$ prediction and VAE decoding. Therefore, LPO can perform sampling entirely within the noisy latent space throughout the full denoising process, covering $t \in [ 0 , 9 5 0 ]$ .

$$
V _ { d o w n } , V _ { m i d } = \mathrm { A v g P o o l } ( \mathrm { U } \mathrm { - } \mathrm { N e t } ( x _ { t } , f _ { p } ) ) , \quad V _ { d o w n } = \{ V _ { d i } , i = 1 , \ldots , L \} ,
$$

where $L$ is the number of down blocks and $V _ { d _ { i } }$ represents features of the $i$ -th down blocks. However, it is observed that these features lack sufficient correlations with the textual features. Inspired by the Classifier-Free Guidance [36], we propose the Visual Feature Enhancement (VFE) module to enhance correlations between visual and textual features. It first extracts middle-block features $V _ { m i d \_ u c o n d }$ without textual information, following a process similar to extracting $V _ { m i d }$ , but with a null prompt. The enhanced visual features $V _ { e n h } \in \mathbb { R } ^ { 1 \times n _ { m } }$ are then computed as follows:

$$
V _ { e n h } = V _ { m i d } + ( g s - 1 ) * ( V _ { m i d } - V _ { m i d \_ u c o n d } ) ,
$$

where $g s \geq 1$ is a hyperparameter and $n _ { m }$ is the dimension of $V _ { m i d }$ . A larger $_ { g s }$ value injects more text-related features into $V _ { m i d }$ , thus enhancing its focus on text-image alignment. When $g s = 1$ , the VFE module is disabled. Next, $V _ { e n h }$ is concatenated with down-block features $V _ { d o w n }$ along the channel dimension and projected into the final visual features $V \in \mathbb { R } ^ { 1 \times n _ { d } }$ via a visual projection layer. Finally, the preference score of $x _ { t }$ and $p$ is the dot product between textual and visual features:

$$
S ( p , x _ { t } ) = \tau * ( l _ { 2 } ( V ) \cdot l _ { 2 } ( T ) ) ,
$$

where $\tau$ is a temperature coefficient following CLIP [9] and $l _ { 2 }$ denotes the L2 Norm.

Training Loss. LRM is trained on the public preference dataset Pick-a-Pic v1 [16], denoted as $D$ , which consists of triples, each containing a preferred image $I ^ { w }$ , a less preferred image $I ^ { l }$ , and the corresponding prompt $p$ . As depicted in Fig. 4 (b), given uniformly sampled timestep $t \sim \mathcal { U } ( 0 , T )$ where $T$ denotes the total denoising steps, the pixel-level image $I$ is encoded into the latent image $x _ { 0 }$ using the VAE encoder. Noise $\epsilon _ { t } \stackrel { - } { \sim } \mathcal { N } ( \mathbf { 0 } , \mathbf { I } )$ is then added to simulate $x _ { t }$ in the backward denoising process. Following the Bradley-Terry (BT) model [37], the training loss of LRM is formulated as:

$$
L _ { L R M } = - \mathbb { E } _ { t \sim \mathcal { U } ( 0 , T ) , ( I ^ { w } , I ^ { l } , p ) \in D } \log \frac { e x p ( S ( p , x _ { t } ^ { w } ) ) } { e x p ( S ( p , x _ { t } ^ { w } ) ) + e x p ( S ( p , x _ { t } ^ { l } ) ) } ,
$$

$$
x _ { t } ^ { * } = \sqrt { \bar { \alpha } _ { t } } * \mathrm { V A E } _ { \mathrm { e n c o d e r } } ( I ^ { * } ) + \sqrt { 1 - \bar { \alpha } _ { t } } * \epsilon _ { t } ^ { * } , \quad * \in \{ w , l \} .
$$

During training, the parameters of VAE are frozen to ensure that the latent space of the LRM remains stable, while the text encoder and U-Net are trainable.

# 4.2 Multi-Preference Consistent Filtering

Issue of Inconsistent Preferences. The training loss of LRM in Eqn. (10) involves the assumption that if $x _ { 0 } ^ { w }$ is preferred over $x _ { 0 } ^ { l }$ , then after adding noise of equal intensity, the preference order remains unchanged, meaning $\boldsymbol { x } _ { t } ^ { w }$ continues to be preferred over $x _ { t } ^ { l }$ . However, this assumption breaks down

when the winning image excels in one aspect but is inferior in other aspects. For example, if the winning image $x _ { 0 } ^ { w }$ has better details but exhibits weaker text-image alignment compared to the losing image $\mathbf { \overline { { { x } _ { 0 } ^ { l } } } }$ the advantage in detail may be diminished after introducing significant noise, making the noisy losing image $\boldsymbol { x } _ { t } ^ { l }$ potentially more preferred than $\boldsymbol { x } _ { t } ^ { w }$ . Such situations frequently occur in the Pick-a-Pic v1 [16] dataset. To demonstrate this, we employ the Aesthetic Score $S _ { A }$ [38] to evaluate the aesthetic quality while using CLIP Score

Figure 5: The distribution of preference consistency between human labels and reward scores in Pick-a-Pic.

$S _ { C }$ [9] and VQAScore $S _ { V }$ [39] to assess the text-image alignment. Let $G _ { * } = S _ { * } ( I ^ { w } ) - S _ { * } ( I ^ { l } ) , * \in$ $\{ A , C , V \}$ denote the preference score gaps between winning and losing images. As illustrated in Fig. 5, nearly half of the winning images have Aesthetic Scores lower than those of losing images. Similarly, around $40 \%$ of the winning images exhibit lower CLIP Scores and VQAScores. When considering both Aesthetic and CLIP scores, over $70 \%$ of the winning images score lower than the losing images in at least one aspect.

Multi-Preference Consistent Filtering. We hypothesize that if the winning image outperforms the losing image across various aspects, the preference order is more likely to remain consistent after introducing similar noise. Based on this hypothesis, we propose the Multi-Preference

Table 1: Data filter strategies for Pick-a-Pic.   
Consistent Filtering (MPCF) strategy, which aims to approximate the condition of the above hypothesis by filtering data using various preference score gaps. Pick-a-Pic v1 contains 511,840 win-lose pairs and 71,907 tie pairs. Three strategies are explored for win-lose pairs, as detailed in Tab. 1. The first strategy is the most strict, but it is observed that it causes the LRM to overfit to the aesthetic aspect while neglecting the text-image alignment. In contrast, the third strategy is the most lenient regarding aesthetics, resulting in the LRM being unable to perceive the aesthetics of the images. It is found that the second strategy effectively balances both aspects, leading us to choose it ultimately. Further investigations and experiments are detailed in Sec. 5.3.

# 4.3 Latent Preference Optimization

To utilize LRM for step-level preference optimization, we propose the Latent Preference Optimization (LPO) method. We also explore the application of LRM on GRPO [15] in Section B.

Sampling and Training. As illustrated in Fig. 4 (d), at each timestep $t$ , LPO samples a set of $x _ { t } ^ { i } , i = 1 , . . . , K$ from the same $x _ { t + 1 }$ . These noisy latent images are then directly fed into LRM to predict preference scores $S _ { t } ^ { i } , i = 1 , . . . , K$ . The highest and lowest scores are normalized by the SoftMax function. If their score gap exceeds a predefined threshold $t h _ { t }$ , the $x _ { t }$ with the highest score is selected as $\boldsymbol { x } _ { t } ^ { w }$ , while the one with the lowest score is designated as $x _ { t } ^ { l }$ , forming a qualified training sample $( x _ { t + 1 } , x _ { t } ^ { w } , x _ { t } ^ { l } )$ . Finally, these samples are used to optimize the diffusion model using the loss in Eqn. (6). As a result, the entire process of LPO is conducted within the noisy latent space, eliminating the need for $\hat { \boldsymbol { x } } _ { 0 , t }$ prediction and VAE decoding, which significantly enhances the training effectiveness and efficiency of LPO.

Optimization Timesteps. Due to the inaccuracy of SPM at high-noise levels, SPO samples training data only at low to medium noise levels, specifically when $t \in [ 0 , 7 5 0 ]$ , as shown in Fig. 4 (c). In contrast, owing to LRM’s noise-aware ability, LPO can perform sampling and training throughout the entire denoising process, covering $t \in [ 0 , 9 5 0 ]$ . Experiments in Sec. 5.3 and Section B demonstrate that optimization at high noise levels plays a crucial role in preference optimization.

Dynamic Threshold. The sampling threshold $^ { t h }$ is a crucial hyperparameter in LPO. A higher threshold tends to sample win-lose pairs with more pronounced differences, improving the quality of the training samples but reducing their overall quantity. Conversely, a lower threshold increases the number of training samples but may introduce a certain amount of noisy samples. Given that the standard deviation $\sigma _ { t }$ in Eqn. (2) decreases with $t$ , using a constant threshold across all timesteps can hinder the training effectiveness. To handle this, we implement a dynamic threshold strategy, which sets lower thresholds for smaller timesteps, as follows:

$$
t h _ { t } = \frac { \sigma _ { t } - \sigma _ { m i n } } { \sigma _ { m a x } - \sigma _ { m i n } } * \left( t h _ { m a x } - t h _ { m i n } \right) + t h _ { m i n } ,
$$

where $\sigma _ { m a x }$ and $\sigma _ { m i n }$ are the maximum and minimum values of $\sigma _ { t }$ . The hyperparameters $t h _ { m a x }$ and $t h _ { m i n }$ are used to adjust the range of thresholds.

Selection of LRM in LPO. To avoid confusion, we refer to the diffusion model optimized in LPO as DMO. Since LPO is performed within the latent space, which is determined by the VAE encoder, the VAE of LRM should be identical to that of DMO. Therefore, the specific architecture of LRM can be initialized from DMO or any other diffusion models that share the same VAE encoder with DMO, as depicted in Fig. 2 (b). The former is termed homogeneous optimization because LRM and DMO share the same architecture, whereas the latter is called heterogeneous optimization.
