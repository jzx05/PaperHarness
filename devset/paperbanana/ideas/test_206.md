# 3 Method

## Figure caption (what the figure must convey)

Figure 2: Overview of our designed CNN-RNN network. The event data is first converted into a tensor representation before being fed into the first stage. After passing through a shared shallow stem, the data is processed by our Decoupled Deformable-enhanced Recurrent Layer for spatiotemporal feature extraction. The extracted spatiotemporal features are then further processed in a more flexible manner. Finally, the resulting multi-scale features are fed into the detection head.

## Method section

# 3 Method

This section presents the proposed CNN-RNN hybrid architecture for event-based object detection. Our design is motivated by two core observations: (1) fine-grained temporal patterns in event data often appear at early stages and are best captured before spatial abstraction; and (2) scale-specific spatiotemporal encoding enables complementary feature extraction across object sizes and motion dynamics. Meanwhile, we adopt a divide-and-conquer approach to decouple feature fusion from motion estimation, further leveraging temporal information, which not only enhances the current frame features, but also leverages the smoothing effect of deformable convolution to effectively suppress the propagation of task-irrelevant information in low-dimensional features. The overall framework is shown in Figure 2.

# 3.1 Event Representation

Event cameras output a stream of asynchronous events represented as tuples $\boldsymbol { e } = ( x , y , t , p )$ , where $( x , y )$ denotes the spatial location, $t$ is the timestamp, and $p \in \{ + 1 , - 1 \bar  \} $ is the polarity indicating intensity increase or decrease. To make the data compatible with convolutional processing, we discretize the event stream into voxel grids [45] over a short temporal window. The events within a temporal window $\Delta T$ are converted into a voxel grid of size $B \times H \times W$ , where $H$ and $W$ denote the height and width of the event frame, respectively, and $B$ represents the number of temporal bins.

$$
V ( x , y , t ) = \sum _ { i } p _ { i } \delta _ { b } ( x - x _ { i } ) \delta _ { b } ( y - y _ { i } ) \delta _ { b } ( t - t _ { i } ^ { * } ) ,
$$

where $\begin{array} { r } { t _ { i } ^ { * } = \frac { B - 1 } { \Delta T } ( t _ { i } - t _ { 1 } ) } \end{array}$ and $\delta _ { b } ( a ) = m a x ( 0 , 1 - | a | )$ . Our models use a time window $\Delta T = 5 0 m s$ and $B = 5$ temporal bins.

# 3.2 Overall Architecture

The proposed model consists of three major components: Early-stage recurrent encoding for finegrained temporal modeling, Decoupled Deformable-enhanced Recurrent Layer (DDRL) designed based on the divide-and-conquer principle and the inherent motion information of event data, Scalespecific spatiotemporal branches with independent downsampling.

As shown in Figure 2, the input voxel slice is processed through a shared shallow stem $~ ( s t r i d e =$ 1) followed by three successive Decoupled Deformable-enhanced Recurrent Layers with built-in downsampling, yielding spatiotemporal features at three different scales. These features are then fed into three parallel branches, each employing its own temporal encoding mechanism at a specific spatial scale. It is worth noting that each $2 \times$ downsampling is accompanied by a doubling of the channel dimensions, except for the final downsampling in each branch, which is intended to reduce the overall model complexity. The outputs of all branches are subsequently passed to the detection head for multi-scale object detection.

# 3.3 Temporal Modeling at Lower Scales

A key challenge in object detection with event cameras lies in whether neural networks can effectively extract meaningful information from both recent events and those generated several seconds earlier. Since event cameras respond to intensity changes caused by object motion, they produce very few events when objects move slowly or remain stationary. This inherent sparsity of event data means that critical information is often embedded in subtle details, which becomes particularly crucial when performing detection across multiple consecutive frames. To preserve this critical temporal information, we place the proposed Decoupled Deformable-enhanced Recurrent Block (DDRB, detailed in Section 3.4) at higher-resolution stages with downsampling factors of 2, 4, and 8. To effectively capture both short-term and long-term dependencies, our model also processes temporal sequences at multiple spatial resolutions. However, unlike previous works [31, 38, 11] emphasizing high-level temporal information propagation, we introduce temporal recurrence before significant spatial downsampling, allowing the model to capture dense temporal structures with minimal loss.

In general, the hidden state $H _ { t } ^ { s }$ and the cell state $C _ { t } ^ { s }$ in recurrent blocks at time $t$ and scale $s$ are updated as:

$$
F _ { t } ^ { s } = R e l u ( B N ( C o n v 5 \times 5 ( F _ { t } ^ { s - 1 } ) ) ) ,
$$

$$
H _ { t } ^ { s } , C _ { t } ^ { s } = \mathrm { D D R B } ( F _ { t } ^ { s } , H _ { t - 1 } ^ { s } , C _ { t - 1 } ^ { s } ) ,
$$

where $B N$ means batch normalization [17]. $F _ { t } ^ { s - 1 }$ denotes the feature map obtained from the preceding stage, and DDRB represents our proposed Decoupled Deformable-enhanced Recurrent Block, which encapsulates our novel integration of deformable spatial adaptation and temporal recurrence mechanisms.

# 3.4 Decoupled Deformable-enhanced Recurrent Layer

In event-based object detection tasks, event cameras exclusively detect moving objects, leading to suboptimal performance when relying solely on isolated event frames in scenarios involving slowmoving or stationary targets. ConvLSTM [33], a neural network architecture specifically designed for temporal data sequences, addresses this limitation through its capacity for modeling long-range temporal dependencies. This characteristic enables enhanced detection of objects with low-motion or static states within dynamic scenes. Furthermore, the inherent integration of convolutional operations in ConvLSTM facilitates effective processing of spatial features within visual data. Particularly in event-driven object detection, where distinct spatial regions may contain heterogeneous motion patterns, ConvLSTM assists the model in capturing these spatially distributed temporal characteristics, thereby substantially improving detection capabilities. In our proposed Deformable Enhanced Recurrent Layer, we also employ ConvLSTM for spatiotemporal modeling. However, diverging from conventional implementations, we identify that conventional ConvLSTM structures may underutilize extracted spatiotemporal features. To address this, we propose an innovative fusion module based on modulated deformable convolution [48], specifically designed for the characteristics of event data, by adopting a divide-and-conquer strategy. This architectural enhancement enables comprehensive exploitation of spatiotemporal information generated by ConvLSTM, particularly optimizing feature representation through adaptive receptive field adjustment and motion pattern alignment in complex scenarios. Meanwhile, since the recurrent layers are placed at low-dimensional stages, the lowdimensional features may contain task-irrelevant information in addition to the key information we need. The smoothing effect of the deformable convolution can effectively suppress such redundant information.

Specifically, the Decoupled Deformable-enhanced Recurrent Layer (DDRL) comprises a $2 \times$ downsampling module and a Decoupled Deformable-enhanced Recurrent Block (DDRB) (as shown in Figure 3). The downsampling module integrates a convolutional layer with kernel size 5 and stride 2, followed by batch normalization (BN) and ReLU activation, to perform preliminary spatial reduction. The DDRB includes a recurrent module (ConvLSTM), and a decoupled modulated deformable convolution specifically designed based on the characteristics of event data. ConvLSTM is employed to capture spatiotemporal information from consecutive event frames, while the decoupled modulated deformable convolution is used to fuse current frame features with historical spatiotemporal representations.

Given the high temporal resolution of event cameras, event data inherently contain fine-grained motion cues. Inspired by this, our design decouples per-pixel motion estimation from feature fusion. We leverage the intrinsic motion information in event data to learn the offsets $\Delta x _ { k }$ and modulated scalars $\Delta m _ { k }$ that 1) adapt the sampling grid of the modulated deformable convolution to pixel-wise motion patterns in the scene, and 2) dynamically weight each sampling positions based on their actual contribution to feature representation. The estimated offsets $\Delta x _ { k }$ and modulation masks $\Delta m _ { k }$ are applied to the features obtained from the preliminary fusion of the current frame and previous spatiotemporal representations, where the fusion is performed by concatenating along the channel dimension followed by a $3 { \times } 3$ convolution for dimensionality reduction. The deformable convolution subsequently adaptively samples features from the compressed representation using the learned $\Delta x _ { k }$ to spatially align with motion patterns, while $\Delta m _ { k }$ dynamically recalibrates sampling weights according to motion relevance. This hierarchical fusion mechanism effectively preserves fine-grained motion cues while eliminating feature redundancy, ensuring optimal utilization of event-driven spatiotemporal correlations.

Figure 3: (a) Architecture of the Decoupled Deformable-enhanced Recurrent Layer. Approaches for feature fusion typically employ direct combination through element-wise summation or channel-wise concatenation followed by convolutional integration, or alternatively leverage attention mechanisms for adaptive feature aggregation. Here, we leverage the divide-and-conquer principle to introduce modulated deformable convolution into feature fusion, further exploiting temporal information. (b) Architecture of the SE Block.

Given a convolution kernel with $K$ sampling locations, let $w _ { k }$ and $x _ { k }$ denote the weight and predefined offset of the $k - t h$ location, respectively. In this work, we adopt $3 \times 3$ convolution kernel, i.e., $K = 9$ and $x _ { k } \in \{ ( - 1 , - 1 ) , ( - 1 , 0 ) , \cdot \cdot \cdot , ( 1 , 1 ) \}$ . At time $t$ and scale $s$ , the Decoupled Deformable-enhanced Recurrent Block (DDRB) can be represented as:

$$
F _ { t } ^ { s ^ { \prime } } = R e l u ( B N ( C o n v 3 \times 3 ( C o n c a t ( F _ { t } ^ { s } , T _ { t - 1 } ^ { s } ) ) ) ) ,
$$

$$
{ F _ { t } ^ { s } } ^ { \prime \prime } ( x ) = \sum _ { k = 1 } ^ { K } w _ { k } \cdot { F _ { t } ^ { s } } ^ { \prime } ( x + x _ { k } + \Delta x _ { k } ) \cdot \Delta m _ { k } ,
$$

$$
H _ { t } ^ { s } , C _ { t } ^ { s } = C o n v L S T M ( S E ( F _ { t } ^ { s ^ { \prime \prime } } ) , H _ { t - 1 } ^ { s } , C _ { t - 1 } ^ { s } ) ,
$$

where $\Delta x _ { k }$ and $\Delta m _ { k }$ represent the learnable offset and modulation scalar for the $k - t h$ location, respectively, both obtained from the current event feature $F _ { t } ^ { s }$ through two separate $3 \times 3$ convolution layers. $T _ { t - 1 } ^ { s }$ denotes the spatiotemporal information from the previous time step $t - 1$ ( $H _ { t - 1 } ^ { s }$ or $C _ { t - 1 } ^ { s } )$ he experimental section, we investigate the performance differences when using the h, which represents the features of the previous time step, versus the memory cell $H _ { t - 1 } ^ { s }$ $C _ { t - 1 } ^ { s }$ diverse deformation patterns across different spatial regions and enhance its representation capability for complex geometric transformations, we adopt grouped deformable convolutions. Specifically, the input channels are divided into multiple groups (set to 8), with each group independently learning distinct deformation patterns. Furthermore, considering that the offset features generated by different groups may contribute unequally to the final task, we incorporate a Squeeze-and-Excitation (SE)

Block [14] after the grouped deformable convolution. The SE Block[14] leverages global average pooling and fully connected layers to learn channel-wise attention weights, thereby enhancing informative channels and suppressing redundant ones, leading to optimized feature representations.

# 3.5 Scale-Specific Spatiotemporal Encoding

Multi-scale feature representation has been extensively employed in object detection frameworks to address scale variation challenges, particularly in detecting objects with diverse sizes. For instance, lower-scale branches preserve higher spatial resolution with shallower network depth, making them particularly suitable for detecting small or rapidly moving objects. As feature resolution progressively decreases through the network hierarchy, the expanded receptive fields enable context-aware detection of larger objects. This multi-scale temporal encoding structure allows the model to learn both finegrained and coarse-grained motion features. In the present work, we process three low-dimensional multi-scale spatiotemporal features derived from preceding layers using three independent processing branches. Each branch implements scale-specific downsampling operations, followed by feature fusion through a Feature Pyramid Network [24]. This hierarchical architecture enables adaptive resolution adjustment across different network levels, effectively preserving critical information with enhanced flexibility while mitigating information degradation during downsampling.
