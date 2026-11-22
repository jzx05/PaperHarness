# 3 Point-MaDi

## Figure caption (what the figure must convey)

Figure 2: The pipeline of our Point-MaDi framework. The encoder adopts a center diffusion process, where noise is added to the centers of both visible and masked patches. A multilayer perceptron (MLP) maps the noisy centers to positional embeddings, and both these and visible patch embeddings are input to a transformer to predict the clean centers. The decoder performs a patch diffusion process, conditioned on the visible tokens and the predicted centers, to progressively denoise and reconstruct the masked patches. The chamfer distance guides the patch reconstruction, while the stop gradient (SG) operation prevents leakage of ground-truth masked patch positions during pre-training.

## Method section

# Point-MaDi: Masked Autoencoding with Diffusion for Point Cloud Pre-training

Xiaoyang Xiao1, Runzhao $\mathbf { Y a o 1 }$ , Zhiqiang Tian2, Shaoyi $\mathbf { D } \mathbf { u } ^ { 1 * }$   
1 State Key Laboratory of Human-Machine Hybrid Augmented Intelligence,   
National Engineering Research Center for Visual Information and Applications,   
and Institute of Artificial Intelligence and Robotics, Xi’an Jiaotong University 2 School of Software Engineering, Xi’an Jiaotong University lopeture@stu.xjtu.edu.cn, rzy3320@163.com zhiqiangtian@xjtu.edu.cn, dushaoyi@xjtu.edu.cn

# Abstract

Self-supervised pre-training is essential for 3D point cloud representation learning, as annotating their irregular, topology-free structures is costly and labor-intensive. Masked autoencoders (MAEs) offer a promising framework but rely on explicit positional embeddings, such as patch center coordinates, which leak geometric information and limit data-driven structural learning. In this work, we propose Point-MaDi, a novel Point cloud Masked autoencoding Diffusion framework for pre-training that integrates a dual-diffusion pretext task into an MAE architecture to address this issue. Specifically, we introduce a center diffusion mechanism in the encoder, noising and predicting the coordinates of both visible and masked patch centers without ground-truth positional embeddings. These predicted centers are processed using a transformer with self-attention and cross-attention to capture intra- and inter-patch relationships. In the decoder, we design a conditional patch diffusion process, guided by the encoder’s latent features and predicted centers to reconstruct masked patches directly from noise. This dual-diffusion design drives comprehensive global semantic and local geometric representations during pre-training, eliminating external geometric priors. Extensive experiments on ScanObjectNN, ModelNet40, ShapeNetPart, S3DIS, and ScanNet demonstrate that Point-MaDi achieves superior performance across downstream tasks, surpassing Point-MAE by $5 . 5 0 \%$ on OBJ-BG, $5 . 1 7 \%$ on OBJ-ONLY, and $4 . 3 4 \%$ on PB-T50- RS for 3D object classification on the ScanObjectNN dataset. Codes are available at https://github.com/YangParky/Point-MaDi.

# 3 Point-MaDi

# 3.1 Overview of Point-MaDi

The proposed framework contains two modules, each driven by distinct diffusion models for specific tasks. Fig. 2 illustrates the end-to-end diffusion process of Point-MaDi. For a given clean point cloud, the encoder module partitions the input into $g$ patches and trains a diffusion model that iteratively adds noise to the visible and masked patch centers. Then a denoising process predicts clean centers for all patches. The decoder module, conditioned on the encoder’s visible tokens and predicted patch centers, aims to reconstruct the noisy masked patches supervised by Chamfer Distance. This dual-diffusion design enables Point-MaDi to learn both sparse structural and dense geometric representations.

# 3.2 Point cloud processing

Point patches generation. Following previous works [62, 31], we divide point clouds into overlapping point patches via Farthest Point Sampling (FPS) and K-Nearest Neighbors (KNN) algorithm. Formally, given the input point cloud $X \in \mathbb { R } ^ { n \times 3 }$ with three-dimensional $( x , y , z$ coordinates) $n$ number of points, we first choose the centers $C \in \mathbb { R } ^ { g \times 3 }$ for $g$ number of groups through FPS. For centers $C$ , we adopt the KNN to select $k$ nearest points and obtain local geometric groups $\textstyle P \in \mathbb { R } ^ { g \times k \times 3 }$ .

$$
C = \mathrm { F P S } ( X ) , \quad P = \mathrm { K N N } ( X , C ) ,
$$

To eliminate global location bias, each patch in $P$ is normalized by subtracting its corresponding center coordinates. The resulting centered patches are treated as sub-clouds and served as a sequence of localized point representations treated like words in NLP or image patches in vision.

Patch masking. For the point patches, we select a predefined mask ratio $m \in ( 0 , 1 )$ and deploy random masking, outputting the visible point patches $P ^ { v } \in \mathbb { R } ^ { ( g - r ) \times k \times 3 }$ and masked point patches

$P ^ { m } \in \mathbb { R } ^ { r \times k \times 3 }$ , where $r = \lfloor g \cdot m \rfloor$ is the number of masked patches, $g - r$ is the number of visible patches, and $\lfloor \cdot \rfloor$ denotes the floor function. The corresponding centers are denoted as $C ^ { v } \in \mathbb { R } ^ { ( g - r ) \times 3 }$ and $C ^ { m } \in \mathbb { R } ^ { \bar { r } \times 3 }$ , respectively. We also obtain a binary indicator of whether the patch is masked.

Embedding. The visible point patches $P ^ { v }$ are embedded through a simplified PointNet which employs $1 \times 1$ convolutions and max pooling to generate the visible tokens $E ^ { v }$ .

$$
\begin{array} { r } { E ^ { v } = \mathrm { P o i n t N e t } ( P ^ { v } ) , \quad E ^ { v } \in \mathbb R ^ { ( g - r ) \times d } . } \end{array}
$$

where $d$ is the hidden dimension of the network. To incorporate spatial information, we compute positional embeddings for both visible and masked patches by applying a shared-weight MLP with GELU activation to their respective center points:

$$
P E ^ { v } = \mathrm { M L P } ( C ^ { v } ) , \quad P E ^ { m } = \mathrm { M L P } ( C ^ { m } ) .
$$

The position embeddings $P E ^ { v }$ and $P E ^ { m }$ are added to every transformer block. For the encoder, these positional embeddings are fixed, derived directly from the input patch centers to provide stable spatial cues during the masking and diffusion process. In contrast, the decoder leverages predicted center positions estimated from the encoder’s output. Note that we use the same MLP for the encoder and decoder in our autoencoder to compute positional embeddings.

# 3.3 Center diffusion process

After obtaining visible and masked point patches $E ^ { v }$ , $E ^ { m }$ . We adopt a 12-layer standard transformer encoder as the diffusion backbone, with each block containing a multi-head self-attention (MSA) layer and a feed-forward network (FFN). The encoder applies self-attention to $E ^ { v }$ to extract conditioning features that guide the diffusion dynamics, and then performs cross-attention using $E ^ { m }$ as the query to generate masked token representations conditioned on visible context.

Forward diffusion process. To model geometric corruption, we apply a forward diffusion process to the centers of visible and masked point patches. At each of the $T$ time steps, Gaussian noise is incrementally added to $C ^ { v }$ and $C ^ { m }$ following a Markov chain:

$$
q ( C _ { t } ^ { v } | C _ { t - 1 } ^ { v } ) = \mathcal { N } ( C _ { t } ^ { v } ; \sqrt { 1 - \beta _ { t } } C _ { t - 1 } ^ { v } , \beta _ { t } I ) ,
$$

where $t _ { c } \in [ 1 , 2 , 3 , . . . , T ]$ is the time step of center diffusion process and $\beta _ { t } I$ is the variance of the noise at step $t _ { c }$ , which controls the amount of noise added at each step. Since all transition kernels of the diffusion process are Gaussian, samples from the intermediate distributions can be directly formulated in a single step by applying the reparameterization trick:

$$
q ( C _ { t } ^ { v } | C _ { 0 } ^ { v } ) = \mathcal { N } ( C _ { t } ^ { v } ; \sqrt { \bar { \alpha } _ { t } } C _ { 0 } ^ { v } , ( 1 - \bar { \alpha } _ { t } ) I ) ,
$$

with $\alpha _ { t } = 1 - \beta _ { t }$ and $\begin{array} { r } { \bar { \alpha } _ { t } = \prod _ { i = 1 } ^ { T } \alpha _ { i } } \end{array}$ . Similarly, the forward process for masked centers can be sampled directly:

$$
q \big ( C _ { t } ^ { m } | C _ { 0 } ^ { m } \big ) = \mathcal { N } ( C _ { t } ^ { m } ; \sqrt { \bar { \alpha } _ { t } } C _ { 0 } ^ { m } , ( 1 - \bar { \alpha } _ { t } ) I ) .
$$

We use a linear variance schedule with $\beta _ { t }$ increasing from 0.0001 to 0.02 over 2000 steps. As time goes by, the centers gradually diffuse into a chaotic set of points. To ensure stability and consistency, we use the same variance schedule for both visible and masked centers.

Conditional reverse process. Providing strong conditioning information $c$ is usually helpful to reduce the number of inference steps and improve the generation quality. For visible centers and corresponding tokens, we input the latent space $E ^ { v }$ from the token layer and the corresponding noised position embedding $P E _ { t } ^ { v }$ to generate the conditional latent visible patches.

$$
T ^ { v } = \operatorname { E n c o d e r } ( E ^ { v } , P E ^ { v } ) , \quad T ^ { m } = \operatorname { E n c o d e r } ( E ^ { m } , E ^ { v } , P E ^ { m } ) ,
$$

where $T ^ { v }$ serves as the conditioning feature for visible centers, guiding the reverse transition, while $T ^ { m }$ serves as the conditioning feature for masked centers, integrating visible and masked patch information to guide the reverse diffusion process. It is performed via self-attention and crossattention within each transformer block, which includes both MSA and FFN layers. The self-attention and cross-attention for a single block can be formulated as:

$$
Z ^ { v } = \mathrm { S e l f A t t n } ( Q ^ { v } , K ^ { v } , V ^ { v } ) , \quad Z ^ { m } = \mathrm { C r o s s A t t n } ( Q ^ { m } , K ^ { m + v } , V ^ { m + v } ) ,
$$

where $Q ^ { v }$ , $K ^ { v }$ , $V ^ { v }$ are the Query, Key, Value of the visible features, and $Q ^ { m }$ , $K ^ { m + v }$ , $V ^ { m + v }$ are the masked query, concatenated key, and value, respectively. These attention outputs $( Z ^ { v } , Z ^ { m } )$ are passed through the FFN and normalization layers with shared parameters to produce the final encoder outputs $T ^ { v }$ and $T ^ { m }$ . The self-attention and cross-attention share the parameters of transformer encoder blocks to avoid increasing parameters.

Unlike conventional diffusion models predicting additive noise, our reverse process aims to recover the visible and masked centers $C ^ { v }$ and $C ^ { m }$ by gradually removing the noise under the condition of both the visible and masked representations. However, it is non-trivial to approximate $q ( C _ { t - 1 } ^ { v } \big | C _ { t } ^ { v } , T _ { t } ^ { v } )$ without knowing the entire diffusion process. Therefore, we train the Encoder module with transformers to learn $\bar { p } _ { \theta } \big ( C _ { t - 1 } ^ { v } \big | \underline { { C } } _ { t } ^ { v } , T _ { t } ^ { v } \big )$ for approximating the conditional probabilities to infer the entire reverse diffusion process. The reverse transition for the visible centers can be formulated as:

$$
C _ { t - 1 } ^ { x } = \left( \frac { \sqrt { \alpha _ { t } } ( 1 - \bar { \alpha } _ { t - 1 } ) } { 1 - \bar { \alpha } _ { t } } C _ { t } ^ { x } + \frac { \sqrt { \bar { \alpha } _ { t - 1 } } \beta _ { t } } { 1 - \bar { \alpha } _ { t } } \hat { C } _ { 0 } ^ { x } \right) + \sigma _ { t } \cdot \epsilon , \quad \epsilon \sim \mathcal { N } ( 0 , I ) .
$$

Here, $x \in \{ v , m \}$ indicates visible or masked centers. ${ \hat { C } } _ { 0 } ^ { x } = f _ { \theta } ( \cdot )$ denotes the predicted clean center, inferred by a shared-parameter encoder. For the visible case $x = v$ ), the prediction is conditioned on $C _ { t } ^ { v } , E ^ { v } , P E _ { t } ^ { v }$ , and $t _ { c }$ ; for the masked case $x = m$ ), additional inputs $E ^ { m }$ and $P E _ { t } ^ { m }$ are included.

# 3.4 Patch diffusion process

Similar to the encoder’s center diffusion process, the decoder in Point-MaDi leverages a diffusionbased approach to pre-train robust point cloud representations by denoising masked patches. However, it differs in its target and conditioning mechanism. While the encoder diffuses both visible and masked group centers $( C ^ { v } , C ^ { m } )$ , employing self-attention for visible centers and cross-attention for masked ones, the decoder exclusively denoises masked point cloud patches $P ^ { m }$ . In the forward diffusion process, Gaussian noise is added to masked patches $P _ { t } ^ { m }$ over $T$ time steps, formulated as $q ( P _ { t } ^ { m } | P _ { 0 } ^ { m } ) = \mathcal { N } ( P _ { t } ^ { m } ; \sqrt { \bar { \alpha } _ { t } } P _ { 0 } ^ { m } , ( 1 - \bar { \alpha } _ { t } ) I )$ , where $\begin{array} { r } { \bar { \alpha } _ { t } = \prod _ { i = 1 } ^ { T } \alpha _ { i } } \end{array}$ , following the same linear variance schedule as in Sec. 3.3. The reverse process approximates the denoising transition $p _ { \theta } ( P _ { t - 1 } ^ { m } \vert \ : P _ { t } ^ { m } , T _ { t } ^ { v } , t ) = \mathcal { N } ( P _ { t - 1 } ^ { m } ; \mu _ { \theta } ( P _ { t } ^ { m } , T _ { t } ^ { v } , t ) , \sigma _ { t } ^ { 2 } \bar { I } )$ , with the transformer decoder predicting clean patches. To this end, we train a diffusion model as the decoder, which conditions on the encoder’s visible encoded features $T ^ { v }$ concatenated with learnable mask tokens $X ^ { m }$ , utilizing a transformerbased architecture with self-attention to process these integrated inputs. This design, coupled with specialized modules for token generation and reconstruction, enables the recovery of dense local geometry, complementing the encoder’s sparse center denoising, with key components as follows.

Mask token layer. The mask token layer maps noisy masked patches $P _ { t } ^ { m }$ from the diffusion process to a latent representation $X _ { t } ^ { m } \in \mathbb { R } ^ { r \times \check { D } }$ , ensuring a constant number of output samples and aligning the masked and visible patches. It consists of a 1D convolutional layer processing input patches of shape $r \times k \times 3$ . The model processes a point cloud with 1024 input points with a mask ratio $m = 0 . 6$ , resulting in $\left\lfloor 1 0 2 4 \cdot 0 . 6 \right\rfloor$ masked points. The output from the mask token layer is size $r \times d$

Time embedding. To provide a unique embedding for each time step in the diffusion sequence, allowing the decoder transformer to learn the temporal relation and handle the time sequence. We construct a 384-dimensional frequency embedding $T E _ { t }$ followed by a two-layer MLP with dimensionality equal to the transformer’s hidden size and SiLU activations.

Transformer decoder. The structure of the decoder contains fewer transformer blocks compared to the encoder. Empirically, the depth of the network affects its diffusion performance. Hence, we explore fine-tuning with a different number of layers. Unlike existing SSL methods such as Point-MAE [31] and ReCon [36], which rely on ground-truth positional embeddings for both visible and masked patches alongside visible tokens $( C ^ { v } , C ^ { m } )$ and learnable mask tokens $X ^ { m }$ , our decoder processes a concatenated input of encoded visible tokens and noisy mask tokens, paired with positional embeddings that combine ground-truth positions for visible patches $P E ^ { v }$ and predicted positions $P E ^ { m , p r e d }$ for masked patches. This can be expressed as:

$$
H ^ { m } = \operatorname { D e c o d e r } ( T ^ { v } , X ^ { m } , P E ^ { v } , \operatorname { S G } ( P E ^ { m , p r e d } ) , T E ) ,
$$

where $H ^ { m } \in \mathbb { R } ^ { r \times d }$ denotes the decoder’s output, SG is the stop-gradient operation. By using ground-truth $P E ^ { v }$ , we leverage accurate spatial context for visible patches, while $P E ^ { m , p r e d }$ , derived from the encoder’s predicted centers $C ^ { m }$ via stop-gradient, prevents leakage of ground-truth masked patch positions and encourages the decoder reliance on the encoder’s learned representations. The stop-gradient further ensures that decoder gradients do not disrupt the encoder’s center diffusion task, preserving the encoder’s robust feature representations. Subsequently, $H ^ { m }$ is passed through a

MLP layer for masked coordinate reconstruction, producing $\hat { P } ^ { m } \in \mathbb { R } ^ { r \times k \times 3 }$ . This hybrid approach enhances the robustness and generalization of patch reconstruction, complementing the encoder’s sparse center denoising objective.

# 3.5 Training objective

Center diffusion loss. The encoder predicts clean group centers from noisy counterparts by leveraging latent features of visible and masked tokens in the forward diffusion process. It predicts visible group centers by feeding their latent features $Z ^ { v }$ into a dedicated MLP, yielding $\hat { C } ^ { v } = \mathbf { M } \mathbf { L } \mathbf { P } _ { v } ( Z ^ { v } )$ . Similarly, it predicts masked group centers by processing $Z ^ { m }$ through a separate MLP, giving $\hat { C } ^ { m } = \mathbf { M } \mathbf { L } \mathbf { P } _ { m } ( Z ^ { m } )$ , for visible and masked tokens, respectively. These two MLP networks do not share parameters, ensuring that each group (visible and masked) is processed independently. The loss function for this task is computed as follows:

$$
\mathcal { L } _ { \mathrm { c e n t e r } } = \frac { 1 } { g - r } \sum _ { i = 1 } ^ { g - r } \left. \hat { C } _ { i } ^ { v } - C _ { i } ^ { v } \right. _ { 2 } ^ { 2 } + \frac { 1 } { r } \sum _ { j = 1 } ^ { r } \left. \hat { C } _ { j } ^ { m } - C _ { j } ^ { m } \right. _ { 2 } ^ { 2 } ,
$$

where $\hat { C } _ { i } ^ { v }$ , $\hat { C } _ { j } ^ { m }$ and $C _ { i } ^ { v }$ , $C _ { j } ^ { m }$ are the predicted and ground-truth visible/masked centers, respectively.

Patch diffusion loss. Unlike the encoder, which predicts the center positions using MSE, the decoder reconstructs masked point cloud patches from noisy inputs. The L2 Chamfer Distance is adopted as the decoder loss function.

$$
\mathcal { L } _ { p a t c h } = \frac { 1 } { | \hat { P } ^ { m } | } \sum _ { \hat { p } \in \hat { P } ^ { m } } \operatorname* { m i n } _ { p \in P ^ { m } } \Vert \hat { p } - p \Vert _ { 2 } ^ { 2 } + \frac { 1 } { | P ^ { m } | } \sum _ { p \in P ^ { m } } \operatorname* { m i n } _ { \hat { p } \in \hat { P } ^ { m } } \Vert p - \hat { p } \Vert _ { 2 } ^ { 2 } .
$$

Final loss. Therefore, we have a final loss with a weighting factor:

$$
\mathcal { L } = \gamma \mathcal { L } _ { c e n t e r } + \mathcal { L } _ { p a t c h } ,
$$

where $\gamma$ adjusts the relative importance of the center denoising task. We set it to 0.1 by default. Intuitively, the training process encourages the encoder to learn geometric features from the corrupted inputs and encourages the decoder to reconstruct the original point cloud. The diffusion process introduces structured perturbations to the data and promotes the encoder to capture both local geometric details and global context, thus enhancing its capacity beyond the original Point-MAE. After pre-training, we abandon the decoder and only keep the encoder for downstream tasks.
