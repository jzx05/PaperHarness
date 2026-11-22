# 3 Methods

## Figure caption (what the figure must convey)

Figure 2: Pipeline of MV-CoLight. In (a), we insert a white puppy as the composite object onto the table between basketballs, and render multi-view inharmonious images, background-only images, and depth maps using a camera trajectory moving from distant to close-up positions. Subsequently in (b), we input a single-view data into the 2D object compositing model, which processes the data through multiple Swin Transformer blocks to output the harmonized result. Finally in (c), we project the multi-view features from 2D models into Gaussian space via $\Phi ( \cdot )$ , combine them with the original inharmonious Gaussian colors projected into 2D Gaussian color space through $\Psi ( \cdot )$ , and then feed them into the 3D object compositing model. The model outputs harmonized Gaussian colors and computes rendering loss by incorporating Gaussian shape attributes.

## Method section

# 3 Methods

In this work, we focus on efficiently synthesizing consistent lighting and shadows to harmonize scenes. Formally, given a background scene and a foreground object, we assume that the inserted object and the background scene are entirely aligned and our task is to produce multi-view renderings that insert, harmonize, and relight the object under novel illumination while maintaining overall coherence, which presents an essential requirement for AR and embodied-intelligence applications that demand real-time, view-consistent integration.

Fig. 2 illustrates our two-stage framework. (1) We begin with an inharmonious scene and convert it into a pixel-aligned 3D Gaussian representation (Sec.3.1). (2) Each image is then processed independently by a transformer-based network for single-view object compositing (Sec.3.2). (3) To achieve multi-view consistency, we concatenate the extracted pixel-wise features with Gaussian-wise features, order them along a Hilbert curve [15], and decode them with a second transformer to predict harmonious Gaussian color attributes (Sec.3.3). (4) Finally, Sec.3.4 describes the loss functions that drive our two-stage training. A brief introduction to Gaussian splatting and the Hilbert curve is provided in the supplementary materials.

Figure 2: Pipeline of MV-CoLight. In (a), we insert a white puppy as the composite object onto the table between basketballs, and render multi-view inharmonious images, background-only images, and depth maps using a camera trajectory moving from distant to close-up positions. Subsequently in (b), we input a single-view data into the 2D object compositing model, which processes the data through multiple Swin Transformer blocks to output the harmonized result. Finally in (c), we project the multi-view features from 2D models into Gaussian space via $\Phi ( \cdot )$ , combine them with the original inharmonious Gaussian colors projected into 2D Gaussian color space through $\Psi ( \cdot )$ , and then feed them into the 3D object compositing model. The model outputs harmonized Gaussian colors and computes rendering loss by incorporating Gaussian shape attributes.

# 3.1 Data Preprocessing

Begin with a composed 3D scene, obtained via synthesis, 3D scanning, or multiview reconstruction pipeline (e.g., [34, 43]), we place a set of cameras orbiting the scene center to obtain multi-view composite images, background-only images, and depth maps. From each view’s images, camera poses, and depth data, we build point maps including 3D positions and colors, then randomly sample a fixed number $M$ of points to initialize the 3D Gaussian model $\mathcal { G } ^ { \prime }$ . During optimization, we fix each Gaussian’s opacity at 1 and adjust only its shape parameters. As illustrated in Fig. 3, we organize 3D Gaussian primitives, each tied to a unique training pixel, into spatially coherent patches by mapping their centers along a space-filling Hilbert curve[15], denoted as mapping $\Phi ( \cdot )$ .

# 3.2 2D Object Compositing

Given an inharmonious composite image $I \in \mathbb { R } ^ { 3 \times H \times W }$ , its background reference $G \in \mathbb { R } ^ { 3 \times H \times W }$ , and depth map D ∈ R1×H×W , we form the input tensor $\{ I , G , { \bar { D } } \}$ and feed it into our 2D object compositing network:

$$
\hat { H } = \mathcal { M } _ { 2 d } ( \{ I , G , D \} ; \theta _ { 2 d } )
$$

where $\hat { H }$ is the predicted harmonized image and $\theta _ { 2 d }$ are the network parameters. Following Grounded DINO [26] and DINO-X [33], we adopt the Swin Transformer as our backbone. Its shifted-window attention mechanism achieves linear computational complexity with respect to image size, while the hierarchical pyramid structure ensures high hardware efficiency. Compared to the original transformer architecture, swin transformer delivers superior performance across a variety of vision tasks, yet requires fewer FLOPS and parameters under the same input resolution.

Specifically, $\mathcal { M } _ { 2 d }$ begins with several $3 \times 3$ convolutions to extract shallow features, which are then partitioned into non-overlapping $P \times P$ patches and fed into $L$ Swin Transformer layers [27]. For each layer $i \in \{ 1 , \ldots , L \}$ , the input $F _ { i - 1 }$ is normalized, processed by window-based multi-head self-attention with a residual connection, renormalized, passed through an MLP with a second residual

Figure 3: Mapping multi-view observations into a 2D Hilbert-ordered Gaussian color map. Starting from inharmonious multi-view images, depth maps, and camera poses, we compute per-view point maps and randomly sample $M$ points to initialize 3D Gaussian primitives, which we then optimize to fit the scene. Next, we construct a 3D Hilbert curve through the Gaussian centers and assign each primitive to its nearest curve point, yielding an ordered 1D sequence. Finally, we fold this sequence into a 2D grid along a 2D Hilbert curve, producing a spatially coherent projection in which each pixel encodes the color of its corresponding Gaussian.

skip, and output as $F _ { i }$ , as summarized by

$$
\begin{array} { r l } & { \hat { F } _ { i } = \mathrm { W - A t t e n } \big ( \mathrm { L N } ( F _ { i - 1 } ) \big ) + F _ { i - 1 } , } \\ & { F _ { i } = \mathrm { M L P } \big ( \mathrm { L N } ( \hat { F } _ { i } ) \big ) + \hat { F } _ { i } . } \end{array}
$$

At inference time, $\mathcal { M } _ { 2 d }$ is applied independently to each input. We extract the output feature maps $F \in \mathbb { R } ^ { m \times n \times H \times W }$ from the final attention block, where $m$ is the number of views and $n$ is the feature dimension. These features are then transformed into 3D Gaussians via the mapping function $\Phi ( \cdot )$ for downstream 3D compositing network (Sec. 3.3). See supplementary material for more details.

# 3.3 3D Object Compositing

For 3D object compositing, we seek an illumination-consistent Gaussian model $\mathcal { G }$ that preserves each primitive’s 3D position $( x , y , z )$ , scale, and rotation from the inharmonious model $\mathcal { G } ^ { \prime }$ , but updates only its color attributes $\mathcal { C } ^ { \prime }$ . Thus, we freeze all positional and geometric parameters and learn a color-only mapping. Inspired by recent advancements [47, 5] in processing point clouds with transformers, like Point Transformer V3, we use a mapping $\Psi$ that first linearizes the sparse 3D Gaussians into a 1D sequence via a 3D Hilbert curve and then arranges them into a 2D grid by the inverse 2D Hilbert curve. We concatenate these Gaussian-wise features, combining the transformed 2D colors and the $\mathcal { M } _ { 2 d }$ features via $\Phi ( \cdot )$ , and feed them into our 3D compositing network:

$$
I _ { \hat { \mathcal { C } } } = \mathcal { M } _ { 3 d } \big ( \{ \Psi ( \Phi ( F ) ) , \Psi ( \mathcal { C } ^ { \prime } ) \} ; \theta _ { 3 d } \big ) ,
$$

where $\theta _ { 3 d }$ are the network parameters and $\scriptstyle { \mathcal { C } } ^ { \prime }$ are the original inharmonious Gaussian colors. The output $I _ { \hat { \mathcal { C } } }$ gives harmonious, view-consistent colors, which we back-project onto the 3D Gaussians to complete the compositing. Notably, $\mathcal { M } _ { 3 d }$ adopts the similar architectural designs as $\mathcal { M } _ { 2 d }$ , differing only in its input and output dimensions. Please refer to supplementary material for more details.

# 3.4 Loss Design

During the two-stage training process, we employ similar loss function design, utilizing mean-square error loss $\mathcal { L } _ { m s e }$ loss and perceptual loss ${ \mathcal { L } } _ { p }$ to optimize the object compositing models:

$$
\mathcal { L } _ { 2 d } = \mathcal { L } _ { m s e } ( \hat { H } , H ) + \lambda \mathcal { L } _ { p } ( \hat { H } , H )
$$

$$
\mathcal { L } _ { 3 d } = \beta ( \mathcal { L } _ { m s e } ( I _ { \hat { \mathcal { C } } } , \Psi ( \mathcal { C } ) ) + \lambda \mathcal { L } _ { p } ( I _ { \hat { \mathcal { C } } } , \Psi ( \mathcal { C } ) ) ) + \frac { ( 1 - \beta ) } { n } \sum _ { i = 1 } ^ { n } ( \mathcal { L } _ { m s e } ( \hat { H } _ { i } , H _ { i } ) + \lambda \mathcal { L } _ { p } ( \hat { H } _ { i } , H _ { i } ) )
$$

Table 1: Single-view quantitative performance on our purposed dataset and the Objects With Lighting dataset [41]. We report visual quality metrics, inference time and memory storage, highlighting the best and second-best in each category. Our\* and Our† denote our method without depth input and without both depth and background input, respectively.   
Figure 4: Single-view qualitative comparison with SOTA methods [48, 4, 12, 38, 53, 52, 54] on our proposed dataset and public datasets [53, 41], with differences highlighted via colored patches. Compared to existing baselines, our method successfully generates illumination consistent with the background and physically plausible shadows while decoupling highlights from inserted objects, demonstrating generalization capabilities on out-of-domain datasets. The method in the green box does not incorporate background images as input, whereas the others do.

where $H _ { i }$ and $\hat { H _ { i } }$ denote the ground truth images and the rendered images from the harmonized Gaussian $\mathcal { G } ^ { \prime }$ , which is composed of $\mathcal { C } ^ { \prime }$ and shape parameter from $\mathcal { G }$ , $\lambda$ and $\beta$ are the hyper-parameter and set as 0.05 and 0.5 by default.
