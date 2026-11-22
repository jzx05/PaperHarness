# 4.2 4DGS-1K for Fast Dynamic Scene Rendering

## Figure caption (what the figure must convey)

Figure 3: Overview of 4DGS-1K. (a) We first calculate the spatial-temporal variation score for each 4D Gaussian on training views, to prune Gaussians with short lifespan (The Red Gaussian). (b) The temporal filter is introduced to filter out inactive Gaussians before the rendering process to alleviate suboptimal rendering speed. At a given timestamp $t$ , the set of Gaussians participating in rendering is derived from the two adjacent key-frames, $t _ { 0 }$ and $t _ { 0 + \Delta _ { t } }$ .

## Method section

# 4.2 4DGS-1K for Fast Dynamic Scene Rendering

Building on the analysis above, we introduce 4DGS-1K, a suite of compression techniques specifically designed for 4DGS to eliminate redundant Gaussians. As shown in Figure 3, this process involves two key steps. First, we identify and globally prune unimportant Gaussians with low Spatial-Temporal Variation Score in Section 4.2.1. Second, we apply local pruning using a temporal filter to inactive Gaussians that are not needed at each timestep in Section 4.2.2.

# 4.2.1 Pruning with Spatial-Temporal Variation Score

We first prune unimportant 4D Gaussians to improve efficiency. Like 3DGS, we remove those that have a low impact on rendered pixels. Besides, we additionally remove short-lifespan Gaussians—those that persist only briefly over time. To achieve this, we introduce a novel spatial-temporal variation score as the pruning criterion for 4DGS. It is composed of two parts, spatial score that measures the Gaussians contributions to the pixels in rendering, and temporal score considering the lifespan of Gaussians.

Spatial score. Inspired by the previous method [30, 31] and $\alpha$ -blending in 3DGS [16], we define the spatial score by aggregating the ray contribution of Gaussian $g _ { i }$ along all rays $r$ across all input images at a given timestamp. It can accurately capture the contribution of each Gaussian to one pixel. Consequently, the spatial contribution score $\mathcal { S } ^ { S }$ is obtained by traversing all pixels:

$$
\mathcal { S } _ { i } ^ { S } = \sum _ { k = 1 } ^ { N H W } \alpha _ { i } \prod _ { j = 1 } ^ { i - 1 } ( 1 - \alpha _ { j } )
$$

where $_ \mathrm { N }$ denotes the number of training views, $_ \mathrm { H }$ , W denote the height and width of the images, and $\begin{array} { r } { \alpha _ { i } \prod _ { j = 1 } ^ { i - 1 } ( 1 - \alpha _ { j } ) } \end{array}$ reflects the contribution of $i ^ { t h }$ Gaussian to the final color of all pixels according to the alpha composition in eq. (2).

Temporal score. It is expected to assign a higher temporal score to Gaussians with a longer lifespan. To quantify this, we compute the second derivative of temporal opacity function $p _ { i } ( t )$ defined in eq. (3). The second derivative $p _ { i } ^ { ( 2 ) } ( t )$ is computed as

$$
p _ { i } ^ { ( 2 ) } ( t ) = ( \frac { ( t - \mu _ { t } ) ^ { 2 } } { \Sigma _ { t } ^ { 2 } } - \frac { 1 } { \Sigma _ { t } } ) p _ { i } ( t )
$$

Intuitively, large second derivative magnitude corresponds to unstable, short-lived Gaussians, while low second derivative indicates smooth, persistent ones.

Moreover, since the second derivative spans the real number domain $\mathbb { R }$ , we apply tanh function to map it to the interval $( 0 , 1 )$ . Consequently, the score for opacity variation, ${ \mathcal { S } } _ { i } ^ { \hat { T } \hat { V } }$ , of each Gaussian $g _ { i , t }$ is expressed as:

$$
\mathcal { S } _ { i } ^ { T V } = \sum _ { t = 0 } ^ { T } \frac { 1 } { 0 . 5 \cdot \operatorname { t a n h } ( \left| p _ { i } ^ { ( 2 ) } ( t ) \right| ) + 0 . 5 } .
$$

In addition to the opacity range rate, the volume of 4D Gaussians is necessary to be considered, as described in eq. (1). The volume should be normalized following the method in [30], denoted as $\gamma ( S ^ { 4 D } ) = N o \dot { r } m ( V ( S ^ { 4 D } ) )$ . Therefore, the final temporal score $\breve { S } _ { i } ^ { T } = S _ { i } ^ { T V } \gamma ( S _ { i } ^ { 4 D } )$

Finally, by aggregating both spatial and temporal score, the spatial-temporal variation score $s _ { i }$ can be written as:

$$
\boldsymbol { S _ { i } } = \sum _ { t = 0 } ^ { T } \boldsymbol { S _ { i } ^ { T } } \boldsymbol { S _ { i } ^ { S } }
$$

Pruning. All 4D Gaussians are ranked based on their spatial-temporal variation score $s _ { i }$ , and Gaussians with lower scores are pruned to reduce the storage burden of 4DGS [1]. The remaining Gaussians are optimized over a set number of iterations to compensate for minor losses resulting from pruning.

# 4.2.2 Fast rendering with temporal filtering

Our analysis reveals that inactive Gaussians induces unnecessary computations in 4DGS, significantly slowing down rendering. To address this issue, we introduce a temporal filter that dynamically selects active Gaussians. We observed that active Gaussians in adjacent frames overlap considerably (as detailed in Section 4.1), which allows us to share their corresponding masks across a window of frames.

Key-frame based Temporal Filtering. Based on this observation, we design a key-frame based temporal filtering for active Gaussians. We select sparse key-frames at even intervals and share their masks with surrounding frames.

Specifically, we select a list of key-frame timestamps $\{ t _ { i } \} _ { i = 0 } ^ { T }$ , where $T$ depends on the chosen interval $\Delta _ { t }$ . For each $t _ { i }$ , we render the images from all training views at current timestamp and calculate the visibility list $\{ m _ { i , j } \} _ { j = 1 } ^ { N }$ , where $m _ { i , j }$ is the visibility mask obtained by eq. (2) from the $j ^ { t h }$ training viewpoint at timestamp $t _ { i }$ and $N$ is the number of training views at current timestamp. The final set of active Gaussian masks is given by nSNj=1 mi,joTi=0.

Table 1: Quantitative comparisons on the Neural 3D Video Dataset.   
1 The metrics of the model are tested without “coffee martini” and the resolution is set to $1 0 2 4 \times 7 6 8$ . 2 The retrained model from the official implementation.

Table 2: Quantitative comparisons on the D-NeRF Dataset.   
1 The retrained model from the official implementation.

Filter based Rendering. To render the images from any viewpoint at a given timestamp $t _ { t e s t }$ , we   
consider its two nearest key-frames, denoted considering the Gaussians marked by mask $t _ { l }$ $t _ { r }$ we perform rasterization while only. This method explicitly filters out $\left\{ \bigcup _ { j = 1 } ^ { N } m _ { i , j } \right\} _ { i = l , r }$   
inactive Gaussians to speed up rendering.

Note that using long intervals may overlook some Gaussians, reducing rendering quality. Therefore, we fine-tune Gaussians recorded by the masks to compensate for losses.
