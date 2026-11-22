# 4 Method

## Figure caption (what the figure must convey)

Figure 2: The Structure of D-RF model: (a) Dendrite Resonate-and-Fire Neuron: D-RF model consists of multiple dendritic branches, each encoding frequency-specific dynamics. The soma integrates membrane potentials from all branches through an adaptive threshold mechanism to enable sparse spikes. (b) Adaptive Threshold: The threshold at time t is dynamically determined based on the historical spiking activity. (c) Parallel Computation: Different convolution kernels on each branch and a causal convolution for the adaptive threshold allow parallel processing of the input over time.

## Method section

# 4 Method

# 4.1 Problem Analysis

Limited Performance in Complex Tasks: Benefiting from the design of the decay kernel and complex-valued states, RF neurons exhibit pronounced frequency selectivity. However, this property also limits the model’s ability to discriminate diverse input patterns. As shown in Fig. 1(b), input signals with distinct frequency components may elicit similar spiking responses, as components misaligned with the neuron’s intrinsic frequency tend to be suppressed, thereby impairing the network’s capacity to capture and distinguish diverse temporal features. To further verify this limitation, we visualize the frequency response of a single RF neuron. The results show that the neuron responds primarily within a narrow bandwidth and reaches its peak at the intrinsic frequency, making it difficult to capture complex frequency compositions. This observation highlights an inherent representational limitation of RF neurons in modeling complex temporal features.

Figure 1: Problem Analysis: (a) Response of Different Spike Trains: Frequency-matched inputs lead to rapid membrane potential accumulation, whereas mismatched inputs yield weaker responses. (b) Limited Ability to Time Series: A single RF neuron struggles to respond to different frequencyvarying inputs due to its narrow band selectivity. (c) Energy Efficiency vs. Training Speed: The time-variant method enables sparse spiking but has a high training cost of $\mathcal { O } ( \mathcal { L } ^ { 2 } )$ . The time-invariant method allows faster training with complexity of $\mathcal { O } ( \mathcal { L } \bar { \log } \mathcal { L } )$ , but often leads to continuous fire.

Challenges in Balancing Energy Efficiency and Training Speed: In long sequence tasks, RF neurons incur significant training costs and potentially excessive energy consumption. Existing research focuses on two main strategies. First, as shown in Fig. 1(c).1, Higuchi et al. [21] propose an adaptive decay factor that instantly raises the decay coefficient after each spike, suppressing membrane potential oscillations and promoting sparse spikes. However, this approach requires temporal unfolding during backpropagation, resulting in $\mathcal { O } ( \bar { \mathcal { L } } ^ { 2 } )$ complexity. Second, Huang et al. [24] employ a learnable decay factor to the reset mechanism and use a Fourier transform reformulation to reformulate the temporal dynamics into a parallel convolutional process between an oscillatory kernel and the input signal, reducing computational complexity to $\bar { \mathcal { O } } ( \mathcal { L } \log \mathcal { L } )$ . Nevertheless, due to the decay factor remains time-invariant, the model preserves its pre-spike amplitude. As shown in Fig. 1(c).2, it results in sustained burst firing that undermines the low-power advantages of SNNs.

# 4.2 Dendritic Resonate-and-Fire Neuron

To better capture features across different frequency bands, we propose the D-RF neuron model. Unlike the vanilla RF model [27], D-RF model comprises a soma and multiple dendritic branches. Each dendritic branch extracts state responses corresponding to specific frequency preferences in the input signal $\mathcal { T } [ t ]$ . When $\mathcal { T } [ t ]$ contains frequency components aligned with a branch’s preference, the membrane potential of that branch accumulates rapidly. The soma integrates input currents from all dendritic branches and generates a spike once its membrane potential exceeds a predefined threshold. Specifically, the membrane potential dynamics of the $i$ -th dendritic branch is defined as follows:

$$
\frac { d z _ { i } ( t ) } { d t } = \{ - 1 / \tau _ { i } + \mathrm { i } \omega _ { i } \} \cdot z _ { i } ( t ) + \gamma _ { i } \mathcal { T } ( t ) ,
$$

where $\tau _ { i }$ and $\omega _ { i }$ represent the decay factor and membrane potential oscillation coefficient associated with the $i$ -th dendritic branch, respectively. $\mathcal { T } ( t )$ denotes the presynaptic input at time $t$ , and $\gamma _ { i }$ represents the membrane capacitance of the $i$ -th dendritic branch. This modeling framework allows different dendritic branches to selectively respond to specific frequency components. To enable efficient inference, the Zero-Order Hold (ZOH) method [10] is employed for discretization. The membrane potential dynamics of all dendrites are given by:

$$
\mathcal { Z } [ t ] = \exp \left\{ \left[ \begin{array} { c c c c } { - \frac { 1 } { \tau _ { 1 } } + \mathrm { i } \omega _ { 1 } } & { 0 } & { \cdots } & { 0 } \\ { 0 } & { - \frac { 1 } { \tau _ { 2 } } + \mathrm { i } \omega _ { 2 } } & { \cdots } & { 0 } \\ { \vdots } & { \vdots } & { \ddots } & { \vdots } \\ { 0 } & { 0 } & { \cdots } & { - \frac { 1 } { \tau _ { n } } + \mathrm { i } \omega _ { n } } \end{array} \right] \cdot \delta \right\} \mathcal { Z } [ t - 1 ] + \Gamma ^ { l } I [ t ] .
$$

Here, $\delta$ denotes the discrete timestep, and $\mathcal { Z } = [ z _ { 1 } , z _ { 2 } , \cdot \cdot \cdot , z _ { n } ] ^ { T }$ represents the states of individual dendritic branches, with $\Gamma = [ \gamma _ { 1 } , \gamma _ { 2 } , \cdot \cdot \cdot , \gamma _ { n } ] ^ { T }$ denoting their respective time constants. To further enhance the frequency characteristics across dendritic branches, each branch is assigned an individual importance weight. The dynamics of soma are defined as follows:

$$
H [ t ] = { \mathcal { C } } \Re \{ Z ( t ) \} , \qquad S [ t ] = \Theta \left( H [ t ] - V _ { t h } [ t ] \right) ,
$$

$\mathcal { C } \in \mathbb { R } ^ { n \times 1 }$ denotes the importance weights assigned to each dendritic branch. $\Theta ( \cdot )$ represents the Heaviside function. When the presynaptic membrane potential of the soma $H [ t ]$ exceeds the threshold $V _ { \mathrm { t h } }$ , a spike $S [ t ]$ is generated.

We further analyze the effectiveness of the dendrite design by examining its frequency band responses. For time-invariant RF neuron with decay kernel $b + \mathrm { i } \omega$ , it can be modeled as a time-invariant convolutional process with kernel $h ( n )$ , defined as $h ( n ) = \exp \{ \delta ( b + \mathrm { i } \omega ) \} ^ { n }$ . Detailed proof is provided in the Appendix. A. Its frequency response is described as follows:

$$
| | H ( \exp \{ { \mathrm { i } \Omega } \} ) | | = \left| \left| \sum _ { n = 0 } ^ { \infty } h ( n ) \exp \{ - { \mathrm { i } \Omega n } \} \right| \right| = \left| \left| { \frac { \delta } { 1 - \exp \{ \delta b + \mathrm { i } ( \delta \omega - \Omega ) \} } } \right| \right| .
$$

Therefore, a single RF neuron can be regarded as a first-order band-pass filter with a resonance peak at $\Omega \approx \omega$ , and a narrow frequency band determined by the damping factor $\delta b$ (as shown in Fig. 1(b)). In contrast, the frequency response of our D-RF model is defined as follows:

$$
| | H _ { \mathrm { D - R F } } ( \exp \{ { \mathrm { i } \Omega } \} ) | | = \sum _ { i = 1 } ^ { n } { \mathcal { C } } _ { i } \cdot | | H ( \exp \{ { \mathrm { i } \Omega } \} ) | | , \quad B _ { \mathrm { e f f } } \approx \sum _ { i = 1 } ^ { n } \beta _ { i } \left| \left| { \frac { \tau _ { i } } { \delta } } \right| \right| ,
$$

$B _ { \mathrm { e f f } }$ denotes the total frequency response of the D-RF neuron, while $\beta _ { i } \in [ 0 , 1 )$ quantifies the independent contribution of the $i$ -th branch to the overall frequency coverage. Consequently, compared to its single-branch counterpart, the D-RF neuron provides a significantly broader frequency sensitivity.

# 4.3 Adaptive Threshold for Accelerated and Efficient Learning

To balance training speed and energy efficiency, we propose an adaptive thresholding strategy that dynamically adjusts the threshold based on the spiking activity from previous timesteps. Specifically, the threshold at timestep $t$ is defined as:

$$
V _ { \mathrm { t h } } [ t ] = \sum _ { k = 1 } ^ { n } \alpha _ { k } \Theta ( \Re \{ \mathcal { Z } [ t - k - 1 , . . . , t - 1 ] \} - V _ { \mathrm { p r e } } ) + V _ { \mathrm { p r e } } ,
$$

where $V _ { \mathrm { p r e } }$ denotes the origin threshold (set to 1), and $\alpha _ { k } \in ( 0 , 1 )$ represents the importance of preceding spikes. As shown in Fig. 2(b), $\alpha _ { k }$ is the shared parameter during the adaptive threshold

Figure 2: The Structure of D-RF model: (a) Dendrite Resonate-and-Fire Neuron: D-RF model consists of multiple dendritic branches, each encoding frequency-specific dynamics. The soma integrates membrane potentials from all branches through an adaptive threshold mechanism to enable sparse spikes. (b) Adaptive Threshold: The threshold at time t is dynamically determined based on the historical spiking activity. (c) Parallel Computation: Different convolution kernels on each branch and a causal convolution for the adaptive threshold allow parallel processing of the input over time.

computation. This process can be interpreted as a one-dimensional causal convolution with kernel size $n$ , where the kernel is defined as $\bar { \mathcal { A } } = [ \alpha _ { 1 } , \dotsc , \alpha _ { n } ]$ . The spiking process can be reformulated as:

$$
\begin{array} { r }   { \boldsymbol { S } } [ t ] = \Theta \{ \underbrace   { \underbrace { C ^ { l } \mathfrak { R } \{  { \mathcal { Z } } \} } _ { \mathrm { D e n d r i t i c \ I n p u t } } } _ { \mathrm { D e n d r i t i c \ I n p u t } } - \underbrace { (  { \mathrm { C o n v 1 d } } ( \Theta (  { C ^ { l } \mathfrak { R } \{  { \mathcal { Z } } \} } - V _ { \mathrm { p r e } } ) + V _ { \mathrm { p r e } } ) \} _ { \mathrm { A d a p t i v e \ T h r e s h o l d } } [ t ] . } \end{array}
$$

Conv1d(·) present causal convolution along the temporal domain, enabling sparser spike activity while preserving the parallelizable nature of training. We demonstrate the effectiveness of this strategy by analyzing both the forward and backward propagation processes.

In the forward propagation, the computational complexity of the D-RF neuron is determined by multi-dendritic input and an adaptive threshold mechanism. Without the need for temporal unfolding, the D-RF neuron can be formulated in a parallelized manner. For the component of dendritic input, each dendritic branch functions independently and is decoupled in time. Therefore, the membrane potentials of all branches at time t are defined as follows:

$$
\begin{array} { r } { \mathcal { Z } ^ { l } [ t ] = \sum _ { k = 0 } ^ { t } \Gamma ^ { l } \exp { \left\{ k \cdot \delta \mathcal { D } \right\} } \cdot \mathcal { T } ^ { l } [ t - k ] , } \end{array}
$$

$\mathcal { D }$ characterizes the oscillatory resonators of individual dendritic branches and is defined as a diagonal matrix: $\mathcal { D } \ = \ \mathrm { D i a g } \left\{ - 1 / \bar { \tau _ { 1 } } + \omega _ { 1 } , \ - 1 / \tau _ { 2 } + \omega _ { 2 } , \ \cdot \cdot \cdot , \ - 1 / \tau _ { n } + \omega _ { n } \right\}$ . Since $\mathcal { D }$ is time-invariant, Eq. 13 can be reformulated as a convolution between the input signal $\mathcal { T }$ and the kernel $\kappa$ :

$$
\mathcal { Z } [ t ] = ( K \ast \mathcal { Z } ) [ t ] = \mathcal { F } ^ { - 1 } \left\{ \mathcal { F } \{ K \} \cdot \mathcal { F } \{ \mathcal { Z } \} \right\} [ t ] , \quad K = \big [ \delta \mathcal { D } ^ { 1 } , \delta \mathcal { D } ^ { 2 } , . . . , \delta \mathcal { D } ^ { n } \big ] ,
$$

$\mathcal F ( \cdot )$ and $\mathcal { F } ^ { - 1 } ( \cdot )$ denote the forward and inverse Fourier transform operations. Consequently, the charging process ensures a computational complexity of $\mathcal { O } ( \mathcal { L } \log \mathcal { L } )$ without introducing additional training overhead. For the adaptive threshold mechanism, its implementation via convolution operations is well-suited for GPU acceleration. Additionally, since $\alpha _ { k } > 0$ , a greater number of spikes in the previous timestep increases the threshold at time t, thereby promoting sparser spikes.

In the backward propagation stage, the adaptive threshold removes temporal dependencies between the gradient, enabling highly parallelizable training. Given $\mathcal { T } [ t ] = w ^ { l } S ^ { l - 1 } [ t ]$ , the gradient of the loss with respect to the weight $w$ can be expressed as:

$$
\nabla _ { w ^ { l } } \mathcal { L } = \sum _ { t = 0 } ^ { T } \frac { \partial \mathcal { L } } { \partial \mathcal { S } ^ { l } [ t ] } \frac { \partial \mathcal { S } ^ { l } [ t ] } { \partial \mathcal { Z } ^ { l } [ t ] } \frac { \partial \mathcal { Z } ^ { l } [ t ] } { \partial w ^ { l } } = \left. \underbrace { \frac { \partial \mathcal { L } } { \partial \mathcal { S } ^ { l } [ t ] } \frac { \partial \mathcal { S } ^ { l } [ t ] } { \partial \mathcal { Z } ^ { l } [ t ] } } _ { \partial \mathcal { S } ^ { l } [ t ] } , ( \mathcal { K } * \mathcal { S } ^ { l - 1 } ) [ t ] \right. ,
$$

$\langle \cdot , \cdot \rangle$ is the inner product. The derivative $\frac { \partial \mathcal { S } ^ { l } [ t ] } { \partial \mathcal { Z } ^ { l } [ t ] }$ can be further defined as follows:

$$
\frac { \partial \mathcal { S } [ t ] } { \partial \mathcal { Z } [ t ] } = \mathcal { C } ^ { l } \mathcal { G } \left( C ^ { l } \Re \{ Z [ t ] \} - V _ { \mathrm { t h } } [ t ] \right) \frac { \partial \Re \{ \mathcal { Z } [ t ] \} } { \partial \mathcal { Z } [ t ] } ,
$$

$\mathcal { G } ( \cdot )$ denotes the surrogate gradient function. In this work, it is implemented as a double Gaussian function [72]. As shown in Eq. 15 and Eq. 16, the gradient during backpropagation depends only on the current timestep. Consequently, the incorporation of the adaptive threshold introduces no additional training complexity, while encouraging sparse spike activity and preserving low computational cost. Detailed proof is provided in the Appendix. B.

# 5.1 Compare with the SOTA methods

To validate the effectiveness of our proposed method, we conduct experiments on multiple time-series datasets. All experiments are conducted at least five times. First, we compare the performance of D-RF with other SOTA models on commonly datasets, including Spiking Heidelberg Digits (SHD) [8] with 250 timesteps, Sequential MNIST, Permuted Sequential MNIST (S/PS-MNIST) [31] with 784 timesteps, and the more challenging Sequential CIFAR10 (S-CIFAR10) [7] with 1024 timesteps. As presented in Table 1, D-RF achieves SOTA performance while using fewer or comparable parameters.

Table 1: Performance Comparison of Various Models.   
Additionally, experimental results demonstrate that the RF-based model consistently outperforms the similarly sized LIF model across all datasets. It further confirms the temporal modeling capabilities of RF neurons in long sequence tasks. Moreover, our model also demonstrates superior recognition performance compared to other dendritic models. Compared to the DH-LIF model [80], our approach enables parallel computation, effectively lowering the training speed associated with dendritic neurons. Compared to the PMSN model [7], our threshold resetting strategy prevents frequent spike generation and more effectively captures temporal dependencies. On the more challenging Sequential CIFAR10 dataset, our method achieves a recognition accuracy of $8 4 . 2 0 \%$ , representing a $2 . 1 6 \%$ improvement.

We also evaluate our approach on the more challenging LRA benchmark [60]. As shown in Table 2, our model achieves significantly higher recognition accuracy than other neural models. Notably, it achieves $6 0 . 0 2 \%$ accuracy on the ListOps task. It also demonstrates strong performance on tasks with longer timesteps, reaching $8 6 . 5 2 \%$ precision on the Text task (4096 timesteps) and $9 0 . 0 2 \%$ precision on the Retrieval task (4000 timesteps). For the Image Task, D-RF attains $8 5 . 3 2 \%$ accuracy which underperforming SpikingSSM [51]. This gap stems from the use of LayerNorm in SpikingSSMs, which reduces temporal variance. Furthermore, the performance gap between our model and ANNbased approaches like S4 [19] is no greater than $3 \%$ . Specifically, our model’s accuracy is $0 . 4 2 \%$ higher for ListOps tasks. These findings highlight the strong temporal modeling ability of our method.

Table 2: Comparison of Model Accuracy on LRA Benchmark.   
# 5.2 Sparser Spike with Accelerated Training

To evaluate the sparsity of the D-RF method, we compare the spike firing rates and theoretical energy consumption [45] with those of similar approaches on the LRA dataset [60]. As shown in Table 3, our model demonstrates a significant advantage. Specifically, on the ListOps task [39], it achieves a Spiking Rate of $9 . 8 \%$ and an energy consumption of $6 2 . 4 8 \mathrm { m J }$ . Moreover, on the Image tasks [30], the spike firing rate is reduced by $4 9 . 7 \%$ compared to the SD-TCM method. These results highlight the effectiveness of the adaptive threshold mechanism in enhancing energy efficiency.

Figure 3: Comparison of Spiking Behavior Across Different Methods: (a) The SD-TCM method exhibits continuous spiking activity, as reflected in its membrane potential and spike output. (b) The D-RF method shows sparser spike generation, indicating more efficient spiking behavior.

Additionally, we visualize the spiking behaviors of different reset methods to further the sparsity of our method. The SD-TCM model [24] assumes that a learnable decay constant can effectively approximate the reset process, with a static threshold. In contrast, our method dynamically adjusts the threshold based on previous timesteps. As shown in Fig. 3, the proposed method significantly increases spike sparsity, indicating greater potential for energy efficiency.

Our method also ensures high training efficiency. We compare the per-epoch training cost across different sequence lengths. As shown in Fig. 4(a), we visualize the average epoch time under a batch size of 128. The results indicate that the proposed method achieves higher execution efficiency as the sequence length increases. At a sequence length of 32768, our method achieves a $5 8 1 \times$ speedup over BPTT [68]. Furthermore, compared to the SDN method [51], our method also shows competitive performance, achieving $4 . 2 \times$ acceleration. We further validate the strategy on Text tasks (4096). As shown in Fig. 4(b), benefiting from highly parallelized membrane potential accumulation and spike generation processes, D-RF achieves faster simulation on GPU, yielding a $1 . 1 \times$ speedup. Moreover, the adaptive threshold mechanism enables the transformation of the serial accumulation-decay-firing process into a parallelizable form, resulting in up to $1 4 7 \times$ training acceleration. These results confirm that D-RF effectively addresses the high training cost.

Table 3: Comparison of Metrics across the LRA Benchmark.   
† Results reproduced by ourselves, as the original code is not publicly available.

Figure 4: Train Speed and Frequency Analysis of D-RF: (a) Comparison of Training Runtime. (b) Sequential vs. Parallel Training Cost: Our method accelerates both forward and backward propagation. (c) Frequency Responses of D-RF: D-RF exhibits a broader frequency response.

# 5.3 Ablation Experiment

To assess the impact of the dendritic structure and the adaptive threshold mechanism, we conduct ablation experiments on the S-CIFAR10 and ListOps datasets. We compare the performance in different numbers of dendrites $( \mathtt { n } = 1$ , 4, 8, 16). As shown in Table 4, the model performance improves with an increasing number of dendrites. Considering the

Table 4: Ablation Experiment   
trade-off between complexity and performance, we set the number of dendrites to $n = 4$ for the S-CIFAR10 dataset and $n = 8$ for the LRA dataset. As shown in Fig. 3(c), we visualize the frequency responses of individual dendritic branches. The results indicate that the proposed D-RF neuron captures nearly the entire frequency spectrum, further confirming the effectiveness of the dendritic structure. In addition, we evaluate the effectiveness of the adaptive threshold mechanism. Experimental results demonstrate that the adaptive threshold improves model performance, primarily by effectively suppressing the adverse impact of redundant feature information on the results.

# A.2 Discretization via Exponential Euler Method

We use the exponential Euler method to discretize the continuous differential equation as follows:

$$
z ( t + \delta ) = \exp \left\{ ( b + \mathrm { i } \omega ) \delta \right\} z ( t ) + \int _ { t } ^ { t + \delta } \exp \{ ( b + i \omega ) ( t + \delta - s ) \} \mathcal { T } ( s ) d s ,
$$

where $\delta$ is discrete the timesteps. Assuming that the input $\mathcal { T } ( s )$ remains approximately constant over the small interval $[ t , t + \delta ]$ . This discretization can be derived as follows:

$$
\begin{array} { r l } & { z ( t + \delta ) = \exp \{ ( b + \mathrm { i } \omega ) \delta \} z ( t ) + \displaystyle \int _ { t } ^ { t + \delta } \exp \{ ( b + \mathrm { i } \omega ) ( t + \delta - s ) \} Z ( s ) d s } \\ & { \qquad \approx \exp \{ ( b + \mathrm { i } \omega ) \delta \} z ( t ) + Z ( t ) \displaystyle \int _ { t } ^ { t + \delta } \exp \{ ( b + \mathrm { i } \omega ) ( t + \delta - s ) \} d s } \\ & { \qquad = \exp \{ ( b + \mathrm { i } \omega ) \delta \} z ( t ) + Z ( t ) \displaystyle \left[ \frac { - 1 } { b + \mathrm { i } \omega } \exp \{ ( b + \mathrm { i } \omega ) ( t + \delta - s ) \} \right] _ { s = t } ^ { s = t + \delta } } \\ & { \qquad = \exp \{ ( b + \mathrm { i } \omega ) \delta \} z ( t ) + Z ( t ) \Big ( \displaystyle \frac { - 1 } { b + \mathrm { i } \omega } e ^ { 0 } - \displaystyle \frac { - 1 } { b + \mathrm { i } \omega } \exp \{ ( b + \mathrm { i } \omega ) \delta \} \Big ) } \\ & { \qquad = \exp \{ ( b + \mathrm { i } \omega ) \delta \} z ( t ) + Z ( t ) \displaystyle \frac { 1 - \exp \{ ( b + \mathrm { i } \omega ) \delta \} } { b + \mathrm { i } \omega } . } \end{array}
$$

When $\delta  0$ , the second term can be represented using Taylor expansion as:

$$
\mathcal { I } ( t ) \frac { 1 - \exp \{ ( b + \mathrm { i } \omega ) \delta \} } { b + \mathrm { i } \omega } \approx \delta \mathcal { I } ( t ) + \mathcal { O } ( \delta ^ { 2 } ) .
$$

Therefore, the discretized form of Eq.1 can be expressed as:

$$
z [ t ] = \exp \{ ( b + i \omega ) \delta \} z [ t - 1 ] + \delta \mathcal { T } [ t ] .
$$

$z [ t ]$ represents the complex state at discrete timestep $t , \delta$ is the time interval, and $\mathcal { T } [ t ]$ is the external input at timestep $t$ .
