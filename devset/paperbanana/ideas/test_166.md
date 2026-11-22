# 3 Neptune-X

## Figure caption (what the figure must convey)

Figure 2: Architecture of our X-to-Maritime generator. BiOW-Attn serves as the core component for integrating object and water surface conditions.

## Method section

# Neptune-X: Active X-to-Maritime Generation for Universal Maritime Object Detection

Yu Guo1,3, Shengfeng $\mathbf { H e ^ { 2 , * } }$ , Yuxu $\mathbf { L u ^ { 4 } }$ , Haonan $\mathbf { A } \mathbf { n } ^ { 1 }$ , Yihang Tao1, Huilin $\mathbf { Z } \mathbf { h } \mathbf { u } ^ { \mathrm { 5 } }$ , Jingxian $\mathbf { L i u ^ { 3 } }$ , Yuguang Fang1

1Hong Kong JC STEM Lab of Smart City and Department of Computer Science, City University of Hong Kong 2Singapore Management University 3State Key Laboratory of Maritime Technology and Safety, Wuhan University of Technology 4The Hong Kong Polytechnic University 5Wuhan University of Science and Technology https://github.com/gy65896/Neptune-X

# Abstract

Maritime object detection is essential for navigation safety, surveillance, and autonomous operations, yet constrained by two key challenges: the scarcity of annotated maritime data and poor generalization across various maritime attributes (e.g., object category, viewpoint, location, and imaging environment). To address these challenges, we propose Neptune-X, a data-centric generative-selection framework that enhances training effectiveness by leveraging synthetic data generation with task-aware sample selection. From the generation perspective, we develop X-to-Maritime, a multi-modality-conditioned generative model that synthesizes diverse and realistic maritime scenes. A key component is the Bidirectional ObjectWater Attention module, which captures boundary interactions between objects and their aquatic surroundings to improve visual fidelity. To further improve downstream tasking performance, we propose Attribute-correlated Active Sampling, which dynamically selects synthetic samples based on their task relevance. To support robust benchmarking, we construct the Maritime Generation Dataset, the first dataset tailored for generative maritime learning, encompassing a wide range of semantic conditions. Extensive experiments demonstrate that our approach sets a new benchmark in maritime scene synthesis, significantly improving detection accuracy, particularly in challenging and previously underrepresented settings.

# 3 Neptune-X

This section introduces two key components of the proposed Neptune-X, including X-to-Maritime Generation and High-quality Data Generation.

# 3.1 X-to-Maritime Generation

Latent Diffusion Model. As a state-of-the-art approach for text-to-image generation, SD [30] establishes itself as an effective framework for generative modeling. In this paper, we adopt SD as the foundational architecture due to its demonstrated effectiveness in conditional image generation. To be specific, SD is a classic Latent Diffusion Model (LDM), comprising two parts:

• Latent Space Projection: A Variational Auto-Encoder (VAE) learns bidirectional mappings between pixel-level images $I \in \mathbb { R } ^ { H \times W \times 3 }$ in RGB space and compressed latent codes $z \in \mathbb { R } ^ { \hat { h } \times w \times c }$ where $c$ denotes the number of channels, while $h = H / m$ and $w = W / m$ denote the reduced spatial dimensions through a compression factor $m$ . This dimensionality reduction enables computationally efficient diffusion processes while preserving essential visual features.

• Conditional Diffusion Process: SD employs text-conditioned diffusion training through caption embeddings $\mathcal { C }$ , implementing a Markov chain that gradually denoises latent representations across $T$ timesteps. The denoising operator $g _ { \theta }$ , parameterized by $\theta$ , is optimized to estimate noise components through a noise prediction objective, which can be given by

$$
\mathcal { L } = \mathbb { E } _ { z , t , \epsilon \sim \mathcal { N } ( \mathbf { 0 } , \mathbf { I } ) } \left[ \Vert \epsilon - g _ { \theta } ( z _ { t } , t , \mathcal { C } ) \Vert _ { 2 } ^ { 2 } \right] ,
$$

where $z _ { t }$ represents the noisy latent at timestep $t$ . This formulation enables stable SD training through gradient updates while maintaining semantic alignment between the caption conditions and generated images.

Multi-Condition Guidance. Despite extensive training in the SD model and its remarkable efficacy in text-to-image synthesis, effectively incorporating layout conditions to jointly guide the maritime scenario generation process remains challenging. To address this limitation, we design a novel domain-specific model (named Neptune-X) for the generation of maritime images, as shown in Fig. 2a. In particular, we propose a well-designed Bidirectional Object-Water Attention (BiOW-Attn) module to integrate additional layout conditions from the water surface targets and the water body itself, thereby enhancing the generative capability and controllability in maritime scenarios. To enable multi-condition guidance, we thus extend the denoising objective in Eq. (1) as

$$
\begin{array} { r } { \mathcal { L } = \mathbb { E } _ { z , t , \epsilon \sim \mathcal { N } ( \mathbf { 0 } , \mathbf { I } ) } \left[ \lVert \epsilon - g _ { \theta } ( z _ { t } , t , \mathcal { C } , \underbrace { \{ \mathcal { C } _ { o } ^ { i } , \mathcal { M } _ { o } ^ { i } \} _ { i = 1 } ^ { O } } _ { \mathrm { o b j e c t ~ c o n d i t i o n s } } , \underbrace { \{ \mathcal { C } _ { w } , \mathcal { M } _ { w } \} } _ { \mathrm { w a t e r ~ s u r f a c e ~ c o n d i i i o n } } ) \rVert _ { 2 } ^ { 2 } \right] , } \end{array}
$$

Figure 3: Data generation flowchart of Neptune-X. AAS holistically integrates both detection accuracy and training difficulty through introducing the attribute-related training difficulty factors as weights to select high-value samples generated by X-to-Maritime.

where $O$ denotes the number of total objects, $ { \mathcal { C } } _ { o } ^ { i }$ and $\mathcal { M } _ { o } ^ { i }$ represent the $i$ -th object’s feature embedding and binary spatial mask, respectively, and $\mathcal { C } _ { w }$ and $\mathcal { M } _ { w }$ denote the water surface feature embedding and corresponding binary mask.

Layout Condition Embedders. Inspired by GLIGEN [18], our module employs an identical embedding strategy to transform both conditional types into token representations. For the $i$ -th object with class label $L _ { o } ^ { i }$ and spatial coordinates $P _ { o } ^ { i }$ , we first encode the coordinates through Fourier embedding $\Phi$ to obtain positional features ${ \mathbf e } _ { o } ^ { i } = \Phi ( P _ { o } ^ { i } )$ . Simultaneously, the textual label $L _ { o } ^ { i }$ is encoded by a CLIP text encoder $\xi$ into semantic tokens $\mathbf { t } _ { o } ^ { i } = \xi ( L _ { o } ^ { i } )$ . The final feature embedding of the $i$ -th object $ { \mathcal { C } } _ { o } ^ { i }$ is then derived through channel-wise concatenation $[ \cdot ; \cdot ]$ and MLP projection, i.e.,

$$
\begin{array} { r } { \mathcal { C } _ { o } ^ { i } = \mathbf { M } \mathbf { L P } \left( \left[ \mathbf { e } _ { o } ^ { i } ; \mathbf { t } _ { o } ^ { i } \right] \right) . } \end{array}
$$

Similarly, we obtain the water surface embedding $\mathcal { C } _ { w }$ following the same procedure as object embedding, where we replace $L _ { o } ^ { i }$ with a water surface description $L _ { w }$ and $P _ { o } ^ { i }$ with the minimum enclosing rectangle $P _ { w }$ of the water mask.

Bidirectional Object-Water Attention. As shown in Fig. 2b, we propose BiOW-Attn to enable the targeted generation of maritime scenarios, which comprises two stages, i.e., conditional integration and bidirectional feature interaction. In the first stage, cross-attention modules independently process each object and water embeddings through identical operations applied to the input feature and each embedding, generating conditionally augmented features as defined mathematically by

$$
\mathrm { C r o s s - A t t } ( Q , K _ { k } , V _ { k } ) = \mathrm { S o f t m a x } \left( \frac { Q \cdot K _ { k } ^ { \top } } { \lambda } \right) V _ { k } , \quad k \in \{ \mathcal { C } _ { o } ^ { i } , \mathcal { C } _ { w } \} ,
$$

where $\lambda$ is a scaling factor. $Q$ denotes the query vector computed from input features, while $\{ K _ { k } , V _ { k } \}$ corresponds to the key-value pairs projected from water and object embeddings.

For the object cross attention module in Fig. 2b.1, the enhanced features $\{ f _ { o } ^ { i } \} _ { i = 1 } ^ { O }$ guided by each object are summed to produce the output. The aggregated output is then masked using the union of all object masks $\{ \mathcal { M } _ { o } ^ { i } \} _ { i = 1 } ^ { O }$ , while non-object regions are filled with a learnable null object embedding $\mathbf { n u l l } _ { \mathrm { o b j } }$ to stabilize spatial localization. Mathematically, the output $\mathbf { F } _ { o }$ can be generated by

$$
\mathbf { F } _ { o } = \left( \sum _ { i = 1 } ^ { O } f _ { o } ^ { i } \right) \odot \mathbf { M } + \mathbf { n u l l } _ { \mathrm { o b j } } \odot ( 1 - \mathbf { M } ) , \quad \mathrm { w h e r e ~ } \mathbf { M } = \bigcup _ { i = 1 } ^ { O } \mathcal { M } _ { o } ^ { i } .
$$

In contrast, the water cross attention module in Fig. 2b.2 follows an identical architecture to obtain the output $\mathbf { F } _ { w }$ , with $\mathbf { M }$ replaced by the water-specific mask $\mathcal { M } _ { w }$ and $\mathbf { n u l l } _ { \mathrm { o b j } }$ substituted by the water null embedding $\mathrm { \bf n u l l _ { \mathrm { w a t } } }$ .

The second stage processes $\mathbf { F } _ { o }$ and $\mathbf { F } _ { w }$ generated from the previous step through bidirectional cross attention in Fig. 2b.3 by exchanging the input sources of query vectors and key-value pairs. This module significantly improves the object-water boundary interaction of generated images, thereby generating more physically plausible water surface targets. The final output is produced by a Feed-Forward Network (FFN).

# 3.2 High-quality Data Generation

Fig. 3 shows the data generation process of Neptune-X. Building upon the X-to-Maritime generation model constructed in Sec. 3.1, we employ random transformations (including randomly sampling image and water surface descriptions, and resizing or flipping annotated bounding boxes, etc.) on the existing training set labels to enhance the diversity of generated data. Subsequently, we apply a filter inspired by AeroGen [34] to eliminate low-quality data. This filter evaluates the generated data from two perspectives: 1) semantic consistency assessed by a CLIP model, and 2) layout accuracy verified by a pre-trained ResNet classifier (ensuring alignment between generated objects in bounding boxes and their actual label categories). Finally, we pre-train a detector model on the small-scale training dataset and employ it for active sampling on the filtered data to automatically select the final samples with high value. Notably, this process incorporates a specially designed active sampling mechanism (named AAS) by introducing Attribute-correlated Training Difficulty Factors (ATDF) to optimize downstream detector accuracy.

Attribute-correlated Training Difficulty Factors. The proposed ATDF can prompt the detector to select more challenging samples, thereby balancing training difficulty. Specifically, the ATDF is computed during the detector’s pretraining phase. We measure each box’s accuracy against ground truth, aggregate attribute-specific difficulties, and perform intra-dimensional normalization. In this process, the accuracy of each predicted bounding box is calculated using the method proposed in [4], which can be defined as

$$
\operatorname { A c c } ( b , { \hat { b } } ) = { \hat { p } } ^ { \gamma } \cdot \operatorname { I o U } ( b , { \hat { b } } ) ^ { 1 - \gamma } .
$$

Here, $\gamma$ donates a hyper-parameter, $\hat { b }$ and $b$ are the predicted box and the corresponding ground truth, $\hat { p } \in [ 0 , 1 ]$ is the prediction confidence of $\hat { b }$ , the notation $\mathrm { I o U } ( b , \hat { b } ) \in [ 0 , \hat { 1 } ]$ represents the Intersection-over-Union (IoU) metric calculation between $b$ and $\hat { b }$ .

Based on the defined bounding box prediction accuracy, we compute the ATDF across all attributes in four dimensions3. Each predicted box inherits the extra three specified attributes from its image’s category label. Ultimately, each predicted box’s accuracy is assigned to the specified attributes across all four dimensions. For the $j$ -th evaluation iteration, let $N _ { s } ^ { j }$ be the number of predicted boxes possessing the $s$ -th attribute. Its initial training difficulty $d _ { s } ^ { j }$ can be expressed as

$$
d _ { s } ^ { j } = \frac { 1 } { N _ { s } ^ { j } } \sum _ { n = 1 } ^ { N _ { s } ^ { j } } ( 1 - \mathrm { A c c } _ { n } ) .
$$

Then, we employ Exponential Moving Average (EMA) to update the ATDF for each attribute, enabling it to characterize the difficulty discrepancy across the entire training and validation sets. Specifically, the final ATDF of the $s$ -th attribute in the $j$ -th iteration is obtained by weighting the initial ATDF with the previous timestep’s ATDF, expressed as

$$
d _ { s } ^ { j } \gets m _ { s } ^ { j - 1 } d _ { s } ^ { j - 1 } + ( 1 - m _ { s } ^ { j - 1 } ) d _ { s } ^ { j } ,
$$

with $m _ { s } ^ { j - 1 }$ being the attribute-wise momentum at the previous moment. The momentum term for the current iteration $m _ { s } ^ { j }$ is updated based on object presence/absence, formalized as

$$
m _ { s } ^ { j } = \left\{ { \begin{array} { l l } { m _ { s } ^ { j - 1 } , } & { { \mathrm { I f ~ } } N _ { s } ^ { j } > 0 , } \\ { m _ { s } ^ { 0 } \cdot m _ { s } ^ { j - 1 } , } & { { \mathrm { I f ~ } } N _ { s } ^ { j } = 0 , } \end{array} } \right.
$$

where $m _ { s } ^ { 0 }$ being the initial momentum. This adaptive momentum mechanism accelerates update rates for rare samples, thereby mitigating update speed disparities caused by sample imbalance within the same dimension [42]. Finally, the ATDFs of all attributes within the same dimension are transformed into a probability distribution via the softmax function, which can represent the training difficulty of each attribute in the entire pretraining phase. Note that higher probability values indicate higher training difficulty.

Attribute-dependent Active Sampling. We design the AAS to actively select high-value samples from the data pool generated by $\mathbf { X }$ -to-Maritime to optimize downstream detection tasks. Specifically, taking the original train set as $X _ { \mathrm { t r a i n } }$ , the filtered generative dataset pool is defined as $X _ { \mathrm { g e n } }$ . The core objective of AAS is to select high-value samples $X _ { \mathrm { s e l } } \subset X _ { \mathrm { g e n } }$ using a detector $\mathcal { D }$ pre-trained on $X _ { \mathrm { t r a i n } }$

Figure 4: Comparison of image generation on MGD. The red, green, and yellow bounding boxes indicate low-quality/incorrect generation, missed generation, and unexpected generation, respectively.   
ing costs and preserve the base model’s generative capabilities by freezing the SD weights while only updating layout condition embedders and BiOW-Attn modules.

Subsequently, both $X _ { \mathrm { t r a i n } }$ and $X _ { \mathrm { s e l } }$ are utilized to fine-tune $\mathcal { D }$ further. Specifically, each predicted box is first used to calculate accuracy with its corresponding ground truth label according to Eq. 6. The ATDF values serve as weights for the detection accuracy scores, producing a composite training difficulty measure per image. For a given image with viewpoint, location, and imaging environment ATDFs defined as $d _ { \mathrm { v i e w } }$ , $d _ { \mathrm { l o c } }$ , and $d _ { \mathrm { e n v } }$ , respectively, and with class-wise ATDFs $\{ \breve { d } _ { \mathrm { c l s } } ^ { n } \} _ { n = 1 } ^ { N }$ of $N$ objects, the image’s training difficulty $d$ is computed as

$$
d = \delta \prod _ { \alpha \in A } d _ { \alpha } \cdot \frac { 1 } { N } \sum _ { n = 1 } ^ { N } d _ { \mathrm { c l s } } ^ { n } \cdot ( 1 - \mathrm { A c c } _ { n } ) ,
$$

where $A = \{ \mathrm { v i e w } , \mathrm { l o c } , \mathrm { e n v } \}$ and $\delta$ is a tunable parameter. Finally, all samples are ranked by $d$ , and the top- $\mathbf { \nabla } \cdot \mathbf { k }$ highest-difficulty instances are selected to form the $X _ { \mathrm { s e l } }$ .

# A.3 More Details of Neptune-X

Bidirectional Object-Water Attention. The detailed process of the proposed BiOW-Attn module is shown in Algorithm 1. Specifically, we first reshape the input features $\mathbf { F } _ { i n }$ to facilitate cross-attention computation (line 1). We then perform spatially masked cross-attention operations via Eq. (4) and (5) to obtain object-conditioned feature $\mathbf { F } _ { o }$ and water-conditioned feature $\mathbf { F } _ { w }$ respectively (lines 2-5). A bidirectional cross-attention module subsequently models interaction relationships between the water surface object and the aquatic surrounding, followed by gated residual fusion (lines 6-7). During initial training, we set $\beta _ { o } = \beta _ { w } = 0$ to ensure fine-tuning stability. Finally, a Feed-Forward Network (FFN) processes the fused features, with output obtained through final reshaping (lines 8-9).

Input: X-to-Maritime generator $G$ , text condition $\mathcal { C }$ , object conditions $\{ \mathcal { C } _ { o } ^ { i } , \mathcal { M } _ { o } ^ { i } \} _ { i = 1 } ^ { O }$ , water surface condition $\{ \mathcal { C } _ { w } , \mathcal { M } _ { w } \}$ , number of samples $N$ , selected sample collection $X _ { \mathbf { s e l } }$ , ResNet classifier $\zeta$ , CLIP text/visual encoder $\{ \xi , \xi _ { v } \}$ , pre-trained detetcor $\mathcal { D }$ .   
1: for $n = 1 , . . . , N$ do   
2: $I _ { \mathbf { g e n } } = G ( \mathcal { C } , \{ \mathcal { C } _ { o } ^ { i } , \mathcal { M } _ { o } ^ { i } \} _ { i = 1 } ^ { O } , \{ \mathcal { C } _ { w } , \mathcal { M } _ { w } \} )$ .   
3: Calculate layout accuracy $\operatorname { A c c } _ { l }$ between $\zeta ( I _ { \mathbf { g e n } } )$ and category labels $c l s$ corresponding to $\{ \mathcal { C } _ { o } ^ { i } \} _ { i = 1 } ^ { O }$ .   
4: Calculate semantic accuracy $\operatorname { A c c } _ { s }$ between $\xi _ { v } ( I _ { \mathbf { g e n } } )$ and $\xi ( c l s )$ .   
5: if $\mathrm { A c c } _ { l } > \tau _ { l }$ and $\mathbf { A c c } _ { s } > \tau _ { s }$ then   
6: Get the predicted bounding boxes via $\mathcal { D } ( I _ { \mathbf { g e n } } )$ .   
7: Calculate the training difficulty $d _ { n }$ of $n$ -th samples via Eq. (10).   
8: end if   
9: end for   
10: Sort by $d$ and get the sorted sample set.   
11: Select the top- $k$ samples and put them into $X _ { \mathrm { s e l } }$ .   
12: return $X _ { \mathrm { s e l } }$

High-quality Data Generation. During the data generation phase, we enrich the generated samples by combining layout conditions and text caption conditions, ultimately producing 100,000 generated images. Subsequently, we perform data filtering through two key evaluation metrics: layout similarity and semantic similarity.

For layout similarity assessment, we train a ResNet-based classifier on the MGD dataset to evaluate the generated samples. Meanwhile, we employ the CLIP model to compute the cosine similarity between each image and its corresponding textual object descriptions as the semantic similarity metric. For example, if the image contains a ship and a person, then the description is ‘an image of a ship and a person’.

In the active sampling stage, we first use the pre-trained detector to identify objects in the images and calculate accuracy by comparing them with the bounding boxes specified in the layout conditions. We then introduce the attribute-related training difficulty factors (ATDFs) as weighting coefficients. Finally, we rank the results and filter underperforming samples into a training pool for iterative model optimization. The detailed flowchart is illustrated in Algorithm 2.
