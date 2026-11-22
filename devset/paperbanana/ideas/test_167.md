# 2 Method

## Figure caption (what the figure must convey)

Figure 3: Overview of our NEURIPT, which comprises Amplitude-Aware Masked Pretraining (AAMP), 3D Electrode Embedding, Progressive Mixture-of-Experts (PMoE), and Intra-Inter Lobe Pooling (IILP) for fine-tuning. See Figure 4 for details on the IILP module.

## Method section

# 2 Method

The framework of NEURIPT is illustrated in Figure 3. In Section 2.1, we provided the details on how NEURIPT integrates spatial and temporal EEG representations by embedding 3D spatial electrode coordinates and employing Amplitude-Aware Masking to enhance self-supervised learning. Subsequently, Section 2.2 describes our Progressive Mixture-of-Experts architecture to dynamically manage EEG variations, complemented by Intra-Inter Lobe Pooling to effectively capture regional brain features for downstream tasks.

# 2.1 Embedding Spatial Context into Temporal Representations

We pretrain our NEURIPT using self-supervised learning to learn robust representations of EEG signals across diverse setups and settings, without relying on annotations or incorporating any downstream EEG task data. Specifically, given a set of unannotated EEG dataset $\mathcal { D } ^ { ( u ) } = \left\{ \mathbf { x } ^ { ( i ) } \right\} _ { i = 1 } ^ { N } ,$ where each sample $\mathbf { x } ^ { ( i ) } \in \mathbb { R } ^ { T \times D }$ represents multivariate EEG signals with $T$ time steps and $D$ electrode channels.

3D Electrode Embedding This is designed to leverage the three-dimensional spatial relationships among EEG electrodes, which are typically arranged according to the international 10–20 electrode placement system. Specifically, for the $d$ -th electrode channel positioned at $( x _ { d } , y _ { d } , z _ { d } )$ , we encode its three spatial coordinates separately and concatenate them as follows:

$$
P E _ { d } ^ { ( s ) } = \mathrm { C o n c a t } \big ( P E _ { x } \left( x _ { d } \right) , P E _ { y } \left( y _ { d } \right) , P E _ { z } \left( z _ { d } \right) \big ) .
$$

Each coordinate embedding uses a sinusoidal function defined as $P E _ { \alpha } ( p o s ) _ { 2 j } \ = \ \sin ( p o s \ .$ $1 0 0 0 0 ^ { - 2 j / d _ { \alpha } } )$ and $P E _ { \alpha } ( p o s ) _ { 2 j + 1 } = \cos ( p o s \cdot 1 0 0 0 0 ^ { - 2 j / d _ { \alpha } } )$ , where $\alpha \in \{ x , y , z \}$ denotes the spatial axes, pos represents the position along the corresponding spatial coordinate, $j$ indexes the embedding dimensions, and $d _ { \alpha } = d _ { m o d e l } / 3$ is the dimensionality of the embedding for axis $\alpha$ .

Building upon pixel-level embeddings in CV [12], we adopt single-point embeddings to preserve temporal details and effectively capture sharp spikes crucial for brain activity analysis. We represent each EEG sample as a collection of data points $\mathbf { x } ^ { ( i ) } = \{ x _ { t , d } ^ { ( i ) } \mid 1 \leq t \leq T , 1 \leq d \leq D \}$ , each point is then embedded with both temporal and spatial information:

$$
\mathbf { s } _ { t , d } ^ { ( i ) } = \mathbf { E } \mathbf { x } ^ { ( i ) } + P E ^ { ( t ) } + P E ^ { ( s ) } .
$$

Here, $\mathbf { E } \in \mathbb { R } ^ { d _ { m o d e l } }$ denotes a learnable linear projection vector, $P E ^ { ( t ) }$ represents temporal positional encoding following the sinusoidal formulation from Vaswani et al. [9]. After embedding, the encoder

Figure 4: (Left) Intra-Inter Lobe Pooling (IILP) leverages regional brain features during fine-tuning. (Right) Visualization of attention scores from the temporal attention module and analysis of Pearson correlation between class logits and channel perturbation using Gaussian multiplicative noise. Note that colors in the right panel correspond to the brain regions depicted on the left.

input is represented as follows:

$$
\mathbf { S } ^ { e n c } = \left\{ \mathbf { s } _ { t , d } ^ { ( i ) } \Big \vert t = 1 , \ldots , T , d = 1 , \ldots , D \right\} ,
$$

where each vector s(i)t,d encapsulates both spatial and temporal features, which are crucial for capturing EEG dynamics in subsequent modeling stages. Both temporal and spatial encodings natively support varying temporal lengths $T$ and spatial dimensions $D$ , enabling seamless adaptation to diverse EEG electrode placement systems, such as the 10-05 and 10-20 standards, without additional convolutional components or padding as used in EEGPT [20] and CBraMod [21]. This design is also naturally consistent with the proposed AAMP method introduced below.

Amplitude-Aware Masked Pretraining (AAMP) Self-supervised learning techniques like BERT [22] and MAE [13], which reconstruct randomly masked data, have shown promising results in multivariate time series (MTS) [15, 18, 20]. However, random masking often degrades to simple interpolation between unmasked points in time series data [24], thereby limiting the extraction of meaningful structural representations. To address this, we propose a novel Amplitude-Aware Masking Pretraining (AAMP) approach, explicitly designed to capture more informative features while avoiding mere interpolation, illustrated in Figure 2. After obtaining the embedding array $\mathbf { S }$ , we generate our Amplitude-Aware Masking:

$$
\mathcal { M } = \left\{ \mathbb { 1 } \{ x _ { t , d } ^ { ( i ) } \in [ \mathcal { L } _ { d } , \mathcal { U } _ { d } ] \} \mid t = 1 , \ldots , T , d = 1 , \ldots , D \right\} ,
$$

where the interval $[ \mathcal { L } _ { d } , \mathcal { U } _ { d } ]$ covers $T \cdot { \mathcal { P } }$ points, centered around the $\xi _ { d } ^ { ( i ) } \cdot T$ -th point in sorted $\big ( \mathbf { x } _ { d } ^ { ( i ) } \big )$ . Specifically, probability $\mathcal { P }$ denotes the masking ratio and $\xi _ { d } ^ { ( i ) } \sim \mathcal { U } ( 0 , 1 )$ is a randomly sampled percentile for dimension $d$ of data instance $i$ . Subsequently, we derive the EEG embedding S, partitioned into the masked set $\mathbf { S } ^ { \mathcal { M } } = \{ \mathbf { s } _ { t , d } | m _ { t , d } = 1 \}$ and the unmasked set $\mathbf { S } ^ { \mathcal { U } } = \{ \mathbf { s } _ { t , d } \vert m _ { t , d } = 0 \}$ according to the corresponding $\mathbf { s } _ { t , d }$ and $m _ { t , d }$ .

Hierarchical Attention Modules In complex MTS tasks, i.e., EEG signals processing, capturing both temporal and spatial dimensions is significant [21, 25]. To effectively extract these spatiotemporal characteristics at multiple granularities, we adopt Crossformer [26] as part of our backbone architecture, which hierarchically captures alternating temporal and spatial dependencies by using TSA module. Further implementation details of our modified Crossformer are provided in Appendix C.1.

Specifically, our hierarchical attention model comprises an encoder $\mathbb { E N C } _ { \theta _ { E } }$ and a decoder $\mathbb { D } \mathbb { E } \mathbb { C } _ { \theta _ { D } }$ each equipped with trainable parameters $\theta _ { E }$ and $\theta _ { D }$ , respectively. These components jointly capture spatio-temporal relationships and reconstruct masked portions of the input data as follows:

$$
\begin{array} { r } { \hat { \mathbf { x } } = \mathbb { D } \mathbb { E } \mathbb { C } _ { \boldsymbol { \theta } _ { d } } \left( \mathbb { E } \mathbb { N } \mathbb { C } _ { \boldsymbol { \theta } _ { e } } \left( \mathbf { S } ^ { e n c } \right) , \mathbf { S } ^ { d e c } \right) , } \end{array}
$$

and the decoder input $\mathbf { S } ^ { d e c }$ is formulated as:

$$
\mathbf { S } ^ { d e c } = \mathbf { E } \left( \left( 1 - \mathcal { M } \right) \odot \mathbf { x } ^ { ( i ) } \right) + P E _ { t } ^ { ( t ) } + P E _ { d } ^ { ( s ) } .
$$

The encoder $\mathbb { E N } \mathbb { C } _ { \theta _ { e } }$ processes the unmasked input $\mathbf { S } ^ { \mathcal { U } }$ to extract meaningful features while setting the attention scores of the masked set $\mathbf { S } ^ { \mathcal { M } }$ to zero, thereby preventing unintended access to masked tokens. Thereafter, the decoder $\mathbb { D E } \mathbb { C } _ { \theta _ { d } }$ reconstructs the signals in $\mathbf { S } ^ { d e c }$ through a specific [mask] token, leveraging both the encoder outputs and unmasked signals enriched by comprehensive positional information. We then optimize the parameters $\theta _ { E }$ and $\theta _ { D }$ by minimizing the $\ell _ { p }$ -norm reconstruction loss:

$$
\mathcal { L } _ { \mathrm { A A M P } } \left( \theta _ { E } , \theta _ { D } \right) = \frac { 1 } { n } \left( \sum _ { i = 1 } ^ { n } \lVert \mathbf { x } ^ { ( i ) } - \hat { \mathbf { x } } ^ { ( i ) } \rVert ^ { p } \right) ^ { 1 / p } .
$$

# 2.2 Integrating Temporal Dynamics into Spatial Representations

EEG signals exhibit complex, heterogeneous information across various frequency bands, transient events, and even inevitable artifacts, making their representations challenging for a single feedforward network (FFN). To address this, we leverage a Progressive Mixture-of-Experts (PMoE) architecture, enabling distinct sub-networks as specialized experts to capture specific EEG features, combined with a shared expert to ensure stable generalization. Subsequently, we fine-tune with Intra-Inter Lobe Pooling (IILP), which effectively captures cross-channel connectivity patterns.

Progressive Mixture-of-Experts (PMoE) Given $\hat { \mathbf { Z } } ^ { l } \in \mathbb { R } ^ { T \times D \times d _ { m o d e l } }$ , the output after the attention layer and subsequent layer normalization, a gating mechanism computes token-level routing weights:

$$
g ^ { l } = T o p K S o f t m a x ( \mathrm { R o u t e r } ^ { ( l ) } ( \hat { \mathbf { Z } } ^ { l } ) ) , \quad \sum _ { e = 1 } ^ { E _ { l } } g _ { e } ^ { l } = 1 ,
$$

where $E _ { l }$ denotes number of experts at the $l$ -th encoder layer and each expert $e$ applies its private sub-network $Y _ { e } ^ { l } = \mathrm { F F N } _ { e } ^ { ( l ) } ( \hat { \mathbf { Z } } ^ { l } )$ . Introduced by [27], TopKSoftmax applies the softmax function exclusively to the top- $k$ logits, representing the sparse activation that serves to save computation. These representations are aggregated through gating weights $g$ and further produced the output of transformer block $l$ :

$$
\mathtt { P M o E } ^ { ( l ) } ( \hat { \mathbf { Z } } ^ { l } ) = \sum _ { e = 1 } ^ { E _ { l } } g _ { e } ^ { l } \odot Y _ { e } ^ { l } + \mathtt { F F N } _ { s h a r e d } ^ { ( l ) } ( \hat { \mathbf { Z } } ^ { l } ) ,
$$

$$
\mathbf { Z } ^ { l } = \mathsf { P M o E } ^ { ( l ) } ( \hat { \mathbf { Z } } ^ { l } ) + \tilde { \mathbf { Z } } ^ { l } ,
$$

where $\odot$ denotes element-wise multiplication, $\mathrm { F F N } _ { s h a r e d }$ denotes the shared expert, and $\tilde { \mathbf { Z } } ^ { l }$ denotes the residual connection from the attention output. Then we incorporate an auxiliary loss $\mathcal { L } _ { \mathrm { a u x } }$ to encourage balanced expert utilization and robust routing behavior [27]. Please refer to Appendix C.1 and C.3 for more details about specific architecture and MoE, respectively.

The shared expert captures generalizable patterns, while the progressively introduced experts handle increasingly specialized signal features [28], effectively adapting to the inherent complexity and variability of EEG signals.

Finetuning with Intra-Inter Lobe Pooling (IILP) Following the pretraining phase, we performed fine-tuning using downstream labeled datasets D(l) =  x(j), y(j)	nj= comprising $n$ instances. Each instance $\mathbf { x } ^ { ( j ) } \in \mathbb { R } ^ { T \times D }$ is associated with a class label $\mathbf { y } ^ { ( j ) } \in \mathcal { C } : = \{ 1 , \dots , C \}$ , indicating the downstream classification category.

To better capture EEG functional connectivity patterns while suppressing redundant information across channels, we propose IILP, a two-step pooling strategy, Intra-lobe Pooling followed by Interlobe Concatenation, illustrated in Figure 4. Given an encoder block output $\mathbf { Z } ^ { e n c , l } \in \mathbb { R } ^ { T \times D \times d _ { m o d e l } }$ , where $T , D$ , and $d _ { m o d e l }$ denote the temporal length, number of EEG channels, and embedding dimension, respectively.

We first average-pool $Z ^ { e n c }$ along the temporal axis to aggregate information from all time steps:

$$
\widetilde { \mathbf { V } } _ { d } ^ { l } = \frac { 1 } { T } \sum _ { t = 1 } ^ { T } \mathbf { Z } _ { t , d } ^ { e n c , l } , \quad d = 1 , \ldots , D .
$$

Intra-lobe Pooling. We partition EEG channels into $n$ functional brain lobes, such as frontal and occipital lobes, denoted as $\mathcal { P } = \{ P _ { 1 } , \ldots , P _ { n } \}$ . To suppress redundancy within each channel group $P$ , we compute lobe-level embeddings by averaging corresponding channel embeddings:

$$
V _ { k } ^ { l } = \frac { 1 } { | P _ { k } | } \sum _ { d \in P _ { k } } \widetilde { \mathbf { V } } _ { d } ^ { l } , \quad k = 1 , \ldots , n .
$$

Inter-lobe Concatenation. To leverage discriminative features across different brain lobes, we concatenate the lobe embeddings into a joint representation:

$$
v ^ { l } = \mathrm { c o n c a t } \bigl ( V _ { 1 } ^ { l } , \ldots , V _ { n } ^ { l } \bigr ) ,
$$

where $v ^ { l } \in \mathbb { R } ^ { n d _ { m o d e l } }$ indicates the aggregation vector for encoder block $l$ . Repeating the above IILP process across all encoder blocks and stacking the results yields the final representation:

$$
v = \mathrm { c o n c a t } \big ( v ^ { 1 } , \dots , v ^ { L } \big ) ,
$$

where $L$ is the number of encoder blocks. Finally, we use a multilayer perceptron as the classifier on the representation obtained at different granularities to predict the task-specific class from the set $\mathcal { C }$ .

# C Additional Methodological Details

# C.1 Backbone Architecture

We adopt Crossformer [26] as our backbone architecture, which leverages the TSA (Two-stage attention, including cross-time attention and cross-dimension attention) module to hierarchically capture alternating temporal and spatial dependencies. Additionally, the hierarchical structure of TSA, especially at deeper layers with coarser granularity, significantly reduces sequence lengths and computational demands, enabling efficient resource utilization during large-scale pre-training. Furthermore, we replace the Post-LN with Pre-LN [42] and switch the activation function from GELU [43] to SwiGLU [44] for a more stable training process, aligning with mainstream large language models such as the Llama [45, 46], Qwen [41, 47, 48], and Deepseek [40, 49] series. The mathematical formulation of our modified backbone is as follows:

Temporal Stage After embedding, $\mathbf { S } ^ { e n c } \in \mathbb { R } ^ { T \times D \times d _ { m o d e l } }$ is the encoder block $\mathbb { E N C }$ ’s input, where $T$ and $D$ are the number of time steps and electrode channels, respectively. Consistent with Section 2.2, ${ \bf Z } ^ { l - 1 }$ is the output of the layer $l - 1$ and $\bar { \mathbf Z } ^ { l }$ is the input of the layer $l$ after merging. Thus at the first layer, ${ \bf Z } ^ { 0 } = { \bf S } ^ { e n c }$ . For convenience, in the following, we use $\mathbf { Z } _  i , $ : to denote the vectors of all dimensions at time step $i$ , $\mathbf { Z } _ { : , d }$ for those of all time steps in dimension $d$ . In the temporal stage, we directly apply multi-head self-attention MSA to each dimension:

$$
\begin{array} { r l } & { \check { \mathbf { Z } } ^ { t i m e , l } = \mathrm { L a y e r N o r m } \left( \bar { \mathbf { Z } } ^ { l - 1 } \right) } \\ & { \hat { \mathbf { Z } } _ { : , d } ^ { t i m e , l } = \mathrm { L a y e r N o r m } \left( \bar { \mathbf { Z } } ^ { l - 1 } + { \tt M S A } \left( \check { \mathbf { Z } } _ { : , d } ^ { t i m e , l } , \check { \mathbf { Z } } _ { : , d } ^ { t i m e , l } , \check { \mathbf { Z } } _ { : , d } ^ { t i m e , l } \right) \right) } \\ & { \mathbf { Z } ^ { t i m e , l } = \mathrm { P M o E } _ { 1 } ^ { ( l ) } \left( \hat { \mathbf { Z } } _ { : , d } ^ { t i m e , l } \right) + \tilde { \mathbf { Z } } _ { : , d } ^ { t i m e , l } } \end{array}
$$

where $1 \leq d \leq D$ and LayerNorm denotes pre-layer normalization [42], $\mathsf { M S A } ( \mathbf { Q } , \mathbf { K } , \mathbf { V } )$ denotes the   
multi-head self-attention layer [9] where Progressive Mixture-of-Experts introduc $\mathbf { Q } , \mathbf { K } , \mathbf { V }$ serve as quion 2.2, and lues, PMoE denotes thehe residual connection $\tilde { \mathbf { Z } } _ { : , d } ^ { t i m e , l }$ $1 \leq d \leq D$   
layer. ${ \bf Z } ^ { t i m e , l }$ denotes the output of the cross-time stage.

Spatial Stage Similarly to the temporal stage, we also apply the above architecture to each time step:

$$
\begin{array} { r l } & { \check { \mathbf { Z } } ^ { d i m , l } = \mathrm { L a y e r N o r m } \left( \mathbf { Z } ^ { t i m e , l } \right) } \\ & { \quad \hat { \mathbf { Z } } _ { i , : } ^ { d i m , l } = \mathrm { L a y e r N o r m } \left( \mathbf { Z } ^ { t i m e , l } + \mathrm { M S A } \left( \check { \mathbf { Z } } _ { i , : } ^ { d i m , l } , \check { \mathbf { Z } } _ { i , : } ^ { d i m , l } , \check { \mathbf { Z } } _ { i , : } ^ { d i m , l } \right) \right) } \\ & { \quad \quad \quad \mathbf { Z } ^ { l } = \mathrm { P M o E } _ { 2 } ^ { ( l ) } \left( \hat { \mathbf { Z } } _ { : , d } ^ { d i m , l } \right) + \tilde { \mathbf { Z } } _ { : , d } ^ { d i m , l } } \end{array}
$$

where $1 \leq i \leq T$ and $\tilde { \mathbf { Z } } _ { : , d } ^ { d i m , l }$ denotes the residual connection result from Equation 19 but without LayerNorm. Finally, $\mathbf { Z } ^ { l }$ is the output of the entire TSA layer . Notably, in practice, at the first layer, we split Equation 2 into the following two parts to embed the temporal and spatial information separately:

$$
\begin{array} { r l } & { \check { \mathbf { Z } } ^ { t i m e , 1 } = \mathrm { L a y e r N o r n } \left( \mathbf { Z } ^ { 0 } + \mathbf { P E } ^ { ( t ) } \right) } \\ & { \check { \mathbf { Z } } ^ { d i m , 1 } = \mathrm { L a y e r N o r n } \left( \mathbf { Z } ^ { t i m e , 1 } + \mathbf { P E } ^ { ( s ) } \right) } \end{array}
$$

Equations 21, 22 correspond to Equations 15, 18, respectively, and represent special cases at the first layer. Here, multi-head self-attention MSA is implemented through FlashAttention-2 by [50] to achieve faster speeds.

Hierarchical Attention Modules In each encoder layer (except the first layer), every adjacent $m _ { l }$ vectors are merged to produce representations at progressively coarser temporal scales. Then, a TSA layer captures dependencies at this new scale. Formally, the encoder process $\mathbb { E N C }$ for layer $l$ is defined as:

$$
\left\{ \begin{array} { l l } { { l = 1 : } } & { \bar { \mathbf { Z } } ^ { e n c , 0 } = \mathbf { Z } ^ { e n c , 0 } , } \\ { { l > 1 : } } & { \bar { \mathbf { Z } } _ { i , d } ^ { e n c , l } = \mathbf { M } \left[ \mathbf { Z } _ { ( i - 1 ) m _ { l } + 1 , d } ^ { e n c , l } \cdot \mathbf { Z } _ { ( i - 1 ) m _ { l } + 2 , d } ^ { e n c , l } \cdot \cdot \cdot \cdot \mathbf { Z } _ { i m _ { l } , d } ^ { e n c , l } \right] , } \end{array} \right.
$$

where $\begin{array} { r } { 1 \leq i \leq \Big \lceil \frac { T _ { l - 1 } } { m _ { l } } \Big \rceil , 1 \leq d \leq D , \mathbf { Z } ^ { e n c , l } } \end{array}$ denotes the output of the $l$ -th encoder layer, $\textbf { M } \in$ $\mathbb { R } ^ { d _ { m o d e l } \times m _ { l } d _ { m o d e l } }$ is a learnable matrix for dynamic segment merging, "·" denotes the concatenation operation, $T _ { l - 1 }$ denotes the number of segments in layer $l - 1$ , and if not divisible by $m _ { l }$ , padding is applied to ${ \bf Z } ^ { e n c , l - 1 }$ accordingly.

# C.2 Additional Masking Strategy

Besides Amplitude-Aware Masking Pretraining (AAMP), we incorporate an additional basic masking strategy proposed in BERT [22]: $8 \hat { 0 } \%$ of the selected tokens are replaced with the [mask] token, $1 0 \%$ are replaced with a randomly sampled embedding from a predefined set $\mathbf { S }$ to mitigate overfitting, and the remaining $1 0 \%$ are left unchanged to prevent the model from overly relying on the [mask] token.

# C.3 Mixture-of-Experts

We incorporate an auxiliary loss consisting of an importance loss $\mathcal { L } _ { \mathrm { i m p o r t a n c e } } ^ { ( l ) }$ and a load-balancing loss L balance of layer $l$ proposed by Google Brain [27]. This auxiliary loss promotes equitable expert allocation, improving model efficiency and generalization:

$$
\mathcal { L } _ { \mathrm { a u x } } = \sum _ { l = 1 } ^ { L } \mathcal { L } _ { \mathrm { i m p o r t a n c e } } ^ { ( l ) } + \mathcal { L } _ { \mathrm { b a l a n c e } } ^ { ( l ) } .
$$

# C.4 Balanced Binary Cross Entropy

We applied Bal-BCE [51], a logit-adjusted balanced binary cross-entropy loss that has achieved promising results in long-tailed image datasets. Here, we explore similar approaches for imbalanced BCI downstream datasets. Let $\pi _ { \mathbf { y } _ { i } } \overset { \_ } { = } n _ { \mathbf { y } _ { i } } / N$ represent the class distribution for $\mathbf { y } _ { i }$ , where the bias term of the logit $\mathbf { z } _ { \mathbf { y } _ { i } }$ is given by $B _ { { \mathbf { y } } _ { i } } ^ { \mathrm { b c e } } = \log \pi _ { \mathbf { y } _ { i } } - \log ( 1 - \pi _ { \mathbf { y } _ { i } } )$ . Based on this logit bias adjustment, the loss function we adopt during the fine-tuning stage is as follows:

$$
\mathcal { L } _ { \mathrm { B a l - B C E } } = - \sum _ { \mathbf { y } _ { i } \in \mathcal { C } } w _ { i } \left[ \mathbb { 1 } ( \mathbf { y } _ { i } ) \cdot \log \sigma \left( \mathbf { z } _ { \mathbf { y } _ { i } } + B _ { \mathbf { y } _ { i } } ^ { \mathrm { b c e } } \right) + \left( 1 - \mathbb { 1 } ( \mathbf { y } _ { i } ) \right) \cdot \log \left( 1 - \sigma \left( \mathbf { z } _ { \mathbf { y } _ { i } } + B _ { \mathbf { y } _ { i } } ^ { \mathrm { b c e } } \right) \right) \right] ,
$$

where $\mathbb { 1 }$ is 1 if the condition is true and $\sigma ( x ) = 1 / \left( 1 + e ^ { - x } \right)$ indicates the sigmoid operation.

# D Implementation Details

# D.1 Hyperparameters and Settings

Table 13: Hyperparameters for NEURIPT pre-training.   
Table 14: SVM grid search hyperparameters (ablation study only).   
Hyperparameters of pre-training are reported in Table 13, while Table 14 presents the parameters we used in SVM grid search discussed in Appendix B. For complete details of the settings used on downstream datasets, please refer to Appendix E.2. During fine-tuning, we conducted a grid search over the hyperparameters within the ranges specified in Table 15. Owing to the inherent variability and heterogeneity of EEG datasets, we observed that, for certain datasets, reinitializing model weights was essential for NEURIPT to effectively adapt and fine-tune to downstream tasks (i.e., SEED-V, and BCIC-IV-2A). This behavior is likely attributed to a representational mismatch between the pretrained model’s and the target task. To address this issue, we performed reinitialization when validation performance showed early saturation during fine-tuning. By resetting the model parameters, this enables the network to escape suboptimal representational basins. Benefiting from distributed data parallelism and FlashAttention-2 [50], the entire pre-training procedure was completed within 30 hours. The subsequent fine-tuning on downstream tasks typically required only a few minutes to several hours, depending on the scale of the specific datasets involved.

Table 15: Hyperparameter tuning ranges used for diverse BCI tasks.   
Table 16: The number of parameters in different methods.   
# D.2 Baselines and Metrics

Baselines We compare NEURIPT against eight non-foundation methods— BENDR [15], EEGNet [52], EEGConformer [53], SPaRCNet [54], ContraWR [23], CNN-Transformer [55], FFCL [6], and ST-Transformer [8] —and five foundational model baselines: BIOT [17], LaBraM [18], EEGPT [20], NeuroLM [19], and CBraMod [21]. For any model without published downstream results, we directly followed the results reported in CBraMod [21] and EEGPT [20]. Strictly following the settings of CBraMod, we fine-tune BIOT and LaBraM based on their open-source code and pre-trained weights, unless their experimental results have already been reported in the original papers. Table 16 demonstrates the number of activated parameters for different baselines.

Metrics For binary classification tasks, we report Balanced Accuracy, Area Under the Precision–Recall Curve (AUC-PR), and Area Under the ROC curve (AUROC). For multi-class tasks, we use Balanced Accuracy, Cohen’s Kappa, and Weighted F1 score. Note that for PhysioP300, we replace AUC-PR with Cohen’s Kappa to match the evaluation protocol of our EEGPT baseline [20]. More details about the metrics we used:

• Balanced Accuracy: the average recall across all classes, mitigating class imbalance;   
• AUC-PR: the area under the precision-recall curve;   
• AUROC: the area under the receiver operating characteristic curve;   
• Cohen’s Kappa: a measure of inter-rater agreement that accounts for chance, computed based on observed versus expected agreement in a confusion matrix;   
• Weighted F1 Score: the harmonic mean of precision and recall, weighted by class frequency.

# E Dataset Description

# E.1 Pre-training Datasets

Table 17 presents the statistics of the datasets used for pre-training NEURIPT.

Table 17: Overview of pretraining datasets.   
# E.1.1 Description of Pre-training Datasets

Emobrain [56] A multimodal emotion dataset contains fNIRS and 64-channel EEG recordings at a sampling rate of $1 0 2 4 \ : \mathrm { H z }$ . EEGs are recorded by the Biosemi Active 2 acquisition system, including 16 subjects.Emotional responses were induced using a subset of the IAPS dataset.

Grasp and Lift EEG challenge [57] A dataset containing 32-channel EEG recordings at a sampling rate of ${ 5 0 0 } \mathrm { H z }$ . It includes data from 12 subjects performing grasp-and-lift (GAL) trials. EEG signals were recorded using an EEG cap in conjunction with a BrainAmp EEG signal amplifier.

Inria BCI Challenge [58] A P300-Speller dataset that includes 26 subjects with 56-channel EEG recordings at a sampling rate of $6 0 0 \mathrm { H z }$ using Ag/AgCl EEG sensors (VSM-CTF compatible system).

EEG Motor Movement/Imagery [59] A motor imagery dataset comprises EEG recordings from 109 subject performing 2 baseline tasks (eyes-open and eyes-closed), motor movement and motor imagery (both fists or both feet).The EEGs were collected using 64 channels at a sampling rate of $1 6 0 \mathrm { H z }$ with the BCI2000 system.

Raw EEG Data [60] A dataset containing 64-channel EEG recordings sampled at $2 5 6 \mathrm { H z }$ , recorded during the reported Information-Integration categorization task and the reported multidimensional Rule-Based categorization task.

Resting State EEG Date [61] An EEG dataset (64 channels, $2 5 6 \mathrm { H z }$ ) containing 22 subjects for a resting task of 8 mins with 4 mins of eyes closed and 4 mins of eyes open using active $\mathrm { { A g / A g C l } }$ electrodes either mounted in a BioSemi electrode cap or via freestanding electrodes.

SEED-Series [62, 63, 64] A series of datasets, including SEED, SEED-IV, SEED-GER, SEEDFRA. All EEG signals were recorded from 62 channels at a sampling rate of $1 0 0 0 \mathrm { H z }$ with the ESI NeuroScan System in response to videos.

Siena Scalp EEG Database [65] A database consists of 31-channel EEG recordings from 14 patients, collected at a sampling rate of $5 1 2 \mathrm { H z }$ using EB Neuro and Natus Quantum LTM amplifiers, along with reusable silver/gold cup electrodes.

SPIS Resting State Dataset [66] A dataset including recordings from 10 subjects, with 2.5-minute EEG segments collected in both eyes-closed and eyes-open resting states, prior to a 105-minute session of Sustained Attention to Response Task (SART) using fixed-sequence and varying ISIs. Monopolar EEG activity (64 channels, $2 0 4 8 \mathrm { H z }$ ) was recorded using $6 4 ~ \mathrm { A g / A g C l }$ active electrodes.

Target Versus Non-Target [67] A P300 dataset including 32-channel EEG signals at a sampling rate of $5 1 2 \mathrm { H z }$ from 50 subjects.

TUAR [68] This subset of TUEG contains EEG recordings annotated with 5 different artifacts, recorded from 23 channels at a sampling rate of $2 5 6 \mathrm { H z }$ .

TUEP [69] This subset of the TUEG comprising EEG recordings from 100 subjects with epilepsy and 100 subjects without epilepsy, as determined by a certified neurologist. The EEG was recorded using 19-23 channels at a sampling rate of $2 5 6 \mathrm { H z }$ .

TUSZ [70] This corpus contains EEG signals that have been manually annotated for seizure events (including start time, stop time, channel, and seizure type). The EEG was recorded using 19-23 channels at a sampling rate of $2 5 6 \mathrm { H z }$ .

TUSL [71] This is another subset of the TUEG containing annotations of slowing events, recorded from 23 channels at $2 5 6 ~ \mathrm { H z }$ . This corpus has been used to study common error modalities in automated seizure detection.

# E.1.2 Preprocessing of Pre-training Datasets

In preprocessing, a $0 . 1 { - } 3 0 \mathrm { H z }$ band-pass filter was applied to suppress low- and high-frequency noise, followed by a notch filter to eliminate powerline interference. Data were resampled to $6 4 \ : \mathrm { H z }$ and segmented into non-overlapping 4-second windows.

To further improve data quality, we removed samples with any signal exceeding $1 0 0 \mu \mathrm { V }$ in absolute amplitude, or with values consistently below $3 ~ \mu \mathrm { V }$ or above $3 ~ \mu \mathrm { V }$ across all time points in any channel, as these likely reflect artifacts or flatlining. Subsequently, data were normalized using A-law companding (from digital signal processing) with $A = 0 . 2 5$ was used to adjust the dynamic range all EEG signals to ensure consistent scaling. After pre-processing, we retained 2,219,455 EEG segments, totaling over 2,100 hours of clean data for pre-training.

# E.2 Downstream Datasets

# E.2.1 Description of Downstream Datasets

I. Mental Stress Detection This task focuses on identifying an individual’s stress level using EEG signals. The MentalArithmetic dataset [72, 73] contains EEG recordings from 36 subjects of varying genders and ages, collected both before and during the performance of mental arithmetic tasks.

II. Mental Disorder Diagnosis This task aims to categorize mental health states based on EEG activity. The Mumtaz2016 dataset [74] comprises EEG recordings from 34 patients diagnosed with major depressive disorder and 30 healthy control subjects.

III. P300 Task This task involves detecting the P300 wave, an event-related potential reflecting cognitive processes such as attention, stimulus evaluation, and target recognition. The PhysioNetP300 dataset [75] provides EEG recordings commonly used for benchmarking P300-based brain–computer interface studies.

IV. Sleep Staging Detection This task aims to classify sleep stages based on polysomnographic EEG recordings. The SleepEDFx dataset [76] contains 197 whole-night recordings and is widely used as a benchmark for automated sleep staging.

V. Emotion Recognition This task concerns the detection and interpretation of emotional states from EEG data. The SEED-V dataset [3] provides EEG recordings collected while subjects watched emotionally evocative videos.

VI. Motor Imagery Task This task focuses on decoding motor imagery activities from EEG signals. The BCI Competition IV-2A dataset [4] consists of EEG recordings from 9 healthy subjects performing four types of motor imagery tasks.

VII. Abnormal Detection This task involves identifying abnormal neural patterns in EEG data. We followed CBraMod [21], TUAB [2] was chosen as the downstream dataset for this task. The TUAB dataset [2], a large-scale clinical EEG corpus, provides recordings annotated for abnormal events and has been widely used for automated abnormality detection.

VIII. Event Type Classification This task focuses on categorizing EEG segments into distinct event types. Similarly, following CBraMod [21], TUEV [2] was chosen as the downstream dataset for this task. The TUEV dataset [2] includes EEG recordings annotated for epileptic and non-epileptic events, making it a standard resource for event-type classification studies.

# E.2.2 Mental Stress Detection: MentalArithmetic (2-class)

MentalArithmetic [72, 73] is an EEG dataset that contains recordings of 36 subjects of different genders and ages before and during the performance of mental arithmetic tasks. The EEGs are recorded from 20 silver/silver chloride electrodes placed according to the international 10-20 system at $5 0 0 \mathrm { H z }$ sampling rate. All EEG recordings during mental arithmetic are labeled "under stress". The ones that are not during mental arithmetic are labeled "no stress". We present the analysis of expert participation on this dataset in Figure 10.The channel relationships are visualized in Figure 8.

Table 18: Comparison of different methods on mental stress detection (MentalArithmetic, 2-class).   
Preprocessing All data were first converted to uniform units. A $5 0 \mathrm { H z }$ notch filter was applied to attenuate power-line noise, followed by resampling the data to $6 4 \ : \mathrm { H z }$ . A global average reference was then used. And following CBraMod [21], the data were segmented into 5-seconds.

Experimental Configuration Following CBraMod [21], subject 1 to 28 are set to training set, subject 29 to 32 are set to validation set and subject 33 to 36 are set to test set.

Results As shown in Table 18, NEURIPT achieves the state-of-the-art performance and gets a great improvement. NEURIPT performs $1 3 . 9 \%$ better than the best baseline in balanced accurary, $1 5 . 6 \%$ better than the best baseline in AUC-PR and $1 2 . 0 6 \%$ better than the best baseline in AUROC.

# E.2.3 Mental Disorder Diagnosis: Mumtaz2016 (2-class)

Mumtaz2016 [74] consists of EEG recordings from 34 patients diagnosed with major depressive disorder (MDD) and 30 healthy subjects $\mathrm { ( H ) }$ . All EEGs recorded from 19 electrodes placed according to the international 10–20 system at $2 5 6 \mathrm { H z }$ sampling rate. The dataset collects three sessions, including eyes-open session, eyes-closed session, and task session. We present the analysis of expert participation on this dataset in Figure 11. The channel relationships are visualized in Figure 8.

Preprocessing The data were first converted to uniform units. A $5 0 \mathrm { H z }$ notch filter was then applied to attenuate power-line noise. After that, the data were resampled to $6 4 \ : \mathrm { H z }$ and re-referenced using a global average reference. Following CBraMod [21], the data were segmented into 5-seconds.

Experimental Configuration In our experiment, we only uses eyes-open session and eyes-closed session. Similarly, following CBraMod [21], 24 MDD and $1 9 \mathrm { H }$ are used for training,5 MDD and 4 H are used for validation, and 5 MDD and $5 \mathrm { H }$ are used for test.

Table 19: Comparison of different methods on mental disorder diagnosis (Mumtaz2016, 2-class).   
Results As shown in Table 19, NEURIPT achieves the state-of-the-art performance. NEURIPT performs $2 . 4 3 \%$ better than the best baseline in balanced accuracy.

# E.2.4 P300 Task: PhysioNetP300 (2-class)

PhysioNetP300 [75] is typical P300 task dataset. Each record in the dataset contains the signals, triggers and annotations corresponding to a single run. In this dataset, each subject was asked to spell a total of 20 characters using a Donchin speller. The target characters were randomly selected before the start of the run. Each row and column of a standard 6x6 character matrix was randomly augmented for $1 0 0 \mathrm { m s }$ at $5 0 \mathrm { m s }$ intervals with approximately 20 flashes. During this time, subjects need to focus on the target and count the number of times the target was highlighted. When the target was highlighted, we labeled it as "Target". Otherwise, we label it as "Non-target". We present the analysis of expert participation on this dataset in Figure 12. The channel relationships are visualized in Figure 8.

Table 20: The results of different methods on P300 task (PhysioNetP300, 2-class).   
Preprocessing The data were first converted to uniform units. A $6 0 \mathrm { H z }$ notch filter was applied to attenuate power-line noise. The signals were then resampled to $6 4 \ : \mathrm { H z }$ and re-referenced using a global average reference. Following the preprocessing steps used in EEGPT [20], the data were segmented into 2-seconds starting at 0.7 seconds before the onset of the flicker stimulus.

Experimental Configuration Following EEGPT [20], subjects 8, 10, and 12 were removed and the data from the remaining subjects were retained. We split the subjects into training set and testing set randomly.

Results As shown in Table 20, NEURIPT achieves the state-of-the-art performance. NEURIPT performs better than the best baseline in all 3 evaluation metrics.

# E.2.5 Sleep Stage Detection: SleepEDFx (5-class)

SleepEDFx [76] is a dataset that contains 197 (78 healthy subjects) whole-night polysomnographic sleep recordings, including EEG, EOG, chin EMG, and event markers. The sampling rate are $1 0 0 \mathrm { H z }$ of the EEG and EOG channels, the ohter channels are 1Hz. We present the analysis of expert participation on this dataset in Figure 13. The channel relationships are visualized in Figure 8.

Table 21: The results of different methods on sleep stage detection (SleepEDFx, 5-class).   
Preprocessing The data were first converted to uniform units. They were then resampled to $6 4 \ : \mathrm { H z }$ and re-referenced using a global average reference. Following EEGPT [20], the data were segmented into 30-seconds.

Experimental Configuration We use the whole sleep-cassette (SC) and sleep-telemetry (ST) dataset that includes 197 subjects. Following EEGPT [20], subjects were randomly divided according to the ratio of 60.

Results As shown in Table 21, NEURIPT achieves the state-of-the-art performance. NEURIPT performs better than the best baseline in all 3 evaluation metrics. In particular, NEURIPT gets a great improvement in Cohen’s Kappa and Weighted F1.

# E.2.6 Emotion Recognition: SEED-V (4-class)

The SEED-V dataset [3] comprises EEG and eye movement recordings from 16 participants during emotion elicitation tasks. Each participant completed three sessions on separate days, with each session containing 15 trials—three trials for each of five emotion categories: happy, sad, neutral, disgust, and fear. EEG signals were recorded using a 62-channel ESI NeuroScan system at a sampling rate of $1 0 0 0 \mathrm { H z }$ . The dataset provides both raw EEG data and extracted differential entropy (DE) features across five frequency bands, facilitating various analyses in emotion recognition research. We also present the analysis of expert participation on the this dataset in Figure 14, and report the Pearson correlation between class logits and channel perturbations induced by Gaussian multiplicative noise in Figure 16. The channel relationships are visualized in Figure 8.

Table 22: The results of different methods on emotion recognition (SEED-V, 5-class).   
Preprocessing EEG signals were band-pass filtered between $0 . 1 \mathrm { H z }$ and $3 0 \mathrm { H z }$ and downsampled to $6 4 \ : \mathrm { H z }$ . A $5 0 \mathrm { H z }$ notch filter was applied to remove power line interference. Each trial was segmented into non-overlapping 1-second epochs, resulting in a total of 115,001 samples. Following CBraMod [21], data from subjects 1–10 were used for training, while subjects 11–15 were reserved for testing. Detailed results are reported in Table 22.

Experimental Configuration Each 1-second segment was treated as an independent sample labeled according to the corresponding emotion category. The model was trained for 10 epochs using a batch size of 256. We use both bipolar and non-bipolar methods, and the non-bipolar one is slightly better than the bipolar one.

Results Our proposed NEURIPT model achieves state-of-the-art performance on SEED-V emotion recognition task, outperforming existing models across the evaluation metrics. These results highlight the effectiveness and robustness of our approach in modeling complex emotional dynamics from EEG signals.

# E.2.7 Motor Imagery Task: BCIC-IV-2A (4-class)

The BCIC-IV-2A dataset [4] comprises EEG recordings from 9 healthy subjects performing 4 motorimagery tasks: left hand (Class 1), right hand (Class 2), feet (Class 3) and tongue (Class 4). Each subject completed two sessions on separate days; each session contains six runs of 48 trials (12 trials per class), yielding 288 trials per session. Signals were acquired at $2 5 0 \mathrm { H z }$ from 22 channels positioned according to the international 10–20 system and band-pass filtered between $0 . 5 \mathrm { H z }$ and $1 0 0 ~ \mathrm { H z }$ . We also present the analysis of expert participation on the this dataset in Figure 6, and report the Pearson correlation between class logits and channel perturbations induced by Gaussian multiplicative noise in Figure 4. The channel relationships are visualized in Figure 8.

Table 23: The results of different methods on motor imagery classification (BCIC-IV-2A, 4-class).

Preprocessing Raw EEG signals were band-pass filtered between $0 . 1 \ : \mathrm { H z }$ and $3 0 \mathrm { H z }$ , followed by downsampling to $6 4 \ : \mathrm { H z }$ . For each trial, we extracted the segment from 2 s to 6 s after cue onset and assigned labels according to the instructed motor imagery class. This procedure yielded 288 non-overlapping $4 \ : \mathrm { s }$ segments per session. Signals were re-referenced using 16 predefined bipolar channel pairs. The model input comprised the 16 bipolar channels. Following CBraMod [21], data from subjects 1–5 were used for training, subjects 6–7 for validation, and subjects 8–9 for testing. The detailed channel configuration and corresponding sample counts are provided in Table 23.

Experimental Configuration Optimization employed a cosine-annealed learning rate schedule, warming up linearly from $1 . 7 \times 1 0 ^ { - 5 }$ to $3 . 5 \times 1 0 ^ { - 5 }$ , then decaying back to $1 . 7 \times \mathsf { \bar { 1 0 } } ^ { - 5 }$ by epoch 150. We trained with a batch size of 16 for 150 epochs.

Results Our proposed NEURIPT model achieves state-of-the-art performance on BCIC-IV-2A motor imagery classification, outperforming existing baselines across all evaluation metrics. These results demonstrate the effectiveness and robustness of our approach.

# E.2.8 Abnormal Detection: TUAB (2-class) and Event Type Classification: TUEV (6-class)

The TUEV dataset [2] is a curated subset of the Temple University Hospital EEG Corpus (TUEG), enriched with expert annotations for epileptiform and non-epileptiform events. Each EEG segment is labeled into one of six categories: spikes and sharp waves (Class 1), generalized periodic epileptiform discharges (Class 2), periodic unilateral epileptiform discharges (Class 3), eye movements (Class 4), artifacts (Class 5), and background (Class 6). Recordings were acquired using 23 EEG channels with a sampling rate of $2 5 0 \mathrm { H z }$ . We present the analysis of expert participation on this dataset in Figure 15. The channel relationships are visualized in Figure 8.

The TUAB dataset [2] is a large-scale EEG corpus annotated for abnormality detection. Each recording is labeled as either normal or abnormal based on clinical reports. Similar to TUEV, the EEG signals were recorded using 23 channels with a sampling rate of $2 5 0 \mathrm { H z }$ . The dataset serves as a benchmark for evaluating automated EEG abnormality detection methods. We present the analysis of expert participation on this dataset in Figure 9. The channel relationships are visualized in Figure 8.

Table 24: Comparison of different methods on TUAB (2-class) and TUEV (6-class).   
Preprocessing All EEG recordings were band-pass filtered between $0 . 1 \ : \mathrm { H z }$ and $3 0 \mathrm { H z }$ to attenuate low- and high-frequency noise, and a $6 0 \mathrm { H z }$ notch filter was applied to remove power-line interference. Signals were then resampled to $6 4 \ : \mathrm { H z }$ and segmented into fixed-length epochs: 5 s non-overlapping segments for TUEV, and $1 0 \mathrm s$ segments for TUAB. We maintained the original training/test partitions provided by each dataset to ensure a fair comparison with the three baselines-LaBraM[18], EEGPT [20] and CBraMod[21]. The training subjects were further divided into training and validation subsets in an $8 0 \% / 2 0 \%$ ratio.

Experimental Configuration For TUEV, each 5-second segment was treated as an independent sample labeled according to the corresponding category. The model was trained for 20 epochs using a batch size of 16. The learning rate peaked at $1 \times \mathrm { \overline { { 1 } } 0 ^ { - 5 } }$ , and then gradually decayed to a minimum of $1 \times 1 0 ^ { - 7 }$ . For TUAB, each 10-second segment was treated as an independent sample labeled according to the corresponding category. The model was trained for 10 epochs using a batch size of 16. The learning rate peaked at $5 \times \mathrm { \overline { { 1 0 } } ^ { - 6 } }$ , and then gradually decayed to a minimum of $3 \times 1 0 ^ { - 7 }$ .

Results Our proposed NEURIPT model achieves state-of-the-art performance on the TUEV dataset, consistently outperforming existing baselines across all evaluation metrics. These results highlight the effectiveness and robustness of our method. On the TUAB abnormality detection task, NEURIPT attains higher balanced accuracy compared to prior methods. While the performance on the other two metrics is slightly lower than the best results, it still exceeds most baseline models. This indicates that NEURIPT is both competitive and effective, demonstrating strong generalization ability in learning transferable EEG representations.
