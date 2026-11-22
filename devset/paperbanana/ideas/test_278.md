# 4 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of our method. The training includes five loss functions: $\mathcal { L } _ { I }$ , ${ \mathcal { L } } _ { n c }$ , ${ \mathcal { L } } _ { n s }$ , ${ \mathcal { L } } _ { p }$ and $\mathcal { L } _ { f }$ . The occlusion weight $\omega$ , visibility item $\upsilon$ and homography matrix $\pmb { H }$ are involved in ${ \mathcal { L } } _ { p }$ and $\mathcal { L } _ { f }$ . The image features $\pmb { F _ { s } }$ and ${ \pmb F } _ { r }$ are extracted using a pretrained network $f$ . $\{ K , M \}$ is the intrinsic/extrinsic parameter matrix of the camera view.

## Method section

# 4 Method

Fig. 2 illustrates the overall framework of our approach. Given a set of posed RGB images, our goal is to learn a bunch of 3D Gaussian functions with associated attributes, such as color, opacity, position and shape, to represent the geometry of a 3D scene. We introduce novel constraints to enable accurate surface reconstruction while preserving high-quality novel view synthesis.

# 4.1 Single-View Alignment

Edge-aware Image Reconstruction. The original 3DGS [21] and its variants typically employ a color rendering loss, which combines the L1 reconstruction error with a D-SSIM term. While effective for overall image quality, this loss alone is insufficient for accurately capturing object boundaries during surface reconstruction, and it tends to overly smooth high-frequency regions and complex structures. To address this limitation, we propose an edge-aware image reconstruction loss that encourages the model to better preserve sharp structures and boundary details:

$$
\mathcal { L } _ { I } = ( 1 - \beta _ { 1 } ) L _ { 1 } ( \tilde { I } - I ) + \beta _ { 1 } L _ { S S I M } ( \tilde { I } - I ) + \beta _ { 2 } L _ { 1 } ( \nabla \tilde { I } - \nabla I ) ,
$$

where $\tilde { I }$ is the rendered image, $\pmb { I }$ is the ground-truth image, and $\nabla I$ denotes the image gradient normalized to the range $[ 0 , 1 ]$ . $\beta _ { 1 }$ and $\beta _ { 2 }$ are weight factors. The incorporation of gradient-based supervision leads to better preservation of object contours and improves reconstruction quality in boundary and texture-rich regions.

Normal-based Geometry Alignment. 2DGS [16] introduces a normal consistency loss that aligns the normals of Gaussian primitives with those derived from the rendered depth map, ensuring that each 2D splat locally approximates the underlying object surface. However, in boundary regions, the Gaussian primitives often exhibit ambiguous normal directions due to insufficient local support, which can lead to inaccurate geometry reconstruction across different surfaces. To address this issue, we utilize image edges as proxies for geometric edges, assuming that areas with strong image gradients are likely to correspond to surface discontinuities. Thus, we adopt an edge-aware normal consistency loss defined as:

$$
\mathcal { L } _ { n c } = \frac { 1 } { \mathcal { T } } \sum _ { p \in \mathcal { T } } \delta \ \cdot \parallel \hat { N } - \tilde { N } \parallel _ { 1 } ,
$$

where $\delta = ( 1 - \nabla I ) ^ { 2 }$ serves as a per-pixel weight [4] that downweights loss contributions from edge regions, and $\mathcal { T }$ denotes the set of image pixels. $\tilde { N }$ is the rendered normal, and $\hat { N }$ is the normal estimated from the depth map gradient [16]. To compute normal $\hat { N }$ , we first project four neighboring depth samples into 3D points in the camera coordinate system. We then estimate the surface normal at pixel $\pmb { p }$ by computing the cross product of vectors formed from these projected points, effectively fitting a local plane.

While the above loss enforces the global alignment of Gaussian primitives with the actual surface, noisy primitives can still appear in flat or texture-less regions, leading to abrupt and unnatural changes in surface normals. Moreover, illumination changes, such as shadows shown in Fig. 1, may introduce false edges during reconstruction. To address these, we use a normal smoothing loss that encourages local continuity of surface normals by penalizing large discrepancies between adjacent pixels:

$$
\mathcal { L } _ { n s } = \frac { 1 } { \mathcal { T } } \sum _ { i , j , k } \delta _ { k } \cdot \mathcal { R } \left( \left| \hat { N } _ { k } - \hat { N } _ { ( i , j ) } \right| - \tau ^ { 2 } \right) \cdot \left[ \left| \tilde { N } _ { k } - \tilde { N } _ { ( i , j ) } \right| - \tau \right] ,
$$

where $\hat { N } _ { ( i , j ) }$ and $\tilde { N } _ { ( i , j ) }$ denote the normals at pixel location $( i , j )$ , and $k \in \{ ( i + 1 , j ) , ( i , j + 1 ) \}$ refers to its neighboring pixels in the horizontal and vertical directions. $\mathcal { R } ( \cdot )$ is the ReLU function, and $[ \cdot ]$ denotes the Iverson bracket, which evaluates to 1 if the condition inside is true and 0 otherwise. The threshold $\tau$ and weight $\delta$ help distinguish surface edges and prevents over-smoothing in high-frequency regions. This loss promotes smoother local geometry while preserving meaningful structural edges, thereby improving the overall surface fidelity.

# 4.2 Multi-View Alignment

Multi-View Photometric Alignment. While image reconstruction and geometry alignment losses help reduce artifacts and preserve coarse geometry, they often fail to capture fine details. To address this, we draw inspiration from traditional multi-view stereo (MVS) methods [37, 3, 12], which refine surfaces by enforcing photometric consistency across views. Specifically, they project 3D points derived from depth maps onto multiple views and compare their colors to evaluate consistency. By introducing a photometric consistency loss based on plane patches, we leverage multi-view observations to resolve geometric ambiguities, particularly at object boundaries, and enhance reconstruction accuracy.

As shown in Fig. 2, let ${ { I } _ { r } }$ be the reference view image, and $\pmb { I _ { s } } \in \{ \pmb { I _ { s , i } } | i = 1 , 2 , \ldots , N \}$ denote its neighboring source views. For a pixel $\pmb { p } _ { r }$ in the reference view, we define its corresponding plane by normal ${ \mathbf { } } n _ { r }$ and distance $\scriptstyle d _ { r }$ . Using a homography matrix $H _ { r s } , p _ { r }$ is projected to $\pmb { p } _ { s } ^ { r }$ in the source view as follows:

$$
p _ { s } ^ { r } = H _ { r s } p _ { r } , H _ { r s } = K _ { s } \left( R _ { r s } - \frac { T _ { r s } n _ { r } ^ { \top } } { d _ { r } } \right) K _ { r } ^ { - 1 } \ ,
$$

where $\mathbf { \delta } _ { R _ { r s } }$ and $\mathbf { \delta } _ { \mathbf { T } _ { r s } }$ are the relative rotation and translation from the reference to the source view. Assuming local planarity, we warp a reference patch $\mathcal { P } _ { r }$ centered at $\pmb { p } _ { r }$ to its corresponding source patch $\mathcal { P } _ { s }$ using $H _ { r s }$ . We enforce multi-view photometric alignment by encouraging consistency between $\mathcal { P } _ { r }$ and $\mathcal { P } _ { s }$ :

$$
\mathcal { L } _ { p } = \sum _ { I _ { s } \in \{ I _ { s , i } \} } \frac { 1 } { V } \sum _ { p _ { r } \in I _ { r } } v _ { r s } ( p _ { r } ) \cdot \omega ( p _ { r } ) \cdot \big ( 1 - \mathcal { C } \big ( \mathcal { P } _ { r } ( p _ { r } ) , \mathcal { P } _ { s } ( p _ { s } ^ { r } ) \big ) \big ) , \ i = 1 , 2 , \dots , N ,
$$

where $\mathcal { C } ( \cdot )$ is the normalized cross-correlation [51], and $V$ is the number of visible pixels. The visibility term $v _ { r s } ( p _ { r } )$ indicates whether $\pmb { p } _ { r }$ is visible in the source view, and $\omega ( \pmb { p } _ { r } )$ is a weight accounting for geometric occlusion. Note that we aggregate the losses from all source views by summation, not averaging. The definitions of $v _ { r s } ( p _ { r } )$ and $\omega ( \pmb { p } _ { r } )$ are detailed in the following.

• Due to viewpoint changes, a 2D pixel $\pmb { p } _ { r }$ in the reference view may fall outside the field of view when projected into a source view. We define a visibility term $v _ { r s } ( p _ { r } )$ to indicate whether $\pmb { p } _ { r }$ is visible from the source viewpoint. Given a pixel $\pmb { p } _ { r }$ with rendered depth $z _ { r }$ , its corresponding 3D point ${ \pmb x } _ { r }$ and projected pixel coordinate $\pmb { p } _ { s } ^ { \prime }$ in the source view are computed as:

$$
\pmb { p } _ { s } ^ { \prime } = \pi ( \pmb { K } \pmb { M } _ { s } \pmb { M } _ { r } ^ { - 1 } \pmb { x } _ { r } ) , \pmb { x } _ { r } = z _ { r } \pmb { K } ^ { - 1 } \bar { \pmb { p } } _ { r } ,
$$

where $M$ is the extrinsic matrix of the camera, $\pi ( \cdot )$ converts 3D coordinates to 2D pixels. The pixel $\pmb { p } _ { r }$ is considered visible in the source view if its projection $\pmb { p } _ { s } ^ { \prime }$ lies within the image bounds. Thus the visibility term is defined as:

$$
v _ { r s } ( p _ { r } ) = \big [ ( 0 , 0 ) < p _ { s } ^ { \prime } < ( W , H ) \big ] ,
$$

where $( W , H )$ is the image resolution, and $[ \cdot ]$ denotes the Iverson bracket.

• During projection via the homography matrix, some pixels may be occluded or exhibit significant geometric error [4]. To avoid the influence of such outliers, we exclude them from the multi-view alignment loss using an occlusion-aware weight. Given a reference 3D point ${ \mathbf { \mathcal { x } } } _ { r }$ and its corresponding rendered (or interpolated) depth $z _ { s }$ in the source view, we first compute the projection error at ${ \pmb p } _ { r }$ as:

$$
\varphi ( { \pmb p } _ { r } ) = \| { \pmb p } _ { r } - { \pmb p } _ { r } ^ { \prime } \| _ { 2 } ,
$$

$$
p _ { r } ^ { \prime } = \pi ( { \cal K } M _ { r } M _ { s } ^ { - 1 } x _ { s } ) , ~ x _ { s } = \ddot { x } _ { s } ^ { \prime } \cdot z _ { s } , ~ x _ { s } ^ { \prime } = M _ { s } M _ { r } ^ { - 1 } x _ { r } ,
$$

where ${ \pmb p } _ { r } ^ { \prime }$ is the reprojected pixel in the reference view, $\ddot { \pmb { x } } _ { s } ^ { \prime }$ denotes the depth normalized version of $\pmb { x } _ { s } ^ { \prime }$ . We then define the occlusion weight as $\omega ( \pmb { p } _ { r } ) = 1 / \mathrm { e x p } ( \varphi ( \pmb { p } _ { r } ) )$ if $\varphi ( p _ { r } ) < 1$ , and otherwise 0. A small projection error indicates reliable geometry, resulting in a higher weight, while a large error implies occlusion or misalignment, thus being downweighted or discarded.

Multi-View Feature Alignment. The previously introduced image reconstruction and photometric alignment losses help preserve the shape and structure of the objects. However, image-based losses are susceptible to noise, blur, and low-texture regions. Additionally, due to lighting variations, the color of the same surface point may differ across views, making photometric consistency unreliable. To address these limitations, we introduce a multi-view feature alignment loss. We extract image features using a pretrained network $f$ [57], i.e., $\pmb { F } = f ( \pmb { I } )$ . Let ${ \pmb F } _ { r }$ denote the reference view’s feature map, and ${ \pmb F } _ { s }$ be one of the source view features, with $\pmb { F _ { s } } \in \{ \pmb { F _ { s , i } } \ | \ i = 1 , 2 , \dots , N \}$ . Then the pixel-wise feature alignment loss is defined as:

$$
\mathcal { L } _ { f } = \frac { 1 } { N } \sum _ { F _ { s } \in \{ F _ { s , i } \} } \frac { 1 } { V } \sum _ { p _ { r } \in I _ { r } } { v _ { r s } ( p _ { r } ) } \cdot { \omega ( p _ { r } ) } \cdot { \big | 1 - \cos \big ( F _ { r } ( p _ { r } ) , { F _ { s } ( p _ { s } ^ { \prime } ) } \big ) \big | } , i = 1 , 2 , \ldots , N .
$$

where $\cos ( \cdot )$ denotes the cosine similarity between feature vectors. This feature-level loss improves robustness under challenging conditions such as appearance variation and poor lighting consistency.

Final loss. To summarize, the final training objective integrates five components:

$$
\begin{array} { r } { \mathcal { L } = \mathcal { L } _ { I } + \lambda _ { 1 } \mathcal { L } _ { n c } + \lambda _ { 2 } \mathcal { L } _ { n s } + \lambda _ { 3 } \mathcal { L } _ { p } + \lambda _ { 4 } \mathcal { L } _ { f } \ , } \end{array}
$$

where $\lambda _ { 1 } , \lambda _ { 2 } , \lambda _ { 3 }$ and $\lambda _ { 4 }$ are weighting factors determined based on validation performance.
