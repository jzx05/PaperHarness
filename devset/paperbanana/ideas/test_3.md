# 3 Method

## Figure caption (what the figure must convey)

Figure 2: An overview of our method in training and rendering. 4DGT takes a series of monocular frames with poses as input. During training, we subsample the temporal frames at different granularity and use all images in training. We first train 4DGT to predict pixel-aligned Gaussians at coarse resolution in stage one. In stage two training, we pruned a majority of non-activated Gaussians according to the histograms of per-patch activation channels, and densify the Gaussian prediction by increasing the input token samples in both space and time. At inference time, we run the 4DGT network trained after stage two. It can support dense video frames input at high resolution.

## Method section

# 3 Method

Given a posed monocular video, 4DGT uses a transformer to predict a set of 4DGS, which can be rendered in real time. We first describe the architecture and dynamic scene representation in section 3.1. To enable efficient training and rendering at scale, we introduce a pixel density control strategy and a level-of-detail structure based on spatial attention. Both techniques improve space-time sampling rates under fixed compute budgets. In section 3.3, we detail our training process and regularization strategies designed to resolve space-time ambiguities in monocular videos.

# 3.1 Feed-Forward Dynamic Gaussian Prediction

Input encoding. Given a posed monocular video, we extract a set of image frames $\mathbf { I } _ { i }$ with camera calibration $\mathbf { P } _ { i }$ and timestamp $\mathbf { T } _ { i }$ , denoted as $\{ \mathbf { I } _ { i } \in R ^ { H \times W \times 3 } , \mathbf { P } _ { i } \in R ^ { H \times \tilde { W } \times 6 } , \mathbf { T } _ { i } \in \tilde { R } ^ { H \times W \times 1 } | i =$ $1 \cdots N \}$ , where $\mathbf { P } _ { i }$ represents the Plücker coordinates [18] and $N$ is the total number of frames. We convert them into patches. For frame $i$ , the patches are denoted as $\{ \mathbf { I } _ { i , j } \in \mathsf { R } ^ { p \times p \times 3 } | j \rrangle =$ $1 \cdots H W / p ^ { 2 } \}$ , $\{ \mathbf { T } _ { i , j } \}$ and $\{ \mathbf { P } _ { i , j } \}$ , where $p$ is the patch size.

Feature fusion. We use the pretrained DINOv2 image encoder [33] to extract high-level $C$ dimensional features $\mathbf { F } _ { i , j } \in R ^ { C }$ . These are concatenated with the temporal and spatial encoding $\mathbf { T } _ { i , j }$ and $\mathbf { P } _ { i , j }$ as well as the input RGB image $\mathbf { I } _ { i , j }$ to form the fused transformer input:

Figure 2: An overview of our method in training and rendering. 4DGT takes a series of monocular frames with poses as input. During training, we subsample the temporal frames at different granularity and use all images in training. We first train 4DGT to predict pixel-aligned Gaussians at coarse resolution in stage one. In stage two training, we pruned a majority of non-activated Gaussians according to the histograms of per-patch activation channels, and densify the Gaussian prediction by increasing the input token samples in both space and time. At inference time, we run the 4DGT network trained after stage two. It can support dense video frames input at high resolution.

$$
\begin{array} { r } { \{ \mathbf { X } _ { i , j } \} = \mathcal { F } ( \{ \mathbf { I } _ { i , j } \oplus \mathbf { T } _ { i , j } \oplus \mathbf { P } _ { i , j } \oplus \mathbf { F } _ { i , j } | i = 1 \cdots N , j = 1 \cdots H W / p ^ { 2 } \} ) , } \end{array}
$$

where $\oplus$ denotes the concatenation operation and $\mathcal { F }$ denotes the all-to-all self-attention transformer module. In contrast to ViT, input used static LRMs in that it uses only Plücker rays [69] or DINO feature [14], our transformer takes timestamp-aware Plücker rays with DINO feature together as input, which we found to be beneficial to provide the best prediction in view synthesis as well as geometry prediction.

Dynamic Gaussians. We use a variant of 4DGS [65, 55] to unify the various components in dynamic scene predictions. To better represent geometry, we adopt the 2DGS [15] defined by the center $\mathbf { x } \in \hat { R } ^ { 3 }$ , scale $\textbf { s } \in \ R ^ { 2 }$ , opacity $\mathbf { o } \in \bar { \cal R } ^ { 1 }$ and orientation $\mathbf { \check { q } } \in R ^ { 4 }$ (quaternion) of the Gaussians. Compared to 3DGS[19] used in previous work [65, 55], 2DGS yields better geometry predictions. To represent motion, we use four temporal attributes, namely the temporal center $\mathbf { c } \in \bar { \cal R } ^ { 1 }$ , life-span $1 \in \hat { R } ^ { 1 }$ , velocity $\mathbf { v } \in R ^ { 3 }$ , and angular velocity $\omega \in R ^ { 3 }$ (as angle-axis) for each Gaussian. Given a specific timestamp $t _ { s }$ for rendering a particular dynamic Gaussian point $\mathbf { g } = \{ \mathbf { x } , \mathbf { s } , \mathbf { q } , \mathbf { o } , \mathbf { c } , 1 , \mathbf { v } , \omega \}$ , we first calculate the offset to the opacity, location and orientation of the Gaussian point from the temporal attributes [65]. Specifically, the life-span l is used to influence the Gaussian opacity $\mathbf { o }$ over time:

$$
\pmb { \sigma } = \sqrt { - \frac { 1 } { 2 } \cdot \frac { ( 1 / 2 ) ^ { 2 } } { \log ( o _ { t h } ) } } , \mathbf { o } _ { t _ { s } } = \mathbf { o } \cdot e ^ { - \frac { 1 } { 2 } \cdot \frac { ( t _ { s } - \mathbf { c } ) ^ { 2 } } { \sigma ^ { 2 } } } ,
$$

where $o _ { t h }$ is the opacity multiplier at the life-span boundary and $\pmb { \sigma }$ is the standard deviation of the Gaussian distribution in the temporal domain. Intuitively, the Gaussian retains its full opacity at its temporal center and fades in a Gaussian distribution along the temporal axis. At $1 / 2$ time relative to the temporal center c, the opacity of the point is reduced by multiplying a small factor $o _ { t h }$ , which is set to 0.05 for all experiments. The location and orientation of each Gaussian is adjusted by the velocity $\mathbf { v }$ and angular velocity $\omega$ to account for the motion:

$$
\mathbf { x } _ { t _ { s } } = \mathbf { x } + \mathbf { v } \cdot ( t _ { s } - \mathbf { c } ) , \ \mathbf { q } _ { t _ { s } } = \mathbf { q } \cdot { \boldsymbol { \phi } } ( \omega \cdot ( t _ { s } - \mathbf { c } ) ) ,
$$

where $\phi$ denotes converting the angle-axis representation to a quaternion. For each 2DGS with $\mathbf { x } _ { t _ { s } } , \mathbf { s } _ { t _ { s } } , \mathbf { q } _ { t _ { s } } , \mathbf { o } _ { t _ { s } }$ at timestamp $t _ { s }$ , we apply 2DGS rasterizer implemented in [67] to render image.

Dynamic Gaussian decoding. Given the pixel-aligned features $\{ \mathbf { X } _ { i , j } \}$ , we use a transformer to decode the pixel-aligned 4DGS for each frame as

$$
\{ \mathbf { G } _ { i , j } \} = \mathcal { D } _ { \mathbf { x } , \mathbf { s } , \mathbf { q } , \mathbf { o } , \mathbf { c } , \mathbf { l } , \mathbf { v } , \omega } ( \{ \mathbf { X } _ { i , j } | i = 1 \cdots N , j = 1 \cdots H W / p ^ { 2 } \} ) ,
$$

where $\begin{array} { r } { \mathcal { D } _ { \mathbf { x } , \mathbf { s } , \mathbf { q } , \mathbf { o } , \mathbf { c } , \mathbf { l } , \mathbf { v } , \omega } } \end{array}$ denotes the MLP-based decoder head for producing the full suite of dynamic Gaussian parameters $\{ \mathbf { G } _ { i , j } \}$ .

Our proposed 4DGS can unify the prediction of appearance and geometry properties of both static and dynamic elements. For static scenes, the network can learn to predict Gaussians with a long-living lifespan $1 \to \infty , \mathbf { v } \to 0 , \omega \to 0$ . For complex dynamic motions with occlusions, it predicts transient dynamic objects with short-living Gaussians $1  0$ .

# 3.2 Multi-level Pixel & Token Density Control

While pixel-aligned Gaussian has been a standard choice in prior work [69, 72], it has a severe limitation in representing video frames that require dense, long-term sampling to capture motion effectively. Naively sampling frames spatial-temporally would result in two key issues. First, the increasing number of aligned Gaussians degrades optimization and rendering performance, leading to suboptimal training and blurry details in dynamic regions. Second, the growing number of input tokens significantly increases computational cost, resulting in under-trained models.

Two-stage training. We introduce a two-stage approach to address these challenges. First, we train on coarsely sampled low-resolution images from scratch until convergence. In the second stage, inspired by 3DGS [19], we propose to filter pixel-aligned Gaussians by pruning low-opacity predictions per patch based on the histograms and increasing the token count to predict more Gaussians across space-time. Additionally, we introduce a multi-level spatiotemporal attention mechanism to further reduce the computational cost of self-attention layers.

Pruning. After the initial training stage at coarse resolution, we compute a histogram of activated Gaussians per patch and observe that only a few channels are activated. A similar pattern emerges in other pixel-aligned Gaussian methods [69], motivating us to decode only a small set of Gaussians using the activated channels. Formally, for each patch of Gaussian parameters $\mathbf { G } _ { i , j }$ , we consider the standard deviation of their opacity values $\mathbf { o } _ { i , j } = \{ \mathbf { o } _ { i , j , k } | k = 1 \cdot \cdot \cdot p ^ { 2 } \}$ :

$$
\mu ( \mathbf { o } _ { i , j } ) = \frac { 1 } { p ^ { 2 } } \sum _ { k = 1 } ^ { p ^ { 2 } } \mathbf { o } _ { i , j , k } , ~ \sigma ( \mathbf { o } _ { i , j } ) = \sqrt { \mu ( \mathbf { o } _ { i , j } ^ { 2 } ) - \mu ( \mathbf { o } _ { i , j } ) ^ { 2 } } ,
$$

where $\mu ( \mathbf { o } _ { i , j } )$ is the mean of the opacity values and $\sigma ( \mathbf { o } _ { i , j } )$ is the standard deviation. A particular pixel $k$ is considered activated if it has a value larger than 1 unit of the standard deviation:

$$
\begin{array} { r } { \mathbf { m } _ { i , j , k } = \left\{ \begin{array} { l l } { 1 , } & { \mathbf { o } _ { i , j , k } > \mu ( \mathbf { o } _ { i , j } ) + \sigma ( \mathbf { o } _ { i , j } ) , } \\ { 0 , } & { \mathrm { o t h e r w i s e } . } \end{array} \right. } \end{array}
$$

where $k$ is the index of the pixel in the patch and $\mathbf { m } _ { i , j , k }$ indicates whether the pixel is activated. A histogram $\mathbf { h } _ { i , j }$ of all activation mask $\mathbf { m } _ { i , j } = \{ \mathbf { m } _ { i , j , k } | k = 1 \cdot \cdot \cdot p ^ { 2 } \}$ for the patch output is:

$$
\mathbf { H } = \sum _ { i = 1 , j = 1 } ^ { N , H W / p ^ { 2 } } \mathbf { M } _ { i , j } ,
$$

where $\mathbf { M } _ { i , j } \in \mathbb { N } ^ { p ^ { 2 } }$ is the activation mask for patch $( i , j )$ , $\mathbf { H } \in \mathbb { N } ^ { p ^ { 2 } }$ is the aggregated histogram of all activation masks, and $p$ is the patch size. We select $S$ channel from the histogram $\mathbf { h } _ { i , j }$ for the patch output for all patches onward in training. This effectively implements an $S / p ^ { 2 }$ times reduction in the number of Gaussians for each patch, mimicking the pruning strategy of 3DGS [19]. We provide more in-depth analysis for this histogram-based pruning strategy compared to alternatives with visualizations in the appendix.

Densification. The predicted Gaussian number can naturally increase with more space-time token inputs, either in resolution per frame or temporal frame numbers. The initially trained model provides a good scaffolding for pixel-aligned Gaussians when we increase the input token number in space and time. In the second stage of training, we increase the spatial and temporal resolution by a factor of $R _ { s }$ and $R _ { t }$ , respectively. Combining the densification process and pruning strategy, this would result in $R _ { s } ^ { 2 } \cdot R _ { t } \cdot \bar { S } / p ^ { 2 }$ times of the Gaussians compared to the first stage. We select $R _ { s } = 2$ , $R _ { t } = 4$ $S = 1 0$ , and $p = 1 4$ for all experiments, leading to only $8 0 \%$ of the original number of Gaussians while greatly increasing the sampling rate of space-time by 16 times.

Multi-level spatial-temporal attention. The number of patches participating in the self-attention module $\mathcal { F }$ increases by a factor of $R _ { s } ^ { 2 } \cdot R _ { t }$ , which will slow down optimization and inference significantly. To mitigate this, we propose a temporal level-of-detail attention mechanism to reduce the computational cost. We propose to divide the $N$ input frames into $M$ equal trunks in the highest level. This division limits the attention mechanism in the temporal dimension, but reduces the computation of calculating $n$ total tokens to $O \big ( \frac { n ^ { 2 } } { M } \big )$ . To balance spatial-temporal samples, we construct a temporal level-of-detail structure by alternating the temporal range and spatial resolution, achieving a much smaller overhead while maintaining the ability to handle long temporal windows. For each level $l$ , we reduce the spatial resolution by a factor of $2 ^ { l }$ and increase temporal samples by 2. Empirically, we use level $L = 3$ and $M = 4$ , which leads to an approximately 2 times reduction in the computational cost.

# 3.3 Training

Loss and regularization. We train 4DGT using segments of $W = 1 2 8$ consecutive frames from the monocular video and subsample every 8 frames as input, resulting in $N = 1 6$ input frames. Notably, for the second stage training where we apply techniques mentioned in section 3.2 and section 3.2, we increase the number of input frames to $N = 6 4$ . After obtaining all Gaussian parameters $\{ \mathbf { G } _ { i , j } \}$ from each of the $N$ input frames, we render them to all $W = 1 2 8$ images for self-supervision and compute the MSE loss. Additionally, we add the perceptual LPIPS loss [17] $\mathcal { L } _ { l p i p s }$ and SSIM loss [56] $\mathcal { L } _ { s s i m }$ for better perceptual quality.

$$
\mathcal { L } _ { \mathrm { m s e } } = \sum _ { i = 1 } ^ { W } \frac { \left\| \mathbf { I } _ { i } - \mathbf { I } _ { i } ^ { \prime } \right\| _ { 2 } } { W } , \mathcal { L } _ { \mathrm { l p i p s } } = \sum _ { i = 1 } ^ { W } \frac { \left\| \psi ( \mathbf { I } _ { i } ) - \psi ( \mathbf { I } _ { i } ^ { \prime } ) \right\| _ { 1 } } { W } , \mathcal { L } _ { \mathrm { s s i m } } = \sum _ { i = 1 } ^ { W } \frac { \mathrm { S S I M } ( \mathbf { I } _ { i } , \mathbf { I } _ { i } ^ { \prime } ) } { W } ,
$$

where $\mathbf { I } _ { i }$ denotes the input image and $\mathbf { I } _ { i } ^ { ' }$ is the rendered image, $\psi$ is the pre-trained layers AlexNet [20] and SSIM is the SSIM function [56]. To better regularize the training, we encourage the points to be static and have a long lifespan using:

$$
\mathcal { L } _ { \mathbf { v } } = \sum _ { i = 1 , j = 1 , k = 1 } ^ { N , H W / p ^ { 2 } , p ^ { 2 } } \frac { \| \mathbf { v } _ { i , j , k } \| _ { 1 } } { N H W } , \mathcal { L } _ { \omega } = \sum _ { i = 1 , j = 1 , k = 1 } ^ { N , H W / p ^ { 2 } , p ^ { 2 } } \frac { \| \omega _ { i , j , k } \| _ { 1 } } { N H W } , \mathcal { L } _ { 1 } = \sum _ { i = 1 , j = 1 , k = 1 } ^ { N , H W / p ^ { 2 } , p ^ { 2 } } \frac { \left\| \mathbf { \frac { 1 } { 1 } } _ { i , j , k } \right\| _ { 1 } } { N H W } ,
$$

where $\mathbf { v } _ { i , j , k }$ is the velocity of the Gaussian point, $\omega _ { i , j , k }$ is the angular velocity of the Gaussian point and $\mathbf { l } _ { i , j , k }$ is the life-span of the Gaussian point.

Expert guidance. We observe that training can benefit from leveraging monocular export models in geometry prediction. We extract the depth map $\mathbf { D } _ { i }$ and normal map $\mathbf { N } _ { i }$ from all $W$ frames using DepthAnythingV2 [64] and StableNormal [66] and use them as a pseudo-supervision signal:

$$
\mathcal { L } _ { \mathbf { D } } = \sum _ { i = 1 } ^ { W } \frac { \left\| \mathbf { D } _ { i } - \mathbf { D } _ { i } ^ { ' } \right\| _ { 2 } } { W } , ~ \mathcal { L } _ { \mathbf { N } } = \sum _ { i = 1 } ^ { W } \frac { \left\| \mathbf { N } _ { i } - \mathbf { N } _ { i } ^ { ' } \right\| _ { 2 } } { W } ,
$$

where $\mathbf { D } _ { i } ^ { ' }$ and $\mathbf { N } _ { i } ^ { ' }$ are the predicted depth and normal map rendered using the 2DGS rasterizer [15]. The final loss function for training the feed-forward prediction pipeline is:

$$
{ \mathcal { L } } = { \mathcal { L } } _ { \mathrm { m s e } } + \lambda _ { \mathrm { l p i p s } } { \mathcal { L } } _ { \mathrm { l p i p s } } + \lambda _ { \mathrm { s s i m } } { \mathcal { L } } _ { \mathrm { s s i m } } + \lambda _ { \mathrm { v } } { \mathcal { L } } _ { \mathrm { v } } + \lambda _ { \omega } { \mathcal { L } } _ { \omega } + \lambda _ { 1 } { \mathcal { L } } _ { 1 } + \lambda _ { \mathrm { D } } { \mathcal { L } } _ { \mathrm { D } } + \lambda _ { \mathrm { N } } { \mathcal { L } } _ { \mathrm { N } } ,
$$

where $\lambda _ { \mathrm { l p i p s } }$ $\mathbf { \Phi } _ { \mathrm { o s } } , \lambda _ { \mathrm { s s i m } } , \lambda _ { \mathbf { v } } , \lambda _ { \omega } , \lambda _ { 1 } , \lambda _ { \mathbf { D } }$ and $\lambda _ { \mathbf { N } }$ are the weights for the corresponding loss functions. We set $\lambda _ { \mathrm { l p i p s } } = 2 . 0$ , $\lambda _ { \mathrm { s s i m } } = 0 . 2 , \lambda _ { \mathbf { v } } = 1 . 0 , \lambda _ { \omega } = 1 . 0 , \lambda _ { \mathbf { l } } = 1 . 0 , \lambda _ { \mathbf { D } } = 0 . 1$ and $\lambda _ { \mathbf { N } } = 0 . 0 1$ for all experiments. All weights for the regularization losses are warmed up linearly from 0 to their final values during the first 2500 iterations of training.

# 3 Method 3

3.1 Feed-Forward Dynamic Gaussian Prediction . . . 3   
3.2 Multi-level Pixel & Token Density Control . 5   
3.3 Training . . 6
