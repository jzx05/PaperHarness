# 3.2 Multi-view geometry-guided supervisions

## Figure caption (what the figure must convey)

Figure 3: Overview of our multi-view geometry-guided supervision of MS-GS. Initialized from our proposed dense point cloud, we first create virtual views between training cameras. A 3D point cloud is back-projected given a training view $I _ { T }$ and its corresponding rendered depth $D _ { T }$ , and then forward-projected onto the virtual view to obtain the warped image $I _ { V } ^ { * }$ for a pixel loss. The correspondences from $I _ { T }$ to $I _ { V } ^ { * }$ are mapped to feature maps extracted from these two images to form a feature loss.

## Method section

# 3.2 Multi-view geometry-guided supervisions

Modeling multi-appearance scenes under sparse-view constraints is especially difficult: view-specific lighting and weather variations demand more observations to disentangle appearance from structure. Consequently, overfitting, where the model memorizes the sparse training images instead of learning view-invariant geometry, becomes more severe than in the single appearance setting, as the SoTA methods for unconstrained settings exhibit obvious floaters and appearance inconsistencies. To encourage 3D consistency and appearance regularization, our method, illustrated in Fig. 3, exploits virtual cameras for multi-view supervision and utilizes 3D warping to establish correspondences for fine-grained pixel loss and coarse feature loss.

Figure 3: Overview of our multi-view geometry-guided supervision of MS-GS. Initialized from our proposed dense point cloud, we first create virtual views between training cameras. A 3D point cloud is back-projected given a training view $I _ { T }$ and its corresponding rendered depth $D _ { T }$ , and then forward-projected onto the virtual view to obtain the warped image $I _ { V } ^ { * }$ for a pixel loss. The correspondences from $I _ { T }$ to $I _ { V } ^ { * }$ are mapped to feature maps extracted from these two images to form a feature loss.

Appearance modeling To handle appearance variations, MS-GS uses per-image appearance embedding $E ^ { a } \in \mathbb { R } ^ { N \times 3 2 }$ for optimization, where $\mathcal { N }$ is the number of images.

Meanwhile, MS-GS models a canonical scene representation through per-Gaussian feature embeddings $E ^ { f } \in \mathbb { R } ^ { N \times 1 6 }$ , where $N$ is the number of Gaussians. A feature fusion network $M L P _ { \theta }$ takes these two appearance components to decode the RGB colors of 3D Gaussians $\boldsymbol { c } \in \mathbb { R } ^ { N \times 3 }$ :

$$
c = M L P _ { \theta } \left( E ^ { a } , E ^ { f } \right) .
$$

Virtual view creation The scene-reconstruction task is under-constrained when limited viewpoints are available. To introduce multi-view regularization, we create virtual views, which enable the additional supervision detailed in the following sections. At each iteration, we interpolate the current training view toward one of its top-“ ‰ $\mathbf { \nabla } \cdot \mathbf { k }$ nearest-neighbour views. Camera translations are linearly interpolated with a weight in $[ 0 , 1 ]$ , while rotations are blended with SLERP [28]. The field of view (FOV) is also interpolated to avoid empty regions when moving between near-/far or wide-/narrow FOV pairs. Crucially, each virtual view uses the appearance embedding of the current training image, ensuring that it renders the same appearance and allows the optimization of the same embedding.

Pixel warping supervision Leveraging the geometry optimized from our proposed dense initialization, we create supervision based on 3D warping [29, 30, 31]. We warp one view onto another with known depth and camera matrices. We first render the training and its virtual view to get colors $I _ { T } , I _ { V }$ and depths $D _ { T } , D _ { V }$ . The training view pixels are back-projected to 3D points, then forward-projected onto the virtual view to produce a warped image $I _ { V } ^ { * }$ . Furthermore, pixels that have smaller values in the rendered depth $D _ { V }$ than those in the warped depth are removed due to occlusion, forming a mask $M _ { \mathrm { o c l } }$ . This explicit pixel-wise loss is formulated as:

$$
\mathcal { L } _ { \mathrm { p i x } } = \Vert M _ { \mathrm { o c l } } \odot ( I _ { V } - I _ { V } ^ { * } ) \Vert _ { 1 } .
$$

Such a loss allows supervision from multiple views by leveraging reasonably accurate depth to constrain the geometry and appearance along the newly created rays at virtual cameras, as if a "floater" Gaussian exists that will alter the re-projected pixel color.

Semantic feature supervision While the pixel loss provides fine-grained supervision at virtual views, blank pixels are produced due to occlusions and rounding errors when moving viewpoints. Thus, we propose to use a coarse semantic feature supervision at the local patch level, i.e, the receptive field of each feature-map element. Given a feature extractor [32], we can obtain the feature maps of the training view $F _ { T }$ and virtual view $F _ { V }$ . We make use of the geometry correspondences from 3D warping once again for more effective supervision. Formally, the feature map of the training view $F _ { T }$ is transformed to $F _ { V } ^ { * }$ , which is computed using cosine distance loss with $F _ { V }$ :

$$
\mathcal { L } _ { \mathrm { f e a t } } = \operatorname { d i s t } \left( F _ { V } , F _ { V } ^ { * } \right) , \mathrm { w h e r e } F _ { V } ^ { * } ( i ^ { * } , j ^ { * } ) = F _ { T } ( i , j ) ,
$$

where $( i , j )$ and $( i ^ { * } , j ^ { * } )$ are origin pixel coordinates on $I _ { T }$ and warped pixel coordinates on $I _ { V }$ . The correspondences $( i , j ) \to ( i ^ { * } , j ^ { * } )$ , illustrated in Fig. 3, are mapped to the feature map resolution from image resolution.

Optimization Incorporating all the aforementioned techniques, the training objective of MS-GS is:

$$
\mathcal { L } _ { \mathrm { t o t a l } } = \lambda _ { I } \Vert I _ { T } - I _ { T } ^ { * } \Vert _ { 1 } + ( 1 - \lambda _ { I } ) \mathrm { S S I M } ( I _ { T } , I _ { T } ^ { * } ) + \lambda _ { \mathrm { p i x } } \mathcal { L } _ { \mathrm { p i x } } + \lambda _ { \mathrm { f e a t } } \mathcal { L } _ { \mathrm { f e a t } } ,
$$

where $I _ { T } ^ { * }$ is the ground-truth training image. Notably, the geometry-guided supervisions start after the scene converges to a sufficiently accurate geometry to establish correspondences.
