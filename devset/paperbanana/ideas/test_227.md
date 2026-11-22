# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Pipeline of LIAR. The input $\boldsymbol { X }$ is initially processed by SLLIE to generate an illumination map $\pmb { I }$ and an enhanced image $\tilde { \boldsymbol { X } }$ . Using $\pmb { I }$ , the 2D-IGS module modulates feature sampling to enhance degraded features in underexposed regions, while the 3D-IDP module constructs 3D illumination intensity fields to compensate for deficient semantics in overexposed regions. Finally, a prediction head is deployed to output the occupancy.

## Method section

# 3 Method

# 3.1 Overview

As illustrated in Fig. 2, our LIAR comprises a SLLIE, 2D encoder, 2D-IGS, 3D-IDP and predictor. The pipeline begins with SLLIE, which takes a nighttime image $\boldsymbol { X }$ as input and outputs an illumination map $\pmb { I }$ along with an enhanced image $\tilde { \boldsymbol X }$ . The 2D encoder then extracts image feature $F _ { \mathrm { i m g } }$ from $\tilde { \boldsymbol X }$ .

Guided by the spatial distribution of $\pmb { I }$ , 2D-IGS performs adaptive feature sampling on $F _ { \mathrm { i m g } }$ , resulting in illumination-aware feature $F _ { \mathrm { i g s } }$ . Subsequently, 3D-IDP integrates $\pmb { I }$ and $F _ { \mathrm { i g s } }$ to project features into 3D space. Specifically, DepthNet $\Phi _ { \mathrm { D } }$ is employed to generate context feature $\pmb { F } _ { \mathrm { c t x } }$ and depth prediction $_ { D }$ , which are processed through BEVPooling to produce context query $Q$ . Meanwhile, 3D illumination intensity field $\pmb { S }$ is derived from $\pmb { I }$ to modulate deformable querying between $Q$ and $\pmb { F } _ { \mathrm { c t x } }$ . Finally, the resulting BEV feature $\pmb { F } _ { \mathrm { b e v } }$ is passed to the predictor for occupancy prediction.

# 3.2 Selective Low-light Image Enhancement

Retinex Decomposition. Based on the Retinex theory [19], given a nighttime image $\pmb { X } \in \mathbb { R } ^ { 3 \times H \times W }$ , the Retinex-enhanced image $X _ { \mathrm { e n h } }$ is formulated as:

$$
X _ { \mathrm { e n h } } = X \oslash I , \quad I \in ( 0 , 1 ] ,
$$

where $\pmb { I } \in \mathbb { R } ^ { 1 \times H \times W }$ represents the illumination map and $\oslash$ denotes element-wise division. To accurately estimate $\pmb { I }$ from the RGB input, we adapt a stage-wise estimation strategy using a selfcalibrated module from SCI [30]. Specifically, $\pmb { I }$ is derived from the input $\boldsymbol { X }$ via a cascaded learning process in a self-supervised manner. To reduce training overhead, we pretrain this module on the nighttime subset of the nuScenes dataset [1] and freeze its weights within the LIAR framework.

Selective Mechanism. Leveraging the estimated illumination map $\pmb { I }$ , we define an illumination factor $\lambda ( I )$ to quantify the overall image brightness:

$$
\lambda ( I ) = \frac { 1 } { \left| \Omega \right| } \sum _ { ( u , v ) \in \Omega } I ( u , v ) ,
$$

where $\Omega$ denotes the set of all pixel coordinates in the image. As illustrated in Fig. 3, we assume that daytime images generally exhibit appropriate illumination and can thus serve as a natural reference for well-exposed scenes. Notably, certain nighttime images yield $\lambda ( I )$ values comparable to those of daytime images, indicating that not all nighttime images suffer from insufficient illumination. Based on this observation, nighttime images can be categorized into low-light and well-lit subsets. To avoid unnecessary enhancement, only low-light images should be processed, while well-lit ones remain unchanged. To this end, we aim to determine an illumination threshold $t ^ { * }$ that effectively separates low-light $( \lambda ( I ) \leq t ^ { * } )$ from well-lit ones $( \lambda ( I ) > t ^ { * } )$ . Following the principle of maximum inter-class variance [33], we formulate the threshold selection as an optimization problem. For a candidate threshold $t$ , let $\omega _ { 0 } ( t )$ and $\omega _ { 1 } ( t ) = 1 - \omega _ { 0 } ( t )$ denote the proportions of images whose illumination factor satisfies $\lambda ( I ) \leq t$ and $\lambda ( I ) > t$ , respectively. Let $\mu _ { 0 } ( t )$ and $\mu _ { 1 } ( t )$ denote the corresponding mean illumination values for the two groups. The global mean illumination is computed as:

$$
\begin{array} { r } { \mu _ { T } = \omega _ { 0 } ( t ) \mu _ { 0 } ( t ) + \omega _ { 1 } ( t ) \mu _ { 1 } ( t ) , } \end{array}
$$

and the inter-class variance is given by:

$$
\sigma _ { b } ^ { 2 } ( t ) = \omega _ { 0 } ( t ) \left( \mu _ { 0 } ( t ) - \mu _ { T } \right) ^ { 2 } + \omega _ { 1 } ( t ) \left( \mu _ { 1 } ( t ) - \mu _ { T } \right) ^ { 2 } .
$$

The optimal threshold $t ^ { * }$ is obtained by maximizing the inter-class variance:

$$
t ^ { * } = \arg \operatorname* { m a x } _ { t } \sigma _ { b } ^ { 2 } ( t ) .
$$

This threshold separates low-light nighttime images from well-lit ones, enabling selective enhancement while preventing over-processing. The enhanced output $\tilde { X }$ is given by:

$$
\tilde { X } = \left\{ \begin{array} { l l } { X _ { \mathrm { e n h } } , } & { \mathrm { i f } ~ \lambda ( I ) \le t ^ { * } , } \\ { X , } & { \mathrm { o t h e r w i s e } . } \end{array} \right.
$$

# 3.3 2D Illumination-guided Sampling

As illustrated in Fig. 2, the 2D-IGS module enhances 2D image feature representations by learning adaptive sampling points from the illumination maps. Specifically, given an illumination map $\pmb { I }$ , we first apply a lightweight guidance network $\Phi _ { \mathrm { { G } } }$ to downsample its resolution, producing $\pmb { I } ^ { \prime }$ with the

Figure 3: Distributions of the illumination factor in night and day scenes.

Figure 4: (a) Visualization of sampling points in low-light regions. (b) Statistical analysis of the offset distribution.

same resolution as the image feature $F _ { \mathrm { i m g } }$ . Subsequently, we compute the illumination guidance map $\textbf {  { g } }$ by applying min-max normalization to the inverse of $\pmb { I } ^ { \prime }$ :

$$
g = \frac { I ^ { \prime - 1 } - \operatorname* { m i n } \left( I ^ { \prime - 1 } \right) } { \operatorname* { m a x } \left( I ^ { \prime - 1 } \right) - \operatorname* { m i n } \left( I ^ { \prime - 1 } \right) } .
$$

Next, we map $\pmb { I } ^ { \prime }$ to offset $\Delta p = ( \Delta p _ { x } , \Delta p _ { y } )$ and weight $\Delta w$ via one convolution layer, allowing illumination-aware control over the receptive field. Then, we modulate $\Delta p$ using $\textbf {  { g } }$ :

$$
\Delta \tilde { p } = \Delta p \odot { \pmb g } ,
$$

where $\odot$ Day Histogram denotes element-wise multiplication. Finally, these illumination-aware parameters are then utilized in a deformable convolution [5] operation $\mathcal { F } _ { \mathrm { d c n } } ( \cdot )$ , which performs differentiable warping on the image feature $F _ { \mathrm { i m g } }$ . The illumination-aware feature $F _ { \mathrm { i g s } }$ is computed as:

$$
\begin{array} { r } { \pmb { F } _ { \mathrm { i g s } } = \mathcal { F } _ { \mathrm { d c n } } ( \pmb { F } _ { \mathrm { i m g } } , p + \Delta \tilde { \pmb { p } } ) \odot \Delta \pmb { w } + \pmb { F } _ { \mathrm { i m g } } , } \end{array}
$$

where $p$ denotes the regular grid of pixel coordinates. Fig.4(a) provides an intuitive visualization of this process, where the sampled points in underexposed regions generate offsets toward adequatelyexposed regions. Furthermore, we perform a statistical analysis to investigate the relationship between the offset magnitude at each pixel and its corresponding illumination value, where $\iota$ denotes the pixel value in $\pmb { I }$ . As shown in Fig.4(b), pixels in adequately-exposed regions (red and yellow dots) exhibit minor offsets, while those in underexposed regions (blue dots) tend to have significantly larger offsets. These results indicate that 2D-IGS efficiently mitigates feature degradation in 2D representations.

# 3.4 3D Illumination-driven Projection

Illumination Modeling. For each BEV grid centered at $( x , y )$ , we first uniformly sample $N _ { z }$ points along the vertical axis, yielding heights $\{ z _ { j } \} _ { j = 1 } ^ { N _ { z } }$ within a predefined range. Each 3D point $( x , y , z _ { j } )$ is projected onto the 2D image plane using the camera projection matrix $M \in \mathbb { R } ^ { 3 \times 4 }$ :

$$
\begin{array} { r } { d _ { j } \left[ \boldsymbol { u } _ { j } \quad \boldsymbol { v } _ { j } \quad 1 \right] ^ { \top } = M \left[ \boldsymbol { x } \quad \boldsymbol { y } \quad z _ { j } \quad 1 \right] ^ { \top } , \quad \forall j \in \{ 1 , \ldots , N _ { z } \} , } \end{array}
$$

where $( u _ { j } , v _ { j } )$ are the projected pixel coordinates, and $d _ { j }$ represents the corresponding depth. The illumination intensity at each height is then sampled from the illumination map $\pmb { I }$ at position $( u _ { j } , v _ { j } )$ . Finally, the aggregated illumination value at the BEV location $( x , y )$ is given by:

$$
\boldsymbol { S } ( x , y ) = \frac { 1 } { N _ { z } } \sum _ { j = 1 } ^ { N _ { z } } { \boldsymbol { I } \left( \lfloor v _ { j } \rfloor , \lfloor u _ { j } \rfloor \right) } ,
$$

where $\lfloor \cdot \rfloor$ denotes the floor operation to discretize continuous coordinates into pixel indices. This aggregated $_ { s }$ provides an informative estimation of 3D illumination distribution, enabling the model to localize overexposed regions and emphasize them during subsequent feature reasoning.

BEV Context Refinement. As shown in Fig. 2, given $F _ { \mathrm { i g s } }$ as input, the DepthNet $\Phi _ { \mathrm { D } }$ is first employed to predict context-aware feature $\pmb { F } _ { \mathrm { c t x } }$ and depth $_ D$ . Subsequently, BEVPooling [10] projects $\pmb { F } _ { \mathrm { c t x } }$ into BEV space based on $_ { D }$ , producing context query $Q$ . To refine the BEV context features, we propose constructing illumination intensity fields to emphasize overexposed regions. Specifically, each BEV query position $( x , y )$ is first lifted into a vertical set of $N _ { z }$ points $\{ z _ { j } \} _ { j = 1 } ^ { N _ { z } }$ along the height dimension. For each point $( x , y , z _ { j } )$ , its corresponding 2D coordinates are computed using the projection function $\mathcal { P }$ defined in Eq. 10. The residual query $\pmb { Q } ^ { \prime }$ at $( x , y )$ is defined as:

Table 1: Quantitative comparison on the Occ3D-nuScenes dataset. "1f" denotes single-frame method. "2f","4f" and "8f" denotes methods fusing temporal information from 2, 4 and 8 frames.   
$$
\pmb { Q } ^ { \prime } ( x , y ) = \sum _ { j = 1 } ^ { N _ { z } } \mathcal { F } _ { \mathrm { d c a } } \left( \pmb { Q } ( x , y ) , \mathcal { P } \left( x , y , z _ { j } \right) , \pmb { F } _ { \mathrm { c t x } } \right) .
$$

In this formulation, $\mathcal { F } _ { \mathrm { d c a } }$ denotes the deformable cross-attention module [67], which leverages the query $ { \boldsymbol { Q } } (  { \boldsymbol { { x } } } ,  { \boldsymbol { { y } } } )$ to sample relevant context feature $\pmb { F } _ { \mathrm { c t x } }$ around the projected coordinates. Finally, the refined BEV feature ${ \pmb { F } } _ { \mathrm { b e v } }$ is given by:

$$
{ \cal F } _ { \mathrm { b e v } } = Q + Q ^ { \prime } \odot S ,
$$

where the illumination intensity field $\pmb { S }$ acts as a spatial weighting factor.

# 3.5 Training Loss

First, we employ a weighted cross-entropy loss $\mathcal { L } _ { \mathrm { c e } }$ to supervise the learning of the predictor:

$$
\mathcal { L } _ { \mathrm { c e } } = - \sum _ { v = 1 } ^ { N _ { \mathrm { v o x } } } \sum _ { m = 1 } ^ { N _ { \mathrm { c l a } } } c \hat { r } _ { v , m } \log \left( \frac { e ^ { r _ { v , m } } } { \sum _ { m } e ^ { r _ { v , m } } } \right) ,
$$

where $N _ { \mathrm { v o x } }$ and $N _ { \mathrm { c l a } }$ denote the total number of voxels and classes. Here, $r _ { v , m }$ is the prediction logit for $v$ -th voxel belonging to class $m$ , $\hat { r } _ { v , m }$ is the corresponding label. The weight $c$ is a class-wise balancing factor computed as the inverse[3], we incorporate two auxiliary losses: and geometric consistency of the predicti $\mathcal { L } _ { \mathrm { { s c a l } } } ^ { \mathrm { { s e m } } }$ e claand  Fina $\mathcal { L } _ { \mathrm { { s c a l } } } ^ { \mathrm { { g e o } } }$ quency. In addition,, which respectivelyhe total training loss pired by MonoScenegularize the semanticis formulated as: ${ \mathcal { L } } _ { \mathrm { t } }$

$$
\mathcal { L } _ { \mathrm { t } } = \alpha \mathcal { L } _ { \mathrm { c e } } + \beta \mathcal { L } _ { \mathrm { s c a l } } ^ { \mathrm { s e m } } + \gamma \mathcal { L } _ { \mathrm { s c a l } } ^ { \mathrm { g e o } } ,
$$

where $\alpha$ , $\beta$ and $\gamma$ are hyper-parameters and we empirically set to 10, 0.2, and 0.2, respectively.

Table 2: Quantitative comparison on the nuScenes-C dataset under three severity levels.   
# A.4 Comparison of SLLIE and Other Methods

We compare the low-light enhancement performance of SLLIE with Gamma Correction [14], Histogram Equalization [35], and CLAHE [35]. All models are trained on the nighttime split of the Occ3D-nuScenes dataset [38], using cross-entropy loss exclusively. As listed in Tab. 5, SLLIE achieves the best performance. For instance, it surpasses the second best CLAHE [35] by $0 . 5 5 \mathrm { m I o U }$ . Fig. 9 presents the qualitative comparisons in challenging lighting conditions. It is evident that other methods tend to amplify overexposed regions and introduce excessive noise in low-light regions, whereas SLLIE effectively avoids over-enhancement and improves overall visual quality.

Figure 9: Qualitative comparison of SLLIE and other low-light image enhancement methods.

Table 6: Comparison with low-light enhancement methods on the Occ3D-nuScenes.   
Table 7: Performance on the Occ3D-nuScenes.   
Moreover, we conduct experiments where we apply state-of-the-art low-light enhancement methods as a preprocessing step before standard occupancy models. Specifically, we use LCDPNet [39] and CSEC [23] as low-light enhancement modules. As shown in Tab. 6, while applying enhancement methods leads to marginal improvements, our LIAR consistently outperforms existing methods. For example, our LIAR outperforms $\mathrm { C O T R } + \mathrm { L C S D P N e t }$ and $\mathrm { C O T R } + \mathrm { C S E C }$ by 1.87 and 1.92 mIoU, respectively. This highlights that the improvements are not solely attributable to low-light preprocessing, but also stem from our illumination-aware designs.

# A.5 Performance on Daytime Scenes

While our method is primarily designed for nighttime scenarios, we also evaluate our method on daytime scenes. Tab. 7 shows that our LIAR consistently outperforms existing methods on both the daytime and full datasets, surpassing the second-best COTR [31] by 0.87 and 0.95 mIoU, respectively. These results highlight the generalizability of our approach beyond nighttime conditions.
