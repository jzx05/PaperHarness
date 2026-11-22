# 3 Our Method

## Figure caption (what the figure must convey)

Figure 2: (Left) Distil-E2D architecture supporting event-only (E) and event+image $\left( \mathrm { E + I } \right)$ inputs. (Right) Overview of the Confidence-guided Calibrated Depth Loss (CCDL).

## Method section

# 3 Our Method

Formulation. Event cameras output asynchronous streams of events at the pixel level, capturing changes in log intensity with high temporal precision. Each pixel independently monitors log-intensity signal $\scriptstyle L ( \mathbf { u } , t )$ , at pixel location $\mathbf { u }$ and time $t$ . An event $e _ { i } = ( { \mathbf { u } } _ { i } , t _ { i } , p _ { i } )$ is generated whenever the change in log-intensity exceeds a contrast threshold $C _ { \mathrm { t h r e s } }$ :

$$
\Delta L ( \mathbf { u } _ { i } , t _ { i } ) = L ( \mathbf { u } _ { i } , t _ { i } ) - L ( \mathbf { u } _ { i } , t _ { i } - \delta t ) , \quad | \Delta L ( \mathbf { u } _ { i } , t _ { i } ) | \geq C _ { \mathrm { t h r e s } } ,
$$

with the polarity $p _ { i } \in \{ - 1 , + 1 \}$ indicating an increase or decrease in brightness. We represent a window of events as:

$$
E = \{ e _ { i } \} _ { i = 1 } ^ { N } ,
$$

where $N$ is the number of events in the interval. Given an event window $E _ { [ t - T , t ] }$ , the aim in EMDE is to predict a dense metric depth map

$$
d _ { t } ^ { m } = \mathcal { F } _ { \mathrm { e 2 d } } ( E _ { [ t - T , t ] } ) \in \mathbb { R } ^ { H \times W } ,
$$

where $\mathcal { F } _ { \mathrm { e 2 d } }$ is the learned event-to-depth model and $H \times W$ is the image resolution.

Event Representation. Following prior works [8, 9, 35, 36], we convert the asynchronous event stream into a grid-based voxel representation. Given a stream of events $E = \{ ( \mathbf { u } _ { i } , \mathbf { \bar { t } } _ { i } , p _ { i } ) \} _ { i = 1 } ^ { N }$ within a fixed temporal window $\Delta T$ , we divide this window into $B$ temporal bins to construct a voxel

grid $V \in \mathbb { R } ^ { H \times W \times B }$ , where $H$ and $W$ are the spatial dimensions of the sensor, and $B$ denotes the temporal resolution. Each event is first temporally normalized to the range $[ 0 , B - 1 ]$ using:

$$
t _ { i } ^ { * } = \frac { ( B - 1 ) ( t _ { i } - T _ { 0 } ) } { \Delta T } ,
$$

where $T _ { 0 }$ is the start time of the event slice. We then perform linear interpolation to distribute the polarity of each event $p _ { i }$ across its nearest temporal bins. The voxel value at $( \mathbf { u } , t )$ is accumulated as:

$$
V ( \mathbf { u } , t ) = \sum _ { i } p _ { i } \cdot \operatorname* { m a x } ( 0 , 1 - | t - t _ { i } ^ { * } | ) \delta ( \mathbf { u } - \mathbf { u } _ { i } ) ,
$$

which ensures that contributions are smoothly distributed over time. This results in a dense spatiotemporal tensor that encodes both the spatial layout and fine-grained motion cues of the event stream for effective learning of dynamic structure in monocular depth estimation.

# 3.1 Dense Depth Prior Distillation

To enhance supervision in EMDE, we distill dense depth priors from pretrained image-based foundational depth models. Specifically, we use DepthAnythingV2 [14], a state-of-the-art monocular depth predictor trained on large-scale RGB-depth datasets to generate synthetic depth pseudolabels from image frames temporally aligned with events. These frames may be (i) APS images captured by hybrid event cameras (e.g., DAVIS240C) or (ii) RGB frames from synchronized external cameras. The resulting synthetic depths serve as auxiliary supervision signals during training. Fig.3 illustrates the supervision signals. Compared to the sparse and artifact-laden LiDAR depth maps, the synthetic pseudolabels are significantly denser, smoother, and more spatially coherent, especially around

Figure 3: LiDAR vs. synthetic depth. LiDAR is sparse, incomplete, and exhibits artifacts, while synthetic depths are dense and consistent.

object boundaries. This enables more effective spatial learning from sparse event inputs. To maximize label quality, we apply DepthAnythingV2 primarily to well-lit daytime scenes. Formally, for an image frame $I _ { t }$ at time $t$ , we define the synthetic pseudolabel as:

$$
\begin{array} { r } { \boldsymbol { y } _ { t } ^ { \mathrm { s y n } } = \mathcal { F } _ { \mathrm { d a } } ( \boldsymbol { I } _ { t } ) , \quad \boldsymbol { y } _ { t } ^ { \mathrm { s y n } } \in \mathbb { R } ^ { H \times W } , } \end{array}
$$

where $\mathcal { F } _ { \mathrm { d a } }$ denotes the pretrained DepthAnythingV2 model. The resulting depth map ${ \boldsymbol y } _ { t } ^ { \mathrm { s y n } }$ is then used alongside sparse LiDAR ground truth $y _ { t } ^ { \mathrm { g t } }$ to supervise the event-based depth prediction network. This cross-modal distillation transfers rich structural priors from the image domain into the event domain to improve depth estimation in regions where LiDAR is missing or unreliable.

# 3.2 Confidence-guided Calibrated Depth Loss (CCDL)

The Confidence-guided Calibrated Depth Loss (CCDL) aims to metrically align synthetic depth pseudolabels and emphasize reliable spatial regions to provide useful synthetic supervision. Illustrated in Fig. 2, the CCDL comprises two subcomponents: 1) Nonlinear Depth Calibration (NDC) to metrically align synthetic depths to LiDAR depths, and 2) Alignment-aware Confidence Estimation (ACE) to emphasize spatial supervision based on mapped depth agreement.

Nonlinear Depth Calibration (NDC). The dense predictions from DepthAnythingV2 are relative depth estimates (RDE) that lack metric scale. In contrast, EMDE is supervised using metric depths derived from LiDAR. Consequently, synthetic depths cannot be directly used as pseudolabels without appropriate calibration. Existing methods [8, 9, 11, 12, 18, 19, 13] commonly rely on the scaleinvariant loss $\mathcal { L } _ { \mathrm { s i } }$ [8] to address this mismatch, which assume a global scale and shift discrepancy between relative and metric spaces. However, this scale-shift assumption is often over-simplified. In practice, relative depths exhibit nonlinear scale compression, especially in scenes with large depth variaMLP $\mathcal { F } _ { \mathrm { c a l } }$ To address this issue, we propose, which maps synthetic log-depths $\log y _ { t } ^ { \mathrm { s y n } }$ g a nonlinear calibrationto calibrated log-depths $\log { \tilde { y } _ { t } ^ { \mathrm { s y n } } }$ n using a small:

$$
\log \tilde { y } _ { t } ^ { \mathrm { s y n } } = \mathcal { F } _ { \mathrm { c a l } } ( \log y _ { t } ^ { \mathrm { s y n } } ) , \quad \mathcal { L } _ { \mathrm { c a l } } = \Vert \log \tilde { y } _ { t } ^ { \mathrm { s y n } } - \log y _ { t } ^ { \mathrm { g t } } \Vert _ { 2 } ^ { 2 } ,
$$

where $\mathcal { L } _ { \mathrm { c a l } }$ is the loss function. This allows us to correct systematic nonlinear distortions in the synthetic depths for better alignment to real-world metric scales. Using a logarithmic depth representation improves numerical stability and emphasizes relative depth relationships, which is important for aligning synthetic and LiDAR depths. Driving scenes span a large depth range, from near objects under $2 \textrm { m }$ to distant backgrounds tens of meters away. The logarithmic transform compresses this range into a bounded interval (approximately 0–1 in our normalized setup), allowing both near and far regions to contribute comparably to the loss.

The calibrated depths $\tilde { y } _ { t } ^ { \mathrm { s y n } }$ are subsequently used to supervise the metric depth predictions $d _ { t } ^ { m }$ from our Distil-E2D network using an alignment loss:

$$
\mathcal { L } _ { \mathrm { a l i g n } } ( d _ { t } ^ { m } , \tilde { y } _ { t } ^ { \mathrm { s y n } } ) = \mathcal { L } _ { \mathrm { s i } } ( d _ { t } ^ { m } , \tilde { y } _ { t } ^ { \mathrm { s y n } } ) + \mathcal { L } _ { \mathrm { g m } } ( d _ { t } ^ { m } , \tilde { y } _ { t } ^ { \mathrm { s y n } } ) ,
$$

where ${ \mathcal { L } } _ { \mathrm { g m } }$ denotes the multi-scale gradient matching loss from [8]. Concurrently, metric predictions also receive supervision from sparse LiDAR depths:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { m d e } } ( d _ { t } ^ { m } , y _ { t } ^ { \mathrm { g t } } ) = \mathcal { L } _ { \mathrm { s i } } ( d _ { t } ^ { m } , y _ { t } ^ { \mathrm { g t } } ) + \mathcal { L } _ { \mathrm { g m } } ( d _ { t } ^ { m } , y _ { t } ^ { \mathrm { g t } } ) . } \end{array}
$$

The use of calibrated synthetic depths provides dense and semantically rich supervision that complements sparse LiDAR signals. This encourages better generalization by exposing the model to a broader range of depth cues during training. Dense supervision helps the network learn finegrained spatial structures, such as object boundaries and scene layout, which are difficult to infer from sparse labels alone.

Figure 4: Learned nonlinear maps for relative-to-metric depth alignment.

Alignment-Aware Confidence Estimation (ACE). However, nonlinear calibration may leave residual misalignments that make some synthetic depth regions less reliable. To address this issue, we introduce an Alignment-Aware Confidence Estimator (ACE) that assigns per-pixel reliability scores given a calibrated depth map $\tilde { y } _ { t } ^ { \mathrm { s y n } }$ and a sparse LiDAR depth map $y _ { t } ^ { \mathrm { g t } }$ :

$$
w _ { t } ^ { s } = \exp ( - | \log \tilde { y } _ { t } ^ { \mathrm { s y n } } - \log y _ { t } ^ { \mathrm { g t } } | ) , \quad w _ { t } ^ { s } \in \mathbb { R } ^ { H \times W } .
$$

The ACE formulation ensures that: 1) well-aligned regions receive higher weights, and 2) a fixed absolute error at larger ground-truth depth results in smaller penalization. Due to the sparsity of $y _ { t } ^ { \mathrm { g t } }$ , the initial confidence map $w _ { t } ^ { s }$ is also sparse. Therefore, we train a lightweight CNN $\mathcal { F } _ { \mathrm { c o n f } }$ to propagate the sparse confidences to produce a dense confidence map $w _ { t } ^ { d }$ :

$$
w _ { t } ^ { d } = \mathcal { F } _ { \mathrm { c o n f } } ( w _ { t } ^ { s } , y _ { t } ^ { \mathrm { s y n } } , m _ { t } ^ { \mathrm { g t } } ) ,
$$

Figure 5: ACE confidence maps at epoch 1 (top row) and epoch 200 (bottom row).

where $m _ { t } ^ { \mathrm { g t } }$ is the binary validity mask indicating valid depth locations in $y _ { t } ^ { \mathrm { g t } }$ The network leverages the synthetic

depth map to provide spatial context and uses $m _ { t } ^ { \mathrm { g t } }$ to provide LiDAR location cues. The resulting dense confidence map $w _ { t } ^ { d }$ is then used to weigh $\mathcal { L } _ { \mathrm { a l i g n } }$ , emphasizing supervision in spatially reliable regions.

To prevent collapse of $w _ { t } ^ { d }$ , we incorporate two stabilizing mechanisms: base clamping and a sparse confidence regularizer. Specifically, we reparametrize:

$$
\tilde { w } _ { t } ^ { d } = \alpha + ( 1 - \alpha ) w _ { t } ^ { d } ,
$$

with $\alpha = 0 . 1$ . This enforces $\tilde { w } _ { t } ^ { d } \in [ 0 . 1 , 1 ]$ to avoid vanishing gradients. Additionally, we apply an L1 regularization loss:

$$
\mathcal { L } _ { \mathrm { c o n f } } = \| \tilde { \boldsymbol { w } } _ { t } ^ { d } - \hat { \boldsymbol { w } } _ { t } ^ { s } \| _ { 1 } ,
$$

where $\hat { w } _ { t } ^ { s }$ is the min-max normalized sparse confidence map from section 3.2. This regularizer encourages consistency with high-confidence regions and promotes non-trivial and spatially adaptive weighting.

Figure 5 illustrates the evolution of the ACE confidence maps from epoch 1 (top) to epoch 200 (bottom). Initially, the confidence weights are poorly defined due to the lack of reliable correspondence between synthetic and ground-truth depths. As training progresses, the confidence maps converge toward coherent spatial patterns that align closely with scene geometry, highlighting regions where depth alignment is more consistent. This progression shows that $\mathcal { F } _ { \mathrm { c o n f } }$ learns to propagate confidence from sparse LiDAR locations to structurally meaningful areas, enabling adaptive weighting of $\mathcal { L } _ { \mathrm { a l i g n } }$ . Consequently, the network focuses training on geometrically reliable regions, leading to more stable and accurate depth learning.

Combining NDC and ACE, we define the final training objective as CCDL:

$$
\begin{array} { r } { \mathcal { L } _ { \mathrm { c c d } } = \mathcal { L } _ { \mathrm { c a l } } + \tilde { w } _ { t } ^ { d } \cdot \mathcal { L } _ { \mathrm { a l i g n } } ( d _ { t } ^ { m } , \tilde { y } ^ { \mathrm { s y n } } ) + \mathcal { L } _ { \mathrm { m d e } } ( d _ { t } ^ { m } , y ^ { \mathrm { g t } } ) . } \end{array}
$$

This composite loss combines dense calibrated synthetic priors, sparse metric supervision, and adaptive weighting to effectively guide the learning of EMDE.

# 3.3 Network Architecture

As illustrated in Fig. 2 (left), we introduce two model variants: Distil-E2D(E) (left, top) for event-only input, and Distil-E2D(E+I) (left, bottom) for configurations including co-recorded APS or RGB frames. Distil-E2D(E) comprises two main branches: 1) an event branch that employs a recurrent convolutional encoder to process event voxel sequences, and 2) a context branch that encodes depth prediction of the previous timestep along with the current event voxel. 3) An image branch is introduced in Distil-E2D(E+I), which uses DepthAnythingV2 [14] as the frame encoder. Both models incorporate a Context Transformer for temporal integration and a Dual-Decoder Training regime to improve the quality of the encoder representation. The encoders in the context, event and image branches produce feature tensors $f _ { t } ^ { c } , f _ { t } ^ { e }$ , and $f _ { t } ^ { i }$ , respectively.

Context Transformer (CT). As highlighted in green in Fig.2, we introduce the CT modules in the bottleneck region of our network. The CT module connects the event branch to the context branch, and also the image branch to the event branch in Distil-E2D $\left( \mathrm { E } { + } \mathrm { I } \right)$ . To incorporate past context into current predictions, we refine the event features $f _ { t } ^ { e }$ by attending to the context features $f _ { t } ^ { c }$ via cross-attention:

$$
\mathrm { { C r o s s A t t e n t i o n } } ( Q , K , V ) = \mathrm { { s o f t m a x } } \left( { \frac { Q K ^ { \top } } { \sqrt { d _ { k } } } } \right) V , \quad Q = f _ { t } ^ { e } W ^ { Q } , \quad K = f _ { t } ^ { c } W ^ { K } , \quad V = f _ { t } ^ { c } W ^ { V } ,
$$

where $f _ { t } ^ { e }$ serves as the query and $f _ { t } ^ { c }$ supplies the keys and values. Multi-head cross-attention is performed within a Transformer module placed at the bottleneck of the event branch. The refined event features are denoted by:

$$
\hat { f } _ { t } ^ { e } = \mathcal { F } _ { \mathrm { e v t r } } ( f _ { t } ^ { e } , f _ { t } ^ { c } ) , \quad \hat { f } _ { t } ^ { e } \in \mathbb { R } ^ { \frac { H } { 1 6 } \times \frac { W } { 1 6 } } ,
$$

where $\mathcal { F } _ { \mathrm { e v t r } }$ denotes the event-branch transformer module. In Distil- $E 2 \mathrm { D } ( \mathrm { E } { + } \mathrm { I } )$ , the image branch updates $f _ { t } ^ { i }$ with refined event features $\hat { f } _ { t } ^ { e }$ :

$$
\hat { f } _ { t } ^ { i } = \mathcal { F } _ { \operatorname* { i m t r } } ( f _ { t } ^ { i } , \hat { f } _ { t } ^ { e } ) , \quad \hat { f } _ { t } ^ { i } \in \mathbb { R } ^ { \frac { H } { 1 6 } \times \frac { W } { 1 6 } } ,
$$

where ${ \mathcal { F } } _ { \mathrm { i m t r } }$ is the image-branch transformer module. We use two Transformer blocks per branch with a multi-head self-attention layer followed by a multi-head cross-attention layer, respectively. Attention is applied in a low-resolution latent space for per-pixel reasoning. Positional encodings are learned for each latent pixel to preserve spatial consistency. This architecture allows efficient extraction of relevant temporal and semantic context for more accurate and consistent depth predictions.

Figure 6: (Left) Qualitative results on MVSEC Dataset.

Table 1: Quantitative results on MVSEC Dataset.   
Dual-Decoder Training (DDT). As highlighted in pink in Fig. 2, we introduce two decoders: the MDE Decoder for metric depth estimation and the RDE Decoder for relative depth estimation to enrich the feature representations of the encoder. The MDE Decoder predicts $d _ { t } ^ { m }$ and is supervised using CCDL (section 3.2), and the RDE Decoder predicts $d _ { t } ^ { r }$ and is trained with uncalibrated synthetic depths $y ^ { \mathrm { s y n } }$ via:

$$
\begin{array} { r } { \mathcal L _ { \mathrm { r d e } } ( d _ { t } ^ { r } , y ^ { \mathrm { s y n } } ) = \mathcal L _ { \mathrm { s i } } ( d _ { t } ^ { r } , y ^ { \mathrm { s y n } } ) + \mathcal L _ { \mathrm { g m } } ( d _ { t } ^ { r } , y ^ { \mathrm { s y n } } ) . } \end{array}
$$

The RDE Decoder used only during training provides dense supervision to accelerate convergence and guide the encoder to focus on fine-grained scene details: object boundaries and edge consistency, which are often missed with sparse LiDAR supervision. Using separate MDE and RDE Decoders also prevents gradient interference and allows each to specialize in its respective depth abstraction while jointly regularizing the encoder towards a robust and generalizable feature space.
