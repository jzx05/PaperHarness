# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview. Given a video sequence, TrackingWorld first generates dense 2D tracking results that are capable of capturing newly emerging objects in the scene. These 2D trajectories are then fed into an optimization-based framework to transform them into a world-centric 3D space. Specifically, we begin by estimating the initial camera poses for each frame at the clip level. We then perform dynamic background refinement to exclude potentially dynamic regions and refine the camera poses. Based on the optimized poses, we finally reconstruct the trajectories of all dynamic regions.

## Method section

# 3 Method

# 3.1 Overview

Given a video consisting of $T$ frames $\{ \mathbf { I } _ { t } \in \mathbb { R } ^ { \mathrm { H } \times \mathrm { W } \times 3 } \mid t = 1 , \dots , T \}$ , the goal of TrackingWorld is to estimate the corresponding dense 3D trajectories (3D tracks) $\{ \mathbf { \bar { T } } _ { t } \in \mathbb { R } ^ { \mathbf { M } _ { t } \times 3 } \mid t = 1 , \cdot \cdot \cdot , T \}$ of almost all pixels, where $\mathrm { M } _ { t }$ denotes the number of tracked points at timestep $t$ , along with the camera poses $\{ \pi _ { t } \in \mathbb { R } ^ { 3 \times 4 } | t = 1 , . . . , T \}$ . Our proposed TrackingWorld framework, illustrated in Fig. 2, achieves this through two main components: first, generating dense 2D tracking results that are capable of following nearly every object in the scene; second, back-projecting these dense 2D tracking results into a world-centric 3D space.

Preprocessing with vision foundation models. For the monocular video, we first preprocess it with a 2D tracking model, a foreground dynamic mask estimation module, and a monocular depth estimation module to get a set of 2D tracks, dynamic masks, and depth maps for all frames. For the 2D tracking model, we choose the CoTrackerV3 [1] or the 2D tracking part of DELTA [4]. For the dynamic mask estimation method, we follow Uni4D [24] to apply VLM [41] and GroundingSAM [42, 43] to segment out foreground dynamic objects. Alternatively, we could also choose the SegmentAnyMotion [44] to get dynamic masks. For the depth estimation, we choose UniDepth [23]. Note that all these predictions are not required to be accurate, and we may also adopt other foundation models for this purpose.

# 3.2 Dense 2D Tracking for Every Pixel

In this section, our target is to achieve dense 2D tracking of almost any pixels in the video. We achieve this through two modules: First, we lift the input sparse 2D tracks for a frame to dense 2D tracks; Second, we repeat tracking on every frame and eliminate the overlapped redundant 2D tracks.

Sparse to dense tracks. Given the sparse 2D tracks $\mathbf { P } _ { \mathrm { s p a r s e } } \in \mathbb { R } ^ { ( \frac { H } { s } \times \frac { W } { s } ) \times T \times 2 }$ for a specific frame, this module aims to lift the sparse 2D tracks to dense 2D tracks $\mathbf { P } _ { \mathrm { d e n s e } } \in \mathbb { R } ^ { ( H \times W ) \times T \times 2 }$ . $s$ means the downsampled factor. We achieve this by utilizing the upsampler module of DELTA [4]. The upsampler module takes the sparse tracks $\mathbf { P } _ { \mathrm { s p a r s e } }$ and features defined on the sparse 2D tracks $\mathbf { F } _ { \mathrm { s p a r s e } } \in \mathbb { R } ^ { \frac { H } { s } \times \frac { W } { s } \times T \times C } .$ , where $C$ is the feature dimension, as inputs and predicts a weight matrix $\mathbf { W } \in \mathbb { R } ^ { ( \frac { H } { s } \times \frac { W } { s } ) \times ( H \times W ) }$ . Then, the upsampled dense 2D tracks are

$$
\mathbf { P } _ { \mathrm { d e n s e } } = \mathbf { W } ^ { T } \mathbf { P } _ { \mathrm { s p a r s e } } ,
$$

where W actually only correlates a dense track in $\mathbf { P } _ { \mathrm { d e n s e } }$ with its neighboring 2D tracks in $\mathbf { P } _ { \mathrm { s p a r s e } }$ . We find that this upsampler module is not only compatible with DELTA’s 2D tracks but also generalizes to arbitrary 2D tracks, so we adopt it here to upsample the arbitrary input sparse 2D tracks into dense 2D tracks for a specific frame.

Tracking every frame. Based on the above upsampler, we further enable tracking of almost all pixels of all frames. To achieve this, we conduct 2D tracking and the sparse-to-dense upsampling on all frames in the video. However, this leads to a large redundancy on the tracking points because most regions are already seen in the previous frames, while only a few regions are new. To avoid wasting computation on these redundant 2D tracks in the subsequent computation, if a pixel resides near the tracking trajectory of arbitrary visible previous 2D tracks, then we discard the pixel. More details can be found in A.6 of the supplementary material.

# 3.3 Lifting 2D Tracks to World-centric 3D Tracks

In this module, we will estimate the camera poses of all frames and lift the dense 2D tracks estimated by the previous section to 3D tracks in the world-centric coordinate system. We achieve this through the following three steps: First, we utilize the input estimated coarse dynamic masks and estimate the camera poses using only the coarse static regions. However, the dynamic masks are usually not accurate enough, and some dynamic objects in the background still remain. Second, we utilize an as-static-as-possible constraint to further improve the camera pose estimation and find out the dynamic objects in the background. Finally, we transform all 2D tracks within the dynamic regions into 3D tracks in the world-centric coordinate system.

Initial camera pose estimation. In this step, we want to estimate per-frame camera poses $\{ \pi _ { t } \in$ $\mathrm { S E ( 3 ) } \}$ from the 2D tracks on static regions and the estimated depth maps. We first utilize the input dynamic foreground masks to select 2D tracks $\mathbf { P } _ { \mathrm { s t a t i c } } \in \mathbb { R } ^ { N _ { \mathrm { s t a t i c } } \times T \times 2 }$ on these static regions. Then, for each static 2D track, we unproject its location at timestep $t _ { 1 }$ into the 3D space using the monocular depth map $\mathbf { D } _ { \mathrm { s t a t i c } } \in \mathbb { R } ^ { N _ { \mathrm { s t a t i c } } \times \mathbf { \dot { T } } \times \mathbf { \dot { 1 } } }$ . The resulting 3D points are subsequently reprojected into the image plane at timestep $t _ { 2 }$ using the camera poses. Then, we define the projection loss to optimize the camera poses

$$
\mathcal { L } _ { \mathrm { p r o j } } = \sum _ { i } ^ { N _ { \mathrm { i n t e s } } } \sum _ { t _ { 1 } } ^ { T } \sum _ { t _ { 2 } } ^ { T } \Vert \pi _ { t _ { 2 } } \pi _ { t _ { 1 } } ^ { - 1 } \big ( \mathbf { P } _ { \mathrm { s t a i c } } ( i , t _ { 1 } ) , \mathbf { D } _ { \mathrm { s t a i c } } ( i , t _ { 1 } ) \big ) - \mathbf { P } _ { \mathrm { s t a i c } } ( i , t _ { 2 } ) \Vert _ { 2 } ^ { 2 } ,
$$

where $\pi _ { t } ( \cdot )$ means project with the camera pose on timestep $t$ , and $\mathbf { P } _ { \mathrm { s t a t i c } } ( i , t ) \in \mathbb { R } ^ { 2 }$ means the position of the $i$ -th static 2D track on timestep $t$ , $\mathbf { D } _ { \mathrm { s t a t i c } } ( i , t )$ means the depth value for the $i$ -th static point on time step $t$ , and $N _ { \mathrm { i n l i e r s } }$ denotes the number of static 2D tracks whose projection errors fall within the threshold $\tau$ .

To further improve the computational efficiency for camera pose estimation, we first divide the entire video into $C$ clips and estimate camera poses within each clip in parallel. After estimating camera poses within each clip, we estimate the pose between clips to merge the camera poses together.

Dynamic background refinement. The foreground dynamic object masks are usually not accurate enough, so some dynamic objects in the background still exist in the assumed “static” regions and prevent us from accurately estimating camera poses. Thus, we further refine the camera pose estimation by treating these static regions as dynamic and introducing an as-static-as-possible constraint.

Specifically, each static 2D track corresponds to a unique 3D point in the world-centric coordinate system, denoted as $\mathbf { T } _ { \mathrm { s t a t i c } } \in \mathbb { R } ^ { N _ { \mathrm { s t a t i c } } \times 3 }$ . We initialize $\mathbf { T } _ { \mathrm { s t a t i c } }$ by back-projecting the static 2D tracks using the depth estimated by UniDepth and the camera poses obtained from the previous stage: Initial camera pose estimation. Notably, for each 2D track $\in \mathbb { R } ^ { T \times 2 }$ , we only back-project the visible timesteps and take the average of the resulting 3D points. To better model the potentially dynamic regions that are not accurately segmented, we introduce an additional object motion term $\dot { \mathbf { O } } _ { \mathrm { s t a t i c } } \in \mathbb { R } ^ { \widetilde { \mathrm { N } } _ { \mathrm { s t a t i c } } \times T \times 3 }$ , which captures residual object motions over time. With this term, the timedependent world-centric static tracking becomes

$$
\mathbf { T } _ { \mathrm { s t a t i c } } ^ { \prime } ( i , t ) = \mathbf { T } _ { \mathrm { s t a t i c } } ( i ) + \mathbf { O } _ { \mathrm { s t a t i c } } ( i , t ) ,
$$

where $\mathbf { T } _ { \mathrm { s t a t i c } } ^ { \prime } ( i , t ) \in \mathbb { R } ^ { 3 }$ means the 3D coordinate of the $i$ -th static point at timestep $t$ and $\mathbf { O } _ { \mathrm { s t a t i c } } ( i , t )$ is the corresponding 3 dimensional offset. We then jointly optimize the camera poses $\pi _ { t }$ and the static 3D coordinates $\mathbf { T } ^ { \prime } \mathrm { { _ { s t a t i c } } }$ using a bundle adjustment loss:

$$
\mathcal { L } _ { \mathrm { b a } } = \sum _ { i = 1 } ^ { N _ { \mathrm { s t a t i c } } } \sum _ { t = 1 } ^ { T } \left. \pi _ { t } ( \mathbf { T } _ { \mathrm { s t a t i c } } ^ { \prime } ( i , t ) ) - \mathbf { P } _ { \mathrm { s t a t i c } } ( i , t ) \right. _ { 2 } ^ { 2 } ,
$$

where $\mathbf { P } _ { \mathrm { s t a t i c } } ( i , t )$ is the observed 2D projection of the $i$ -th track at timestep $t$ . In addition to the bundle adjustment loss, we also compute a depth consistency loss ${ \mathcal { L } } _ { \mathrm { d c } }$ to enforce the consistency between the projected depth maps from $T _ { \mathrm { s t a t i c } } ^ { \prime }$ and the estimated monocular depth maps, as introduced in the supplementary material. To ensure that residual motion remains minimal for genuinely static regions, we regularize the offset $\mathbf { O } _ { \mathrm { { s t a t i c } } }$ with an as-static-as-possible constraint

$$
\mathcal { L } _ { \mathrm { a s a p } } = \sum _ { i , t } \Vert \mathbf { O } _ { \mathrm { s t a t i c } } ( i , t ) \Vert _ { 1 } ,
$$

where we minimize the L1 norms of offsets to make all points as static as possible. This $\mathcal { L } _ { \mathrm { a s a p } }$ enables the accurate camera estimation and also models the dynamics of background objects.

Dynamic object tracking. In this step, our target is to lift the 2D tracks of dynamic regions to 3D tracks. We also include the dynamic background points with $\lVert \mathbf { O } _ { \mathrm { s t a t i c } } ( i , \cdot ) \rVert _ { 2 } ^ { } \geq \varepsilon$ here as the dynamic 3D tracks. For these dynamic 3D tracks, we directly represent their 3D coordinates by $\dot { \mathbf { T } } _ { \mathrm { d y n a m i c } } \in \mathbb { R } ^ { N _ { \mathrm { d y n a m i c } } \times T \times 3 }$ . Similar to the 3D static tracks, we initialize the dynamic 3D tracks by back-projecting them using the depths predicted by UniDepth and the camera poses refined in the second stage. Based on $\mathbf { T } _ { \mathrm { d y n a m i c } }$ , we also compute the projection loss in Eq. 4, the depth consistency loss ${ \mathcal { L } } _ { \mathrm { d c } }$ , as-rigid-as-possible loss $\mathcal { L } _ { \mathrm { a r a p } }$ [45, 24], and a temporal smoothness loss ${ \mathcal { L } } _ { \mathrm { t s } }$ [24]. All the details of these loss terms are included in the supplementary material. The final outputs are the dynamic 3D tracks $\mathbf { T } _ { \mathrm { d y n a m i c } }$ , static 3D tracks $\mathbf { T } _ { \mathrm { { s t a t i c } } } ^ { \prime }$ , and the camera poses $\pi _ { t }$ .

Discussion. The tracking module TrackingWorld differs from previous 3D tracking methods, DELTA [4] and SpatialTracker [3] by explicitly estimating the camera poses, which enables the estimation of 3D tracks in the world-centric coordinate system. The explicit separation between camera motion and object motion also improves the quality of 3D tracking because of the better decomposition, as demonstrated by experimental results in Tab. 3. In comparison with the existing dynamic video camera pose estimation methods, like Uni4D [24], we do not just assume a single dynamic foreground object but also model the background object motion in the camera pose estimation for a better performance. Instead of simply discarding these dynamic background objects, we also track their 3D points in the world-centric coordinate system, enabling tracking almost all pixels.
