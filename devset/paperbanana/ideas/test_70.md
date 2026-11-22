# 3 Our Method

## Figure caption (what the figure must convey)

Figure 2: The architecture of our Dynam3D framework. Our Dynam3D takes posed monocular RGB and depth images as input and outputs atomic navigation actions. It encodes and updates multi-level 3D representations for scene understanding and target localization. The 3D tokens, navigation instructions and history actions are then consolidated into the 3D-VLM for next action prediction.

## Method section

# 3 Our Method

Overview. Figure 2 shows the framework of our Dynam3D for vision-and-language navigation. The framework takes the posed monocular RGB and depth images as input, and outputs atomic navigation actions such as turning, moving forward, stopping etc. Our Dynam3D maintains a set of patch feature points to encode the generalizable feature field [15] used to render the panoramic 3D patch tokens of the agent. Furthermore, our Dynam3D layer-by-layer encodes and updates 3D instance representations and large-scale cube zone representations for multi-level scene understanding and target localization (cf. Section 3.1). These multi-level 3D tokens, navigation instructions and history actions are then fed into a 3D-VLM for next action prediction (cf. Section 3.2).

# 3.1 Dynamic Layered 3D Representation Model

We first design and pre-train a multi-level 3D representation model to acquire language-aligned 3D representations encompassing both fine-grained details and global layouts.

Encoding the Patch Feature Points. To memorize the geometry and semantics of 3D environments, we follow HNR [45] and g3D-LF [15] in using CLIP-ViT-L/ $1 4 @ 3 3 6 \mathrm { p x }$ [11] as the encoder for RGB images to extract 2D patch features $\{ \mathbf { g } _ { t , i } \in \mathbb { R } ^ { 7 6 8 } \} _ { i = 1 } ^ { I }$ . $\mathbf { g } _ { t , i }$ denotes the $i$ -th patch feature of the 2D feature map extracted from $t$ -th frame observed by the agent and $I = 2 4 \times 2 4$ . The patch features $\{ \mathbf { g } _ { t , i } \} _ { i = 1 } ^ { I }$ are then project to the corresponding 3D world coordinates $\{ P _ { t , i } \} _ { i = 1 } ^ { I }$ using the depth map and camera parameters. For each feature $\mathbf { g } _ { t , i }$ , the observed horizontal orientation $\theta _ { t , i }$ and the regional size $s _ { t , j }$ are also calculated and stored to enhance the spatial representation. The set of feature points $\mathcal { M }$ can therefore be updated online as:

Figure 2: The architecture of our Dynam3D framework. Our Dynam3D takes posed monocular RGB and depth images as input and outputs atomic navigation actions. It encodes and updates multi-level 3D representations for scene understanding and target localization. The 3D tokens, navigation instructions and history actions are then consolidated into the 3D-VLM for next action prediction.

$$
\mathcal { M } _ { t } = \mathcal { M } _ { t - 1 } \cup \{ [ \mathbf { g } _ { t , i } , P _ { t , i } , \theta _ { t , i } , s _ { t , i } ] \} _ { i = 1 } ^ { I } .
$$

Updating the Patch Feature Points. As shown in Figure 3, we employ the Frustum Culling strategy to dynamically update the feature points set $\mathcal { M }$ by discarding outdated features and incorporating new ones, which differs from previous methods [46, 45, 28, 15] simply add new feature points regardless of object motion or removal. Specifically, after obtaining the observed depth image $\mathbf { D } _ { t } \in \mathbb { R } ^ { H \times W }$ , the frustum culling strategy transforms the 3D world coordinate $P _ { w } \in \mathcal { M }$ of each feature point into the pixel coordinate of the depth image using the camera pose $[ \mathbf { R } , \mathbf { T } ]$ and camera intrinsics $\mathbf { K }$ as follows:

$$
P _ { c } ^ { \top } = \left[ \begin{array} { l } { x _ { c } } \\ { y _ { c } } \\ { z _ { c } } \end{array} \right] = \mathbf { R } P _ { w } ^ { \top } + \mathbf { T } , \quad \left[ \begin{array} { l } { u } \\ { v } \\ { 1 } \end{array} \right] = \frac { 1 } { z _ { c } } \mathbf { K } \left[ \begin{array} { l } { x _ { c } } \\ { y _ { c } } \\ { z _ { c } } \end{array} \right] ,
$$

FrustumCulling $( P _ { w } )$ , $\mathrm { i f ~ } 0 < z _ { c } < \operatorname* { m i n } ( d _ { u , v } + \delta , \Delta ) , \ 0 < u < H , \ \mathrm { a n d ~ } \ : 0 < v < W .$

$d _ { h , w }$ denotes the depth value in row $h$ and column $w$ of the depth image $\mathbf { D } _ { t } \in \mathbb { R } ^ { H \times W }$ . A feature point $P _ { w }$ is removed from the feature points set $\mathcal { M }$ by the FrustumCulling(·) function when $0 < z _ { c } < \operatorname* { m i n } ( d _ { u , v } + \delta , \Delta )$ , $0 < u < H$ and $0 < v < W$ , where $\delta$ is a noise threshold and $\Delta$ is the farthest culling distance. The frustum culling is first applied and followed by adding the new feature points when a RGB-D observation is obtained.

Dynamically Encoding 3D Instance Representations. Due to the overwhelming volume of 3D patch features, a direct employment as visual input to 3D-VLM is computationally and economically impractical. In contrast to voxel-level pooling approaches, e.g. LLaVA-3D [44], our Dynam3D encodes features at the 3D instance level since target localization in navigation instructions is mostly described in terms of object instances. As illustrated in Figure 2, FastSAM [12] rapidly segments the observed RGB image into a set of 2D instance masks. Within each mask, a transformer-based instance encoder aggregates the corresponding patch features $\{ \mathbf { p } _ { m } \} _ { m = 1 } ^ { M }$ into a compact instance-level representation $\mathcal { O }$ m m=1 using a learnable token $\{ \mathbf { g } _ { m } \} _ { m = 1 } ^ { M }$ with positional embeddings $\mathbf { q }$ as query:

Figure 3: Left: Illustration of the feature points update and frustum culling strategy. Right: The supervision of feature distillation and 3D-language contrastive learning for our Dynam3D model.

$$
\begin{array} { r l } & { \mathbf { p } _ { m } = \mathbf { M } \mathbf { L } \mathbf { P } ( \mathbf { \phi } [ P _ { m } - \mathrm { A v e r a g e } ( \{ P _ { m } \} _ { m = 1 } ^ { M } ) , s _ { m } , \cos ( \theta _ { m } ) , \sin ( \theta _ { m } ) ] \mathbf { \phi } ) , } \\ & { \mathbf { \phi } ^ { \mathcal { O } } = \mathrm { I n s t a n c e } \mathrm { E n c o d e r } ( \mathbf { q } , \{ \mathbf { g } _ { m } \oplus \mathbf { p } _ { m } \} _ { m = 1 } ^ { M } ) . } \end{array}
$$

In contrast to simple 2D instance representations, 3D instances require both multi-view and geometric consistency, enabling the agent to identify the same instance across different views. To this end, we train a Merging Discriminator to integrate 2D instance representations into consistent 3D instances, as shown in Figure 2. Initially, each 2D instance is treated as a new 3D instance. At each subsequent step, for every new 2D instance, the Top-K nearest existing 3D instances are retrieved. The Merging Discriminator evaluates each 2D–3D instance candidate pair using semantic and geometric encodings to determine correspondence. If no match is found among the Top-K candidates, a new 3D instance is created. Otherwise, the 2D instance is merged with the most similar 3D instance by concatenating their patch features and updating the 3D instance representation through the instance encoder. The 3D representation is updated with the remaining relevant patches when the outdated patches are removed via Frustum Culling. We discard the 3D instance in the case where all patches are removed.

We train the Merging Discriminator using over 5K rooms with 3D instance segmentation data: ScanNet [47], HM3D [48], Matterport3D [22] and 3RScan [49], where the annotation of instances of point clouds are processed for each point with world coordinate and instance ID. Ground truth instance IDs are assigned to patches by searching the nearest matching instance point from annotated instance point clouds. For each 2D or 3D instance, the majority ID of their patches determines the ground truth instance ID. The Merging Discriminator is trained with a binary classification loss, where the label is positive $\mathcal { G } = 1 \dot { }$ ) if the 2D and 3D instances share the same ground truth instance $\mathrm { I D }$ , or negative $\mathcal { G } = 0$ ) otherwise:

$$
\mathcal { L } _ { s e g m } = \frac { 1 } { J } \sum _ { j = 1 } ^ { J } \sum _ { k = 1 } ^ { K } \mathrm { C r o s s E n t r o p y } ( \mathrm { M e r g i n g D i s c r i m i n a t o r } ( \mathcal { O } _ { j } ^ { 2 D } , \mathcal { O } _ { k } ^ { 3 D } , D _ { j , k } ) , \mathcal { G } _ { j , k } ) .
$$

The function MergingDiscriminator $( \cdot )$ is an MLP network which takes as input the 2D instance features $\mathcal { O } _ { j } ^ { 2 D }$ , 3D instance features $\mathcal { O } _ { k } ^ { 3 D }$ and their Euclidean distance $D _ { j , k }$ , and outputs a 2-dimensional logit vector. After extensive pre-training, the function MergingDiscriminator $( \cdot )$ efficiently integrates 2D instances into existing 3D instances to maintain mult-view and geometrically consistent 3D representations that can be updated.

Feature Distillation and Language Alignment for 3D Instances. To align 3D instances with language semantics, we leverage contrastive learning on large-scale 3D-language pairs from SceneVerse [50] and g3D-LF [15]. Given a 3D instance feature $\mathcal { O } _ { i }$ and its corresponding annotated language description feature $\tau _ { i }$ extracted from CLIP text encoder, we treat $\mathcal { T } _ { i }$ as the positive sample and descriptions of other instances serve as negatives:

$$
\mathcal { L } _ { i n s t a n c e \_ t e x t } = \frac { 1 } { I } \sum _ { i = 1 } ^ { I } \mathrm { C r o s s E n t r o p y } ( \{ \mathrm { C o s S i m } ( \mathcal { O } _ { i } , \mathcal { T } _ { j } ) / \tau \} _ { j = 1 } ^ { J } , i ) .
$$

However, the generalization ability is limited by the scale of 3D-language data remains substantially smaller than that of image-language datasets: millions vs. billions [11]. We thus further enhance generalization by distilling visual knowledge from CLIP [11] into our Dynam3D model:

$$
\mathcal { L } _ { i n s t a n c e \_ d i s t i l l a t i o n } = \frac { 1 } { I } \sum _ { i = 1 } ^ { I } \mathrm { C r o s s E n t r o p y } ( \{ \mathrm { C o s S i m } ( \mathcal { O } _ { i } , \mathcal { O } _ { j } ^ { g t } ) / \tau \} _ { j = 1 } ^ { J } , i ) .
$$

To obtain the ground-truth instance feature $\mathcal { O } _ { i } ^ { g t }$ for distillation, we apply FastSAM to generate 2D instance masks and adopt the Masked Average Pooling (MAP) strategy from Feature Splatting [51] to average pool patch-level features within each instance mask and obtain $\mathcal { O } _ { j } ^ { g t }$ . However, we observe that the instance-level features extracted in this strategy are interfered by noise from the overall image background. The ground-truth instance features of the same 3D instance obtained from different views exhibit a significant gap, which greatly affects the effectiveness of distillation since one of our goals is to achieve multi-view consistency in the representation of 3D instances. Consequently, we propose a strategy of Subspace Contrastive Learning:

$$
\mathcal { L } _ { s u b s p a c e \_ d i s t i l l a t i o n } = \frac { 1 } { I } \sum _ { i = 1 } ^ { I } \mathrm { C r o s s E n t r o p y } \big ( \{ \mathrm { C o s S i m } ( ( \mathcal { O } _ { i } - \mathcal { V } _ { j } ) , ( \mathcal { O } _ { j } ^ { g t } - \mathcal { V } _ { j } ) ) / \tau \} _ { j = 1 } ^ { J } , i \big ) ,
$$

where $\nu _ { j }$ is computed by average pooling all patch features within the given 2D view to yield the local semantic center of this view, i.e. semantic subspace. In Equation 6, instance features are optimized by maximizing cosine similarity with respect to the origin of the CLIP semantic space as the anchor. As a result, positive samples are pulled closer and negative samples are pushed farther apart. However, ground truth bias of different views can impede this contrastive process. In Equation 7, we replace the origin anchor with semantic center $\nu _ { j }$ of the view to mitigate the bias effect, impose a stronger optimization constraint and promote a sparser feature space with improved representational capacity.

Feature Distillation and Language Alignment for 3D Zones. As shown in Figure 2 and Figure 3, we introduce the zone-level representations $\mathcal { Z }$ to further capture coarse-grained spatial layout context. Specifically, our Dynam3D partitions the 3D world coordinate space into uniform cubic zones (each spanning several cubic meters) and employs a zone encoder to aggregate the instance-level features $\mathcal { O }$ within each zone to obtain $\mathcal { Z }$ . The encoding process is similar to Equation 3. For feature distillation at the zone level, our Dynam3D adopts a relatively simple strategy: it uses a zone encoder to aggregate 3D instances that belong to the same 2D view, and then aligns the aggregated zone representation $\mathcal { Z }$ with the CLIP feature of the entire 2D view. Although the aggregated instances do not strictly come from the same cube zone, this approach ensures the quality of the distilled ground-truth features. For zone-level language alignment, we follow g3D-LF [15] to use Fine-grained Contrastive Learning for long-text contrastive supervision. Specifically, we compute an affinity matrix between the instance representations within a zone and the long-text representations to measure similarity, and then perform contrastive learning across different zones and texts.

# 3.2 3D Vision-Language Model for Navigation

As illustrated in Figure 2, Dynam3D constructs hierarchical 3D representations, spanning from fine-grained object instances to large-scale environmental zones. Leveraging these multi-level 3D representations as perceptual inputs, we introduce a dedicated 3D Vision-Language Model (3D-VLM) tailored for VLN tasks.

Encoding Panoramic 3D Patch Tokens via Generalizable Feature Fields. To effectively capture fine-grained geometric and semantic information within the surrounding panorama of the agent, we build upon the approach of g3D-LF [15] and adopt a generalizable feature field model to predict agent-centric 3D patch tokens. Specifically, we uniformly sample $1 2 \times 4 8$ rays covering a $9 0 ^ { \circ }$ vertical and $3 6 0 ^ { \circ }$ horizontal field-of-view around the agent, rendering both the 3D patch features $\hat { \bf g }$ and their corresponding depth estimates. These features with positional embeddings provide rich and spatially grounded representations of the scene geometry and semantics from the egocentric viewpoint.

Multimodal Reasoning and Action Prediction. To balance multimodal reasoning capabilities with computational efficiency, the 3.8 billion-parameter LLaVA-Phi-3-mini [52, 53] is integrated into the proposed 3D-VLM framework. Since the 3D tokens (patch-instance-zone) are aligned with the semantic space of CLIP-ViT- $\mathcal { L } / 1 4 @ 3 3 6 \mathrm { p x }$ [11], the strong multimodal understanding and reasoning abilities of this 2D-VLM can be effectively transferred to the 3D domain.

As shown in Figure 2, the input and output format of our 3D-VLM is:

Input: $< u s e r > \{ p a t c h \_ t o k e n s \} \{ i n s t a n c e \_ t o k e n s \} \{ z o n e \_ t o k e n s \} \{ i n s t r u c t i o n s i t i o n s t r a c t i o n s i t i o n s t r a c e \_ t o k e n s \} \{ i n s t a n c e t h e n s i t i o n s i t i o n s p a r a m e t e r s$ on_tokens} {history_action_tokens $\} < e n d > < a s s i s t a n t >$

Output: Next action: 1) Turn left $\theta$ degree. 2) Turn right $\theta$ degree. 3) Forward $d \mathrm { c m } . 4$ ) Stop.

<user> is a special token in LLaVA [36] used to indicate that the following tokens are context. <end> marks the end of a sequence.<assistant> indicates that the following tokens are the response of the model. To encode the relative positional relationship between 3D tokens and the agent, the relative coordinates $[ x _ { c } , y _ { c } , z _ { c } ]$ , i.e. camera coordinates of each 3D token to the agent are calculated along with the relative distance $D _ { c }$ and the relative horizontal angle $\theta _ { c }$ . $[ x _ { c } , y _ { c } , z _ { c } , D _ { c } , c o s ( \theta _ { c } ) , s i n ( \theta _ { c } ) ]$ of each token are then fed into a MLP network to generate the corresponding positional embeddings.

The 3D patch tokens $\{ p a t c h \_ t o k e n s \}$ rendered from the generalizable feature field are organized in a row-major order of $1 2 \times 4 8$ tokens, starting from the rays directly behind the agent and proceeding clockwise. This strategy is similar to that used in the pre-trained LLaVA-Phi-3-mini model [52, 53] when handling a single-view image. The instance tokens $\{ i n s t a n c e \_ t o k e n s \}$ and zone tokens $\{ z o n e \_ t o k e n s \}$ are sorted by their Euclidean distance to the agent from nearest to farthest. As shown in Figure 2, 3D-VLM outputs atomic actions with turning angles or movement distances. The history actions $\{ h i s t o r y \_ a c t i o n \_ t o k e n s \}$ store the four most recent action texts, padding with the special token $< n o n e >$ if fewer than four are available.
