# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of the Genesis architecture for joint video and LiDAR generation. A dual-branch design processes shared semantic conditions via camera and LiDAR pathways, using STDiT blocks for spatiotemporal generation and a BEV encoder for geometric alignment.

## Method section

# 3 Method

In this section, we present Genesis, a unified generation framework designed to jointly synthesize multi-view video and LiDAR point cloud data with fine-grained semantic consistency.

Overview. As shown in Fig. 2, Genesis is architected as a unified world model with a dualbranch design that jointly synthesizes multimodal driving scenes, including videos and LiDAR point clouds. The camera branch leverages a DiT-based spatiotemporal diffusion backbone with a 3D-VAE encoder for fine-grained visual dynamics (Sec. 3.2), while the LiDAR branch employs a BEV-aware autoencoder with NeRF-style rendering and adaptive sampling for accurate geometric reconstruction (Sec. 3.3). Both branches are jointly conditioned on scene layouts, intermediate video latent features, and structured scene semantics to maintain strong cross-modal consistency. Semantic priors such as captions are derived from our DataCrafter module (Sec. 3.1) and injected as global conditioning to enhance alignment across modalities. More architectural details are provided in the supplementary material (Sec. A).

# 3.1 DataCrafter Module for Scene-Level Semantics

We propose DataCrafter, a structured captioning framework designed for multi-view autonomous driving videos. As illustrated in Fig. 3, given multi-view input $\bar { V = \{ V _ { 1 } , \ldots , V _ { K } \} }$ , we segment it

Figure 3: DataCrafter pipeline for structured multi-view captioning. Videos are segmented and filtered via a VLM-based quality checker (1–2), then per-view captions are generated and fused into coherent, structured descriptions (3–4). Steps 1–4 are used during training, while only 3–4 are used at inference.

into clips $\mathcal { C } = \{ c _ { 1 } , \ldots , c _ { N } \}$ via a scene boundary detector. Each clip is scored by a visual-language model (VLM)-based module:

$$
\begin{array} { r } { S ( c _ { i } ) = \lambda _ { 1 } Q _ { \mathrm { c l a r i t y } } ( c _ { i } ) + \lambda _ { 2 } Q _ { \mathrm { s t r u c t u r e } } ( c _ { i } ) + \lambda _ { 3 } Q _ { \mathrm { a e s t h e t i c s } } ( c _ { i } ) , } \end{array}
$$

where $Q$ terms represent VLM-derived subscores and $\lambda _ { i }$ are fixed weights.

To ensure consistency across overlapping views, we introduce a multi-view consistency module. Let ${ \mathcal { V } } _ { k }$ denote the caption from view $V _ { k }$ . Each caption is encoded via a pre-trained VLM:

$$
\hat { \mathcal { V } } = \mathcal { F } ( \{ \phi ( \mathcal { V } _ { k } ) \} _ { k = 1 } ^ { K } ) ,
$$

where $\phi ( \cdot )$ is a language encoder and $\mathcal F ( \cdot )$ performs summarization and redundancy removal.

Finally, we produce a structured caption for each clip $c _ { i }$ :

$$
\mathcal { V } _ { i } = \left\{ E _ { i } , \{ ( o _ { j } , b _ { j } , d _ { j } ) \} _ { j = 1 } ^ { M _ { i } } \right\} ,
$$

where $E _ { i }$ encodes global scene context (e.g., weather, road, time), and each object is represented by its category $o _ { j }$ , bounding box $b _ { j } = ( x _ { 1 j } , y _ { 1 j } , x _ { 2 j } , y _ { 2 j } )$ , and grounded description $d _ { j }$ .

This hierarchical design enables coherent and detailed scene-level and object-level captioning across time and views. More information about DataCrafter can be found in Sec. A.

Figure 4: Left: STDiT-Block-C of Camera branch. Right: STDiT-Block-L of Lidar branch.

# 3.2 Video Generation Model

To ensure coherent multi-view video generation, a DiT-based diffusion backbone is extended with 3D-aware latent encoding and conditioned on scene-level priors—including road topology and linguistic descriptions via attention mechanisms, enabling spatial alignment, temporal consistency, and semantic fidelity.

Structured Semantic Priors and Cross-View Conditioning. To enable view-consistent and semantically grounded video generation, a structured BEV layout $S ^ { l } = \{ \mathcal { L } , \mathcal { H } , B \}$ is constructed as shown in Fig. 5, where $\mathcal { L } , \mathcal { H }$ , and $\boldsymbol { B }$ denote lane segments, human pose keypoints, and 3D vehicle bounding boxes, respectively. Each element in $S ^ { l }$ is projected onto the 2D image plane of view $v$ using calibrated intrinsics $K _ { v }$ and extrinsics $E _ { v }$ , resulting in a set of view-specific semantic control maps $\mathcal { M } _ { v } \in \mathbb { R } ^ { H \times W \times C }$ . These projected maps—comprising layout curves, pose skeletons, and instance masks—are subsequently encoded and fed into a Control-DiT module.

Figure 5: Illustration of the scene layouts projection pipeline, which enables view-consistent and semantically grounded video generation.

Specifically, each block of the spatiotemporal diffusion transformer receives guidance from $\mathcal { M } _ { v }$ via cross-attention, allowing the model to integrate structured priors at every denoising timestep. The forward process at timestep $t$ for view $v$ is formulated as:

$$
\begin{array} { r } { z _ { v } ^ { ( t ) } = \mathrm { D i T } _ { \theta } \big ( z _ { v } ^ { ( t - 1 ) } \big ) + \mathrm { C r o s s A t t n } ( z _ { v } ^ { ( t - 1 ) } , \mathcal { M } _ { v } ) , } \end{array}
$$

where $\operatorname { D i T } _ { \theta }$ denotes the base diffusion transformer and CrossAttn represents the conditional modulation induced by $\mathcal { M } _ { v }$ .

Pedestrian Pose Enhancement. To enhance dynamic scene semantics, human keypoints are detected using YOLOv8x-Pose and projected into each view, forming semantic channels that augment layout and instance conditions.

Latent Encoding via 3D VAE. To ensure spatiotemporal consistency of control signals, a 3D Variational Autoencoder (VAE) is employed to compress the multi-frame scene layouts $S ^ { l }$ and images into a latent representation $z \in \dot { \mathbb { R } } ^ { f \times c \times h \times w }$ . The decoder reconstructs the RGB images from the denoised latents.

Scene-Level Caption Conditioning. To encode high-level semantics, descriptive captions are generated via the DataCrafter module and processed using a pre-trained T5 encoder:

$$
e _ { \mathrm { c a p } } = \mathcal { E } _ { \mathrm { t e x t } } ( \mathrm { c a p t i o n } ) , \quad z _ { s } = \mathcal { E } _ { \mathrm { l a y o u t } } ( s ) .
$$

Both embeddings are used as conditioning inputs via cross-attention in the DiT blocks:

$$
\hat { z } _ { i } = \mathrm { C r o s s A t t n } ( q = z _ { i } , k = [ e _ { \mathrm { c a p } } , z _ { s } ] , v = [ e _ { \mathrm { c a p } } , z _ { s } ] ) .
$$

Spatiotemporal Control via STDiT-Block-Cam. As shown in Fig. 4, our model integrates a Semantic-Aligned Control Transformer to modulate early-stage diffusion blocks. semantic features are injected via control attention:

$$
h _ { i } ^ { \mathrm { c t r l } } = \mathrm { A t t n } ( h _ { i } ^ { \mathrm { b a s e } } , z _ { s } ) , \quad i = 1 , \ldots , K .
$$

This module works in parallel with the core DiT pipeline, which includes spatial self-attention, crossview attention, and temporal attention blocks to ensure view consistency and motion smoothness.

# 3.3 Lidar Generation Model

Lidar generation model is composed of two modules: a Point Cloud AutoEncoder Module for reconstructing point clouds and a SpatioTemporal Diffusion Module for generating Bird’s-EyeView(BEV) representation.

Point Cloud AutoEncoder. We design a BEV representation autoencoder to compress sparse and unordered point clouds into structured latent embedding. Inspired by [49, 48], we first voxelize the point clouds into BEV grids and then employ a Swin Transformer [24] backbone to downsample the BEV features by a factor of $8 \times$ in spatial aspect and output the latent hidden feature with channel

4, which is further used in the SpatioTemporal Diffusion Module, as shown in Fig. 4. We decode point clouds from this latent embedding via a Swin-based decoder and a NeRF [28]-based rendering module. We adopt spatial skipping algorithm [48] to avoid the accumulated errors introduced by empty grids. The total training losses include vanilla depth L1 loss [15], occupancy loss [27], and surface regularization loss [17]. Furthermore, we propose a simple post-process algorithm to filter those noisy points generated from nerf rendering process. Specifically, we use filter point cloud that falls within grids, the occupancy value of which is smaller than the threshold.

Spatiotemporal Diffusion with ControlNet-Branch. With the latent embedding from the Point Cloud AutoEncoder Module, we design a diffusion network to learn this representation to generate realistic point clouds. Similar to the structure adopted in the video generation, we use a dual DiTbased network with ControlNet assistance. For semantic condition input, we use scene captions and scene layouts to provide structured scene priors. To keep cross modal consistency, we use the camera branch’s RGB video outputs as another condition input. We adopt widely used LSS [29] algorithm to convert the perspective images to BEV feature. For geometric condition input, we encode 3D bounding boxes into embeddings for providing accurate foreground information. The image BEV feature is concatenated with the scene layouts latent feature and then send into the ControlNet branch as input. For a given latent token $z _ { i }$ at block $i$ , the cross-attention operation cloud be formulated as:

$$
\hat { z } _ { i } = \mathrm { C r o s s A t t n } ( q = z _ { i } , k = [ e _ { \mathrm { c a p } } , e _ { \mathrm { b o x } } ] , v = [ e _ { \mathrm { c a p } } , e _ { \mathrm { b o x } } ] ) ,
$$

where the embeddings $e _ { \mathrm { c a p } }$ and $e _ { \mathsf { b o x } }$ are derived from road sketches and 3D bounding boxes respectively. To ensure temporal coherence, the STDiT-Block-L applies multi-head self-attention operation. Given input $z ^ { \prime }$ , the tokens are updated as $\bar { z } = \mathrm { M H S A } ( z ^ { \prime } ) + z ^ { \prime }$ . The entire LiDAR diffusion model is trained using a rectified flow schedule [6] to enhance generation quality.
