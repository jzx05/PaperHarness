# 3 The Proposed Method

## Figure caption (what the figure must convey)

Figure 1: Workflow of the proposed method. It consists of two procedures: depth-aware transformation estimation and soft-seam based multi-view fusion. Besides, the transformation estimation process incorporates reparameterized regression to establish the optimal model.

## Method section

# 3 The Proposed Method

Figure 1: Workflow of the proposed method. It consists of two procedure: depth-aware transformation estimation and soft-seam based multi-view fusion. Besides, the transformation estimation process incorporates reparameterized regression to establish the optimal model.

As illustrated in Fig. 1, in the proposed method, we first feed the target image $I _ { t }$ and reference image $I _ { r }$ into the ResNet50 [38] for feature encoding. The extracted features from both views are then processed through a depth-aware transformation estimation module to obtain the warping matrices. To address alignment challenges in large parallax scenarios, a two-step recursive strategy is employed for the shift regression. Subsequently, the resulting transformations are applied to the observed images for alignment, and a soft-seam based multi-view fusion module is employed to blend the aligned images, producing a wide-field-of-view result $I _ { s }$ with natural transitions and no visible artifacts. The comprehensive description of each module is provided in the following.

# 3.1 Depth-Aware Transformation Estimation

We employ ResNet50 [38] to initiate the multi-scale feature extraction from both reference and target images, generating feature pairs at $1 / 1 6$ and $1 / 8$ resolutions, denoted as $\{ F _ { r } ^ { 1 / 1 6 } , F _ { t } ^ { 1 / 1 6 } \}$ and $\{ F _ { r } ^ { 1 / 8 } , F _ { t } ^ { 1 / 8 } \}$ . Beginning with the coarser $1 / 1 6 \AA$ -scale features, the Feature Correlation Aggregation (FCA) block [40] computes inter-view correspondences through:

$$
C _ { i , j } = F C A ( F _ { r } ^ { 1 / 1 6 } , F _ { t } ^ { 1 / 1 6 } ) ,
$$

where $C _ { i , j }$ is the correlation volume. A regression block then predicts quadrilateral vertex offsets $\Delta p \in \mathbb { R } ^ { 4 \times 2 }$ , from which a coarse homography matrix $H _ { C } \in \mathbb { R } ^ { 3 \times 3 }$ is derived via Direct Linear Transformation (DLT) [41]:

$$
H _ { C } = \arg \operatorname* { m i n } _ { H } \sum _ { k = 1 } ^ { 4 } \| p _ { k } ^ { \prime } - H \cdot p _ { k } \| _ { 2 } ^ { 2 } .
$$

$p _ { k }$ denotes the coordinate of the $\mathbf { k }$ -th point in the reference image, and $p _ { k } ^ { \prime }$ means the corresponding point of the target image. This initial alignment warps the target feature to $\hat { F } _ { t } ^ { 1 / 8 } = H _ { C } ( F _ { t } ^ { 1 / 8 } )$ . Subsequently, a mesh-based refinement stage employs grid-wise offset estimation for sub-pixel precision. Let $\mathcal { M } = \{ ( x _ { i } , y _ { j } ) \}$ define the mesh grid, with Radial Basis Function (RBF) interpolation generating the continuous deformation field:

$$
\Delta ( x , y ) = \sum _ { m = 1 } ^ { M } w _ { m } \phi ( \| ( x , y ) - ( x _ { m } , y _ { m } ) \| ) ,
$$

where $\phi ( r ) = - e ^ { - ( \epsilon r ) ^ { 2 } }$ denotes the Gaussian basis function with shape parameter $\epsilon$ . The final dense warping field $\mathcal { W }$ combines coarse homography and residual deformation:

$$
\begin{array} { r } { \mathcal { W } ( p ) = H _ { C } \cdot p + \Delta ( p ) . } \end{array}
$$

In the training process, we calculate the mean pixel error in the overlapping region after the coarse and residual transformations separately, which can be expressed as:

$$
\begin{array} { r l } & { \mathcal { L } _ { a l i g n m e n t } = f _ { a l i g n m e n t } ( I _ { r } , I _ { t } , \lambda , \gamma , \eta ) } \\ & { \quad \quad \quad = \lambda \| I _ { r } \cdot M _ { H } - \mathcal { W } _ { H } ( I _ { t } ) \| _ { 1 } + } \\ & { \quad \quad \quad \gamma \| I _ { t } \cdot M _ { H ^ { - 1 } } - \mathcal { W } _ { H ^ { - 1 } } ( I _ { r } ) \| _ { 1 } + } \\ & { \quad \quad \quad \quad \eta \| I _ { r } \cdot M _ { N } - \mathcal { W } _ { \Delta } ( I _ { t } ) \| _ { 1 } , } \end{array}
$$

where $M _ { H }$ , $M _ { H ^ { - 1 } }$ and $M _ { N }$ are homography transformation masks, inverse homography transformation masks and residual masks, which are obtained through homography $H$ , inverse homography $H ^ { - 1 }$ , and residual transformation $\Delta . \ \lambda , \gamma , \eta$ are balance weights. For ease of calculation, we choose to transform the mask, and since nonlinear transformations do not always support inverse operations, we do not design inverse losses.

To preserve structural consistency with the original scene, we impose a shape-preserving constraint for the mesh. We design the mesh loss from the point of the edge size of a single mesh and the offset of adjacent meshes. The number of control points is recorded as $U \times V$ , $\vec { e } _ { w }$ and $\vec { e } _ { h }$ are the set of two adjacent edges in the mesh, and the edge loss of a single mesh can be described as:

$$
\mathcal { L } _ { e d g e } = \frac { 1 } { U \times ( V - 1 ) } \sum _ { \vec { e } _ { w } } \sigma ( \langle \vec { e } , \vec { i } \rangle - 2 W _ { m e s h } ) + \frac { 1 } { ( U - 1 ) \times V } \sum _ { \vec { e } _ { h } } \sigma ( \langle \vec { e } , \vec { j } \rangle - 2 H _ { m e s h } ) ,
$$

where $\vec { i }$ and $\vec { j }$ are unit horizontal and vertical vectors, $\sigma ( \cdot )$ is a non-linear activation function, $H _ { m e s h }$ and $W _ { m e s h }$ are the length and width of a single mesh. By calculating the loss in the mesh, the mesh stretching is limited and the distortion is reduced. We believe that the adjacent edges between the meshes in the non-overlapping region should be as parallel as possible, so we constrain the mesh angle as:

$$
\mathcal { L } _ { a n g l e } = \frac { 1 } { a } \sum _ { \vec { e } _ { e 1 } , \vec { e } _ { e 2 } } \delta ( 1 - c o s \theta ) ,
$$

where $a$ is the number of edge pairs, $\delta$ is the region label, and is denoted as 1 when the edge pair is in the non-overlapping region, 0 when the edge pair is in the overlapping region, and $\theta$ is the angle between the edge pairs. Considering the large parallax caused by significant depth variation, we incorporate the depth information as knowledge prior to supervise the learning of the transformation estimation. Specifically, we obtain the depth map through Depth Anything [39], characterizing the relative depth rather than the absolute depth. To this end, we perform normalization in the overlapping region of the reference and target images to reduce the relative error caused by the depth mutation of the non-overlapping region, expressed as:

$$
\mathcal { L } _ { d e p t h } = f _ { a l i g n m e n t } ( I _ { d r } , I _ { d t } , \lambda ^ { \prime } , \gamma ^ { \prime } , \eta ^ { \prime } ) .
$$

where $I _ { d r } , I _ { d t }$ mean the depth maps of $I _ { r } , I _ { t }$ . The total loss for depth-aware transformation estimation can be expressed as:

$$
\mathcal { L } ^ { t } = \mathcal { L } _ { a l i g n m e n t } + \mu \mathcal { L } _ { e d g e } + \zeta \mathcal { L } _ { a n g l e } + \xi \mathcal { L } _ { d e p t h } .
$$

# 3.2 Soft-Seam based Multi-View Fusion

Based on the results inferenced from the transformation estimation, we obtain the aligned image pair $I _ { w r } , I _ { w t }$ . However, precise alignment remains challenging in real-world parallax scenarios, and the multi-view image fusion process must additionally ensure authenticity and accurate reconstruction, such as preserving structures and achieving natural transitions between multi-view scenes. To address this, we relax the conventional definition of “seams" in the stitching, and suppose that any region requiring fusion within overlapping areas can be treated as a potential seam. We build upon the low-cost seam localization and establish a soft-seam region diffused from the distinct seam to serve as the adaptive fusion adjustment, aiming to resolve the ghosting and misalignment artifacts while enabling natural transitions.

Specifically, we calculate the corresponding region masks $M _ { w r }$ , $M _ { w t }$ based on the aligned images. These masks are fed into a Soft-Seam Estimation (SSE) to obtain soft-seam mask $M _ { s }$ within overlapping areas, serving as the candidate region for fusion. SSE module is built upon a UNet architecture [42, 43], in which $3 \times 3$ convolutions are replaced with dilated convolutions, with dilation rates are set as $1 , 2 , 3 , 4$ , and 5. At the four skip connections, the same-scale features from both input images are first upsampled using nearest-neighbor interpolation and then passed through a $1 \times 1$ convolution to reduce the number of channels. The difference map is first computed by subtracting the feature maps of the two images pixel by pixel. It is then concatenated with the upsampled features along the channel dimension, and the resulting representation is fed through two dilated convolution layers to further advance the decoding process.

$M _ { s }$ is then integrated with the original aligned image masks through a single filter and the sigmoid function, yielding two more flexible masks $M _ { s r } , M _ { s t }$ with pixel-level regional adaptability. These adaptive masks are subsequently applied to weighted fusion processing of the aligned images, enabling refined fusion tailored to local pixel characteristics.

In the training process, we first need to determine the terminal points of the seam, expressed as:

$$
\mathcal { L } _ { t e r m i n a l } = \| ( I _ { s } - I _ { w r } ) \cdot ( M _ { w r } \odot \neg M _ { w r } ) \| _ { 1 } + \| ( I _ { s } - I _ { w t } ) \cdot ( M _ { w t } \odot \neg M _ { w t } ) \| _ { 1 } .
$$

It combines the inverted and original masks via element-wise multiplication to restrict the fusion mask boundary to the intersection area, controlling its endpoints. In which $\odot$ represents the pixel-by-pixel calculation of the two masks. $\neg M _ { w r }$ and $\neg M _ { w t }$ represent the inverted and expanded mask. In order to improve the sensitivity of the difference values, we choose the pixel square difference to construct the cost map and the cost loss is defined as:

$$
\mathcal { L } _ { c o s t } = \sum _ { i , j } | M _ { s } ^ { i , j } - M _ { s } ^ { i + 1 , j } | ( D ^ { i , j } + D ^ { i + 1 , j } ) + \sum _ { i , j } | M _ { s } ^ { i , j } - M _ { s } ^ { i , j + 1 } | ( D ^ { i , j } + D ^ { i , j + 1 } ) ,
$$

where $D$ is the squared difference between the warped image $I _ { w r }$ and $I _ { w t }$ . In order to constrain the smoothness of the fused image, the smoothness loss, which calculates the smoothness penalty by measuring the distance between adjacent pixels within the fusion region of the stitched image, is also adopted:

$$
\mathcal { L } _ { s m o o t h } = \sum _ { i , j } | M _ { s } ^ { i , j } - M _ { s } ^ { i + 1 , j } | ( I _ { s } ^ { i , j } - I _ { s } ^ { i + 1 , j } ) + \sum _ { i , j } | M _ { s } ^ { i , j } - M _ { s } ^ { i , j + 1 } | ( I _ { s } ^ { i , j } - I _ { s } ^ { i , j + 1 } ) .
$$

urthermore, we also introduce the depth consistency to supervise the inference results. Specifical e base depth maps are first aligned with the estimated transformation. Then, a secondary loc gularization of the aligned depth images $I _ { w d r } , I _ { w d t }$ is performed to further calibrate the loc lative depth, expressed as:

$$
\begin{array} { r } { \mathcal { L } _ { r e g } = \displaystyle \sum _ { i , j } | M _ { s } ^ { i , j } - M _ { s } ^ { i + 1 , j } | ( \mathcal { F } ( I _ { w d r } , I _ { w d t } ) ^ { i , j } - I _ { w d t } ^ { i + 1 , j } ) } \\ { + \displaystyle \sum _ { i , j } | M _ { s } ^ { i , j } - M _ { s } ^ { i , j + 1 } | ( \mathcal { F } ( I _ { w d r } , I _ { w d t } ) ^ { i , j } - I _ { w d t } ^ { i , j + 1 } ) . } \end{array}
$$

$\mathcal { F }$ denotes the fusion process. The total loss for the soft-seam based multi-view fusion can be expressed as:

$$
\mathcal { L } ^ { f } = \rho \mathcal { L } _ { t e r m i n a l } + \tau \mathcal { L } _ { c o s t } + \iota \mathcal { L } _ { s m o o t h } + \sigma \mathcal { L } _ { r e g } .
$$

# 3.3 Reparameterization Regression

In the realm of learning-based image stitching methodologies, the adoption of fully connected architectures for shift regression often incurs significant computational costs while yielding suboptimal performance. To mitigate this issue, we leverage reparameterization techniques [44] to identify the optimal structural configuration during the parameter regression process.

Although reparameterization techniques enhance feature diversity and structural flexibility through the introduction of Reparameterization Blocks (RepBlocks), existing reparameterized architectures fail to achieve robust performance improvements due to inherent limitations in RepBlocks [45]. To address this, we propose a Reparameterization Block Adaption (RBA) algorithm, which dynamically adapts the model training process by selectively integrating either a RepBlock or a standard convolutional layer based on the specific requirements of the convolution layer.

Specifically, in the model forward process, different convolution structures provide distinct feature representations to extract diverse feature maps from input features. Therefore, in the initial model, following the research in [46], we replace the $3 \times 3$ convolution in our regression block located behind the FCA block of the proposed depth-aware transformation estimation to a RepBlock consists of a $1 \times 1$ convolution layer $C o n v ^ { \mathrm { i } }$ and a $3 \times 3$ convolution layer $C o n v ^ { 3 }$ . To evaluate the contribution of these two layers, we formulate a linear combination. Given a set of input feature maps $f _ { i n } \in \mathbb { R } ^ { C _ { i n } \times H \times W }$ , where $C _ { i n }$ , $H$ and $W$ are the input channel number, height and width, the output features $f _ { o u t }$ of a RepBlock are calculated as:

$$
f _ { o u t } = R e ( \mathbf { w _ { 1 } } \times C o n v ^ { 1 } ( f _ { i n } ) + \mathbf { w _ { 3 } } \times C o n v ^ { 3 } ( f _ { i n } ) + \mathbf { b } ) ,
$$

where $\bf { w _ { 1 } } , \ w _ { 3 }$ and $\mathbf { b } \in \mathbb { R } ^ { C _ { o u t } \times 1 \times 1 }$ are the weights and bias. $R e$ denotes the ReLU function. $f _ { o u t } \in \mathbb { R } ^ { C _ { o u t } \times H \times W }$ , where $C _ { o u t }$ is the output channel number. In our formulation, $\mathbf { w _ { 1 } }$ and $\mathbf { w _ { 3 } }$ can be trained to evaluate the contribution of the two branches. The contribution $c _ { 1 }$ of the $C o n v ^ { 1 }$ in the RepBlock is calculated as:

$$
c _ { 1 } = \frac { \frac { 1 } { C _ { o u t } } ( \sum \mathbf { w _ { 1 } } ) } { \frac { 1 } { C _ { o u t } } ( \sum \mathbf { w _ { 1 } } ) + \frac { 1 } { C _ { o u t } } ( \sum \mathbf { w _ { 3 } } ) } .
$$

The effect of our RBA is to prevent the output features of the $C o n v ^ { 1 }$ layer from playing a damaging role in feature extraction. Therefore, in the training process, if $c _ { 1 } ~ < ~ { \hat { c } }$ , where $\hat { c }$ presents the hyperparameter of the minimum threshold, we cut the $\bar { C } o n v ^ { 1 }$ by coupling it to the $C o n v ^ { 3 }$ layer, and the parameter weight $\mathbf { W } _ { 3 } ^ { n e w }$ of the new $3 \times 3$ layer $C o n v ^ { 3 , n e w }$ is calculated as:

$$
\mathbf { W } _ { 3 } ^ { n e w } = \mathbf { w _ { 3 } } \cdot \mathbf { W _ { 3 } } + \mathbf { w _ { 1 } } \cdot p a d ( \mathbf { W _ { 1 } } ) ,
$$

where $\mathbf { W _ { 1 } }$ and $\mathbf { W _ { 3 } }$ are the weights of $C o n v ^ { 1 }$ and $C o n v ^ { 3 }$ , and the pad operation indicates adding value 0 around the $\mathbf { W _ { 1 } }$ [44]. After cutting the $1 \times 1$ branch, we ensure the model can be adapted to the training task while avoiding the feature degradation caused by the additional branches.
