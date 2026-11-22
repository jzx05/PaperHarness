# 3 Methods

## Figure caption (what the figure must convey)

Figure 2: The overall pipeline of ComGS framework. (a) The reconstruction process starts from the first frame initialized using vanilla 3DGS [17]. Subsequent frames are organized into groups of frames (GoFs). For non-key frames, (b) we begin with a motion-sensitive keypoint selection using a viewspace gradient difference strategy, (c) and utilizes an adaptive motion-driven mechanism to control neighboring points motion. For key frames, (d) an error-aware correction strategy is introduced to mitigate the error accumulation across frames.

## Method section

# 3 Methods

Our goal is to reconstruct and transmit FVV in a storage-efficient and streaming manner. To achieve it, we propose a Compact Gaussian Streaming (ComGS) framework for online FVV reconstruction, as illustrated in Fig. 2. First, ComGS begins with a motion-sensitivity keypoint selection using a viewspace gradient difference, ensuring subsequent motion control learning (Sec. 3.2). Second, we develop an adaptive motion-driven mechanism that applies a spatial influence field to control neighboring point motion (Sec. 3.3). Third, we devise an error-aware correction strategy for key frame reconstruction to mitigate error accumulation brought by non-rigid motion and novel objects emergence in online reconstruction (Sec. 3.4). Finally, we introduce our compression techniques and optimization process in Sec. 3.5.

# 3.1 Preliminary

3DGS [17] models a 3D scene as a large amount of anisotropic 3D Gaussian points in world space as an explicit representation. The central position and geometric shape of each Gaussian point $i$ in world space are defined by a mean vector $\mu _ { i }$ and covariance matrix $\Sigma _ { i }$ , mathematically represented as:

$$
G _ { i } ( x ) = \exp ( - \frac { 1 } { 2 } ( { \bf x } - { \mu } _ { i } ) ^ { T } \Sigma _ { i } ^ { - 1 } ( { \bf x } - { \mu } _ { i } ) )
$$

For differentiable optimization, the covariance matrix $\Sigma _ { i }$ is decoupled into a scaling matrix $S _ { i }$ and a rotation matrix $R _ { i }$ . Each Gaussian point is characterized by its color $c _ { i }$ and opacity $\sigma _ { i }$ . For novel view synthesis, the covariance matrix ${ \boldsymbol { \Sigma } } _ { i } ^ { ' }$ in camera coordinate is given as:

$$
\boldsymbol { \Sigma } _ { i } ^ { ' } = \mathbf { J } \mathbf { W } \boldsymbol { \Sigma } _ { i } \mathbf { W } ^ { T } \mathbf { J } ^ { T }
$$

where $\mathbf { J }$ is the Jacobian of the affine approximation of the perspective projection and $\mathbf { W }$ represents the view transformation matrix mapping world coordinates.

During rendering, the Gaussian points are initially projected into viewing plane, and the final color $C$ can be obtained by $\alpha$ -blending of the $N$ ordered 3D Gaussian points overlapping the pixel as:

$$
C = \sum _ { i = 1 } ^ { N } c _ { i } \alpha _ { i } \prod _ { j = 1 } ^ { i - 1 } ( 1 - \alpha _ { j } ) \ /
$$

where $\alpha _ { i }$ represents the blending weight of the $i ^ { t h }$ Gaussian point.

# 3.2 Motion-Sensitive Keypoint Selection

Establishing an effective keypoint-driven motion representation necessitates to select appropriate keypoints. Considering motion locality, keypoints should be located in motion regions, which avoids redundant modeling in static areas and enables accurate modeling of complex motions

Thus, inspired by [13], we propose a motion-sensitive keypoint selection based on viewspace gradient difference (Fig. 2 (b)). The core idea is to identify the dynamic Gaussian by the gradient change of rendering loss in inter-frames, and based on the gradient values, the $k$ Gaussian points with the largest gradient are selected as keypoints. Specifically, following the gradient computation in 3DGS [17], we compute gradients using the previous Gaussian positions $p _ { t - 1 }$ , the rendered images $\hat { I } _ { t - 1 }$ , the reconstruction loss $\mathcal { L } _ { r e c o n }$ , and the ground-truth images $I _ { t - 1 }$ and $I _ { t }$ :

$$
\mathcal { G } _ { t - 1 } = \frac { \partial \mathcal { L } _ { r e c o n } ^ { t - 1 } } { \partial p _ { t - 1 } } , \mathcal { L } _ { r e c o n } ^ { t - 1 } = \mathcal { L } _ { r e c o n } ( \hat { I } _ { t - 1 } , I _ { t - 1 } )
$$

$$
\mathcal { G } _ { t } = \frac { \partial \mathcal { L } _ { r e c o n } ^ { t } } { \partial p _ { t - 1 } } , \mathcal { L } _ { r e c o n } ^ { t } = \mathcal { L } _ { r e c o n } ( \hat { I } _ { t - 1 } , I _ { t } )
$$

Dynamic significance scores $\Delta \mathcal { G } _ { t } \in \mathbb { R } ^ { N }$ ( $N$ is the number of Gaussians) were calculated by means of absolute values of gradient differences:

$$
\Delta \mathcal { G } _ { t } = \frac { 1 } { V } \sum _ { v = 1 } ^ { V } | \mathcal { G } _ { t } ^ { ( v ) } - \mathcal { G } _ { t - 1 } ^ { ( v ) } |
$$

where $V$ is the number of the training viewpoints. Finally, we select the top $k$ high dynamic significance scores from all Gaussian points as keypoints $\textstyle { \boldsymbol { \mathcal { K } } } _ { t }$ at timestamp $t$ . Selecting the top- $k$ Gaussian points with the highest dynamic scores not only identifies those located in motion regions, but also naturally allocates more keypoints to the areas with complex motion, facilitating more accurate modeling of such regions.

In this paper, for a balance of training efficiency and reconstructed quality, we set $k = 2 0 0$ .

# 3.3 Adaptive Motion-Driven Mechanism

Equipped with the selected keypoints $\textstyle { \mathcal { K } } _ { t }$ at current timestep, the next step is to determine which neighboring points are controlled by these keypoints, and apply their transformations to drive the motion of the controlled neighboring points. Previous works [15, 16] employ $\mathbf { k }$ -nearest neighbor (KNN) [29] search to predict the motion of each Gaussian points, showing advanced results in monocular synthetic video reconstruction, but they do not fully consider unnecessary modeling in static region and motion scale difference, which leads to computational redundancy and inaccurate representation.

In contrast, we propose an adaptive motion-driven mechanism that enables each keypoint to drive neighboring points through a spatial influence field, as illustrated Fig. 2 (c). Specifically, motivated by [17], for each keypoints $\mathcal { K } _ { t } ^ { i }$ at $t$ timestep, we initialize a quaternion $q _ { a d a p } ^ { i } \in \mathbb { R } ^ { 4 }$ and a scaling vector siadap $s _ { a d a p } ^ { i } \in \mathbb { R } ^ { 3 }$ to compute the spatial influence field $\Sigma _ { a d a p } ^ { i } \in \mathbb { R } ^ { 3 \times 3 }$ . For a neighboring Gaussian point $G _ { j }$ with position $\mu _ { j }$ , its distance to keypoint $\mathcal { K } _ { t } ^ { i }$ is given by $d _ { i j } = \mu _ { j } - \mu _ { K _ { t } ^ { i } }$ . The influence weight is then computed as:

$$
w _ { i j } = \exp \left( - \frac { 1 } { 2 } d _ { i j } ^ { \top } ( \Sigma _ { a d a p } ^ { i } ) ^ { - 1 } d _ { i j } \right)
$$

If $w _ { i j }$ exceeds a predefined threshold $\tau _ { a d a p }$ , the Gaussian $G _ { j }$ is considered to be controlled by keypoint $\mathcal { K } _ { t } ^ { i }$ :

$$
\mathcal { C } _ { t } ^ { i } = \{ G _ { j } \ | \ w _ { i j } \geq \tau _ { a d a p } \}
$$

where $ { \mathcal { C } } _ { t } ^ { i }$ denotes the set of Gaussian points controlled by keypoint $\mathcal { K } _ { t } ^ { i }$

To model motion, each keypoint $\mathcal { K } _ { t } ^ { i }$ is further assigned a learnable translation offset $\Delta \mu _ { K _ { t } ^ { i } } \in \mathbb { R } ^ { 3 }$ and a rotation represented by a quaternion $\Delta q _ { K _ { t } ^ { i } } \in \mathbb { R } ^ { 4 }$ . For a Gaussian $G _ { j }$ controlled by multiple keypoints $\{ \mathcal { K } _ { t } ^ { i } \} _ { i \in \mathcal { T } _ { t } ^ { j } }$ , its overall motion is computed by aggregating the motions of its associated keypoints, weighted by their influence scores $w _ { i j }$ :

$$
\Delta \mu _ { t } ^ { j } = \sum _ { i \in \mathcal { I } _ { t } ^ { j } } w _ { i j } \cdot \Delta \mu _ { K _ { t } ^ { i } } , \quad \Delta q _ { t } ^ { j } = \sum _ { i \in \mathcal { I } _ { t } ^ { j } } w _ { i j } \cdot \Delta q _ { K _ { t } ^ { i } }
$$

where $\Delta \mu _ { t } ^ { j }$ and $\Delta q _ { t } ^ { j }$ indicate the transformation of Gaussian $j$ at $t$ timestep, and $\boldsymbol { \mathcal { T } } _ { t } ^ { j }$ represents the set of keypoints that control the motion of Gaussian $j$ .

By leveraging a compact set of keypoints with spatial influence fields, our method enables accurate and efficient control of Gaussian motions at each frame. Since Gaussians share motion attributes through keypoints, only 14 parameters per keypoint are required, significantly reducing storage demands and mitigating data redundancy.

# 3.4 Error-Aware Corrector

By using keypoints to drive scene motion, we model the transformation of Gaussian points from the previous frame to the current frame with an extremely compact parameters. Nevertheless, keypointbased motion controlling only supports to represent rigid motion effectively and faces challenge to handle non-rigid motion and novel objects emergence, which results in error accumulation across frames.

A straightforward solution to mitigate error accumulation and ensure accurate long-term FVV representations is to separate the video into frame groups and update the attributes of all Gaussian points at key frames. However, this strategy would lead to a substantial of unnecessary parameters updating, since most of parameters are already correctly representing the scene and do not require modification. To mitigate error accumulation in a compact and efficient manner, we propose an erroraware corrector strategy that only finetunes the Gaussian points with detected errors, significantly decreasing storage demands and promoting more accurate scene reconstruction, as illustrated in Fig. 2 (d).

Specifically, given a video sequence, we select a key frame every $s$ frames, forming the key frame sequence $\{ f _ { s } , f _ { 2 s } , \ldots , f _ { n s } \}$ , as shown in Fig. 2 (a). Note that in this paper, key frames are used for error correction, and only the first frame of the video sequence is independently reconstructed. The remaining frames are reconstructed by keypoints driven. During key frame reconstruction, given the attributes of a Gaussian point at previous timestep $\theta _ { i } ^ { t - 1 } : ( \mu _ { i } ^ { \bar { t } - 1 } , q _ { i } ^ { t - 1 } , s _ { i } ^ { t - 1 } , \sigma _ { i } ^ { t - 1 } , c _ { i } ^ { t - 1 } )$ we introduce a set of learnable parameters $\bar { \Delta } \theta _ { i } ^ { t }$ to model the attribute residuals. To identify which Gaussian points require correction, we predict a learnable mask $m _ { i }$ for each point. A sigmoid function is used to map $m _ { i }$ to the range $( 0 , 1 )$ , which refers as a soft mask:

$$
m _ { i } ^ { s o f t } = S i g m o i d ( m _ { i } ) , m _ { i } ^ { s o f t } \in ( 0 , 1 )
$$

Similar to [20, 21], the soft mask is binarized into a hard mask using a predefined threshold $\phi _ { t h r e s }$ where the non-differentiable binarization is handled with the straight-through estimator (STE) to enable gradient flow, represented as:

$$
m _ { i } ^ { h a r d } = s g ( \mathbb { 1 } ( m _ { i } ^ { s o f t } > \phi _ { t h r e s } ) - m _ { i } ^ { s o f t } ) + m _ { i } ^ { s o f t } , m _ { i } ^ { h a r d } \in \{ 0 , 1 \}
$$

Table 1: Quantitative comparisons on Neural 3D Video (N3DV) [1] and MeetRoom datasets [37].   
where 1 is the indicator function and $s g$ indicates the stop gradient operation. Then, the $m _ { i } ^ { h a r d }$ is applied to the attribute residuals before rendering, followed as:

$$
\boldsymbol { \theta } _ { i } ^ { t } = \boldsymbol { \theta } _ { i } ^ { t - 1 } + m _ { i } ^ { h a r d } \Delta \boldsymbol { \theta } _ { i } ^ { t }
$$

Meanwhile, we define a optimized function to regulate the perceptual error while encouraging sparse residual updates:

$$
\mathcal { L } _ { e r r o r } = \frac { 1 } { N } \sum _ { i } m _ { i } ^ { s o f t }
$$

where $N$ is the number of all Gaussian points. After optimization for the current key frame, only the attribute residuals $\hat { \Delta { \theta } } ^ { t } = \{ \Delta \theta _ { i } ^ { t } | m _ { i } ^ { h a r d } = 1 \}$ and the hard mask set $\mathcal { M } ^ { h a r d } = \{ m _ { i } ^ { h a r d } | i = 1 , 2 , . . . , N \}$ need to be stored and transmitted, minimizing the required data redundancy and transmission overhead.

# 3.5 Optimization and Compression

For the first frame optimization, we employ COLMAP [50] to generate the initial point cloud and follow the pipeline of 3DGStream [2]. The optimization for both the first frame and non-key frames is supervised by the reconstruction loss $\mathcal { L } _ { r e c o n }$ , which is composed by an $L _ { 1 }$ -norm loss $\mathcal { L } _ { 1 }$ and a D-SSIM loss $\not { L } _ { D - S S I M }$ [51]:

$$
\mathcal { L } _ { r e c o n } = ( 1 - \lambda _ { D - S S I M } ) \mathcal { L } _ { 1 } + \lambda _ { D - S S I M } \mathcal { L } _ { D - S S I M }
$$

For key frame optimization, we minimize a combined loss consisting of $\mathcal { L } _ { r e c o n }$ and $\mathcal { L } _ { e r r o r } $

$$
\mathcal { L } _ { t o t a l } = \mathcal { L } _ { r e c o n } + \lambda _ { e r r o r } \mathcal { L } _ { e r r o r }
$$

where $\lambda _ { e r r o r }$ controls the degree of error awareness, thereby balancing reconstruction quality and memory efficiency. We set $\lambda _ { D - S S I M } = 0 . 2$ and $\lambda _ { e r r o r } = 0 . 0 0 1$ in this paper.

After optimization, the initialized Gaussians $\theta ^ { 0 }$ and the residuals $\hat { \Delta \theta ^ { t } }$ for key frame error correction are further compressed through quantization and entropy coding, enabling compact storage without performance degradation. More details are provided in the Appendix.
