# 4 Method

## Figure caption (what the figure must convey)

Figure 2: Encode-process-decode architecture of CALM-PDE. The encoder reduces the spatial dimension and increases the channel dimension. It is based on multiple CALM layers, which perform continuous convolution on learnable query points constrained to an epsilon neighborhood.

## Method section

# 4 Method

First, we introduce the CALM layer, which enhances continuous convolutional layers and acts as a building block for the architecture. Thereafter, we describe the encoder, processor for latent time-stepping, and decoder of the CALM-PDE model. Finally, we elaborate on the training strategy.

# 4.1 Learning Continuous Convolutions with Adaptive Query Points

We follow the formulation of a deep parametric continuous convolutional layer in Equation (4) introduced by Wang et al. (2018) and propose the following improvements for encoding and decoding PDE solutions, which yield the CALM layer used for the encoder and decoder.

Parametrization of Kernel Function. We use a 2-layer MLP that takes $a - \alpha$ as input to parameterize the continuous kernel function $k _ { i , o } ( a - \alpha )$ . The translation $a - \alpha$ is encoded with Random Fourier Features (RFF; Li et al. (2021a)) to allow the kernel function to be less smooth (i.e., a small change in the input translation can lead to large output changes in the weight) which could be beneficial for high-frequency content where slightly different translation vectors should result in a large difference. Thus, the parametrized kernel function is given as $k _ { i , o } ( a - \alpha ) = \mathtt { M L P } \big ( \mathtt { R F F } ( a - \alpha ) \big ) _ { i , o }$ where $i$ is the $i ^ { t h }$ input channel and $o$ the $o ^ { t h }$ output channel.

Epsilon Neighborhood and Distance Weighting. We limit the receptive field by considering only the input points $\alpha _ { n }$ within an epsilon neighborhood of the query point $a _ { j }$ , similar to Wang et al. (2018). The epsilon is dynamically computed by taking the $p ^ { t h }$ percentile of the Euclidean distances from $a _ { j }$ to all input points $\alpha _ { i }$ , similar to the mechanism proposed by Chen & Wu (2024). Thus, the hyperparameter $p$ controls the size of the epsilon neighborhood or receptive field in a relative fashion. Consequently, the size of the epsilon neighborhood varies depending on how densely the spatial points are sampled. In densely sampled regions, the epsilon neighborhood is smaller compared to sparsely sampled regions, with a larger epsilon neighborhood. We denote the receptive field based on this mechanism as $\mathtt { R F } ( a _ { j } ) = \{ \alpha _ { n } \overset { \cdot } { \in } \mathcal { A } \mid \| a _ { j } - \alpha _ { n } \| \le \epsilon ( a _ { j } ) \}$ where $\epsilon ( a _ { j } )$ is the $p ^ { t h }$ percentile of the Euclidean distances from $a _ { j }$ to all input points $\alpha _ { n } \in \mathcal { A }$ . Furthermore, we introduce a distance weighting to the kernel function $k$ . We use softmax with temperature $T$ , similar to a Gaussian kernel, to represent the distances normalized to $[ 0 , 1 ]$ within the epsilon neighborhood, which yields

$$
k _ { i , o } ( a - \alpha ) = \mathtt { M L P } \big ( \mathtt { R F F } ( a - \alpha ) \big ) _ { i , o } \frac { \exp \Big ( - \frac { \| a - \alpha \| ^ { 2 } - \operatorname* { m i n } ( a ) } { T ( \operatorname* { m a x } ( a ) - \operatorname* { m i n } ( a ) ) } \Big ) } { \displaystyle \sum _ { \alpha _ { j } \in \mathtt { R F } ( a ) } \exp \Big ( - \frac { \| a - \alpha _ { j } \| ^ { 2 } - \operatorname* { m i n } ( a ) } { T ( \operatorname* { m a x } ( a ) - \operatorname* { m i n } ( a ) ) } \Big ) }
$$

for the kernel function with $\operatorname* { m i n } ( a ) = \operatorname* { m i n } _ { \alpha _ { j } \in \mathtt { R F } ( a ) } \| a - \alpha _ { j } \| ^ { 2 }$ . This emphasizes input points closer to the query point within the epsilon neighborhood. The softmax also serves as a normalization factor for the Monte Carlo integration. The combination of the limited receptive field and distance weighting is a locality inductive bias, which is helpful because local patterns are often more important in PDE-solving (Chen & Wu, 2024). Part (i) of Figure 2 shows the receptive field and the distance weighting within the receptive field.

Learnable Query Points. In continuous convolution, the input and output points do not have to be the same. This means that downsampling and upsampling are inherently supported, in contrast to CNNs, where strided convolution and variants are needed for downsampling. This allows us to reduce the number of points for encoding and to increase the number of points for decoding. We propose to make the query points for both encoding and decoding learnable. This allows the model to sample more densely in regions with important characteristics (e.g., a region that contains turbulence or an obstacle). The query positions are initially uniformly sampled from the domain $\Omega$ . We assume that $\Omega$ is normalized in a range r the initialization of the $[ 0 , 1 )$ which yields y points in 2D $A = \bar { \{ } a _ { j } \} _ { j = 1 } ^ { K } = \{ ( x _ { j } , y _ { j } ) \} _ { j = 1 } ^ { K }$ with s can $x _ { j } , y _ { j } \sim \mathcal { U } ( 0 , 1 )$ sampling $K$ query points from the underlying mesh. We call this initialization method of the query points as “mesh prior”. During the training, the query points are moved with a variant of stochastic gradient descent such as Adam (Kingma & Ba, 2017) as $\begin{array} { r } { ( x _ { j } , y _ { j } ) ^ { \top }  ( x _ { j } , y _ { j } ) ^ { \top } - \eta \frac { \partial \mathcal { L } _ { \theta } } { \partial ( x _ { j } , y _ { j } ) ^ { \top } } \quad \forall j } \end{array}$ where $\eta$ denotes the learning rate and $\mathcal { L } _ { \theta }$ the cost function. The kernel function provides feedback in which direction to move, and the softmax function in Equation (5) avoids hard cuts caused by the learnable query points and epsilon neighborhood by weighting the input points on the boundary of the epsilon neighborhood lower. The learnable query points are illustrated in part (ii) of Figure 2.

Kernel Modulation. We allow each query point to have a customized filter kernel (i.e., different kernel weights for the same or similar translation vectors). This way, there can be multiple query points at the same location, each paying attention to different features. This could be helpful for simulations that contain a geometry or obstacles (e.g., many query points close to the obstacle, but each query learns different characteristics). The kernel modulation is done by scaling and shifting the intermediate representations (Perez et al., 2018) of the MLP in Equation (5). Each query point has a location as well as scaling and shifting parameters. We denote the modulated kernel function as

$$
\begin{array} { r } { k _ { i , o } ( a - \alpha ) = \bigg ( W _ { 2 } \cdot \sigma \Big ( \big ( W _ { 1 } \cdot \mathtt { R F F } ( a - \alpha ) + b _ { 1 } \big ) \odot \gamma _ { a } + \beta _ { a } \Big ) + b _ { 2 } \bigg ) _ { i , o } } \end{array}
$$

where we exclude the distance weighting for the sake of simplicity. $W$ denotes a weight matrix with a suitable shape, $\sigma$ is a non-linearity, and $\gamma _ { a } , \beta _ { a }$ are the scale and shift for query point $a$ , respectively. Part (iii) of Figure 2 demonstrates that the kernel modulation enables query points, despite having identical receptive fields and translation vectors of input points, to output different kernel weights.

Periodic Boundaries. PDE solutions often involve periodic boundary conditions. Thus, we adapt the translation vector $a - \alpha$ to account for periodic boundaries for the kernel function if the solution has a periodic boundary.

CALM Layer. A non-linearity follows the continuous convolution operation, which completes the CALM layer. Hence, the CALM layer with the previously defined kernel function $k$ is given as

$$
l ( f , \pmb { \mathscr { A } } , \pmb { A } ) = \{ ( f * k ) ( a _ { j } ) \} _ { j = 1 } ^ { N ^ { \prime } } , \quad ( f * k ) _ { o } ( a _ { j } ) = \sigma \biggl ( \sum _ { i = 1 } ^ { N _ { i } } \sum _ { m \in \mathbb { R } \mathbb { P } ( a _ { j } ) } f _ { i } ( \alpha _ { m } ) \cdot k _ { i , o } ( a _ { j } - \alpha _ { m } ) + b _ { o } \biggr )
$$

where $f$ and $\mathcal { A }$ refers to the sampled input and $A$ to the query points. The query points are learnable, except for the final decoding layer, where the query points correspond to the queried spatial points. $\sigma$ corresponds to a suitable non-linearity such as ReLU or GELU, and $b _ { o }$ is the bias for the $o ^ { t h }$ channel.

# 4.2 Neural Architecture for Discretization-Agnostic Reduced-Order PDE-Solving

The architecture of the CALM-PDE model follows an encode-process-decode paradigm (SanchezGonzalez et al., 2020). Figure 2 shows an overview of the CALM-PDE architecture.

Encoder. We stack multiple CALM layers together for the encoder. Each layer increases the number of channels (the number of output channels is larger than the number of input channels, i.e., $N _ { o } \gg N _ { i }$ ) and reduces the number of (spatial) points (the number of query points is much smaller than the number of input points, i.e., $| A | \ll | A | ,$ . This design is similar to CNN-based encoders, which reduce the spatial size of the feature maps and increase the number of feature maps to encourage hierarchical feature learning. The output of the encoder $e _ { \theta }$ is a set of latent tokens $Z ^ { t }$ for time $t$ and their corresponding positions $P$ . We denote the encoder as

$$
e _ { \theta } ( \{ u ^ { t } ( \omega _ { n } ) \} _ { n = 1 } ^ { N } , \{ \omega _ { n } \} _ { n = 1 } ^ { N } ) = \Big ( \underbrace { l _ { k } \big ( . . . l _ { 1 } ( \{ u ^ { t } ( \omega _ { n } ) \} _ { n = 1 } ^ { N } , \{ \omega _ { n } \} _ { n = 1 } ^ { N } , A _ { 1 } ) , A _ { k - 1 } , A _ { k } \big ) } _ { : = Z ^ { t } \in \mathbb { R } ^ { l \times d } } , \underbrace { A _ { k } } _ { : = P } \Big )
$$

where $k$ denotes the number of layers, $l$ is a CALM layer, $\{ u ^ { t } ( \omega _ { n } ) \} _ { n = 1 } ^ { N }$ describes the solution function at time input solution. $t$ evaluated at the locote that the positions ons are $\{ \omega _ { n } \} _ { n = 1 } ^ { N }$ . fi $Z ^ { t }$ and  afte $P$ n=1 are the final representations ofhe training, and independent of $P$ $u ^ { t }$

Processor for Latent Time-Stepping. The model evolves the dynamics within the latent space through an autoregressive prediction. In particular, the processor $\psi _ { \boldsymbol { \theta } }$ predicts the difference from the latent tokens $Z ^ { t }$ at time $t$ to the future latent tokens $Z ^ { t + \Delta t } = \Delta t \cdot \psi _ { \boldsymbol \theta } ( Z ^ { t } , P ) + Z ^ { t }$ . To obtain the solution for a timestep $t + n \cdot \Delta t$ , the processor is applied $n$ times iteratively to completely evolve the dynamics in the latent space (latent time-stepping). We opt for a Transformer model (Vaswani et al., 2017) since attention allows the processor to capture global information from local tokens, and latent tokens can dynamically interact with each other. For instance, the processor can learn the dynamics of a moving vortex in a CFD simulation by adapting the latent tokens on the path of the moving vortex and pushing it from one position to another. We include the positional information of the latent tokens into self-attention using the Euclidean distance, similar to Chen & $\mathrm { W u }$ (2024). We refer to Appendix E.2 for details. Using the processor to predict the residual and scaling it with the temporal resolution $\Delta t$ can be understood as solving a NODE parametrized by $\psi _ { \boldsymbol { \theta } }$ , which is given as $\begin{array} { r } { \bar { Z } ( t + \Delta t ) = Z ( t ) + \int _ { t } ^ { t + \Delta t } \psi _ { \theta } ( Z ( \tau ) , P ) d \tau } \end{array}$ with an explicit Euler solver. Thus, the processor implicitly defines a vector field that could be integrated with solvers more advanced than the explicit Euler method, such as a Runge-Kutta solver.

Decoder. The decoder $d _ { \theta }$ is also based on multiple CALM layers that reduce the number of channels and increase the number of spatial points. The decoder takes the latent tokens $Z ^ { t }$ , positions $P$ , and a set of query points $\{ \omega _ { j } \} _ { j = 1 } ^ { N ^ { \prime } }$ as input and outputs the solution in the physical space for the queried points. The decoder with $k$ layers is given as

$$
\begin{array} { r l } & { d _ { \theta } ( Z ^ { t } , P , \{ \omega _ { j } \} _ { j = 1 } ^ { N ^ { \prime } } ) = l _ { k } \Big ( l _ { k - 1 } \big ( \ldots l _ { 1 } ( Z ^ { t } , P , A _ { 1 } ) , A _ { k - 2 } , A _ { k - 1 } \big ) , A _ { k - 1 } , \{ \omega _ { j } \} _ { j = 1 } ^ { N ^ { \prime } } \Big ) } \\ & { \qquad = \{ u ^ { t } ( \omega _ { j } ) \} _ { j = 1 } ^ { N ^ { \prime } } } \end{array}
$$

which maps from the queried spatial points ens . $Z ^ { t }$ and their position $P$ to the physical domain for the given set of $\{ \omega _ { j } \} _ { j = 1 } ^ { N ^ { \prime } }$

# 4.3 Training Procedure

We opt for an end-to-end training procedure because we found it to be more stable compared to a two-stage training procedure that first trains the encoder-decoder using a self-reconstruction loss and, after that, trains the processor to learn the latent dynamics (Yin et al., 2023; Serrano et al., 2024). The end-to-end training consists of a curriculum strategy that slowly increases the trajectory length during training (Li et al., 2023a) and a randomized starting points strategy (Brandstetter et al., 2022; Hagnberger et al., 2024) that randomly samples ICs along the trajectory. Besides future timesteps, the model predicts the IC, which we incorporate as self-reconstruction into the loss function.
