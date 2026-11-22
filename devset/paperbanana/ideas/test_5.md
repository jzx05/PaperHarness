# 3 Minimalistic multi-task image restoration architecture

## Figure caption (what the figure must convey)

Figure 2: An overview of the MINI architecture. MINI can be built upon any existing image restoration backbone by simply replacing the original convolutional layers with our proposed MINIconv and introducing a lightweight degradation query mechanism. Subfigure (b) shows the structure of MINIconv, which consists of only two parallel embedding pools without any complex components, as detailed in Section 3.1. Subfigure (c) illustrates our lightweight degradation query module, which provides specific task IDs for MINIconv to select the corresponding embeddings for use, as detailed in Section 3.2.

## Method section

# 3 Minimalistic multi-task image restoration architecture

Our proposed MINI architecture is illustrated in Figure 2(a). As shown, the design is remarkably simple and intuitive, and can be built upon any existing image restoration backbone. The only modifications required are to replace the standard convolutions in the original backbone with MINIconvs and to introduce a lightweight query function. In other words, the MINI framework is essentially "MINIconv $^ +$ query $^ +$ any backbone." It is worth emphasizing that our approach does not focus on designing complex novel structures or sub-modules. In contrast, we aim to address the problem of parameter conflicts across multiple tasks using the most minimalistic paradigm possible.

# 3.1 MINIconv: embeddings are all your need

Classical regularization-based methods[11, 12, 13, 22] in incremental learning focus on constraining the model to update parameters that are more relevant to the current task, while minimizing changes to those deemed less important. We consider this essentially a form of "soft" parameter isolation. Inspired by these methods, we seek a hard parameter isolation mechanism, where only a subset of parameters is deterministically updated during incremental learning, while the remaining parameters are completely excluded from training. In this way, when training the model on new tasks, the weights associated with previously learned tasks remain completely unaffected.

Unfortunately, it is difficult to implement the aforementioned hard isolation mechanism in a standard convolutional layer, as convolution kernel is overly compact and the convolution operation itself is inherently continuous and sliding. To address this, we propose MINIconv, a specialized and flexible convolutional structure, as illustrated in Figure 2(b). The core components of MINIconv only consist of two embedding pools, each composed of a fixed number of embeddings with desirable separability. In the PyTorch framework, they can be conveniently implemented using nn.Embedding. Each weight embedding pool is set to have a size of $( C _ { i n } \times \dot { C _ { o u t } } \times K ^ { 2 } ) / G$ , where $C _ { i n }$ is the number of input channels of the hidden state $h$ , $C _ { o u t }$ is the number of output channels, $K$ is the kernel size, and $G$ is the number of groups in the grouped convolution. And each bias embedding pool is set to have a size of $C _ { o u t }$ . Each pool consists of $T$ embeddings of the same size, representing the maximum number of tasks the model can accommodate. During training and inference, one embedding is selected from each of the two pools via the query function (detail in Section 3.2). Then after a simple reshaping, these two embeddings are used to perform standard convolution operations on the hidden state $h$ and the remaining embeddings are excluded from both forward and backward propagation, thereby achieving complete parameter isolation. The complete computation process of MINIconv can be formulated as follows:

$$
\left\{ \begin{array} { l l } { t = q ( x ) , } \\ { W _ { t } = r e s h a p e ( e _ { w } ^ { ( t ) } ) \in \mathbb R ^ { C _ { o u t } \times C _ { i n } \times K \times K } , } \\ { b _ { t } = e _ { b } ^ { ( t ) } \in \mathbb R ^ { C _ { o u t } } , } \\ { h ^ { \prime } = W _ { t } \circledast h + b _ { t } , } \end{array} \right.
$$

where " $\circledast$ " denotes convolution operati $e _ { w } ^ { ( t ) } , e _ { b } ^ { ( t ) }$ denote $t { \cdot }$ -th embedding of weight embedding pool and bias embedding pool respectively, $q ( \cdot )$ is the query function.

Intuitively, a specific task (e.g., deraining or dehazing) exclusively uses its assigned weight and bias embeddings. When a new task arrives, it only needs to be allocated an unused embedding pair as its dedicated parameters. Therefore, this mechanism is highly suitable for task-incremental learning. Interestingly and perhaps surprisingly, although MINIconv increases the total number of convolutional parameters by a factor of $T$ , its minimalist select-and-use mechanism incurs almost no additional computational cost. This is because only the parameters corresponding to a single standard convolution kernel are actually involved during each forward pass. Therefore, MINIconv can be extensively applied throughout the network, unlike traditional MetaConv approaches that rely on auxiliary networks to generate dynamic kernels, which can lead to considerable computational overhead when used widely.

# 3.2 Degradation query mechanism

As described in the previous section, MINIconv requires a query mechanism to determine the task type of the input image and select the corresponding embedding accordingly — essentially serving as a degradation classifier. Some promising related works already be proposed, such as DACLIP[6]. However, to adhere to the principle of minimalism, we propose a lightweight degradation classification module, as illustrated in Figure 2(c). We observe that most image degradations can be roughly categorized into global (e.g., low-light, blur) and local (e.g., rain, raindrops, fog). Therefore, we first divide the input image into patches and feed them into a global/local classification MLP, which outputs a two-dimensional vector. The degradation type is then determined via an argmax operation. Based on this result, the patched image is further routed to either the global or local MLP branch for more fine-grained degradation classification. The final output vector is passed through a softmax function, and the task $\mathrm { I D }$ is obtained via an argmax operation. The entire process can be described as follows:

$$
\left\{ \begin{array} { l l } { \{ x _ { i } \} _ { i = 1 } ^ { N } = \mathrm { P a t c h i n g } ( x ) , } \\ { z = M L P _ { g l o b a l - l o c a l } ( \mathrm { A g g r e g a t e } ( \{ x _ { i } \} ) ) \ \in \mathbb { R } ^ { 2 } , } \\ { t _ { m o d e } = \operatorname * { a r g m a x } ( \sigma ( z ) ) \ \in \{ 1 , 2 \} , } \\ { v = \left\{ \begin{array} { l l } { M L P _ { g l o b a l } ( \{ x _ { i } \} ) , \ i f \ t _ { m o d e } = 1 } \\ { M L P _ { l o c a l } ( \{ x _ { i } \} ) , \ i f \ t _ { m o d e } = 2 } \end{array} \right. \in \mathbb { R } ^ { T } } \\ { t _ { i d } = \operatorname * { a r g m a x } ( \sigma ( v ) ) , } \end{array} \right.
$$

where $N$ is the number of image patches, $\sigma ( \cdot )$ denotes the softmax operation, and $t _ { i d }$ denotes the final task $\mathrm { I D }$ obtained. Before training the main network, the entire query module can be simply pretrained using the following loss function:

$$
\mathcal { L } _ { q u e r y } = - \log \left( \frac { \mathbf { e } ^ { v _ { m } } } { \sum _ { j = 1 } ^ { T } \mathbf { e } ^ { v _ { j } } } \right) - \lambda _ { q u e r y } \log \left( \frac { \mathbf { e } ^ { z _ { n } } } { \sum _ { i = 1 } ^ { 2 } \mathbf { e } ^ { z _ { i } } } \right) ,
$$

where $n \in \{ 1 , 2 \}$ is the ground-truth label indicating whether the degradation is global or local, $m \in \{ 1 , 2 , . . . , T \}$ is the ground-truth task ID, and $\lambda _ { q u e r y }$ is a balance coefficient. In our early experiments, we attempted to build the degradation classifier using either a single MLP or a series of MLPs in sequence. However, we found that the classifier consistently struggled to distinguish certain types of degradations, such as blur and fog. To address this issue, we proposed a two-stage degradation classification mechanism — performing coarse classification first, followed by finegrained classification — which led to the design of our current query module. This simple yet effective change improved the classification accuracy by approximately 15

# 3.3 Embedding-consistency regularization

Although the above MINIconv and query mechanism are sufficient to construct a complete multitask image restoration framework, we observe in practice that the overall performance of MINI is highly sensitive to the accuracy of the query mechanism. Once the degradation type of a sample is misclassified — even for a small number of samples — it can significantly degrade the overall performance. Therefore, in training phase, to enhance the fault tolerance and robustness of MINI, we introduce a specialized embedding-consistency regularization (ECR) method, as formulated below:

$$
\left\{ \begin{array} { l l } { \bar { W } ^ { ( l ) } = \frac { 1 } { t _ { n o w } - 1 } \sum _ { t = 1 } ^ { t _ { n o w } - 1 } W _ { t } ^ { ( l ) } , } \\ { \bar { b } ^ { ( l ) } = \frac { 1 } { t _ { n o w } - 1 } \sum _ { t = 1 } ^ { t _ { n o w } - 1 } b _ { t } ^ { ( l ) } , } \\ { \mathcal { L } _ { e c r } = \sum _ { l = 1 } ^ { L } \| W _ { t _ { n o w } } ^ { ( l ) } - \bar { W } ^ { ( l ) } \| _ { 2 } ^ { 2 } + \sum _ { l = 1 } ^ { L } \| b _ { t _ { n o w } } ^ { ( l ) } - \bar { b } ^ { ( l ) } \| _ { 2 } ^ { 2 } } \end{array} \right.
$$

where $L$ is the total number of MINIconv layers in the model, $W _ { t } ^ { ( l ) } , b _ { t } ^ { ( l ) }$ denote the $t$ -th weight embedding and bias embedding in the $l$ -th MINIconv layer respectively, and $t _ { n o w }$ denotes the ID of the newly introduced task currently being trained, and $\bar { W } ^ { ( l ) } , \bar { b } ^ { ( l ) }$ denote the mean of the first $t _ { n o w } - 1$ weight embeddings and bias embeddings in $l$ -th MINIconv layer, respectively.

Intuitively, we expect the embedding of the new task to not differ significantly from those of existing tasks, encouraging the embeddings responsible for different tasks to remain as consistent as possible. In this way, even if the query mechanism makes an incorrect degradation prediction and selects the embedding of another task, the overall performance will not be significantly degraded. Overall, the total training loss of MINI is as follows:

$$
\mathcal { L } _ { a l l } = \mathcal { L } _ { m a i n } + \lambda _ { e c r } \mathcal { L } _ { e c r } ,
$$

where $\lambda _ { e c r }$ is the ECR regularization coefficient, $\mathcal { L } _ { m a i n }$ refers to common reconstruction losses such as L1, L2, or perceptual loss etc.
