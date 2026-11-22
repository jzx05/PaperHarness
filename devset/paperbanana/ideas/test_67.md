# 3 Methods

## Figure caption (what the figure must convey)

Figure 2: The overall pipeline of the opportunistic breast cancer analysis approach. The Pre-Stage employs a pre-trained segmentation network to perform coarse-grained localization and cropping of each breast region. The Main-Stage consists of the proposed Dual-Res Tandem Mamba-3D (DRT-M3D) network, which jointly performs segmentation-based detection of breast lesions and malignancy classification by leveraging dualresolution features (intuitively represented by orange arrows) and facilitates cross-breast feature interaction between bilateral breast regions (green arrows). Please refer to Sec. 3.2, Sec. 3.3 and Fig. 3 for more details.

## Method section

# 3 Methods

# 3.1 Overall Pipeline

Our pipeline for opportunistic breast cancer analysis on non-contrast chest CT (NCCT) scans is illustrated in Fig. 2. It takes the full NCCT 3D volume as input and produces both voxel-wise breast lesion segmentation and breast-level malignancy classification. The segmentation-based detection result highlights both benign and malignant lesions, guiding clinicians to focus on relevant areas. The classification result automatically identifies potentially malignant regions.

To focus on the breast regions within the entire chest CT, we introduce a Pre-Stage using a pre-trained segmentation network to perform coarse localization and cropping of each breast. The Main-Stage performs core analysis on the cropped breast regions, with all methods using consistent pre-processing and post-processing for fair evaluation. Implementation details are provided in Sec. C.

# 3.2 Dual-Res Mamba-3D

We first introduce the Dual-Res Mamba-3D (DR-M3D) network, which addresses the two interrelated yet distinct tasks: segmentation-based detection of breast lesions and malignancy classification on NCCT scans. DR-M3D operates independently on each breast region and also serves as a baseline for our study, in contrast to our full Dual-Res Tandem Mamba-3D (DRT-M3D) model.

3D data embedding Given a 3D CT image $\boldsymbol { X } \in \mathbb { R } ^ { 1 \times \mathrm { D } \times \mathrm { H } \times \mathrm { W } }$ (with 1 for one channel in grayscale CT, and D, H, W for depth, height, and width), we apply a 3D embedding layer to transforms $\boldsymbol { X }$ into the embedded feature map $\bar { \boldsymbol { Y } } \in \mathbb { R } ^ { \mathrm { C \times D _ { p } \times H _ { p } \times W _ { p } } }$ . Each token in $\mathbf { Y }$ with embedding dimension C corresponds to a $\mathrm { p _ { d } \times p _ { h } \times p _ { w } }$ patch in the original image, where $\begin{array} { r } { \mathrm { { p } _ { d } = \frac { D } { D _ { p } } } } \end{array}$ , $\begin{array} { r } { \mathrm { { p } _ { h } = \frac { H } { H _ { p } } } } \end{array}$ , and $\mathrm { { p _ { w } } = \frac { W } { W _ { p } } }$ . We independently apply amplitude-learnable sinusoidal embeddings along each dimension and add them to equally split segments of the embedding space to help preserve spatial structure.

Figure 2: The overall pipeline of the opportunistic breast cancer analysis approach. The Pre-Stage employs a pre-trained segmentation network to perform coarse-grained localization and cropping of each breast region. The Main-Stage consists of the proposed Dual-Res Tandem Mamba-3D (DRT-M3D) network, which jointly performs segmentation-based detection of breast lesions and malignancy classification by leveraging dualresolution features (intuitively represented by orange arrows) and facilitates cross-breast feature interaction between bilateral breast regions (green arrows). Please refer to Sec. 3.2, Sec. 3.3 and Fig. 3 for more details.

Dual-resolution design with mutual fusion To support both fine-grained lesion segmentation and breast-level malignancy classification, DR-M3D adopts a dual-resolution architecture. Specifically, the embedded feature map $Y \in \mathrm { { \mathbb { R } } ^ { C \times D _ { p } \times H _ { p } \times W _ { p } } }$ is further downsampled via 3D MaxPooling to generate a lower-resolution feature map Z ∈ RC′×D′p×H′p×W′p . H ere, $\mathrm { C } ^ { \prime }$ denotes the increased embedding dimension for a more powerful representation for the low-resolution path, and the downsampling factors are defined as $\begin{array} { r } { \mathrm { p _ { d } ^ { \prime } = \frac { D _ { p } } { D _ { p } ^ { \prime } } , \mathrm { p _ { h } ^ { \prime } = \frac { H _ { p } } { H _ { p } ^ { \prime } } } } } \end{array}$ , and $\mathrm { p _ { w } ^ { \prime } = \frac { W _ { p } } { W _ { p } ^ { \prime } } }$ . Thus, $\mathbf { Y }$ and $z$ are used as the initial inputs to the high-resolution (HR) and low-resolution (LR) paths, respectively, denoted as Y 0 and Z 0 in the following text.

As the DRT-M3D block shown in Fig. 3 (a), each DR-M3D block also contains an HR and an LR Mamba-3D sub-block, forming a dual-path structure. From a black-box view, the $i$ -th DR-M3D block defines the mapping $( { \cal Y } ^ { i + 1 } , \bar { \cal Z } ^ { i + 1 } ) = \mathrm { \cal D } { \mathrm { R } } { \mathrm { - } } { \mathrm { M } } 3 \mathrm { D } ^ { i } ( { \cal Y } ^ { i } , { \cal Z } ^ { i } )$ while preserving the spatial resolutions of both paths. The HR path retains spatial details for voxel-level segmentation, whereas the LR path, operating on shorter sequences, captures long-range dependencies crucial for classification.

To facilitate cross-path information exchange, each DR-M3D block integrates a mutual fusion mechanism. Specifically, after the HR Mamba-3D sub-block processes Y i, the output Ỹi+1 is downsampled and projected to match the LR resolution and channel dimension, allowing residual fusion with the LR path. Conversely, the LR output $\widetilde { Z } ^ { i + 1 }$ is upsampled and projected to match the HR shape before being added to the input of the next HR block.

Formally, the internal update process within the $i$ -th DR-M3D block can be expressed as:

$$
\begin{array} { r } { \left\{ \begin{array} { l c } { \widetilde { Y } ^ { i } = Y ^ { i } , } & { \widetilde { Z } ^ { i } = Z ^ { i } + f _ { \mathrm { d o w n } } ^ { i } ( \widetilde { Y } ^ { i + 1 } ) } \\ { \pmb { Y } ^ { i + 1 } = \widetilde { \pmb { Y } } ^ { i + 1 } + f _ { \mathrm { u p } } ^ { i } ( \widetilde { \pmb { Z } } ^ { i + 1 } ) , } & { \pmb { Z } ^ { i + 1 } = \widetilde { \pmb { Z } } ^ { i + 1 } } \end{array} \right. } \end{array}
$$

where

$$
\left\{ \begin{array} { l l } { { \widetilde { Y } } ^ { i + 1 } = \mathrm { M a m b a } { - 3 \mathrm { D } ( \widetilde { Y } ^ { i } ) } } \\ { { \widetilde { Z } } ^ { i + 1 } = \mathrm { M a m b a } { - 3 \mathrm { D } ( \widetilde { Z } ^ { i } ) } } \end{array} \right.
$$

Figure 3: Dual-Res Tandem Mamba-3D block. (a) The high-resolution (HR) path captures fine-grained local features, while the low-resolution (LR) path focuses on global context. The upsampled LR output is fused back to the HR path, facilitating joint feature alignment. (b) The Tandem Mamba-3D block flattens both 3D inputs to 1D with specific dimension-priority flattening modes and concatenates them to form the Tandem Input. This prevents mixing of bilateral information while enabling cross-side feature interaction during selective scanning.

and the downsampling and upsampling transformations are defined as:

$$
\{ \begin{array} {array} { r } { f _ { \mathrm { d o w n } } ^ { i } ( \widetilde { Y } ^ { i + 1 } ) = \mathrm { L i n e a r } _ { \mathrm { C }  \mathrm { C } ^ { i } } [ 3 \mathrm { D } \mathrm { - } \mathrm { M a x } \mathrm { P o o l i n g } ( \widetilde { Y } ^ { i + 1 } ) ] } \\ { f _ { \mathrm { u p } } ^ { i } ( \widetilde { Z } ^ { i + 1 } ) = \mathrm { L i n e a r } _ { \mathrm { C } ^ { i }  \mathrm { C } } \big [ 3 \mathrm { D } \mathrm { - } \mathrm { I n t e r p o l a t i o n } ( \widetilde { Z } ^ { i + 1 } ) \big ] } \end{array} 
$$

Our dual-resolution architecture assigns tasks to different paths, while residual coupling via mutual fusion encourages joint feature alignment. This setup can be seen as a form of soft parameter sharing [9] under a multi-task optimization framework, also emulating how radiologists integrate local and global cues in clinical reading.

# 3.3 Tandem Input for Mamba-3D Blocks

Building on the DR-M3D structure introduced in Sec. 3.2, we further seek to exploit the inherent correlation between bilateral breasts, aiming to mitigate the limited feature richness of NCCT images. To achieve this, we propose the tandem input mechanism as illustrated in Fig. 3 (b), which transforms each sub-block into a Tandem Mamba-3D block, forming the complete DRT-M3D architecture.

Specifically, we organize the tokens from the left and right breasts into a bilateral pseudo-3D space. The right breast occupies the coordinate range from $( \check { 1 } , 1 , 1 )$ to $\left( \mathrm { D } _ { \mathrm { R } } , \mathrm { H } _ { \mathrm { R } } , \mathrm { W } _ { \mathrm { R } } \right)$ , while the left is positioned from $( \mathrm { D _ { R } } + 1 , \mathrm { H _ { R } } + 1 , \mathrm { W _ { R } } + 1 )$ to $\left( \mathrm { D } _ { \mathrm { R } } + \mathrm { D } _ { \mathrm { L } } , \mathrm { H } _ { \mathrm { R } } + \mathrm { H } _ { \mathrm { L } } \right)$ , $\mathrm { W _ { R } } + \mathrm { W _ { L } } \mathrm { ~ , ~ }$ ). For anatomical alignment, the left breast is pre-flipped along the $\mathbf { X }$ -axis, so both regions share the same orientation and are juxtaposed within the extended space, without assuming direct connectivity along any particular axis. By flattening the pseudo-3D volume while skipping unoccupied regions, we obtain the tandem input sequence as shown in Fig. 3 (b), which is equivalent to flattening the left and right breast regions separately with the same mode and then concatenate them end-to-end. The internal different 3D flattening modes and scanning processes follow the Mamba-3D strategy [38, 70], as detailed in Sec. A and illustrated in Fig. 7.

The tandem input design not only ensures that Mamba-3D scans all voxels from one breast before moving to the other, but also guarantees a roughly fixed distance between anatomically symmetric locations in the sequence, allowing the model to better capture cross-breast relationships. The LR path further enhances cross-side modeling by offering a shorter sequence and higher embedding dimensionality. Moreover, the prioritized scanning strategy across different axes aligns with the multi-orientation analysis and comprehensive assessment performed in real clinical evaluation.

# 3.4 Training Procedure

Efficient self-supervised pre-training We adopt the efficient self-supervised pre-training strategy for Mamba-3D blocks proposed in [70], which improves downstream performance and accelerates convergence without extra data. We set the size of jointly masked regions in the HR path to match the downsampling factors $( \mathrm { p _ { d } ^ { \prime } , p _ { h } ^ { \prime } , p _ { w } ^ { \prime } } )$ from HR to LR, with a masking ratio $p _ { \mathrm { m a s k } }$ . This ensures that each LR token is computed only from unmasked HR tokens, avoiding information leakage and allowing for the removal of masked tokens during pre-training.

To construct the masked autoencoder [22, 58, 70], we append $M$ additional DRT-M3D blocks as the decoder following the backbone network. The pretext task is to reconstruct the masked tokens from both the HR and LR outputs via token-to-patch linear projections. The pretraining objective is optimized using a mean squared error (MSE) loss, formulated as:

$$
\mathcal { L } _ { \mathrm { P R E } } = \frac { 1 } { \left| \mathrm { V } _ { \mathrm { m a s k e d } } \right| } \sum _ { j = 1 } ^ { \left| \mathrm { V } _ { \mathrm { m a s k e d } } \right| } \left[ \left( \left[ X _ { \mathrm { Y p r e d } } \right] _ { j } - \left[ X \right] _ { j } \right) ^ { 2 } + \left( \left[ X _ { \mathrm { Z p r e d } } \right] _ { j } - \left[ X \right] _ { j } \right) ^ { 2 } \right]
$$

where $\mathrm { V } _ { \mathrm { m a s k e d } }$ denotes the set of masked voxels.

Joint segmentation and classification fine-tuning We fine-tune the network jointly for voxel-wise lesion segmentation and breast-level malignancy classification, while the network structure enforces partial task decoupling and soft feature interaction through the dual-resolution paths.

For the segmentation task, supervision is applied to the HR path’s output using a hybrid loss composed of the Dice loss [48] and voxel-level cross-entropy (CE) loss:

$$
\mathcal { L } _ { \mathrm { S E G } } = \mathrm { D i c e } \big ( M _ { \mathrm { Y - p r e d } } , M _ { \mathrm { g t } } \big ) + \frac { 1 } { | \mathrm { V } | } \sum _ { j = 1 } ^ { | \mathrm { V } | } \mathrm { C E } \Big ( \big [ M _ { \mathrm { Y - p r e d } } \big ] _ { j } - \big [ M _ { \mathrm { g t } } \big ] _ { j } \Big ) ^ { 2 }
$$

where MY-pred is the segmentation prediction obtained from the HR output Y N−1 via an MLP, $M _ { \mathrm { g t } }$ is the ground truth mask, and $\mathrm { V }$ denotes the set of all voxels in the cropped 3D-image.

For the classification task, supervision is applied to the LR path’s output using standard image-level cross-entropy loss:

$$
\mathcal { L } _ { \mathrm { C L S } } = \mathrm { C E } \left( { \pmb { y } } _ { \mathrm { Z - p r e d } } , { \pmb { y } } _ { \mathrm { g t } } \right)
$$

where ${ \tt y } _ { \mathrm { Z - p r e d } }$ is the predicted malignancy score obtained by applying global average pooling and an MLP to the LR output $Z ^ { N - 1 }$ , and ${ \bf { y } } _ { \mathrm { { g t } } }$ is the ground-truth breast-level malignancy label.

The overall fine-tuning loss is the weighted sum of the two task losses:

$$
\mathcal { L } _ { \mathrm { F T } } = \mathcal { L } _ { \mathrm { S E G } } + \lambda \mathcal { L } _ { \mathrm { C L S } }
$$

where $\lambda$ balances the relative importance of the two tasks. We empirically set $\lambda = 0 . 1$ , reflecting the relative simplicity and higher overfitting risk of the classification task.
