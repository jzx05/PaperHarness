# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Pipeline of INSTANT4D. We use Deep Visual SLAM model and Unidepth [21] to obtain camera parameters, and metric depth. The metric depth would be further optimized to consistent video depth. After that we back project from consistent depth to get dense point cloud, further voxel filtered to sparse point cloud, as discussed in Section 3.2. Based on the 4d Gaussians Initialization, we can reconstruct a scene in 2 minutes. More details about optimization are described in Section 3.3.

## Method section

# 3 Method

Given an unconstrained video sequence $ { \boldsymbol { \nu } } ~ = ~ \{ I _ { i } \} _ { i = 1 } ^ { N }$ with resolution $H \times W$ , our goal is to estimate camera extrinsics $\hat { \mathbf { G } } _ { i } \in \mathrm { S E } ( 3 )$ , intrinsics $K \in \mathbb { R } ^ { 3 \times 3 }$ , and temporally consistent depth maps $\hat { D } = \{ \hat { D } _ { i } \} _ { i = 1 } ^ { N }$ . Leveraging these estimates, we reconstruct a dynamic 4D scene representation and render novel views in real-time from arbitrary viewpoints at given timestamps using Gaussian Splatting. Our pipeline is illustrated in Figure 2 We first briefly summarize the relevant background on deep visual SLAM and Gaussian Splatting (Section 3.1), before detailing our geometric initialization pipeline (Section 3.2) and optimization strategy (Section 3.3).

# 3.1 Preliminary

MegaSAM [12] extends the differentiable bundle adjustment framework from DROID-SLAM [30] to handle dynamic monocular videos. Specifically, (initialized by Depth Anything [41]), camera poses $\hat { \mathbf { G } } _ { i } \in \mathrm { S E } ( 3 )$ , and camera intrinsics represented by focal length $f$ (initialized by Unidepth [21]).

During optimization, MegaSAM jointly refines these parameters by iteratively minimizing the weighted reprojection residuals between predicted optical flow and rigidly computed flow from current estimates:

$$
{ \bf u } _ { i j } = \pi \left( \hat { \bf G } _ { i j } \circ \pi ^ { - 1 } ( { \bf p } _ { i } , \hat { \bf d } _ { i } , { \cal K } ^ { - 1 } ) , { \cal K } \right) ,
$$

where $\hat { \mathbf { G } } _ { i j }$ denotes the relative transformation from frame $i$ to frame $j$ , and $\pi ( \cdot )$ denotes the camera projection operation.

MegaSAM optimizes these parameters using the Levenberg–Marquardt (LM) algorithm:

$$
\left( \mathbf { J } ^ { \top } \mathbf { W } \mathbf { J } + \lambda \operatorname { d i a g } ( \mathbf { J } ^ { \top } \mathbf { W } \mathbf { J } ) \right) \boldsymbol { \Delta } = \mathbf { J } ^ { \top } \mathbf { W } \mathbf { r } ,
$$

where $\Delta = ( \Delta \mathbf { G } , \Delta \mathbf { d } , \Delta f ) ^ { \top }$ is the parameter update, $\mathbf { J }$ is the Jacobian of reprojection residuals $\mathbf { r }$ with respect to the parameters, and $\mathbf { W }$ is a diagonal weighting matrix derived from each frame pair. The damping factor $\lambda$ is adaptively predicted by the network during each iteration to stabilize optimization.

4D Gaussian Splatting [43] extends the explicit 3D Gaussian Splatting [6] to dynamic scenes by incorporating temporal dynamics into scene modeling. Specifically, a standard 3D Gaussian is parameterized by its mean position $\pmb { \mu } \in \mathbb { R } ^ { 3 }$ , covariance matrix $\Sigma \in \mathbb { R } ^ { 3 \times 3 }$ , and opacity $\alpha \in \mathbb { R }$ as follows:

$$
G ( \mathbf { p } , { \pmb \mu } , { \Sigma } , \alpha ) = \alpha \exp \left( - \frac { 1 } { 2 } ( { \bf p } - { \pmb \mu } ) ^ { \top } { \Sigma } ^ { - 1 } ( { \bf p } - { \pmb \mu } ) \right) .
$$

To represent a view- and time-dependent appearance, 4DGS employs a set of 4D sphericylindrical harmonics (SCH), constructed by combining 3D spherical harmonics (SH) with temporal Fourier basis functions:

$$
Z _ { n l } ^ { m } ( t , \theta , \phi ) = \cos \left( \frac { 2 \pi n } { T } t \right) Y _ { l } ^ { m } ( \theta , \phi ) ,
$$

where $Y _ { l } ^ { m }$ are the standard 3D spherical harmonics indexed by degree $l \geq 0$ and order $m$ with $- l \leq m \leq l$ , $n$ is the temporal frequency index, and $T$ denotes the temporal period.

# 3.2 Geometric Recovery

Back Projection on Consistent Depth Given the input image sequence $\nu$ , we first apply MegaSAM [12] to obtain estimates of camera extrinsics $\hat { \mathbf { G } } _ { i } \in \mathrm { S E } ( 3 )$ and intrinsics $K \in \mathbb { R } ^ { 3 \times 3 }$ . We then refine the initial monocular depth estimates to achieve temporally consistent depth maps $\hat { D } = \{ \hat { D } _ { i } \} _ { i = 1 } ^ { N }$ through an additional first-order optimization. Using these refined depths, we backproject each pixel coordinate $\mathbf { p } _ { i }$ from the image space into 3D world coordinates $\mathbf { X } _ { i } \in \mathbb { R } ^ { 3 }$ :

$$
{ \bf X } _ { i } = \hat { \bf G } _ { i } \circ \pi ^ { - 1 } ( { \bf p } _ { i } , \hat { D } _ { i } , K ^ { - 1 } ) ,
$$

where $\pi ^ { - 1 }$ denotes the back-projection of pixel $\mathbf { p } _ { i }$ (in homogeneous coordinates $\tilde { \mathbf { p } } _ { i }$ ) and depth $\hat { D } _ { i }$ into the camera frame, and $\hat { \mathbf { G } } _ { i }$ transforms the 3D point into the world coordinate frame. This procedure yields a dense colored point cloud representing the scene geometry. To handle variations in depth scale, particularly in outdoor scenes with unbounded regions (e.g., skies), we adaptively increase the voxel size $S _ { v }$ during subsequent grid pruning.

Motion Probability Estimation Separating dynamic foreground objects from the static background remains beneficial, as it allows us to efficiently allocate computational resources by representing the static background sparsely while preserving detailed granularity in dynamic regions. To this end, we leverage intermediate predictions from the deep visual SLAM pipeline’s low resolution motion probability map $\hat { m } \in \mathbb { R } ^ { \frac { H ^ { - } } { 8 } \times \frac { W } { 8 } }$ . to interpolate to a per-pixel motion probabilities. We then employ Otsu’s thresholding method [17] on these probability maps to generate binary masks that distinguish static from dynamic scene elements. Empirically, we observed that in sequences with large temporal sampling intervals, motion estimation can fail to reliably identify moving objects at the sequence boundaries (i.e., first and last frames). To mitigate this issue, we introduce synthetic pseudo-frames at both ends of the sequence, thereby improving motion consistency. Additional visualizations of our motion estimation procedure are provided in the supplementary materials.

Grid Pruning Back-projecting depth maps for a $5 1 2 \times 5 1 2$ video sequence of four seconds (30 FPS) yields $\sim 3 0 \mathbf { M }$ raw 3D points. To eliminate redundancy and resolve self-occlusions, we partition the world space into a regular voxel grid and retain only the centroid of points within each occupied voxel. The edge length is adapted to the scene scale,

$$
S _ { v } = \lambda _ { s } \cdot \frac { 1 } { N } \sum _ { i = 1 } ^ { N } \frac { \hat { D } _ { i } } { \hat { f } } ,
$$

where $\hat { D } _ { i }$ is the mean depth of the frame $i$ , $\hat { f }$ the estimated focal length, $N$ the number of frames, and $\lambda _ { s }$ a user-defined scale factor. Each 3D point is assigned to a voxel by integer division with $S _ { v }$ ; points in the same cell are aggregated via a hash-map and replaced by their centroid, while other attributes other than position, such as color, timestamp, time scale $s _ { t }$ , and motion probability $\hat { m }$ are averaged. Voxels with insufficient support are discarded as outliers to suppress noise.

In the NVIIDA Dynamic Scene benchmark [45], this pruning reduces the model’s memory footprint from $1 0 . 7 \mathrm { G B }$ to 0.83 GB $( 9 2 \% )$ , reduces the training time from 181 s to $4 2 s$ $4 \times$ speed-up), and improves rendering performance from 154 FPS to 981 FPS (see Table 2). With the resulting compact geometric priors, we can reduce the need of the densification stage conventionally applied by 3D Gaussian Splatting [6].

# 3.3 Optimization

Motion Modeling Once 3D positions and RGB colors are acquired, we optimize the remaining Gaussian attributes such as rotation $r$ , scaling $s$ , opacity $o$ , and motion $m$ with a lightweight 4D Gaussian formulation. Each Gaussian is described by a 4D mean $\pmb { \mu } = ( \mu _ { x } , \mu _ { y } , \pmb { \mu } _ { z } , \mp \mu _ { t } ) ^ { \top } \in \mathbb { R } ^ { 4 }$ , a diagonal scale vector $\mathbf { s } = ( s _ { x y z } , s _ { t } ) ^ { \top }$ , a scalar opacity $\alpha$ , and a rotation matrix $R \in \mathbb { R } ^ { 4 \times 4 }$ . Unlike prior 4DGS [43] work that relies on two entangled quaternions and high-order SCH, we model the Gaussian’s appearance with simple RGB value, rather than a high-order spherical harmonious function. The simple design cuts the per-Gaussian parameter count by over $60 \%$ and empirically lessens over-fitting in monocular settings.

We condition a multivariate 4D Gaussian primitive towards a 3D Gaussian primitive at timestamp $t$ during the rendering time, which can be formulated as follows:

$$
\begin{array} { r l } & { \pmb { \mu } _ { x y z | t } = \pmb { \mu } _ { 1 : 3 } + \sum _ { 1 : 3 , 4 } \sum _ { 4 , 4 } ^ { - 1 } ( t - \mu _ { 4 } ) , } \\ & { \sum _ { x y z | t } = \sum _ { 1 : 3 , 1 : 3 } - \sum _ { 1 : 3 , 4 } \sum _ { 4 , 4 } ^ { - 1 } \sum _ { 4 , 1 : 3 } , } \end{array}
$$

where $\Sigma \in \mathbb { R } ^ { 4 \times 4 }$ is the full covariance matrix. This conditioned form encodes continuous motion without explicit trajectory storage.

Isotropic Gaussian Although anisotropic Gaussians can model fine-grained shape details, their additional degrees of freedom frequently destabilize optimization in monocular scenarios. Inspired by Gaussian Marbles [28], we therefore adopt an isotropic variant: the orientation matrix is fixed to the identity $R = I ,$ , and the covariance is parameterized by two scalars, one shared spatial scale $s _ { x y z }$ and one temporal scale $s _ { t }$ . This compact parameterization improves numerical stability, reduces memory usage, and acts as an implicit regularizer. As evidenced in Table 4, the isotropic model delivers higher robustness without sacrificing rendering quality.

Figure 3: Visual comparison on the NVIDIA dataset. [45]

Table 1: Quantitative comparison of efficiency and visual quality on NVIDIA dataset following [13]. $^ { * 1 }$ : Our implementation on the same server by replacing the calibration method (COLMAP) from the original paper with Visual SLAM for fair comparison.

Motion-Aware Gaussian In monocular 4DGS primitive modeling, static background primitives can vanish once they leave the camera frustum unless they are explicitly distinguished from moving objects. We apply the mask obtained from 3.2.

To make our 4D primitive aware of underlying motion in the monocular dynamic scene. Considering opacity $\boldsymbol { o } _ { t } = \overset { \cdot } { o } \times \mathcal { N } ( t , \mu _ { 4 } , \Sigma _ { 4 , 4 } )$ and Equation 7, we can find that in the case of our isotropic Gaussians, the temporal scaling $s _ { t }$ would be the only term in the covariance affect the Gaussian attribute related with time.

$$
\Sigma _ { 4 , 4 } = s _ { t } \times s _ { t }
$$

Therefore, by explicitly setting $s _ { t }$ higher for the static region, those Gaussians that should remain in the 4D space will not disappear. Those dynamic Gaussians will change their position and scaling according to the deviation of timestamp $t$ . During rendering, Gaussians farther away from the timestamp $t$ will be culled if their opacity $o _ { t } = o \mathcal { N } ( t ; \mu _ { 4 } , \Sigma _ { 4 , 4 } )$ falls below a threshold.

# B Methods Detail& Ablation Analysis

# B.1 Runtime Analysis

Table A1 reports a fine–grained runtime and memory profile of the entire pipeline. The experiment is conducted on a single A6000 GPU with an 82-frame input video of $8 5 4 \times 4 8 0$ resolution. We report the breakdown of our model’s running time. The whole end-to-end training finishes in 6 minutes after which the model renders at 247 FPS in real time. The proposed grid pruning only takes less than 3 seconds and overall optimization process only takes less than 4 GB memory, which showcase that our design is less redundant and light-weighted.
