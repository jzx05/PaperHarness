# 3 Method

## Figure caption (what the figure must convey)

Figure 2: The UTILGEN framework for feedback-driven data augmentation, comprising three key stages: (1) Task-Oriented Data Valuation (Sec. 3.1); (2) Model-Level Generation Capability Optimization (Sec. 3.2); (3) Instance-Level Generation Policy Optimization (Sec. 3.3).

## Method section

# 3 Method

In this section, the framework of our utility-centric generative data augmentation system is presented, as illustrated in Fig. 2. Specifically, the proposed approach comprises three key components: (1) Task-Oriented Data Valuation (Sec. 3.1), which quantitatively assesses the utility of synthetic data for downstream tasks; (2) Model-Level Generation Capability Optimization (Sec. 3.2), which tailors the generative model to align with the training data preferences of the downstream task via DPO; and (3) Instance-Level Generation Policy Optimization (Sec. 3.3), which adapts generation policy to maximize the task-specific utility of the synthetic data.

Figure 2: The UTILGEN framework for feedback-driven data augmentation, comprising three key stages: (1) Task-Oriented Data Valuation (Sec. 3.1); (2) Model-Level Generation Capability Optimization (Sec. 3.2); (3) Instance-Level Generation Policy Optimization (Sec. 3.3).

# 3.1 Task-Oriented Data Valuation (TODV)

It is noted that individual training instances exhibit heterogeneous influences on model performance during the training process [32], with certain data samples potentially introducing negative influences. This observation has motivated a line of research to mitigate model overfitting to data samples with negative influences, such as training sample re-weighting strategies implemented through learnable weight networks[15, 16, 17]. Moreover, it is recognized that these learned weights can be implicitly interpreted as indicators of each sample’s utility for downstream tasks [15]. Drawing inspiration from this insight, we propose Task-Oriented Data Valuation, which employs a weight network trained via meta-learning to quantitatively assess the utility of synthetic data for downstream tasks.

Specially, given a classifier $f _ { \theta }$ , the weight $\omega _ { i }$ assigned to each sample $x _ { i }$ is derived through a loss-based process as follows:

$$
\omega _ { i } = \mathcal { W } _ { \phi } \left( \mathcal { L } ( f ( x _ { i } ; \theta ) , y _ { i } ) \right) ,
$$

where $\mathcal { W } _ { \phi }$ denotes an MLP network with a single hidden layer. This network is trained to predict normalized weights within the range $[ 0 , 1 ]$ , where higher values reflect samples with greater utility.

To develop such a weight network $\mathcal { W } _ { \phi }$ capable of measuring task-specific data utility, we adopt a bi-level optimization strategy comprising two iterative steps:

Classifier training: To enhance the generalization capability of the weight network and mitigate distribution shift in subsequent generation optimization stages, we first perform textual inversion [65] to learn class-specific identifiers $[ I _ { i } ]$ from a small set of real images per class. Using these learned identifiers, we generate synthetic data $\mathcal { D } _ { g }$ with class-conditioned prompts $c _ { i }$ of the form “a photo of $[ I _ { i } ]$ ”. The synthetic data is then combined with the real training data to form a merged dataset ${ \mathcal { D } } _ { \mathrm { m e r g e } } ^ { \mathrm { ~ \tiny ~ \cdot ~ } } = ( { \mathcal { D } } _ { r } \cup { \mathcal { D } } _ { g } )$ , where $\mathcal { D } _ { r }$ denotes the real data. The classifier parameters $\theta$ are optimized using a weighted loss computed over $\mathcal { D } _ { \mathrm { m e r g e } } = \{ ( x _ { i } , y _ { i } ) \} _ { i = 1 } ^ { N }$ :

$$
\theta ^ { * } ( \phi ) = \arg \operatorname* { m i n } _ { \theta } \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \omega _ { i } \mathcal { L } ( f ( x _ { i } ; \theta ) , y _ { i } ) ,
$$

Weight network training: Given the classifier’s updated parameters, the weight network parameters $\phi$ are trained to minimize the loss on the validation set $\bar { \mathcal { D } _ { v } } = \{ ( x _ { j } , y _ { j } ) \} _ { j = 1 } ^ { M }$ :

$$
\phi ^ { * } ( \theta ) = \arg \operatorname* { m i n } _ { \phi } \frac { 1 } { M } \sum _ { j = 1 } ^ { M } \mathcal { L } \left( f ( x _ { j } ; \theta ^ { * } ( \phi ) ) , y _ { j } \right) .
$$

This bi-level optimization framework establishes a dynamic feedback loop between data valuation and model training. By quantifying data utility through learned weights, the trained weight network

is subsequently used to guide the optimization of the data generation process. The full procedure for TODV is described in Algorithm 1.

# Algorithm 1 Task-Oriented Data Valuation (TODV)

Input: Training data $\mathcal { D } _ { r } \cup \mathcal { D } _ { g } = \{ ( x _ { i } , y _ { i } ) \} _ { i = 1 } ^ { N }$ ; validation data $\mathcal { D } _ { v } = \{ ( x _ { j } , y _ { j } ) \} _ { j = 1 } ^ { M }$ Required: Classifier parameters $\theta$ ; weight network parameters $\phi$ ; max iteration $T$ .

1: Initialize $\theta ^ { ( 0 ) }$ , $\phi ^ { ( 0 ) }$ randomly   
2: for $\mathrm { t } = 0$ to $T - 1$ do   
3: Sample batch $\{ ( x _ { i } , y _ { i } ) \} _ { i = 1 } ^ { n }$ from $\mathcal { D } _ { r } \cup \mathcal { D } _ { g }$   
4: Sample batch $\{ ( x _ { j } , y _ { j } ) \} _ { j = 1 } ^ { m }$ from $\mathcal { D } _ { v }$   
5: Predict weights $\{ \omega _ { i } ^ { ( t ) } \} _ { i = 1 } ^ { n }$ for the batch $\{ ( x _ { i } , y _ { i } ) \} _ { i = 1 } ^ { n }$ that reflect their task-specific utility (Eq. 1)   
6: Update $\theta ^ { ( t + 1 ) }$ using the loss weighted by $\{ \omega _ { i } ^ { ( t ) } \} _ { i = 1 } ^ { n }$ (Eq. 2)   
7: Update $\phi ^ { ( t + 1 ) }$ (Eq. 3)

8: end for

Output: Optimized weight network parameter $\phi ^ { T }$

# 3.2 Model-Level Generation Capability Optimization (MLCO)

Although standard diffusion models demonstrate remarkable capabilities in generating visually high-quality images, their outputs often fail to meet the specific data requirements of downstream applications. To address this misalignment, we propose an iterative DPO framework that adapts the generative model to downstream task-specific data preferences.

Each optimization cycle begins by prompting the diffusion model with prompts $c _ { i }$ of the form “a photo of $[ I _ { i } ] ^ { \dag }$ , where class-specific identifiers $[ I _ { i } ]$ are obtained via textual inversion [65], to generate a synthetic dataset $\mathcal { D } _ { \mathrm { s y n } } = \{ ( x _ { i } ) \} _ { i = 1 } ^ { M }$ . The pre-trained weight network $\mathcal { W } _ { \phi }$ subsequently evaluates each sample’s utility via the weight score $\omega _ { i } = \mathcal { W } _ { \phi } ( \mathcal { L } ( f ( x _ { i } ; \theta ) , y _ { i } ) )$ , where $\mathcal { L } ( f ( x _ { i } ; \theta ) , y _ { i } )$ is the loss of the classifier $f _ { \theta }$ on sample $x _ { i }$ with its label $y _ { i }$ . Based on these scores, high-utility samples $\boldsymbol { x } _ { i } ^ { w }$ and low-utility samples $x _ { i } ^ { l }$ are paired to construct a preference dataset:

$$
\mathcal { D } _ { \mathrm { p r e f e r e n c e } } = \{ ( c _ { i } , x _ { i } ^ { w } , x _ { i } ^ { l } ) \ | \ \mathcal { W } _ { \phi } ( \mathcal { L } ( f ( x _ { i } ^ { w } ; \theta ) , y _ { i } ^ { w } ) ) > \mathcal { W } _ { \phi } ( \mathcal { L } ( f ( x _ { i } ^ { l } ; \theta ) , y _ { i } ^ { l } ) ) \} _ { i = 1 } ^ { N } ,
$$

We then use the preference dataset $\mathcal { D } _ { \mathrm { p r e f e r e n c e } }$ to fine-tune the diffusion model’s U-Net $\psi$ using DPO, with the optimization objective formulated according to the Diffusion DPO [66].

$$
\begin{array} { r l } &  \mathcal { L } _ { \mathrm { D P O } } ( \psi ) = - \mathbb { E } _ { ( x _ { 0 } ^ { w } , x _ { 0 } ^ { l } ) \sim \mathcal { D } _ { \mathrm { p r e f e r e n c e } } , t \sim \mathcal { U } ( 0 , T ) , x _ { t } ^ { w } \sim q ( x _ { t } ^ { w } | x _ { 0 } ^ { w } ) , x _ { t } ^ { l } \sim q ( x _ { t } ^ { l } | x _ { 0 } ^ { l } ) } \\ & { \quad \quad \quad \left[ \log \sigma \left( - \beta T \omega ( \lambda _ { t } ) \left( \Delta \mathcal { L } _ { w } - \Delta \mathcal { L } _ { l } \right) \right) \right] , } \end{array}
$$

$$
\Delta \mathcal { L } _ { w } = \| \epsilon ^ { w } - \epsilon _ { \psi } ( x _ { t } ^ { w } , t ) \| ^ { 2 } - \| \epsilon ^ { w } - \epsilon _ { \mathrm { r e f } } ( x _ { t } ^ { w } , t ) \| ^ { 2 }
$$

$$
\begin{array} { r } { \Delta \mathcal { L } _ { l } = \Vert \epsilon ^ { l } - \epsilon _ { \psi } ( x _ { t } ^ { l } , t ) \Vert ^ { 2 } - \Vert \epsilon ^ { l } - \epsilon _ { \mathrm { r e f } } ( x _ { t } ^ { l } , t ) \Vert ^ { 2 } . } \end{array}
$$

Here, $\epsilon _ { \psi }$ and $\epsilon _ { \mathrm { r e f } }$ denote the noise predictions from the trainable and reference U-Nets, respectively. The forward diffusion process $q ( x _ { t } | x _ { 0 } )$ adds noise to $x _ { 0 }$ at timestep $t$ , where $t$ is sampled from $\mathcal { U } ( 0 , T )$ . $\beta$ balances preference alignment and KL regularization, while $\sigma ( \cdot )$ is the sigmoid activation in the loss. $\lambda _ { t }$ is the signal-to-noise ratio [67] and $\omega ( \lambda _ { t } )$ is weighting function [1].

Through iterative DPO fine-tuning, we progressively adapt the diffusion model’s generative capability according to the downstream task’s preferences for the training data. This process enables better alignment between the model’s output distribution and the target application requirements.

# 3.3 Instance-Level Generation Policy Optimization (ILPO)

While MLPO tailors the generative model to the downstream task at a coarse level, ILPO performs fine-grained refinement of the generation policy by jointly optimizing the prompt embeddings and the initial noise. The overall optimization objective is formulated as:

$$
( p ^ { * } , \epsilon _ { T } ^ { * } ) = \arg \operatorname* { m a x } _ { p , \epsilon _ { T } } \mathbb { E } \left[ \mathcal { W } _ { \phi } ( \mathcal { L } ( f ( g ( p , \epsilon _ { T } ) ; \theta ) , y ) ) \right] ,
$$

Figure 3: (a) Feature space visualization on the Flower dataset [68]shows that our synthetic data achieves closer alignment with the real data distribution compared to vanilla Stable Diffusion. (b) Utility-aware weight distributions for synthetic and real data on the Flower dataset [68], showing sample utility scores for downstream tasks.

# Algorithm 2 Instance-Level Generation Policy Optimization (ILPO)

Input: $K$ classes: $\{ c _ { 1 } , . . . , c _ { K } \}$ ; number of images to generate for each class: $\{ N _ { 1 } , \ldots , N _ { K } \}$ , where $N _ { k }$ is the number of samples to generate for class $c _ { k }$   
Required: Diffusion model $g ( \cdot , \cdot )$ fine-tuned by MLCO; Textual Inversion technology $T I ( \cdot , \cdot )$ using few-shot real images per class $\mathcal { D } _ { k } = \{ x _ { 1 } ^ { k } , . . . , x _ { N } ^ { k } \}$ for each $c _ { k }$ ;

1: for each class $k \in \{ 1 , . . . , K \}$ do   
2: // Prompt Embedding Optimization   
3: Initialize $p _ { k } \gets T I ( c _ { k } , D _ { k } )$   
4: $p _ { k } ^ { * }  p _ { k }$ (Eq. 8)   
5: // Noise Optimization   
6: for $i = 1$ to $N _ { k }$ do   
7: Sample noise $\epsilon _ { T } \sim \mathcal { N } ( 0 , I )$   
8: $\epsilon _ { T } ^ { \prime }  \epsilon _ { T }$ by (Eq. 9)   
9: $x _ { i } ^ { \prime }  g ( p _ { k } ^ { * } , \epsilon _ { T } ^ { \prime } )$ 1   
10: ${ \mathcal { D } } _ { \mathrm { s y n t h } } \gets { \mathcal { D } } _ { \mathrm { s y n t h } } \cup \{ x _ { i } ^ { \prime } \}$   
11: end for   
12: end for

Output: High-utility synthetic dataset $\mathcal { D } _ { \mathrm { s y n t h } }$

where $p$ denotes the prompt embedding, $\epsilon _ { T }$ represents the initial noise vector, $g ( \cdot )$ is the diffusion model, $f ( \cdot ; \theta )$ is the downstream classifier, $y$ is the ground-truth label, and $\mathcal { L } ( \cdot )$ is the classification loss. The optimization process consists of two synergistic components:

Prompt embedding optimization: Building upon the class-specific identifiers $[ I _ { i } ]$ learned through textual inversion [65], we optimize the prompt embeddings $p _ { i } = E ($ (“a photo of $[ I _ { i } ] ^ { \dag } )$ using gradientbased optimization, where $E ( \cdot )$ denotes the text encoder. This process aims to maximize the utility score predicted by the pre-trained weight network. To preserve semantic alignment during optimization, a CLIP-based regularization term $L _ { \mathrm { C L I P } } = - \cos ( E ( x _ { i } ) , e _ { i } )$ is applied, where $x _ { i }$ is the generated image, $E ( \cdot )$ is the CLIP image encoder and $e _ { i } = \arg ( E ( \{ x _ { j } \} )$ is the mean embedding of a set of target-class real images $\{ x _ { j } \}$ . The complete prompt optimization objective is:

$$
p ^ { * } = \arg \operatorname* { m a x } _ { p } \left[ \mathcal { W } _ { \phi } ( \mathcal { L } ( f ( g ( p , \epsilon _ { T } ) ; \theta ) , y ) ) - \lambda L _ { \mathrm { C L I P } } \right] ,
$$

where $\lambda$ controls the regularization strength. This joint optimization enhances sample utility while preserving semantic coherence with the original class concept.

Noise optimization: The quality of synthetic images is influenced by both the text prompt and the random Gaussian noise. Yet, since each image generation requires independently sampled noise, directly optimizing noise vectors via gradient ascent to improve utility is computationally prohibitive. Recent studies [69, 70, 71] show that the discrepancy between denoising and inversion Classifier-Free Guidance (CFG) scales can be leveraged to implicitly inject prompt semantic information into the initial noise. Leveraging this observation, we adapt the methodology to optimize the initial noise, enabling it to incorporate semantic information of high-utility data. Formally, the noise optimization

Table 1: Classification performance across eight datasets using ResNet-50 [18] as the backbone classifier. UTILGEN and DataDream [11] generate synthetic data guided by 16-shot real images per class, while other methods use the full real dataset as guidance for generation. The top block shows results using synthetic data only, while the bottom includes joint training (synthetic $^ +$ full real dataset). Each method produces synthetic data at $5 \times$ the scale of the original real dataset.   
process is defined as:

$$
\boldsymbol { \epsilon } _ { t } ^ { \prime } = \mathrm { D D I M \mathrm { - } I n v e r s i o n } _ { \omega _ { w } } \big ( \mathrm { D D I M } _ { \omega _ { l } } \big ( \boldsymbol { \epsilon } _ { t } , \boldsymbol { p } ^ { * } \big ) \big ) .
$$

where $\omega _ { l }$ and $\omega _ { w }$ are the CFG scales for the denoising process $\mathrm { D D I M } ( \cdot )$ and the inversion process DDIM-Inversion $( \cdot )$ , respectively. The condition $\omega _ { l } > \omega _ { w }$ enables the implicit injection of semantic information into the initial noise. The entire process of ILPO is outlined in Algorithm 2.

The synergistic integration of MLCO (Sec.3.2) and ILPO (Sec.3.3) enables UTILGEN to synthesize data that closely aligns with real data feature distributions, as visualized in Fig.3(a). This approach simultaneously achieves higher utility scores (Fig.3(b)), demonstrating enhanced task relevance and superior data utility in downstream applications.
