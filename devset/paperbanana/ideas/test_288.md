# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Method overview. The first row illustrates how to construct a Viewpoint map from a CubeMap or an Equirectangular Map. We begin by constructing subregions, using $\mathcal { F }$ as an example to create a pseudo-perspective region centered around it. Subsequently, we combine the four subregions to form a ViewPoint map. The second row shows the pipeline design: we first concatenate the noisy Viewpoint map, input video, and relevant mask along the channels dimension, and then employ a Pano-Perspective attention mechanism to learn how to maintain global spatial consistency while modeling fine-grained visual information.

## Method section

# 3 Method

# 3.1 Preliminary

Latent diffusion models [29, 10, 26] conduct a series of diffusion and denoising processes in latent space. Given a clean latent code $x _ { 0 }$ from the training data, a noisy latent $x _ { t }$ is obtained by adding an random noise $x _ { 0 } \sim \mathcal { N } ( 0 , I )$ to $x _ { 0 }$ according to a timestep $t \in [ 0 , 1 ]$ . Following the flow matching paradigm [17, 7], $x _ { t }$ is defined as:

$$
\begin{array} { r } { x _ { t } = t x _ { 1 } + ( 1 - t ) x _ { 0 } . } \end{array}
$$

The training objective of the model is to predict the velocity $v _ { t }$ , thus, the loss function of the training process can be formulated as:

$$
L = \mathbb { E } _ { x _ { 0 } , x _ { 1 } , c _ { t x t } , t } \left. \left. u ( x _ { t } , c _ { t x t } , t ; \theta ) - v _ { t } \right. \right. ^ { 2 } ,
$$

where $c _ { t x t }$ is the text condition, $\theta$ is the model weights, $u$ is the predicted velocity and $v _ { t }$ is the ground truth velocity.

Figure 2: Method overview. The first row illustrates how to construct a Viewpoint map from a CubeMap or an Equirectangular Map. We begin by constructing subregions, using $\mathcal { F }$ as an example to create a pseudo-perspective region centered around it. Subsequently, we combine the four subregions to form a ViewPoint map. The second row shows the pipeline design: we first concatenate the noisy Viewpoint map, input video, and relevant mask along the channels dimension, and then employ a Pano-Perspective attention mechanism to learn how to maintain global spatial consistency while modeling fine-grained visual information.

# 3.2 ViewPoint Map

To maintain spatial continuity while reducing spatial distortion, we propose ViewPoint Map, a novel panorama representation that combines the advantages of ERP and CP. We first sample six cube faces from either an equirectangular map or a cubemap, namely $\mathcal { F } , \mathcal { R } , B , \mathcal { L } , \mathcal { U }$ , and $\mathcal { D }$ , which represent the front, right, back, left, up, and down faces, respectively. The four faces in the horizontal view, i.e., $\mathcal { F } , \mathcal { R } , B , \mathcal { L }$ , typically contain most of the visual content that people focus on. Therefore, we construct pseudo-perspective subregions centered around these four faces. As shown in the first row of Fig. 2, we select one face as the central face (assuming the side length of $a$ ), then diagonally dividing each of the four adjacent faces into four parts, and finally, the central face and its four adjacent parts are concatenated to form a square region with a side length $\mathrm { o f } \sqrt { 2 } a$ . This design makes the central face more spatially continuous with the four adjacent faces. For example, if $\mathcal { F }$ is the central face, then its four adjacent faces are $\mathcal { L } , \mathcal { R } , \mathcal { U }$ and $\mathcal { D }$ , located to the left, right, above, and below $\mathcal { L }$ , respectively. After obtaining the four subregions, we perform rotation and concatenation on them to further ensure that the center of the ViewPoint Map—the $\mathcal { D }$ face—is also continuous. To address the splitting of $\mathcal { U }$ , we project the semicircular region on the $\mathcal { U }$ face adjacent to the central face into an equilateral right triangle. Formulally, for any point $P ( r , \theta )$ on the semicircular region, where $r \in [ 0 , a ]$ and $\theta \in [ 0 , \pi ]$ , with $a$ being the diameter of the semicircle. The scale ratio is defined as:

$$
d ( \theta ) = \frac { a } { s i n \theta + | c o s \theta | } ,
$$

then the scaled radial coordinate $r ^ { * }$ is computed by:

$$
r ^ { * } = r \cdot { \frac { d ( \theta ) } { a } } .
$$

This design allows the $\mathcal { U }$ faces of the four subregions to have a small overlapping portion, thereby ensuring internal consistency of the entire $\mathcal { U }$ face.

# 3.3 Pano-Perspective Attention

ViewPoint Map offers global panorama information and effectively utilizes the inherent in-context generation capabilities [11] of diffusion models. To further accelerate convergence and exploit the priors of the base model, we propose a Pano-Perspective Attention mechanism. Specifically, PanoAttention is responsible for contextual learning to maintain spatial consistency, while PerspectiveAttention focuses on generating fine-grained visual information for each subregion. As shown in the second row of Fig. 2, we first concatenate the noisy Viewpoint Map, the projected input perspective video, and the associated mask along the channel dimension in the latent space. The shape of the concatenated features is (batch_size, channels, frames, height, width). After passing through the Pano Attention block, we reshape it to (4×batch_size, channels, frames, height/2, width/2) and feed it into the Perspective Attention for per-regional modeling. Each attention block consists of a self-attention layer, a cross-attention layer, and an FFN, the input prompt is integrated through the cross-attention mechanism.

# 3.4 Overlapping Fusion

Each subregion in a ViewPoint map has a partial spatial overlap with the two adjacent subregions. To achieve smoother transitions between subregions, we propose a gradient fusion mechanism. As shown in Fig. 3, the overlapping parts between two subregions form a regular rhombus, therefore we construct an overlapping fusion weight $W \in \mathbb { R } ^ { n \times n }$ where the values decay from the area near the central face to the edges.

Figure 3: Overlapping fusion. The four subregions partially overlap with each other, thus we propose a gradient fusion mechanism to interpolate the overlapping areas, thereby enhancing spatial consistency.

For each subregion $S _ { d } \in \mathbb { R } ^ { r \times r }$ , $r = 2 n$ , $d \in [ \mathcal { L } , \mathcal { F } , \mathcal { R } , B ]$ , the overlapping fusion process can be described by the following formulas:

$$
W _ { i , j } = \frac { i + j - 2 } { 2 ( n - 1 ) } , \quad i , j = 1 , 2 , \ldots , n
$$

where $i , j$ denote the row and column indices, respectively. Next, we define rotation. For a given matrix $A$ , we have:

$$
\begin{array} { r c l } { { } } & { { } } & { { R _ { 9 0 } ( A ) = A ^ { T } \cdot J , } } \\ { { } } & { { } } & { { } } \\ { { } } & { { } } & { { R _ { - 9 0 } ( A ) = J \cdot A ^ { T } , } } \\ { { } } & { { } } & { { } } \\ { { } } & { { } } & { { R _ { 1 8 0 } ( A ) = J \cdot A \cdot J , } } \end{array}
$$

where $J$ is the exchange matrix. Finally, for each subregion, we have:

$$
S _ { L _ { i , j } } = \left\{ \begin{array} { l l } { S _ { L _ { i , j } } \cdot R _ { 9 0 } ( W ) + R _ { - 9 0 } ( S _ { F } ) _ { i + n , j - n } \cdot R _ { - 9 0 } ( W ) , ( i , j ) \in [ 1 , n ] \times [ n + 1 , r ] } \\ { S _ { L _ { i , j } } \cdot R _ { - 9 0 } ( W ) + R _ { 9 0 } ( S _ { B } ) _ { i - n , j + n } \cdot R o t _ { 9 0 } ( W ) , ( i , j ) \in [ n + 1 , r ] \times [ 1 , n ] } \end{array} \right.
$$

$$
S _ { R _ { i , j } } = \left\{ \begin{array} { l l } { S _ { R _ { i , j } } \cdot R _ { 9 0 } ( W ) + R _ { 9 0 } ( S _ { F } ) _ { i + n , j - n } \cdot R _ { - 9 0 } ( W ) , ( i , j ) \in [ 1 , n ] \times [ n + 1 , r ] } \\ { S _ { R _ { i , j } } \cdot R _ { - 9 0 } ( W ) + R _ { - 9 0 } ( S _ { B } ) _ { i - n , j + n } \cdot R _ { 9 0 } ( W ) , ( i , j ) \in [ n + 1 , r ] \times [ 1 , n ] } \end{array} \right.
$$

$$
S _ { F _ { i , j } } = \left\{ \begin{array} { l l } { S _ { F _ { i , j } } \cdot W + R _ { 9 0 } ( S _ { L } ) _ { i + n , j + n } \cdot R _ { 1 8 0 } ( W ) , ( i , j ) \in [ 1 , n ] \times [ 1 , n ] } \\ { S _ { F _ { i , j } } \cdot R _ { 1 8 0 } ( W ) + R _ { - 9 0 } ( S _ { R } ) _ { i - n , j - n } \cdot W , ( i , j ) \in [ n + 1 , r ] \times [ n - 1 , 2 ] , } \end{array} \right.
$$

$$
S _ { B _ { i , j } } = \left\{ \begin{array} { l l } { S _ { B _ { i , j } } \cdot W + R _ { - 9 0 } ( S _ { L } ) _ { i + n , j + n } \cdot R _ { 1 8 0 } ( W ) , ( i , j ) \in [ 1 , n ] \times [ 1 , n ] } \\ { S _ { B _ { i , j } } \cdot R _ { 1 8 0 } ( W ) + R _ { 9 0 } ( S _ { R } ) _ { i - n , j - n } \cdot W , ( i , j ) \in [ n + 1 , r ] \times [ n + 1 , r ] } \end{array} \right.
$$

Note that we apply overlapping fusion to each subregion simultaneously, rather than in the order specified in the above formulas.

For the $\mathcal { U }$ face, we first project the triangles back into semicircles and transform the rhombus into a petal shape formed by the overlap of two circles. Finally, we use a similar fusion mechanism to fuse the overlapping of the four semicircles.

# 7.2 Methods Comparison

We compare our method with 360DVD [38], Follow-Your-Canvas [5], and Imagine360 [33] in terms of model complexity and inference-time latency on a single NVIDIA A800(80GB). As shown in Tab. 4, in the case of generating $5 1 2 \times 1 0 2 4 4 9$ -frame equirectangular videos (with the exception of 360DVD, which is limited to 16-frame video generation), our method demonstrates superior performance in terms of inference latency, model parameters, and peak VRAM consumption compared to prior approaches. Note that we follow the original settings of the compared methods. Among them, Follow-Your-Canvas [5] exhibits extremely long inference latency due to the progressive outpainting design. Imagine360 [33], on the other hand, shows significantly high model complexity and a large number of parameters, resulting from its dual-branch architecture. In contrast, our method achieves excellent model efficiency, generating high-quality results with significantly fewer computational resources.

Table 4: Comparison of computational resource usage with previous methods. Note that 360DVD only supports the generation of 16-frame videos, while the other three methods are evaluated in the 49-frame scenario.   
![](images/a95f7fd5993a0adf0ba89dc3961a972e811a0bc644fa9b3db940f1fe2f7418e4.jpg)
