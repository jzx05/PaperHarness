# 2 Method

## Figure caption (what the figure must convey)

Figure 2: The framework of CRRL. Top: we plot our two-stage training process. Bottom: we plot the network structure of our permutation network and channel encoder. Right: we plot the evaluation process of CRRL, which needs a well-trained permutation network and channel-based VQ-VAE.

## Method section

# 2 Method

The factors causing channel-wise variability can be summarized into two categories: 1) new or lost neurons, and 2) drifted neurons. CRRL uses two modules to handle these two cases separately.

Specifically, in the rearrangement module, we use the permutation matrix obtained by our permutation network to rearrange the signals of day k, and the training objective is to maximize the similarity between each channel on day $\mathrm { k }$ and day 0. In the reconstruction module, we employ a channel-based Vector Quantized Variational Autoencoder (VQ-VAE) (Van Den Oord et al., 2017) with randomly masked signals of day 0 to achieve the reconstruction of channel signals and frequency domain features. During the evaluation, we used the data of day $\mathtt { k + n }$ as input and obtained the output sequentially through the rearrangement and reconstruction network. Then, we use the output signal to perform downstream decoding tasks, where the decoder is trained by the signals of day 0.

# 2.1 Rearrangement: Channel Permutation Network

Below, we first formulate the tasks of channel permutation and describe the structure of our permutation network. Next, we describe the process of the Sinkhorn-Knopp algorithm (Mena et al., 2018) to

Figure 2: The framework of CRRL. Top: we plot our two-stage training process. Bottom: we plot the network structure of our permutation network and channel encoder. Right: we plot the evaluation process of CRRL, which needs a well-trained permutation network and channel-based VQ-VAE.

obtain differentiable approximations of permutation matrices. Finally, we introduce our loss function for our rearrangement training.

# 2.1.1 Problem Formulation

Given neural signal data from $k$ days $\mathcal { D } = \left\{ \mathbf { X } _ { 0 } , \mathbf { X } _ { 1 } , \ldots , \mathbf { X } _ { k - 1 } \right\}$ , where $\mathbf { X } _ { d } \in \mathbb { R } ^ { N \times C \times T }$ represents the data from day $d$ , with $N$ samples, $C$ channels, and $T$ time points, our goal is to find permutation matrices $\{ \mathbf { M } _ { 1 } , \dotsc , \mathbf { M } _ { k - 1 } \}$ that match each day’s channels with those of day 0. The rearranged data is given by a batched matrix multiplication (BMM) over the time dimension:

$$
\mathbf { X } _ { d } ^ { \prime } = \mathbf { M } _ { d } ^ { \top } \mathbf { X } _ { d } , \quad { \mathrm { f o r } } d = 1 , \ldots , k - 1 .
$$

# 2.1.2 Predicting Permutation Matrices by Neural Network

To parameterize the permutation matrices in a differentiable manner, we employ a multi-layer perceptron (MLP) $f _ { \theta }$ with shared parameters $\theta$ across all days. We chose the MLP for its flexibility across datasets with different channel counts and for its ability to model arbitrary channel dependencies. For each day $d$ , we flatten the data along the channel and time dimensions to form the input to the MLP:

$$
\mathbf { x } _ { d } ^ { \mathrm { f l a t } } = \mathrm { F l a t t e n } ( \mathbf { X } _ { d } ) \in \mathbb { R } ^ { N \times ( C \times T ) } .
$$

The MLP processes the flattened input and reshapes the output to produce logits that represent the unnormalized log probabilities for the permutation matrix $\mathbf { L } _ { d }$ :

$$
\mathbf { L } _ { d } = f _ { \theta } \big ( \mathbf { x } _ { d } ^ { \mathrm { { f i a t } } } \big ) , \quad \mathbf { L } _ { d } \in \mathbb { R } ^ { N \times C \times C } .
$$

# 2.1.3 Sinkhorn Algorithm for Doubly Stochastic Approximation

Permutation matrices are special cases of doubly stochastic matrices with binary entries. To obtain differentiable approximations of permutation matrices while enabling gradient-based optimization, we adopt the Sinkhorn-Knopp algorithm with a continuous relaxation strategy (Mena et al., 2018). This relaxation allows the model to learn permutation patterns in a probabilistic manner during training, while recovering exact permutations via discretization at inference.

Continuous Relaxation via Gumbel-Sinkhorn To bridge the gap between discrete permutations and continuous optimization, we introduce a Gumbel noise perturbation into the logits $\mathbf { L } _ { d }$ , following the Gumbel-Sinkhorn framework (Jang et al., 2017a). The perturbed logits are defined as:

$$
\begin{array} { r } { \tilde { \mathbf { L } } _ { d } = \mathbf { L } _ { d } + \gamma \epsilon , \quad \epsilon \sim \mathrm { G u m b e l } ( 0 , 1 ) , } \end{array}
$$

where $\gamma > 0$ controls the noise intensity. This perturbation encourages exploration during training while maintaining differentiability. And the proof about this differentiability is detailed in Appendix.

The doubly stochastic matrix $\mathbf { M } _ { d }$ is then computed by applying the Sinkhorn operator $s$ to the perturbed logits:

$$
\mathbf { M } _ { d } = \mathcal { S } \left( \frac { \tilde { \mathbf { L } } _ { d } } { \tau } \right) ,
$$

where $\tau > 0$ is a temperature parameter. Lower $\tau$ sharpens the output distribution towards a permutation matrix, whereas higher $\tau$ results in a softer distribution.

Sinkhorn Operator with Iterative Normalization The Sinkhorn operator $s$ iteratively normalizes the input matrix to satisfy row and column stochasticity constraints. Starting from the exponentiated logits:

$$
{ \bf K } _ { d } ^ { ( 0 ) } = \exp \left( \frac { \tilde { \bf L } _ { d } } { \tau } \right) ,
$$

we perform alternating row and column normalizations for $T _ { \mathrm { s i n k } }$ iterations:

$$
\mathbf { K } _ { d } ^ { \left( t \right) } = \mathbf { K } _ { d } ^ { \left( t - 1 \right) } \oslash \left( \mathbf { K } _ { d } ^ { \left( t - 1 \right) } \mathbf { 1 } _ { C } \right) \quad \mathrm { ( R o w \ n o r m ) } ,
$$

$$
\mathbf { K } _ { d } ^ { \left( t \right) } = \mathbf { K } _ { d } ^ { \left( t \right) } \oslash \left( \mathbf { 1 } _ { C } ^ { \top } \mathbf { K } _ { d } ^ { \left( t \right) } \right) \quad ( \mathrm { C o l u m n o r m } ) ,
$$

where $\oslash$ denotes element-wise division, and $\mathbf { 1 } _ { C }$ is a vector of ones. After $T _ { \mathrm { s i n k } }$ iterations, we obtain Md = K(Tsink )d .

Discretization via Hungarian Algorithm at Inference During training, ${ { \mathbf { M } } _ { d } }$ remains a continuous doubly stochastic matrix to preserve differentiability. At inference, we convert $\mathbf { M } _ { d }$ to an exact permutation matrix $\mathbf { P } _ { d }$ using the Hungarian algorithm (Kuhn, 1955):

# 2.1.4 Loss Functions For Rearrangement Training

To train the MLP to produce permutation matrices that effectively align the channels, we define a loss function comprising the negative Pearson correlation loss and an entropy regularization term. Compared to MSE, the negative Pearson correlation loss focuses more on the shape and trend of the signals rather than their absolute amplitudes.

Negative Pearson Correlation Loss For each task $t \in \{ 1 , \ldots , T \}$ and channel $c \in \{ 1 , \ldots , C \}$ , we compute the average signal over all samples from day 0 belonging to task $t$ :

$$
\bar { \mathbf { x } } _ { 0 , t , c } = \frac { 1 } { N _ { 0 , t } } \sum _ { n \in \mathcal { I } _ { 0 , t } } \mathbf { x } _ { 0 , n , c } ,
$$

where $N _ { 0 , t }$ is the number of samples from day 0 belonging to task $t , \mathcal { T } _ { 0 , t }$ is the index set of these samples, $\mathbf { x } _ { 0 , n , c }$ is the signal for sample $n$ and channel $c$ from day 0 data.

Then, the negative Pearson correlation loss is defined as:

$$
\mathcal { L } _ { \mathrm { c o r r } , d } = - \frac { 1 } { N C } \sum _ { n , c } \frac { \left. \mathbf { x } _ { d , n , c } ^ { \prime } - \overline { { \mathbf { x } } } _ { d , n , c } ^ { \prime } , ~ \bar { \mathbf { x } } _ { 0 , y _ { n } , c } - \overline { { \mathbf { x } } } _ { 0 , y _ { n } , c } \right. } { \left| \left| \mathbf { x } _ { d , n , c } ^ { \prime } - \overline { { \mathbf { x } } } _ { d , n , c } ^ { \prime } \right| \right| _ { 2 } \left| \left| \bar { \mathbf { x } } _ { 0 , y _ { n } , c } - \overline { { \mathbf { x } } } _ { 0 , y _ { n } , c } \right| \right| _ { 2 } } ,
$$

where $\mathbf { x } _ { d , n , c } ^ { \prime }$ is the signal for sample $n$ and channel $c$ from reordered day $d$ data, $y _ { n }$ is the task label of sample $n$ , $\bar { \bf x } _ { 0 , y _ { n } , c }$ is the average signal over all day 0 samples belonging to task $y _ { n }$ and channel $c$ , $\overline { { \mathbf { x } } } _ { d , n , c } ^ { \prime }$ and $\overline { { \bar { \bf x } } } _ { 0 , y _ { n } , c }$ are the mean over time of $\mathbf { x } _ { d , n , c } ^ { \prime }$ and $\bar { \bf x } _ { 0 , y _ { n } , c }$ , respectively.

The total correlation loss is then:

$$
\mathcal { L } _ { \mathrm { c o r r } } = \sum _ { d = 1 } ^ { k - 1 } \mathcal { L } _ { \mathrm { c o r r } , d } .
$$

Entropy Regularization To encourage the approximation matrices $\mathbf { M } _ { d }$ to be close to true permutation matrices, we add an entropy regularization term:

$$
\mathcal { L } _ { \mathrm { e n t r o p y } , d } = - \frac { 1 } { N } \sum _ { n } ^ { N } \sum _ { i } ^ { C } \sum _ { j } ^ { C } M _ { d , n , i , j } \log M _ { d , n , i , j } .
$$

The total entropy regularization loss is:

$$
\mathcal { L } _ { \mathrm { e n t r o p y } } = \sum _ { d = 1 } ^ { k - 1 } \mathcal { L } _ { \mathrm { e n t r o p y } , d } .
$$

Total Loss for Stage One The overall loss function for stage one is:

$$
\mathcal { L } _ { \mathrm { s t a g e 1 } } = \mathcal { L } _ { \mathrm { c o r r } } + \lambda _ { \mathrm { e n t r o p y } } \mathcal { L } _ { \mathrm { e n t r o p y } } .
$$

The two components of the loss function guarantee that the rearranged signal on day $\mathbf { k }$ closely resembles that of day 0 while also optimizing the approximation of the permutation matrix. After training, the parameters of the permutation network are fixed for the subsequent training or evaluation phase.

# 2.2 Reconstruction: Channel-based VQ-VAE

Firstly, we formulate the tasks of channel reconstruction. Then, we describe the architecture of our channel-based VQ-VAE. VQ-VAE discretizes the continuous latent space using vector quantization, creating a discrete codebook which is suitable for data with discrete characteristics, such as spike signals. Discrete encoding enhances robustness to input noise and effectively handles random disturbances in spike signals. Next, we introduce the loss function of our reconstruction training.

# 2.2.1 Problem Formulation

Given neural signal data from day 0 and the rearranged data from day $k$ , which are mixed together as $X _ { m i x }$ in a ratio of 7:3. Our goal is to reconstruct missing or corrupted segments in the neural signals. During training, we simulate such conditions by randomly masking a signal segment from one of the channels in each sample. Specifically, for each sample $n$ , we randomly select a channel $c _ { n }$ and a time interval $[ t i _ { \mathrm { s t a r t } } , t i _ { \mathrm { e n d } } ]$ , and set:

$$
\tilde { \mathbf { x } } _ { m i x , n , c _ { n } } \big [ t i _ { \mathrm { s t a r t } } : t i _ { \mathrm { e n d } } \big ] = 0 ,
$$

where $\tilde { \mathbf { x } } _ { m i x , n , c _ { n } }$ is the masked signal for sample $n$ and channel $c _ { n }$ .

# 2.2.2 VQ-VAE Architecture

The architecture of the VQ-VAE is illustrated in Figure 2. It consists of an encoder that independently embeds the raw time series from different channels as tokens, a cross-channel attention module that captures inter-channel dependencies, and a decoder comprising an MLP network that reconstructs the signals. The VQ-VAE also includes a vector quantization layer for discretizing the latent representations.

Channel Encoder The encoder $E _ { \phi }$ processes the masked signals to produce latent representations.

For each sample $n$ , channel $c$ and time $T i$ , the raw signal $\tilde { \mathbf { x } } _ { m i x , n , c } \in \mathbb { R } ^ { T i }$ is embedded using a fully connected layer to produce a token representation:

$$
\mathbf { e } _ { n , c } = \mathrm { E m b e d } ( \widetilde { \mathbf { x } } _ { m i x , n , c } ) = \mathbf { W } _ { e } \widetilde { \mathbf { x } } _ { m i x , n , c } + \mathbf { b } _ { e } \in \mathbb { R } ^ { d _ { e } } ,
$$

where $\mathbf { W } _ { e } \in \mathbb { R } ^ { d _ { e } \times T }$ and $\mathbf { b } _ { e } \in \mathbb { R } ^ { d _ { e } }$ are learnable parameters, and $d _ { e }$ is the embedding dimension.

The embeddings from all channels are input into a cross-channel attention mechanism to capture dependencies among channels. We stack the embeddings for each sample to form $\mathbf { E } _ { n } ~ =$ [en,1; en,2; . . . ; en,C ] ∈ RC×de .

We apply a self-attention mechanism (Vaswani, 2017):

$$
\mathbf { H } _ { n } = \mathbf { M } \mathbf { u } \mathbf { l } { \mathrm { t i H e a d } } { \mathrm { A t t e n t i o n } } ( \mathbf { E } _ { n } ) ,
$$

where $\mathbf { H } _ { n } \in \mathbb { R } ^ { C \times d _ { e } }$ contains the attention representations for each channel.

Each attention representation $\mathbf { h } _ { n , c } \in \mathbb { R } ^ { d _ { e } }$ is passed through a multi-layer perceptron to obtain the latent representation:

$$
\begin{array} { r } { \mathbf { z } _ { n , c } = \operatorname { R e L U } \left( \mathbf { h } _ { n , c } \mathbf { W } _ { 1 } + \mathbf { b } _ { 1 } \right) \mathbf { W } _ { 2 } + \mathbf { b } _ { 2 } \in \mathbb { R } ^ { d } , } \end{array}
$$

where $\mathbf { W } _ { 1 } \in \mathbb { R } ^ { d _ { e } \times d _ { \mathrm { f f } } }$ , $\mathbf { W } _ { 2 } \in \mathbb { R } ^ { d _ { \mathrm { f f } } \times d }$ , and $\mathbf { b } _ { 1 } , \mathbf { b } _ { 2 }$ are biases.

Vector QuantizaEach latent vector Layer We use a codebook is quantized by finding the n ${ \mathcal C } = \{ { \mathbf e } _ { k } \} _ { k = 1 } ^ { K }$ , where each codeword rd: $\mathbf { e } _ { k } \in \mathbb { R } ^ { d }$ ${ \bf z } _ { n , c }$

$$
\mathbf { q } _ { n , c } = \mathbf { e } _ { k ^ { * } } , \quad { \mathrm { w h e r e ~ } } k ^ { * } = \arg \operatorname* { m i n } _ { k } \left\| \mathbf { z } _ { n , c } - \mathbf { e } _ { k } \right\| _ { 2 } ^ { 2 } .
$$

MLP Decoder The decoder $D _ { \psi }$ reconstructs the signals from the quantized embeddings. It consists of a multi-layer perceptron:

$$
\begin{array} { r } { \hat { { \bf x } } _ { n , c } = { \bf W } _ { d } \mathbf q _ { n , c } + { \bf b } _ { d } \in \mathbb { R } ^ { T } , } \end{array}
$$

where $\mathbf { W } _ { d } \in \mathbb { R } ^ { T \times d }$ and $\mathbf { b } _ { d } \in \mathbb { R } ^ { T }$ are learnable parameters.

# 2.2.3 Loss Function For Reconstruction Training

We train the VQ-VAE by minimizing a loss function, including reconstruction and commitment losses. We reconstruct signals in both the time domain and the frequency domain simultaneously to improve the stability of the reconstruction.

Time Domain Reconstruction Loss We compute the mean squared error (MSE) between the reconstructed signals and the original signals for the masked entries $m _ { n , c }$ :

$$
\mathcal { L } _ { \mathrm { t i m e } } = \frac { 1 } { \sum _ { n , c } m _ { n , c } } \sum _ { n , c } m _ { n , c } \left\| \hat { \mathbf { x } } _ { n , c } - \mathbf { x } _ { n , c } \right\| _ { 2 } ^ { 2 } .
$$

Frequency Domain Reconstruction Loss We also compute the MSE in the frequency domain features (amplitude $\boldsymbol { \mathcal { A } } ( \cdot )$ and phase $\phi ( \cdot )$ via Discrete Fourier Transform (DFT)):

$$
\begin{array} { l } { \displaystyle \mathcal { L } _ { A } = \frac { 1 } { \sum m _ { n , c } } \sum _ { n , c } m _ { n , c } \big \| A ( \hat { \mathbf { x } } _ { n , c } ) - A ( \mathbf { x } _ { n , c } ) \big \| _ { 2 } ^ { 2 } } \\ { \displaystyle \mathcal { L } _ { \phi } = \frac { 1 } { \sum m _ { n , c } } \sum _ { n , c } m _ { n , c } \big \| \phi ( \hat { \mathbf { x } } _ { n , c } ) - \phi ( \mathbf { x } _ { n , c } ) \big \| _ { 2 } ^ { 2 } } \\ { \displaystyle \mathcal { L } _ { \mathrm { f r e q } } = \mathcal { L } _ { A } + \mathcal { L } _ { \phi } } \end{array}
$$

Vector Quantization Commitment Loss The commitment loss encourages the encoder outputs to be close to the codewords:

$$
\mathcal { L } _ { \mathrm { v q } } = \frac { 1 } { N C } \sum _ { n , c } \left\| \mathrm { s g } [ \mathbf { z } _ { n , c } ] - \mathbf { q } _ { n , c } \right\| _ { 2 } ^ { 2 } + \beta \left\| \mathbf { z } _ { n , c } - \mathrm { s g } [ \mathbf { q } _ { n , c } ] \right\| _ { 2 } ^ { 2 } ,
$$

where $\mathrm { s g } [ \cdot ]$ denotes the stop-gradient operator, and $\beta$ is the commitment cost weight.

Total Loss The total loss function is:

$$
\mathcal { L } _ { \mathrm { s t a g e 2 } } = \mathcal { L } _ { \mathrm { t i m e } } + \lambda _ { \mathrm { f r e q } } \mathcal { L } _ { \mathrm { f r e q } } + \lambda _ { \mathrm { v q } } \mathcal { L } _ { \mathrm { v q } } ,
$$

where $\lambda _ { \mathrm { f r e q } }$ and $\lambda _ { \mathrm { v q } }$ are hyperparameters.

Figure 2 illustrates the conceptual CRRL training and evaluation processes. Algorithms 1 and 2 specify the two stages of CRRL training in detail. In the rearrangement training, the first step is to predict the permutation matrices. Then, CRRL rearranges the spike channels and obtains the rearranged spike. In the reconstruction training, we predict the masked signal and its frequency feature. During optimization, our approach learns to robustly restore the information of the day 0 signal. For evaluation, we can obtain the reconstructed data by well-trained CRRL. The obtained data can decode downstream tasks by a decoder trained on day 0.

# 3.7 Combining CRRL Module into DA Methods

Since our RC module can be regarded as a special domain adaptation method, and RA is a prealignment before adaptation, it can be incorporated with the existing DA method as a plug-in. We evaluate the performance of plug-ins on the Key (G) dataset. As demonstrated in Table 5. When combined with Cycle-GAN, the RA module boosts $R ^ { 2 }$ scores by $2 2 . 2 \%$ on Day 7 (0.33 vs 0.27 baseline) and maintains $122 \%$ higher accuracy by Day 56 (0.20 vs 0.09). Similar improvements are shown in ADAN. Notably, the $\mathrm { R A } { + } 0$ Cycle-GAN achieves better performance separation over time: $6 . 7 \%$ advantage on Day 7 expands to $1 1 . 1 \%$ by Day 30 and $1 1 . 0 \%$ on Day 56. These results suggest CRRL’s effectiveness design enables plug-and-play enhancement of DA methods.
